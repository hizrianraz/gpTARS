"""Read-only consistency checks. Run with Python 3.10+ in a copy of this directory."""
import csv
from math import acos, atan2, cos, degrees, hypot, isclose, radians, sin, tan
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ROD = hypot(57.2, 5.45)


def read(name):
    with (ROOT / name).open(encoding="utf-8", newline="") as src:
        return list(csv.DictReader(src, strict=True))


def ensure(condition, msg):
    if not condition:
        raise ValueError(msg)


def close(a, b):
    ensure(isclose(a, b, rel_tol=0, abs_tol=1e-6), f"{a} disagrees with {b}")


def linkage(q):
    """Return crank and pusher angles (radians), plus planar closure error (mm)."""
    y = 57.2 + q
    span = hypot(y, 17.55)
    b = atan2(y, 17.55) - acos((span**2 + 23**2 - ROD**2) / (46 * span))
    u, v = y - 23 * sin(b), 17.55 - 23 * cos(b)
    return b, atan2(v, u), abs(hypot(u, v) - ROD)


def check():
    parts = read("fixture.csv")
    f = {p["item"]: p for p in parts}
    ensure(len(parts) == len(f) == 56, "fixture population")
    for p in parts:
        for axis in "xyz":
            ensure(float(p[axis + "0_mm"]) < float(p[axis + "1_mm"]), p["item"])
    def dim(k, high, low):
        return float(f[k][high + "_mm"]) - float(f[k][low + "_mm"])
    def length(k):
        return dim(k, "x1", "x0")
    opening = float(f["B02"]["x0_mm"]) - float(f["B01"]["x1_mm"])
    stack = sum(length(k) for k in "B08 J07 B09 J07b B09b J03 B10".split())
    close(opening, 55)
    close(opening - stack, .04)
    close(length("J04") - length("J07"), .04)
    close(length("J04b") - length("J07b"), .30)
    close(float(f["J01"]["x0_mm"]) - float(f["J02"]["x1_mm"]), 1.4)
    close(length("J08"), 100)
    close(dim("J06", "z1", "z0"), 64.9)
    close(float(f["J06"]["y0_mm"]), -212.965)
    close(float(f["C14"]["z0_mm"]), 18 / cos(radians(3.85)) + 110 * tan(radians(3.85)))
    limits = {r["field"]: r for r in read("metrology.csv")}
    ensure(len(limits) == 58, "metrology population")
    for trial in ("B", "D"):
        sleeve = float(limits["sleeve_max"][trial + "_high"])
        for shape, allowance in (("slot", .430), ("round", .450)):
            minimum = float(limits[shape + "_min"][trial + "_low"])
            gap = (minimum - sleeve) / 2 - allowance
            close(gap, {("B","slot"):.015, ("B","round"):-.005,
                        ("D","slot"):.265, ("D","round"):.245}[trial,shape])
            print(f"{trial} {shape} assumed residual {gap:+.3f} mm")
    pairs = read("interfaces.csv")
    ensure(len(set((r["part_a"], r["part_b"]) for r in pairs)) == len(pairs) == 83, "interface pairs")
    ensure(sum(r["static_review"] == "Conflict" for r in pairs) == 10, "static conflicts")
    ensure(sum(r["swept_result"] == "BOUNDED" for r in pairs) == 21, "bounded count")
    extra = {(r["part_a"], r["part_b"]) for r in pairs
             if r["swept_result"] == "CROSSING" and r["neutral_triangles"] == "separated"}
    ensure(extra == {("P24","P58"), ("P32","P58")}, "new crossings")
    ensure(max(linkage(i/100)[2] for i in range(-290,451)) < 1e-9, "planar closure")
    for q in (-2.90, -1.98, 0., 3.08154, 4.35, 4.50):
        b, a, _ = linkage(q)
        print(f"q {q:8.5f} mm   crank {degrees(b):8.4f} deg   pusher {degrees(a):8.4f} deg")
    print("Reference arithmetic checked. Physical evidence remains open.")


if __name__ == "__main__":
    check()
