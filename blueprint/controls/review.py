"""Offline engineering review. Python 3.10+. No device, network or actuation API."""
import csv
import math
import struct
import unittest
import zlib
from collections import Counter
from pathlib import Path


def fixture(seq, tick, *, boot=7, state=0, bits=0, tag=b"GT", version=1):
    """Make synthetic test bytes in memory."""
    body = struct.pack("<2sBB4I", tag, version, state, boot, seq, tick, bits)
    return body + zlib.crc32(body).to_bytes(4, "little")


def inspect(events):
    """Review one previously drained segment. None represents a display refresh."""
    last = None
    clock = -1
    lag = 0
    label = "UNKNOWN"
    for now, data in events:
        if type(now) is not int or now < 0 or now < clock:
            return "UNKNOWN"
        clock = now
        if data is None:
            if last and lag + now - last[0] >= 250:
                return "UNKNOWN"
            continue
        if not isinstance(data, bytes) or len(data) != 24:
            return "UNKNOWN"
        tag, ver, state, boot, seq, tick, bits, check = struct.unpack("<2sBB5I", data)
        if tag != b"GT" or ver != 1 or not boot or state > 3:
            return "UNKNOWN"
        if check != zlib.crc32(data[:20]) or bits > 4095 or bool(bits) != (state == 3):
            return "UNKNOWN"
        if last:
            previous, epoch, count, source = last
            dt = (tick - source) % (2**32)
            gap = now - previous
            if boot != epoch or (seq - count) % (2**32) != 1:
                return "UNKNOWN"
            if not 40 <= dt <= 60 or not 20 <= gap <= 90:
                return "UNKNOWN"
            lag = max(0, lag + gap - dt)
            if lag >= 250:
                return "UNKNOWN"
            label = ["OFF", "READY", "STEP", "FAULT"][state]
        last = now, boot, seq, tick
    return label


def reasons(r):
    """Apply the straight Glide screen to one synthetic summary, in report order."""
    flags = {
        "cut": r["cut_s"] is not None,
        "abort": r["abort"] != 0,
        "load": r["flight_s"] > 0,
        "clipping": r["clipped_fraction"] > 0,
        "tilt": r["tilt_deg"] >= 5,
        "travel": r["swing_deg"] > 3.60 or r["slide_min_mm"] < -2.75
                  or r["slide_max_mm"] > 4.35,
        "loom": r["slide_min_mm"] < -1.98,
        "slip": r["slip_mm"] > 1,
        "drift": abs(r["lateral_mm"]) >= 10 or abs(r["yaw_deg"]) >= 5,
        "progress": abs(r["travel_mm"] / r["goal_mm"] - 1) > .20,
    }
    return "|".join(name for name, rejected in flags.items() if rejected) or "within_screen"


class Review(unittest.TestCase):
    def test_vector_and_rollover(self):
        frame = fixture(12, 500)
        self.assertEqual(frame.hex(), "47540100070000000c000000f401000000000000d955bca6")
        self.assertEqual(inspect([(0, frame)]), "UNKNOWN")
        for state, label in enumerate(("OFF", "READY", "STEP", "FAULT")):
            newer = fixture(0, 10, state=state, bits=4095 if state == 3 else 0)
            self.assertEqual(inspect([(0, fixture(2**32-1, 2**32-40)), (50, newer)]), label)

    def test_reject_and_latch(self):
        good = fixture(1, 50)
        bad = [good[1:], good[:-1] + bytes([good[-1] ^ 1]), fixture(2, 50), fixture(1, 61)]
        for change in [dict(state=3), dict(bits=1), dict(state=3, bits=4096),
                       dict(state=4), dict(boot=8), dict(boot=0), dict(version=2), dict(tag=b"XX")]:
            bad.append(fixture(1, 50, **change))
        for packet in bad:
            self.assertEqual(inspect([(0, fixture(0, 0)), (50, packet),
                                      (100, fixture(2, 100)), (150, fixture(3, 150))]), "UNKNOWN")

    def test_queue_and_silence(self):
        stream = [(i * 60, fixture(i, i * 50)) for i in range(26)]
        self.assertEqual(inspect(stream[:-1]), "OFF")
        self.assertEqual(inspect(stream), "UNKNOWN")
        self.assertEqual(inspect(stream[:-1] + [(1449, None)]), "OFF")
        self.assertEqual(inspect(stream[:-1] + [(1450, None)]), "UNKNOWN")
        self.assertEqual(inspect(stream[:2] + [(59, None)]), "UNKNOWN")

    def test_four_axis_budget(self):
        group = 34 + 18 + 4 * (21 + 11)
        diagnostics = 3 * (18 + 4 * 12)
        for size, rate, work, residual in [(group, 57600, 0, -26.25),
                                            (group, 1000000, 0, 3.20),
                                            (group + diagnostics, 1000000, 0, 1.22),
                                            (group + diagnostics + 8, 1000000, 1.5, -.36)]:
            self.assertAlmostEqual(5 - size * 10000 / rate - work, residual)

    def test_glide_table(self):
        with Path(__file__).with_name("glide.csv").open(newline="", encoding="utf8") as file:
            rows = list(csv.DictReader(file))
        counts = Counter()
        cuts, long_runs, pairs = [], [], set()
        for row in rows:
            key = row.pop("scenario"), row.pop("direction")
            self.assertNotIn(key, pairs)
            pairs.add(key)
            expected = row.pop("reasons")
            r = {k: float(v) if v else None for k, v in row.items()}
            self.assertTrue(all(v is None or math.isfinite(v) for v in r.values()))
            self.assertEqual(reasons(r), expected, key)
            counts[expected] += 1
            if r["cut_s"] is not None:
                cuts.append((r["excursion_mm"], r["cut_s"]))
            if r["cycles"] == 20:
                self.assertEqual(expected, "slip")
                long_runs.append(r["slip_mm"])
            if key == ("nominal", "walk"):
                self.assertAlmostEqual(r["travel_mm"], 27.8804, places=4)
                self.assertAlmostEqual(r["slip_mm"], .24968, places=5)
        self.assertEqual(len(pairs), 34)
        self.assertIn(("nominal", "walk"), pairs)
        self.assertEqual(counts, {"within_screen": 14, "cut|clipping|progress": 12,
                                  "slip": 6, "progress": 2})
        self.assertEqual((len(long_runs), len(cuts)), (6, 12))
        self.assertEqual(max(cuts)[1], 2.64)
        self.assertAlmostEqual(max(cuts)[0], 4.483, places=3)

    def test_support_summary(self):
        matrix = [[2674, 0, 48], [0, 2344, 71], [16, 11, 2460]]
        total = sum(map(sum, matrix))
        correct = sum(row[k] for k, row in enumerate(matrix))
        self.assertEqual((correct, total), (7478, 7624))
        self.assertAlmostEqual(100 * correct / total, 98.08, places=2)
        self.assertAlmostEqual(100 * 156 / 201, 77.61, places=2)


if __name__ == "__main__":
    unittest.main(verbosity=2)
