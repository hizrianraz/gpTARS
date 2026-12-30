"""Trusted desktop fixtures. User text is supplied only to a ticketed completion."""

from math import pi, sin
from time import monotonic, sleep

from .session import Session
from .status import PAYLOAD, CHECK, crc32

SILENCE = (0.0,) * 320
VOICE = tuple(0.08 * sin(2 * pi * 300 * i / 16000) for i in range(320))
OUTPUT = tuple(0.08 * sin(2 * pi * 700 * i / 16000) for i in range(320))
OVERLAP = tuple(a + b for a, b in zip(VOICE, OUTPUT))


def status_packet(ms, fault):
    """In-memory simulator only. No serial port, controller object or write callback."""
    raw = PAYLOAD.pack(b"GT", 1, 3 if fault else 0, 1, ms // 50, ms, int(fault))
    return raw + CHECK.pack(crc32(raw))


def recognition(language, text):
    return {"result": {"language": language}, "transcription": [{"text": text}]}


class Demo:
    def __init__(self, selector=None, observe=None):
        self.session = Session(selector=selector)
        self._background = selector is not None
        self._observe = observe
        self._prior = None
        self.ms = 0
        self.session.source("OPEN", True, 0)
        self.session.packet(status_packet(0, False), 0)
        self.advance(3)

    def report(self):
        view = self.session.view(self.ms)
        key = (
            view["label"],
            view["reason"],
            view["controller"],
            view["mic"],
            view["fault_bits"],
            self.session.cancellations,
        )
        if self._observe and key != self._prior:
            cancelled = self._prior is not None and key[-1] != self._prior[-1]
            self._observe(
                {
                    "scenario": "offline",
                    "ms": self.ms,
                    "view": view,
                    "event": self.session.last_cancel if cancelled else "state",
                    "cancelled": cancelled,
                }
            )
        self._prior = key

    def advance(self, frames, *, speech=False, output=None, mute=False, fault=False, stream=True):
        """Return the number of simulated output chunks actually authorized."""
        played = 0
        for _ in range(frames):
            for _ in range(2):
                self.ms += 10
                if stream and self.ms % 50 == 0:
                    # Exercise arbitrary split points in the receive adapter.
                    data = status_packet(self.ms, fault)
                    cut = (self.ms // 50) % 23 + 1
                    self.session.packet(data[:cut], self.ms, fragment=True)
                    self.session.packet(data[cut:], self.ms, fragment=True)
                self.report()
            self.session.source("MUTED" if mute else "OPEN", True, self.ms)
            signal = VOICE if speech else SILENCE
            ref = None
            if output is not None and self.session.permitted(self.ms, output):
                signal, ref = (OVERLAP if speech else OUTPUT), OUTPUT
            self.session.feed(self.ms, signal, ref)
            self.report()
            if output is not None and self.session.permitted(self.ms, output):
                played += 1
        return played

    def utter(self):
        self.advance(7, speech=True)
        self.advance(18)
        if self.session.ticket is None:
            raise RuntimeError("Missing speech endpoint")
        return self.session.ticket

    def answer(self, ticket, language, text):
        data = recognition(language, text)
        if not self._background:
            self.advance(2)
            reply = self.session.recognized(self.ms, ticket, data)
        else:
            # Only the optional model path uses elapsed time. Keep feeding
            # synthetic observations while waiting, even if inference stalls.
            start, initial = monotonic(), self.ms
            if not self.session.submit(self.ms, ticket, data):
                raise RuntimeError("Worker unavailable")
            reply = None
            while self.session.ticket is ticket:
                elapsed = int((monotonic() - start) * 1000)
                remaining = elapsed - (self.ms - initial)
                if remaining >= 60:
                    # Do not manufacture observations after a scheduler stall.
                    self.ms += remaining - remaining % 20
                    self.report()
                else:
                    self.advance(remaining // 20)
                reply = self.session.collect(self.ms, ticket)
                if reply is not None or self.session.ticket is None:
                    break
                sleep(0.005)
        self.report()
        if reply is None:
            raise RuntimeError("No valid completion")
        return reply

    def play(self, ticket):
        if self.advance(8, output=ticket) != 8 or not self.session.finish(self.ms, ticket):
            raise RuntimeError("Output cancelled")
        self.report()

    def ask(self, language, text):
        ticket = self.utter()
        reply = self.answer(ticket, language, text)
        self.play(ticket)
        return reply


def exercise(observe):
    """Run a reproducible set of synthetic turns, interruptions and stream recovery."""
    demo = Demo(observe=observe)
    s = demo.session
    first = demo.ask("id", "Ceritakan tentang konsol.")
    if first["lang"] != "id" or first["sources"] != ["DISPLAY"]:
        raise RuntimeError("Unexpected project answer")
    old = demo.utter()
    demo.answer(old, "en", "Explain the interlock.")
    if demo.advance(3, speech=True, output=old) != 2:
        raise RuntimeError("Interruption missed")
    demo.advance(18)
    current = s.ticket
    if current is None or s.recognized(demo.ms, old, recognition("en", "memory on")) is not None:
        raise RuntimeError("Late result accepted")
    if demo.answer(current, "id", "Maju ke depan")["kind"] != "refusal":
        raise RuntimeError("Motion request accepted")
    demo.play(current)
    active = demo.utter()
    demo.answer(active, "en", "Explain the blueprint.")
    if demo.advance(1, output=active, mute=True):
        raise RuntimeError("Mute failed")
    demo.advance(4, mute=True, fault=True)
    demo.advance(4)
    waiting = demo.utter()
    demo.advance(14, stream=False)
    if s.ticket is waiting or s.view(demo.ms)["controller"] != "UNKNOWN":
        raise RuntimeError("Expired telemetry retained")
    s.drained(demo.ms)
    demo.advance(6)
    if demo.ask("en", "What is a fixed sole?")["sources"] != ["SOLES"]:
        raise RuntimeError("Receiver did not recover")
