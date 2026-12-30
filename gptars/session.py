"""Serial host event loop. Only trusted fixtures supply time, audio and status."""

from copy import copy
from queue import Empty, SimpleQueue
from threading import Thread

from .audio import TurnGate
from .dialogue import Assistant
from .status import Receiver, validate_view

IDLE, LISTENING, THINKING, SPEAKING = range(4)


def _answer(assistant, data):
    try:
        return assistant.from_whisper(data)
    except (ValueError, TypeError, KeyError, RuntimeError):
        return None


class Session:
    """Use one owner thread. Keep calling view() while a worker is busy.

    Tokens are identity capabilities, never serial numbers. No model output
    or conversational command is accepted at the observation boundary.
    """

    def __init__(self, *, selector=None):
        self._receiver = Receiver()
        self._gate = TurnGate()
        self._assistant = Assistant(selector=selector)
        self._async_only = selector is not None
        self._thread = None
        self._job = None
        self._mic, self._worker = "UNKNOWN", False
        self._now = -1
        self._source_at = self._frame_at = self._deadline = None
        self._stage = IDLE
        self.ticket = None
        self.cancellations = 0
        self.last_cancel = None

    def _retire(self, reason=None, *, keep_onset=False):
        if reason and self._stage != IDLE:
            self.cancellations += 1
            self.last_cancel = reason
        self.ticket = self._deadline = self._job = None
        self._stage = IDLE
        if not keep_onset:
            self._gate.reset()

    def _stop(self, reason):
        self._retire(reason)
        self._frame_at = None
        self._assistant.forget()

    def _advance(self, ms):
        if type(ms) is not int or ms < 0 or ms < self._now:
            self._receiver.flush()
            self._mic, self._worker, self._source_at = "UNKNOWN", False, None
            self._stop("clock_fault")
            raise ValueError("Expected monotonic milliseconds")
        self._now = ms
        if self._source_at is not None and ms - self._source_at >= 120:
            self._mic, self._worker, self._source_at = "UNKNOWN", False, None
            self._stop("feedback_expired")
        if self._frame_at is not None and ms - self._frame_at >= 60:
            self._stop("frame_gap")
        if self._deadline is not None and ms >= self._deadline:
            self._stop("worker_timeout" if self._stage == THINKING else "playback_timeout")

    def view(self, ms):
        self._advance(ms)
        view = self._receiver.view(ms, self._mic, self._stage, self._worker)
        if view["reason"] != "OK":
            self._stop(view["reason"].lower())
        validate_view(view)
        return view

    def source(self, mic, worker, ms):
        self._advance(ms)
        self._mic = mic if type(mic) is str and mic in ("OPEN", "MUTED") else "UNKNOWN"
        self._worker = worker is True
        self._source_at = ms
        self.view(ms)

    def packet(self, data, ms, *, fragment=False):
        """Feed a complete datagram or part of a stream. False can mean incomplete."""
        self._advance(ms)
        receive = self._receiver.feed_chunk if fragment else self._receiver.feed
        accepted = receive(data, ms)
        self.view(ms)
        return accepted

    def drained(self, ms):
        """The trusted source has discarded all queued bytes and partial reads."""
        self._advance(ms)
        self._stop("drain")
        self._receiver.transport_drained()

    def feed(self, ms, frame, reference=None):
        if self.view(ms)["reason"] != "OK":
            return []
        if self._frame_at is not None and ms - self._frame_at < 15:
            self._stop("timing_fault")
            return ["timing_fault"]
        self._frame_at = ms
        if self._stage == SPEAKING and reference is None:
            self._stop("reference_missing")
            return ["reference_missing", "cancel"]
        try:
            event = self._gate.feed(frame, reference if self._stage == SPEAKING else None)
        except ValueError:
            self.source(None, False, ms)
            return ["audio_fault"]
        if event == "start":
            events = [event]
            if self._stage in (THINKING, SPEAKING):
                reason = "interrupt" if self._stage == SPEAKING else "cancel"
                self._retire(reason, keep_onset=True)
                events.insert(0, reason)
            self._stage = LISTENING
            return events
        if event == "endpoint":
            self._stage, self.ticket, self._deadline = THINKING, object(), ms + 4000
        if event == "utterance_timeout":
            self._retire(event)
        return [event] if event else []

    def _current(self, ms, token, stage):
        return (
            self.view(ms)["reason"] == "OK"
            and token is not None
            and token is self.ticket
            and self._stage == stage
        )

    def _accept(self, ms, reply):
        if reply is None:
            self._retire("invalid_result")
            return None
        # Speech may have begun while recognition was still pending.
        self._stage, self._deadline = SPEAKING, ms + 8000
        return reply

    def recognized(self, ms, token, data):
        """Fast deterministic completion only. Model selection always uses submit."""
        if not self._current(ms, token, THINKING) or self._job or self._async_only:
            return None
        return self._accept(ms, _answer(self._assistant, data))

    def submit(self, ms, token, data):
        """Run one recognition result off the event loop. No work queue builds up."""
        if not self._current(ms, token, THINKING) or self._job:
            return False
        if self._thread is not None and self._thread.is_alive():
            return False
        # Snapshot only immutable strings. A caller may reuse or overwrite the
        # recognition dictionary as soon as submit returns.
        try:
            text, language = Assistant.decode(data)
        except ValueError:
            self._retire("invalid_result")
            return False
        # Topic memory belongs to this job until collection. Only the selector
        # circuit breaker is shared, so cancellation cannot re-enable a stalled call.
        assistant, inbox = copy(self._assistant), SimpleQueue()

        def run():
            try:
                result = assistant.ask(text, language)
            except Exception:
                # A failed worker must not print user content or its traceback.
                result = None
            inbox.put(result)

        self._thread = Thread(target=run, daemon=True)
        self._job = (assistant, inbox)
        try:
            self._thread.start()
        except RuntimeError:
            self._stop("worker_failed")
            return False
        return True

    def collect(self, ms, token):
        """Check a worker without waiting. A retired ticket cannot consume another result."""
        if not self._current(ms, token, THINKING) or self._job is None:
            return None
        assistant, inbox = self._job
        try:
            reply = inbox.get_nowait()
        except Empty:
            return None
        self._job = None
        if reply is not None:
            self._assistant = assistant
        return self._accept(ms, reply)

    def permitted(self, ms, token):
        """Call immediately before every output block."""
        return self._current(ms, token, SPEAKING)

    def finish(self, ms, token):
        if not self.permitted(ms, token):
            return False
        self._retire(keep_onset=True)
        return True
