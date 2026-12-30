"""Read-only MK1 document checks. Run python3 -B blueprint/check.py from the repository root.

Checks the released schedules and reference arithmetic. No hardware interface,
mesh collision engine, model inference or physical qualification is involved.
"""
from __future__ import annotations

import csv
import math
import re
import subprocess
import sys
from collections import Counter, defaultdict
from itertools import combinations
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DRIVES = {"P19", "P21", "P27", "P29"}
PACK = {"P52", "P53", "P60"}
COORDS = "x_mm y_mm z_mm width_mm height_mm depth_mm".split()


def require(ok, message):
    if not ok:
        raise ValueError(message)


def near(actual, expected, label, tol=1e-6):
    if not math.isclose(actual, expected, abs_tol=tol, rel_tol=0):
        raise ValueError(f"{label} gives {actual}, expected {expected}")


def read(name):
    """Reject duplicate headers and malformed rows before joining any tables."""
    with (ROOT / name).open(encoding="utf-8-sig", newline="") as src:
        data = csv.DictReader(src, strict=True)
        header = data.fieldnames or []
        require(header and all(header) and len(header) == len(set(header)), f"{name} header")
        rows = []
        for row in data:
            require(None not in row and None not in row.values(), f"{name} line {data.line_num}")
            rows.append(row)
        require(rows, f"{name} empty")
        return rows


def index(name, field, count):
    rows = read(name)
    items = {r[field]: r for r in rows}
    require(len(items) == len(rows) == count and "" not in items,
            f"{name} expected {count} unique {field} values")
    return items


def numbered(prefix, n):
    return {f"{prefix}{i:02d}" for i in range(1, n + 1)}


def boxes(rows):
    result = {}
    for name, row in rows.items():
        b = tuple(float(row[k]) for k in COORDS)
        require(all(map(math.isfinite, b)) and min(b[3:]) > 0, f"{name} invalid envelope")
        result[name] = b
    return result


def axis_gaps(a, b):
    """Positive if separated on that axis. These are envelope tests only."""
    return [abs(a[k] - b[k]) - (a[k + 3] + b[k + 3]) / 2 for k in range(3)]


def placements():
    groups = index("data/placement.csv", "id", 66)
    require(groups.keys() == numbered("P", 66), "expected P01 through P66")
    require(Counter(r["bench_review"] for r in groups.values()) ==
            dict(PRESERVE=12, REWORK=38, REPLACE=6, CANDIDATE=6, RESERVED=1, EXCLUDED=3),
            "placement review categories")
    require({k for k, r in groups.items() if r["bench_review"] == "EXCLUDED"} == PACK,
            "tethered pack exclusions")
    require(groups["P36"]["bench_review"] == "RESERVED", "P36 bench reservation")
    require(Counter(r["motion"] for r in groups.values()) ==
            dict(F=30, L=14, R=16, SL=1, SR=1, CL=1, CR=1, PL=1, PR=1),
            "motion group counts")

    b = boxes(groups)
    for k, expected in enumerate((250.220, 254.171, 69.550)):
        low = min(v[k] - v[k + 3] / 2 for v in b.values())
        high = max(v[k] + v[k + 3] / 2 for v in b.values())
        near(high - low, expected, f"overall {'XYZ'[k]} span", .0002)
    for item, x, motion in [("P05", -88.9, "L"), ("P11", 0, "F"), ("P17", 88.9, "R")]:
        pad = b[item]
        require(groups[item]["motion"] == motion, f"{item} pod")
        near(pad[0], x, f"{item} centre")
        near(pad[1] - pad[4] / 2, .005, f"{item} sole plane")
        near(pad[5], 64.9, f"{item} depth")
    require(b["P36"] == (0, 109, 25.65, 25, 23, 19.3), "camera envelope")
    require(groups["P36"]["motion"] == "F" and
            all(groups[k]["motion"] == "R" for k in PACK), "camera and pack placement")

    alt = boxes(index("data/alternatives.csv", "id", 6))
    require(alt.keys() == DRIVES | {"P35", "P41"}, "replacement group set")
    for key in ("P35", "P41"):
        side = 1 if key == "P35" else -1
        near(alt[key][2] + side * alt[key][5] / 2, b[key][2] + side * b[key][5] / 2,
             f"{key} interface Z", .0001)
    for left, right in [("P19", "P27"), ("P21", "P29")]:
        require(alt[left][0] == -alt[right][0] and alt[left][1:] == alt[right][1:],
                f"{left}/{right} alternative symmetry")
    gaps = [max(axis_gaps(a, c)) - 2 for a, c in combinations(alt.values(), 2)]
    near(min(gaps), 11.1, "limiting separating-axis gap with 1 mm per face")
    print("66 placement groups, 6 alternative envelopes and 15 pairwise box comparisons checked.")
    return groups, b, alt


def fit_register(b):
    pairs = {}
    static, swept = Counter(), Counter()
    for row in read("mechanical/interfaces.csv"):
        a, c = row["part_a"], row["part_b"]
        key = tuple(sorted((a, c)))
        require(a in b and c in b and a != c and key not in pairs, f"invalid or duplicate pair {key}")
        pairs[key] = row
        require(row["physical_disposition"] == "OPEN", f"{key} physical disposition")
        kind, result = row["static_review"], row["swept_result"]
        require(kind or result, f"{key} missing review")
        volumes = (row["overlap_025_mm3"], row["overlap_0125_mm3"])
        if kind:
            static[kind] += 1
            require(max(axis_gaps(b[a], b[c])) <= 0, f"{key} static envelopes separated")
            require(all(math.isfinite(float(v)) and float(v) > 0 for v in volumes),
                    f"{key} overlap volume")
        else:
            require(not any(volumes), f"{key} unclassified overlap")
        fields = (row["neutral_triangles"], row["sampled_poses"], row["sampled_transverse_hits"])
        if result:
            neutral, poses, hits = fields[0], int(fields[1]), int(fields[2])
            require(poses in (9, 10) and 0 <= hits <= poses, f"{key} sample counts")
            require(neutral in {"separated", "transverse"}, f"{key} neutral result")
            require(result == ("CROSSING" if hits else "BOUNDED"), f"{key} sampled result")
            swept[result] += 1
        else:
            require(not any(fields), f"{key} missing swept result")
    require(len(pairs) == 83 and static == {"Conflict": 10, "Interface": 16, "Seam": 6,
            "Gasket": 5, "Routing risk": 11, "Termination": 12}, "static review totals")
    require(swept == {"CROSSING": 18, "BOUNDED": 21}, "swept review totals")
    for a, c, kind in [("P07", "P36", "Interface"), ("P18", "P52", "Conflict"),
                       ("P52", "P53", "Conflict"), ("P27", "P60", "Routing risk"),
                       ("P56", "P60", "Routing risk"), ("P53", "P60", "Termination")]:
        require(pairs[a, c]["static_review"] == kind, f"{a}/{c} review")
    print("83 unique open interfaces, 60 static reviews and 39 swept records checked.")


def hardware(groups):
    bom = index("electrical/hardware.csv", "id", 47)
    linked = defaultdict(set)
    for code, stage, n in [("V", "Voice", 9), ("R", "Rig", 15),
                           ("C", "Chassis", 19), ("A", "Full concept", 4)]:
        require({k for k, r in bom.items() if r["stage"] == stage} == numbered(code, n),
                f"{stage} hardware IDs")
    for key, row in bom.items():
        require(row["order_state"] in {"DESIGN", "HOLD", "EXCLUDED"}, f"{key} status")
        require(int(row["qty"]) > 0, f"{key} quantity")
        refs = row["c03_groups"].split()
        if refs not in (["external"], ["shared"]):
            require(refs and len(refs) == len(set(refs)) and set(refs) <= groups.keys(),
                    f"{key} placement references")
            for ref in refs:
                linked[ref].add(key)
    for ref, row in groups.items():
        codes = row["bom_refs"].split()
        require(codes and sorted(codes) == sorted(linked[ref]), f"{ref} reciprocal BOM links")
    require({k for k, r in bom.items() if r["order_state"] == "EXCLUDED"} ==
            {"A02", "A03", "A04"}, "pack envelope status")
    for code, ref in zip(("A01", "A02", "A03", "A04"), ("P36", "P52", "P53", "P60")):
        require(linked[ref] == {code}, f"{ref} concept mapping")
    require(all(linked[k] == {"R01", "C03", "C08"} for k in DRIVES), "drive references")
    for item, n in dict(R01=1, C03=3, C08=4, C12=3, C13=3).items():
        require(int(bom[item]["qty"]) == n, f"{item} quantity")
    extra = index("electrical/additional-hardware.csv", "id", 17)
    require(extra.keys() == numbered("X", 17), "expanded hardware IDs")
    for key, row in extra.items():
        require(row["parent"] in bom and row["order_state"] in {"HOLD", "DESIGN"},
                f"{key} parent or state")
    tools = index("electrical/workshop.csv", "id", 29)
    require(tools.keys() == numbered("W", 29), "workshop IDs")
    for key, row in tools.items():
        require(row["order_state"] == {"W06": "SHARED", "W20": "EXCLUDED"}.get(key, "HOLD"),
                f"{key} workshop status")
        require((int(row["qty"]) > 0) == (row["order_state"] == "HOLD"), f"{key} quantity")

    gauge = index("electrical/passive-fixture.csv", "id", 25)
    fixture = index("mechanical/fixture.csv", "item", 56)
    require(all(r["order_state"] == "HOLD" for r in gauge.values()), "fixture state")
    for code, items in {"F01": ["J07", "J07b"], "F02": ["B06", "B07"], "F10": ["J06"]}.items():
        require(int(gauge[code]["qty"]) == len(items) and set(items) <= fixture.keys(),
                f"{code} fixture count")
    require(set("B11 B12 B11b B12b".split()) <= fixture.keys() and gauge["F08"]["qty"] == "1",
            "four retaining lips in one set")
    near(float(fixture["J06"]["y0_mm"]) + float(groups["P20"]["y_mm"]), .005,
         "fixture to assembly pad datum")
    print("47 hardware lines, 17 expansions, 25 fixture entries and 29 workshop entries checked.")
    return bom


def power(bom, b, alt):
    domains = index("electrical/power-domains.csv", "domain", 11)
    require(set(domains) == set("Passive V1 V2 V3 V4 B1 B2 B3 M1 M4 Pack".split()), "power domains")
    refs = set()
    for key, row in domains.items():
        codes = set(re.findall(r"\b[AVRC]\d\d\b", " ".join(row.values())))
        require(codes <= bom.keys(), f"{key} unknown hardware")
        if key == "Pack":
            require(row["source"] == "Excluded" and codes == {"A02", "A03", "A04"}, "pack state")
        else:
            require(not codes & {"A02", "A03", "A04"}, f"{key} active pack reference")
        refs.update(codes)
    require({"R01", "R02", "R06", "R07", "R11", "V01", "V03", "A01"} <= refs,
            "missing power function")
    require(domains["Passive"]["reference"] == "Unpowered", "fixture power")
    drives = index("electrical/drive-comparison.csv", "model", 5)
    for name, row in drives.items():
        volts, amps = float(row["nominal_V"]), float(row["catalog_stall_A"])
        near(float(row["stall_screen_W_per_axis"]), volts * amps, name)
        near(float(row["stall_screen_W_four"]), 4 * volts * amps, name)
        near(float(row["stall_screen_A_four"]), 4 * amps, name)
        near(float(row["mass_g_four"]), 4 * float(row["mass_g"]), name)
        sizes = sorted(float(row[k]) for k in ("W_mm", "H_mm", "D_mm"))
        for key in DRIVES:
            # Sorted matching maximizes the minimum reserve across permutations.
            reserve = min(x - y for x, y in zip(sorted(b[key][3:]), sizes))
            near(reserve, float(row["best_original_reserve_mm"]), f"{name} original pocket {key}")
            if name == "XM430-W210-T":
                require(sorted(alt[key][3:]) == sizes, f"{key} alternative drive envelope")
    comparator = drives["XM430-W210-T"]
    require("XM430-W210-T" in bom["R01"]["item"] and comparator["bus"] == "TTL", "R01 variant")
    for key in ("M1", "M4"):
        near(float(domains[key]["reference"].split()[0]), float(comparator["nominal_V"]), key)
    print("11 power domains and 5 drive comparison rows checked. Stall figures are arithmetic only.")


def interlocks():
    io = index("electrical/controller-io.csv", "signal", 26)
    signals = ("DXL_TX DXL_RX DXL_DIR SUPERVISOR STATUS_TX UNCONNECTED_RX SENSOR_SDA SENSOR_SCL "
               "CONTACT_L CONTACT_C CONTACT_R ARM_EDGE RESET_EDGE GUARD_OK STOP_CHAIN_OK "
               "WD_KICK PERMIT_REQUEST FINAL_FEEDBACK STEP_EDGE HELD UPSTREAM_OK DRIVE_BUS_OK "
               "SUPERVISOR_OK").split()
    for gp, signal in enumerate(signals):
        row = io[signal]
        direction = ("out" if gp in (0, 2, 4, 15, 16) else "unused" if gp == 5 else
                     "bidirectional" if gp in (6, 7) else "in")
        require(row["pico_gpio"] == f"GP{gp}" and int(row["pico_pin"]) == 1 + gp + (gp + 2) // 4
                and row["direction_relative_to_pico"] == direction, f"{signal} GPIO or direction")
    for key, pin in [("PICO_VSYS", "39"), ("PICO_3V3", "36"), ("PICO_GND", "38")]:
        require(io[key]["pico_pin"] == pin and not io[key]["pico_gpio"], f"{key} pin")
    require(io["UNCONNECTED_RX"]["endpoint_or_domain"] == "open" and
            "one-way" in io["STATUS_TX"]["proposed_function"], "one-way status path")
    require(len({r["pico_pin"] for r in io.values()}) == 26, "duplicate Pico pin")
    checks = index("electrical/verification.csv", "id", 10)
    require(checks.keys() == numbered("E-T", 10) and all(r["status"] == "OPEN" for r in checks.values()),
            "open verification register")
    print("23 signal reservations, 3 power pins and 10 open verification entries checked.")


def timing():
    cases, misses = set(), 0
    for row in read("electrical/bus-timing.csv"):
        axes, baud = int(row["axes"]), int(row["baud"])
        extra = int(row["extra_diagnostic_B"])
        stuff, overhead = int(row["stuffing_scenario_B"]), int(row["assumed_other_us"])
        require(axes in (1, 4) and baud in (57600, 1000000), "bus scenario")
        require((stuff, overhead) in ((0, 0), (8, 1500)), "bus overhead")
        expected = (14 + 5 * axes, 14 + axes, 32 * axes)
        require(tuple(int(row[k]) for k in ("write_B", "poll_B", "replies_B")) == expected,
                "bus packet lengths")
        require(extra in (0, 3 * (14 + 13 * axes)), "diagnostic length")
        key = axes, baud, extra, stuff
        require(key not in cases, f"duplicate timing case {key}")
        cases.add(key)
        wire = (sum(expected) + extra + stuff) * 10_000_000 / baud
        slack = 5000 - wire - overhead
        near(float(row["wire_us"]), wire, f"wire time {key}", .00051)
        near(float(row["slack_us"]), slack, f"slack {key}", .00051)
        require(row["verdict"] == ("NO_ROOM" if slack < 0 else "UNPROVEN"), f"verdict {key}")
        misses += slack < 0
    require(len(cases) == 16 and misses == 9, "timing coverage")
    print("16 timing scenarios recomputed. 9 exceed 5 ms and 7 remain unproven.")


def main():
    if sys.version_info < (3, 10):
        raise ValueError("Python 3.10 or newer required")
    groups, base, alt = placements()
    fit_register(base)
    bom = hardware(groups)
    power(bom, base, alt)
    interlocks()
    timing()
    for relative in ("mechanical/check_geometry.py", "controls/review.py"):
        script = ROOT / relative
        print(f"Running {relative}", flush=True)
        subprocess.run([sys.executable, "-B", script.name], cwd=script.parent, check=True)
    print("Digital consistency checks passed. Physical verification remains open.")


if __name__ == "__main__":
    try:
        main()
    except (KeyError, ValueError, OSError, csv.Error, subprocess.CalledProcessError) as exc:
        sys.exit(f"Blueprint check failed — {exc}")
