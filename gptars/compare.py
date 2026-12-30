"""Compare two local metric summaries without collecting data or choosing a model."""

import json
from math import ceil
from statistics import median
import sys

_PINS = {"device", "suite", "asr", "tts_en", "tts_id", "settings", "model"}
_HEADER = _PINS | {"version", "source", "profile", "slots"}
_CASE = ("slot", "case", "lang", "target")
_FLAGS = {"fact_error", "tone_error", "isolation_error", "throttled", "undervoltage"}
_ROW = set(_CASE) | _FLAGS | {"outcome", "response", "first_ms", "ram_mib", "temp_mc"}
_LANGS = ("en", "id")
_LIMIT = 256 * 1024


def _require(ok):
    if not ok:
        raise ValueError("Invalid or unmatched metric summaries")


def _integer(value, lo=1, hi=2**31 - 1):
    _require(type(value) is int and lo <= value <= hi)


def _validate(run):
    _require(type(run) is dict and run.keys() == _HEADER)
    _integer(run["version"], 1, 1)
    _require(run["source"] in ("synthetic", "offline") and run["profile"] == "pi5-16gb")
    for key in _PINS:
        _integer(run[key])
    rows = run["slots"]
    _require(type(rows) is list and len(rows) == 60)
    seen = set()
    for slot, row in enumerate(rows, 1):
        _require(type(row) is dict and row.keys() == _ROW)
        _integer(row["slot"], slot, slot)
        _integer(row["case"])
        _require(row["case"] not in seen)
        seen.add(row["case"])
        _require(row["lang"] in _LANGS and row["target"] in _LANGS)
        _require(row["response"] in ("none", *_LANGS))
        _require(row["outcome"] in ("correct", "wrong", "timeout", "abort"))
        for key in _FLAGS:
            _integer(row[key], 0, 1)
        _integer(row["ram_mib"], 1, 16384)
        _integer(row["temp_mc"], -40000, 150000)
        _integer(row["first_ms"], 0, 29999)
        silent = row["response"] == "none"
        _require(silent == (row["first_ms"] == 0))
        if silent:
            _require(row["outcome"] in ("timeout", "abort"))
            _require(not row["fact_error"] and not row["tone_error"])
        if row["outcome"] == "correct":
            _require(row["target"] == row["response"])
            _require(not (row["fact_error"] or row["tone_error"] or row["isolation_error"]))
    _require(sum(r["lang"] == "en" for r in rows) == 30)
    return rows


def _summary(rows):
    times = sorted(r["first_ms"] for r in rows if r["first_ms"])
    switches = [r for r in rows if r["lang"] != r["target"]]
    return {
        "slots": len(rows),
        **{k: sum(r["outcome"] == k for r in rows) for k in ("correct", "wrong", "timeout", "abort")},
        **{k: sum(r[k] for r in rows) for k in sorted(_FLAGS)},
        "switches": len(switches),
        "switch_errors": sum(r["response"] != r["target"] for r in switches),
        "audio_slots": len(times),
        "p50_ms": median(times) if times else None,
        "p95_ms": times[ceil(0.95 * len(times)) - 1] if times else None,
        "peak_ram_mib": max(r["ram_mib"] for r in rows),
        "peak_temp_mc": max(r["temp_mc"] for r in rows),
    }


def compare(baseline, candidate):
    """Match every slot before computing any aggregate. Never return row data."""
    a, b = _validate(baseline), _validate(candidate)
    _require(all(baseline[k] == candidate[k] for k in _HEADER - {"model", "slots"}))
    _require(baseline["model"] != candidate["model"])
    _require(all(x[k] == y[k] for x, y in zip(a, b) for k in _CASE))
    result = {"source": baseline["source"], "scope": "unverified_aggregates"}
    for lang in ("all", *_LANGS):
        left, right = [[r for r in run if lang == "all" or r["lang"] == lang] for run in (a, b)]
        changes = [
            (y["outcome"] == "correct") - (x["outcome"] == "correct") for x, y in zip(left, right)
        ]
        result[lang] = {
            "baseline": _summary(left),
            "candidate": _summary(right),
            "gained": changes.count(1),
            "lost": changes.count(-1),
        }
    return result


def _unique(pairs):
    obj = dict(pairs)
    _require(len(obj) == len(pairs))
    return obj


def _read(path):
    with open(path, "rb") as stream:
        raw = stream.read(_LIMIT + 1)
    _require(len(raw) <= _LIMIT)
    return json.loads(raw.decode("utf-8"), object_pairs_hook=_unique)


def main(args):
    if len(args) != 2:
        print("Usage: python3 -m gptars.compare BASELINE.json CANDIDATE.json", file=sys.stderr)
        return 2
    try:
        result = compare(_read(args[0]), _read(args[1]))
    except (OSError, ValueError, RecursionError, OverflowError):
        print("Cannot compare inputs. Check the format and matching rules.", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2, allow_nan=False))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
