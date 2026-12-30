"""Receive-only v1 telemetry and Console 03 snapshots. No I/O or control path.

Times are monotonic host milliseconds. CRC detects damage, not spoofing.
A displayed Stopped label says nothing about physical standstill.
"""

from dataclasses import dataclass
from struct import Struct
from zlib import crc32

PAYLOAD = Struct("<2sBB4I")
CHECK = Struct("<I")
SIZE = PAYLOAD.size + CHECK.size
STATES = ("OFF", "READY", "STEP", "FAULT")
LABELS = ("Standby", "Listening", "Thinking", "Speaking")
MICS = ("UNKNOWN", "OPEN", "MUTED")
DEAD_MS = 250
MASK = 2**32 - 1
_FIELDS = {"v", "controller", "fault_bits", "age_ms", "mic", "label", "reason"}


@dataclass(frozen=True)
class Sample:
    state: str
    boot: int
    seq: int
    tick_ms: int
    fault_bits: int


def _valid_prefix(data):
    """Reject damage as soon as constrained fields or CRC bytes arrive."""
    if not data.startswith(b"GT\x01"[: len(data)]):
        return False
    if len(data) >= 4 and data[3] >= len(STATES):
        return False
    if len(data) >= 8 and not any(data[4:8]):
        return False
    if len(data) > 16 and data[3] != 3 and any(data[16:20]):
        return False
    if len(data) >= PAYLOAD.size:
        bits = int.from_bytes(data[16:20], "little")
        if bits > 0xFFF or bool(bits) != (data[3] == 3):
            return False
        return CHECK.pack(crc32(data[:20])).startswith(data[20:])
    return True


def decode(packet: bytes) -> Sample:
    if type(packet) is not bytes or len(packet) != SIZE or not _valid_prefix(packet):
        raise ValueError("Invalid v1 status packet")
    _, _, index, *values = PAYLOAD.unpack_from(packet)
    return Sample(STATES[index], *values)


def _display(controller, mic, stage, voice_ok):
    if controller == "UNKNOWN":
        return "Stopped", "STATUS_UNKNOWN"
    if controller == "FAULT":
        return "Stopped", "MOTION_FAULT"
    if mic == "UNKNOWN":
        return "Stopped", "MIC_UNKNOWN"
    if mic == "MUTED":
        return "Muted", "HARD_MUTE"
    if voice_ok is not True or type(stage) is not int or not 0 <= stage < len(LABELS):
        return "Stopped", "VOICE_OFFLINE"
    return LABELS[stage], "OK"


def validate_view(view: dict) -> None:
    """Reject partial, contradictory or extended snapshots without logging input."""
    if (
        type(view) is not dict
        or any(type(k) is not str for k in view)
        or view.keys() != _FIELDS
        or type(view["v"]) is not int
        or view["v"] != 1
        or any(type(view[k]) is not str for k in ("controller", "mic", "reason", "label"))
    ):
        raise ValueError("Invalid snapshot fields")
    state, mic, label = view["controller"], view["mic"], view["label"]
    age, bits = view["age_ms"], view["fault_bits"]
    if state == "UNKNOWN":
        if age is not None or bits is not None:
            raise ValueError("Unknown status cannot retain readings")
    elif (
        state not in STATES
        or type(age) is not int
        or not 0 <= age < DEAD_MS
        or type(bits) is not int
        or not 0 <= bits <= 0xFFF
        or bool(bits) != (state == "FAULT")
    ):
        raise ValueError("Invalid controller reading")
    stage = LABELS.index(label) if label in LABELS else None
    if mic not in MICS or (label, view["reason"]) != _display(state, mic, stage, True):
        raise ValueError("Inconsistent Console 03 state")


class Receiver:
    """One initially drained segment. Loss latches until transport_drained()."""

    def __init__(self):
        self.transport_drained()

    def flush(self):
        self.needs_drain = True
        self.last = None
        self.fresh = False
        self._partial = b""
        self._clock = -1
        self._start = self._arrival = self._lag = 0

    def transport_drained(self):
        """Trusted caller has discarded any queued bytes outside this object."""
        self.flush()
        self.needs_drain = False

    def _advance(self, now):
        # Enforce expiry *before* a new arrival could mask the preceding gap.
        if (
            type(now) is not int
            or now < 0
            or now < self._clock
            or (self.last is not None and self._lag + now - self._arrival >= DEAD_MS)
            or (self._partial and now - self._start > 90)
        ):
            self.flush()
        else:
            self._clock = now

    def _accept(self, sample, now):
        if self.last is not None:
            gap = now - self._arrival
            dt = (sample.tick_ms - self.last.tick_ms) & MASK
            self._lag = max(0, self._lag + gap - dt)
            if (
                sample.boot != self.last.boot
                or ((sample.seq - self.last.seq) & MASK) != 1
                or not 40 <= dt <= 60
                or not 20 <= gap <= 90
            ):
                self.flush()
                return False
            self.fresh = True
        self.last, self._arrival = sample, now
        return self.fresh

    def feed(self, packet: bytes, now: int) -> bool:
        """Require exactly one whole frame with no outstanding partial read."""
        if self._partial or type(packet) is not bytes or len(packet) != SIZE:
            self.flush()
            return False
        return self.feed_chunk(packet, now)

    def feed_chunk(self, data: bytes, now: int) -> bool:
        """Timestamp completion of a frame. Retain at most 23 trailing bytes.

        False also covers an unfinished frame and the first acquisition sample.
        Two completions in one read would share a timestamp and violate the
        arrival window. Never invent timestamps or scan past corrupted bytes.
        """
        self._advance(now)
        if self.needs_drain:
            return False
        if type(data) is not bytes or len(self._partial) + len(data) >= 2 * SIZE:
            self.flush()
            return False
        buf = self._partial + data
        if not self._partial or len(buf) >= SIZE:
            self._start = now
        accepted = False
        if len(buf) >= SIZE:
            try:
                sample = decode(buf[:SIZE])
            except ValueError:
                self.flush()
                return False
            accepted = self._accept(sample, now)
            if self.needs_drain:
                return False
            buf = buf[SIZE:]
        if self.last and len(buf) > 4:
            boot = self.last.boot.to_bytes(4, "little")
            seq = ((self.last.seq + 1) & MASK).to_bytes(4, "little")
            if not (boot + seq).startswith(buf[4:12]):
                self.flush()
                return False
        if not _valid_prefix(buf):
            self.flush()
            return False
        self._partial = buf
        return accepted

    def view(self, now: int, mic: str, stage: int, voice_ok: bool) -> dict:
        self._advance(now)
        if type(now) is not int or now < 0:
            raise ValueError("Expected monotonic milliseconds")
        if type(mic) is not str or mic not in MICS:
            mic = "UNKNOWN"
        state = self.last.state if self.fresh else "UNKNOWN"
        label, reason = _display(state, mic, stage, voice_ok)
        return dict(
            v=1,
            controller=state,
            mic=mic,
            label=label,
            reason=reason,
            age_ms=self._lag + now - self._arrival if self.fresh else None,
            fault_bits=self.last.fault_bits if self.fresh else None,
        )
