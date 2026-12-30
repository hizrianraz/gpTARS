"""Small deterministic checks. The complete sensitivity study is separate."""

import csv
import subprocess
import unittest

from simulation import run


class GaitTests(unittest.TestCase):
    def test_nominal_micro(self):
        cases = [run.case("micro", mode) for mode in ("walk", "reverse")]
        forward, reverse = run.simulate(cases)
        for r, expected in ((forward, 38.06), (reverse, -38.05)):
            self.assertTrue(run.passes(r))
            self.assertAlmostEqual(float(r["x_mm"]), expected, delta=0.3)
            self.assertAlmostEqual(float(r["tilt_deg"]), 3.83, delta=0.1)

    def test_finer_timestep(self):
        c = run.case("micro", "walk")
        row = run.simulate([dict(c, dt=0.0005, iterations=28)])[0]
        self.assertAlmostEqual(float(row["x_mm"]), 38, delta=1)
        self.assertEqual(row["abort"], "0")

    def test_pass_boundary(self):
        r = dict(
            abort=0,
            tilt_deg=0,
            yaw_deg=0,
            x_mm=-40,
            goal_mm=-40,
            y_mm=0,
            max_slide_mm=0,
        )
        self.assertTrue(run.passes(r))
        for key, val in dict(
            abort=1, tilt_deg=5, yaw_deg=-5, x_mm=40, y_mm=-10, max_slide_mm=16.005
        ).items():
            with self.subTest(key=key):
                self.assertFalse(run.passes({**r, key: val}))

    def test_study_design(self):
        rows = run.conditions()
        self.assertEqual(len(rows), 60)
        self.assertEqual(len({tuple(r.values()) for r in rows}), 60)
        for row in rows:
            c = run.case("micro", "reverse", conditions=row)
            self.assertEqual(set(c), set(run.FIELDS))
            self.assertEqual((c["E"], c["mass"], c["lift"]), (0, 1.60646, 0.003))

    def test_trace(self):
        (run.BUILD / "data").mkdir(exist_ok=True)
        c = run.case("micro", "walk", trace=True)
        c["id"] = "trace_test"
        run.simulate([c])
        with (run.BUILD / "data/trace_test.csv").open() as f:
            rows = list(csv.DictReader(f))
        self.assertGreater(len(rows), 650)
        self.assertTrue(
            all(float(a["t"]) < float(b["t"]) for a, b in zip(rows, rows[1:]))
        )
        self.assertTrue(
            all(float(r[k]) >= 0 for r in rows for k in ("forceL", "forceC", "forceR"))
        )

    def test_bad_batch_rejected(self):
        for line in ("invalid", " ".join(str(v) for v in self.invalid_id_case())):
            r = subprocess.run(
                [str(run.BUILD / "solver")],
                input=line,
                text=True,
                capture_output=True,
                cwd=run.BUILD,
            )
            self.assertEqual(r.returncode, 2)

    @staticmethod
    def invalid_id_case():
        c = dict(run.case("micro", "walk"), id="../outside")
        return [c[k] for k in run.FIELDS]
