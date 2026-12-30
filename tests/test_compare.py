"""Generate anonymous metric inputs in memory. No captured logs or prompts."""

from contextlib import redirect_stderr, redirect_stdout
from io import BytesIO, StringIO
import json
import unittest
from unittest.mock import patch

from gptars.compare import compare, main


def metrics(model):
    rows = []
    for i in range(1, 61):
        lang = "en" if i % 2 else "id"
        target = ("id" if i % 2 else "en") if i <= 4 else lang
        rows.append(
            dict(
                slot=i,
                case=940000 + i,
                lang=lang,
                target=target,
                response=target,
                outcome="correct",
                first_ms=i * 10,
                ram_mib=3000 + i,
                temp_mc=50000 + i,
                fact_error=0,
                tone_error=0,
                isolation_error=0,
                throttled=0,
                undervoltage=0,
            )
        )
    return dict(
        version=1,
        profile="pi5-16gb",
        source="synthetic",
        device=831001,
        suite=831002,
        asr=831003,
        tts_en=831004,
        tts_id=831005,
        settings=831006,
        model=model,
        slots=rows,
    )


class CompareTests(unittest.TestCase):
    def setUp(self):
        self.a, self.b = metrics(870001), metrics(870002)

    def test_paired_changes_and_latency_including_incorrect_audio(self):
        self.a["slots"][0].update(outcome="wrong", response="en", fact_error=1)
        self.b["slots"][1].update(outcome="wrong", tone_error=1, throttled=1)
        self.b["slots"][2].update(outcome="timeout", first_ms=0, response="none")
        self.b["slots"][3].update(outcome="abort", isolation_error=1, undervoltage=1)
        result = compare(self.a, self.b)
        self.assertEqual((result["en"]["gained"], result["en"]["lost"]), (1, 1))
        self.assertEqual(result["id"]["lost"], 2)
        a, b = result["all"]["baseline"], result["all"]["candidate"]
        self.assertEqual((a["fact_error"], a["switch_errors"], a["switches"]), (1, 1, 4))
        self.assertEqual((a["p50_ms"], a["p95_ms"]), (305, 570))
        self.assertEqual((b["p50_ms"], b["p95_ms"], b["audio_slots"]), (310, 580, 59))
        self.assertEqual((b["correct"], b["wrong"], b["timeout"], b["abort"]), (57, 1, 1, 1))
        self.assertEqual((b["peak_ram_mib"], b["peak_temp_mc"]), (3060, 50060))
        for key in ("switch_errors", "isolation_error", "tone_error", "throttled", "undervoltage"):
            self.assertEqual(b[key], 1)

    def test_all_silent_failures_keep_denominators(self):
        for row in self.b["slots"]:
            row.update(outcome="timeout", response="none", first_ms=0)
        result = compare(self.a, self.b)
        for group, n in (("all", 60), ("en", 30), ("id", 30)):
            summary = result[group]["candidate"]
            self.assertEqual((summary["slots"], summary["timeout"], summary["audio_slots"]), (n, n, 0))
            self.assertIsNone(summary["p50_ms"])
            self.assertIsNone(summary["p95_ms"])
            self.assertEqual(result[group]["lost"], n)

    def test_reject_unpaired_runs(self):
        for key in ("device", "suite", "asr", "tts_en", "tts_id", "settings"):
            with self.subTest(key=key), self.assertRaises(ValueError):
                compare(self.a, dict(self.b, **{key: 4}))
        for change in (
            dict(model=self.a["model"]),
            dict(source="offline"),
            dict(version=True),
            dict(profile="other"),
            dict(model=1.0),
            dict(prompt="hidden"),
            dict(slots=self.b["slots"][:-1]),
            dict(slots=self.b["slots"][::-1]),
        ):
            with self.assertRaises(ValueError):
                compare(self.a, {**self.b, **change})

    def test_reject_ambiguous_or_unpaired_slots(self):
        for change in (
            dict(case=940002),
            dict(case=1),
            dict(slot=True),
            dict(lang="id"),
            dict(target="en", response="en"),
            dict(text="hidden"),
            dict(first_ms=0),
            dict(first_ms=30000),
            dict(ram_mib=16385),
            dict(temp_mc=float("nan")),
            dict(undervoltage=False),
            dict(throttled=2),
            dict(response="none"),
            dict(outcome="skipped"),
            dict(isolation_error=1),
            dict(fact_error=1),
        ):
            with self.subTest(change=change), self.assertRaises(ValueError):
                b = metrics(870002)
                b["slots"][0].update(change)
                compare(self.a, b)

    def cli(self, *streams):
        out, err = StringIO(), StringIO()
        with patch("builtins.open", side_effect=streams), redirect_stdout(out), redirect_stderr(err):
            code = main(["private-a", "private-b"])
        return code, out.getvalue(), err.getvalue()

    def test_cli_aggregate_output_has_no_identifiers(self):
        code, out, err = self.cli(*(BytesIO(json.dumps(r).encode()) for r in (self.a, self.b)))
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(json.loads(out), compare(self.a, self.b))
        for key in ("private", "940001", "831001", "870001", "870002", '"case"', '"device"'):
            self.assertNotIn(key, out)

    def test_cli_rejects_duplicate_fields_and_redacts_errors(self):
        good = json.dumps(self.a).encode()
        for raw in (b'{"version":1,' + good[1:], b'{"private":', b"\xff", b" " * (256 * 1024) + good):
            code, out, err = self.cli(BytesIO(raw), BytesIO(json.dumps(self.b).encode()))
            self.assertEqual((code, out), (2, ""))
            self.assertNotIn("private", err)
        code, out, err = self.cli(FileNotFoundError("private-a"))
        self.assertEqual((code, out), (2, ""))
        self.assertNotIn("private", err)
