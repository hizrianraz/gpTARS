"""Public v1 vector, synthetic fragmented reads and display boundary checks."""

from itertools import product
import unittest

from blueprint.controls.review import fixture
from gptars.status import Receiver, SIZE, STATES, decode, validate_view


def acquired():
    rx = Receiver()
    rx.feed(fixture(12, 500), 0)
    rx.feed(fixture(13, 550, state=1), 50)
    return rx


class Telemetry(unittest.TestCase):
    def test_public_vector_and_acquisition(self):
        wire = bytes.fromhex("47540100070000000c000000f401000000000000d955bca6")
        self.assertEqual(decode(wire).tick_ms, 500)
        rx = Receiver()
        self.assertFalse(rx.feed(wire, 90))
        self.assertEqual(rx.view(90, "OPEN", 0, True)["reason"], "STATUS_UNKNOWN")
        self.assertTrue(rx.feed(fixture(13, 550, state=2), 140))
        self.assertEqual(rx.last.state, "STEP")

    def test_every_split_and_single_bytes(self):
        packet = fixture(14, 600, state=3, bits=0x801)
        for n in range(1, SIZE):
            rx = acquired()
            self.assertFalse(rx.feed_chunk(packet[:n], 95))
            self.assertEqual(rx.view(95, "OPEN", 0, True)["age_ms"], 45)
            self.assertTrue(rx.feed_chunk(packet[n:], 100))
            self.assertEqual(rx.view(100, "OPEN", 0, True)["fault_bits"], 0x801)
        rx = acquired()
        for i, value in enumerate(packet):
            self.assertEqual(rx.feed_chunk(bytes([value]), 80 + i), i == SIZE - 1)

    def test_partial_carry_and_coalescing(self):
        a, b = fixture(14, 600), fixture(15, 650)
        rx = acquired()
        self.assertTrue(rx.feed_chunk(a + b[:6], 100))
        self.assertTrue(rx.feed_chunk(b[6:], 150))
        for data in (
            a + b,
            a + b"X",
            b"GT\x00",
            b"G" * 100_000,
            a[:20] + bytes([a[20] ^ 1]),
            fixture(14, 600, boot=8)[:8],
            fixture(13, 550)[:12],
        ):
            rx = acquired()
            self.assertFalse(rx.feed_chunk(data, 100))
            self.assertTrue(rx.needs_drain)

    def test_incomplete_frame_timeout_and_drain(self):
        rx = acquired()
        rx.feed_chunk(b"G", 80)
        self.assertEqual(rx.view(171, "OPEN", 0, True)["controller"], "UNKNOWN")
        self.assertTrue(rx.needs_drain)
        rx.transport_drained()
        self.assertFalse(rx.feed(fixture(1, 50), 200))
        self.assertTrue(rx.feed(fixture(2, 100), 250))
        rx.feed_chunk(b"G", 260)
        self.assertFalse(rx.feed(fixture(3, 150), 300))
        self.assertTrue(rx.needs_drain)

    def test_corruption_drops_history_and_latches(self):
        packet = fixture(14, 600)
        invalid = [packet[:n] + bytes([packet[n] ^ 1]) + packet[n + 1 :] for n in range(SIZE)]
        invalid += [
            fixture(14, 600, **fields)
            for fields in (
                dict(boot=0),
                dict(boot=8),
                dict(state=3),
                dict(state=3, bits=4096),
                dict(state=4),
                dict(state=1, bits=1),
                dict(tag=b"GX"),
                dict(version=0),
            )
        ]
        invalid += [fixture(13, 550), fixture(15, 600), packet[:-1], None]
        for bad in invalid:
            rx = acquired()
            self.assertFalse(rx.feed(bad, 100))
            self.assertIsNone(rx.last)
            self.assertFalse(rx.feed(fixture(15, 650), 150))
            self.assertFalse(rx.feed(fixture(16, 700), 200))
            self.assertTrue(rx.needs_drain)

    def test_timing_limits_and_unsigned_wrap(self):
        for dt, gap in product((39, 40, 60, 61), (19, 20, 90, 91)):
            rx = Receiver()
            rx.feed(fixture(2**32 - 1, 2**32 - 20), 5)
            ok = rx.feed(fixture(0, dt - 20), 5 + gap)
            self.assertEqual(ok, 40 <= dt <= 60 and 20 <= gap <= 90)
            self.assertEqual(rx.needs_drain, not ok)

    def test_lag_plus_silence(self):
        rx = acquired()
        for i in range(1, 10):
            self.assertTrue(rx.feed(fixture(13 + i, 550 + i * 50), 50 + i * 70))
        self.assertEqual(rx.view(749, "OPEN", 0, True)["age_ms"], 249)
        self.assertIsNone(rx.view(750, "OPEN", 0, True)["age_ms"])
        self.assertTrue(rx.needs_drain)

    def test_arrival_cannot_hide_expiry_between_display_refreshes(self):
        for arrival, expected in ((449, True), (450, False)):
            rx = Receiver()
            for i in range(5):
                self.assertEqual(rx.feed(fixture(i, 50 * i), 90 * i), i > 0)
            # Four intervals added 160 ms lag. Another 90 ms hits 250 ms.
            self.assertEqual(rx.feed(fixture(5, 250), arrival), expected)
            self.assertEqual(rx.needs_drain, not expected)

    def test_clock_changes(self):
        rx = acquired()
        self.assertEqual(rx.view(49, "OPEN", 3, True)["controller"], "UNKNOWN")
        self.assertTrue(rx.needs_drain)
        for bad in (49, -1, True, 100.0):
            rx = acquired()
            self.assertFalse(rx.feed(fixture(14, 600), bad))
            self.assertTrue(rx.needs_drain)


class Console(unittest.TestCase):
    def test_priority(self):
        for state, mic, stage, ok in product(
            range(4), ("OPEN", "MUTED", None), (0, 1, 2, 3, -1, 4, True), (True, False)
        ):
            rx = acquired()
            rx.feed(fixture(14, 600, state=state, bits=int(state == 3)), 100)
            view = rx.view(105, mic, stage, ok)
            validate_view(view)
            self.assertEqual(view["controller"], STATES[state])
            if state == 3:
                self.assertEqual(view["reason"], "MOTION_FAULT")
            elif mic is None:
                self.assertEqual(view["reason"], "MIC_UNKNOWN")
            elif mic == "MUTED":
                self.assertEqual(view["label"], "Muted")
            elif not ok or type(stage) is not int or stage not in range(4):
                self.assertEqual(view["reason"], "VOICE_OFFLINE")
            else:
                self.assertEqual(view["label"], ("Standby", "Listening", "Thinking", "Speaking")[stage])

    def test_exact_snapshot(self):
        base = acquired().view(50, "OPEN", 2, True)
        validate_view(base)
        for key in base:
            with self.assertRaises(ValueError):
                validate_view({k: v for k, v in base.items() if k != key})
        for bad in (
            dict(text="x"),
            dict(age_ms=0.0),
            dict(age_ms=250),
            dict(v=True),
            dict(controller="UNKNOWN"),
            dict(controller="FAULT"),
            dict(mic="MUTED"),
            dict(label="Stopped"),
            dict(fault_bits=False),
            dict(reason="HARD_MUTE"),
        ):
            with self.assertRaises(ValueError):
                validate_view({**base, **bad})
        empty = Receiver().view(0, "MUTED", 1, True)
        validate_view(empty)
        self.assertEqual(empty["reason"], "STATUS_UNKNOWN")
        with self.assertRaises(ValueError):
            validate_view(dict(empty, fault_bits=0))
