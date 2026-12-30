"""Small synthetic turn detector for 20 ms, 16 kHz mono frames."""

import math

SAMPLES = 320
ONSET = 3


def _block(values):
    if type(values) not in (list, tuple) or len(values) != SAMPLES:
        raise ValueError("Expected 320 samples")
    if any(type(x) not in (int, float) or not -1 <= x <= 1 for x in values):
        raise ValueError("Invalid normalized sample")
    return values


def _loud(frame, reference):
    """Fit a single delayed echo path on the same 288 samples at each shift."""
    signal = _block(frame)
    if reference is not None:
        ref = _block(reference)
        signal = signal[16:-16]
        best = 0
        match = None
        for offset in range(33):
            segment = ref[offset : offset + len(signal)]
            energy = sum(x * x for x in segment)
            if energy <= 1e-9:
                continue
            projection = sum(x * y for x, y in zip(signal, segment))
            score = projection * projection / energy
            if score > best:
                best = score
                match = (segment, projection / energy)
        if match:
            segment, gain = match
            signal = [x - gain * y for x, y in zip(signal, segment)]
    return math.fsum(x * x for x in signal) >= SAMPLES * 0.015**2


class TurnGate:
    """One pure signal gate, independent of the assistant and status receiver."""

    def __init__(self):
        self.reset()

    def reset(self):
        self.listening = False
        self.run = self.age = self.pause = self.quiet = 0

    def feed(self, frame, reference=None):
        loud = _loud(frame, reference)
        if not self.listening:
            self.run = self.run + 1 if loud else 0
            if self.run < ONSET:
                return None
            self.listening = True
            self.age = ONSET
            return "start"
        self.age += 1
        if loud:
            self.pause = max(self.pause, self.quiet)
            self.quiet = 0
        else:
            self.quiet += 1
        if self.quiet >= min(40, max(18, 12 + self.pause)):
            self.reset()
            return "endpoint"
        if self.age >= 300:
            self.reset()
            return "utterance_timeout"
        return None
