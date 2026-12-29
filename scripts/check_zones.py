"""Checks that the zone fills saved in the board are up to date.

Compares Gerber files plotted from the saved fills with ones plotted after
kicad-cli refilled the zones (--check-zones). The filled area of each net on
each layer has to agree within TOLERANCE. It is not compared point by point,
because KiCad on Linux and on macOS fills the same zone with slightly
different points: a few more or less in a polygon of 16000, less than a
millionth of a mm² apart. A missing teardrop is about 0.1 mm².
Everything else in the files, as pads and tracks, has to be the same.
Run: python3 scripts/check_zones.py saved-folder refilled-folder
"""
import collections, pathlib, re, sys

TOLERANCE = 0.001   # mm²

if len(sys.argv) != 3:
    sys.exit(__doc__)
saved, refilled = map(pathlib.Path, sys.argv[1:])

def content(path):
    text = path.read_text()
    if "%FSLAX46Y46*%" not in text or "%MOMM*%" not in text:
        sys.exit(f"{path.name}: expected coordinates in mm with 6 decimals")
    areas, net = collections.defaultdict(float), None
    for m in re.finditer(r"%TO\.N,([^*]*)\*%|G36\*(.*?)G37\*", text, re.S):
        if m.group(1) is not None:
            net = m.group(1)
            continue
        points = [(int(x), int(y)) for x, y in re.findall(r"X(-?\d+)Y(-?\d+)D0[12]\*", m.group(2))]
        twice = sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(points, points[1:] + points[:1]))
        areas[net] += abs(twice) / 2 / 1e12
    rest = re.sub(r"G36\*.*?G37\*", "", text, flags=re.S)
    # Attributes (%T...) come and go with the regions they describe.
    lines = collections.Counter(l for l in rest.splitlines() if l and not l.startswith("%T") and "date" not in l)
    return areas, lines

files = sorted(saved.glob("*.gbr"))
if not files:
    sys.exit(f"No Gerber files in {saved}")
stale = []
for path in files:
    (a, lines_a), (b, lines_b) = content(path), content(refilled / path.name)
    if lines_a != lines_b:
        stale.append(f"{path.name}: other than zones")
    for net in sorted(set(a) | set(b), key=str):
        if abs(a.get(net, 0) - b.get(net, 0)) > TOLERANCE:
            stale.append(f"{path.name}: {net} has {a.get(net, 0):.4f} mm², refilled {b.get(net, 0):.4f} mm²")
if stale:
    sys.exit("Zone fills are out of date:\n  " + "\n  ".join(stale))
print("Zone fills are up to date")
