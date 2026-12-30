"""Reproduce the MK1 fixed-sole experiments with a local C++17 solver."""

import argparse
import csv
import io
import math
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
BUILD = HERE.parent / "build"
PROFILES = {
    "micro": (3.5, 3),
    "tiny": (4, 3),
    "mid": (4.5, 3),
    "calm": (3.5, 5),
    "high_lift": (3.5, 7),
    "hero": (10.5, 5),
}
NOMINAL = dict(
    mu=0.65,
    offset=0,
    h0=0.105,
    skew=0,
    derate=0.7,
    kground=45000,
    slope=0,
    delay=0.015,
    lash=0.125,
    err=0,
    kservo=1,
    tilt=0,
)
# The order matches Setup extraction in dynamics.cpp. Distances are SI here.
FIELDS = (
    "id mode E smart n iterations trace mass mu angle lift T dt offset h0 "
    "skew derate kground slope delay lash err kservo tilt fault"
).split()


def case(profile, direction, sample=0, conditions=None, trace=False):
    angle, lift_mm = PROFILES[profile]
    return dict(
        id=f"{profile}_{direction}_{sample:02d}",
        mode=direction,
        E=0,
        smart=1,
        n=3,
        iterations=14,
        trace=int(trace),
        mass=1.60646,
        angle=angle,
        lift=lift_mm / 1000,
        T=2,
        dt=0.001,
        fault=-1,
        **(NOMINAL if conditions is None else conditions),
    )


def conditions():
    with (HERE / "conditions.csv").open() as f:
        reader = csv.DictReader(f)
        if reader.fieldnames != list(NOMINAL):
            raise ValueError("Unexpected input columns")
        rows = [{k: float(v) for k, v in r.items()} for r in reader]
    if len(rows) != 60 or not all(math.isfinite(v) for r in rows for v in r.values()):
        raise ValueError("Expected 60 finite parameter sets")
    return rows


def simulate(cases):
    payload = "".join(" ".join(str(c[k]) for k in FIELDS) + "\n" for c in cases)
    result = subprocess.run(
        [str(BUILD / "solver")],
        cwd=BUILD,
        input=payload,
        capture_output=True,
        text=True,
        timeout=180,
    )
    if result.returncode:
        raise RuntimeError(f"Solver failed ({result.returncode}): {result.stderr}")
    rows = list(csv.DictReader(io.StringIO(result.stdout)))
    if [r["id"] for r in rows] != [c["id"] for c in cases]:
        raise RuntimeError("Incomplete or misordered simulation output")
    for row in rows:
        if not all(math.isfinite(float(v)) for k, v in row.items() if k != "id"):
            raise ValueError("Nonfinite solver output")
    return rows


def passes(row):
    goal = float(row["goal_mm"])
    return (
        int(row["abort"]) == 0
        and float(row["tilt_deg"]) < 5
        and abs(float(row["yaw_deg"])) < 5
        and abs(float(row["y_mm"])) < 10
        and abs(float(row["x_mm"]) - goal) <= max(3, 0.2 * abs(goal))
        and float(row["max_slide_mm"]) < 16.005
    )


def save(name, rows):
    path = BUILD / name
    with path.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print(path.relative_to(BUILD.parent))


def experiment(sweep=False, profiles=None):
    (BUILD / "data").mkdir(exist_ok=True, parents=True)
    samples = conditions() if sweep else [None]
    jobs = [(p, d) for p in (profiles or PROFILES) for d in ("walk", "reverse")]
    batches = [
        [case(p, d, i, params, trace=not sweep) for i, params in enumerate(samples)]
        for p, d in jobs
    ]
    records = []
    summary = []
    with ThreadPoolExecutor(max_workers=3) as pool:
        for (p, d), rows in zip(jobs, pool.map(simulate, batches)):
            passed = sum(map(passes, rows))
            aborted = sum(int(r["abort"]) for r in rows)
            for r in rows:
                records.append(dict(profile=p, direction=d, passed=int(passes(r)), **r))
            angle, lift = PROFILES[p]
            summary.append(
                dict(
                    profile=p,
                    direction=d,
                    swing_deg=angle,
                    lift_mm=lift,
                    trials=len(rows),
                    passes=passed,
                    aborts=aborted,
                )
            )
            info = f"{p:10} {d:7}  {passed:2}/{len(rows)} passed  {aborted:2} aborted"
            if not sweep:
                info += f"   {float(rows[0]['x_mm']):7.2f} mm   {float(rows[0]['tilt_deg']):5.2f} deg"
            print(info, flush=True)
    save("trials.csv" if sweep else "nominal.csv", records)
    if sweep:
        save("comparison.csv", summary)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--sweep", action="store_true", help="use 60 matched conditions per direction"
    )
    parser.add_argument("--profile", choices=PROFILES, help="limit output to one gait")
    args = parser.parse_args()
    if not (BUILD / "solver").is_file():
        parser.error("Run make build/solver first")
    experiment(args.sweep, [args.profile] if args.profile else None)
