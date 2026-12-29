"""Writes the positions file of the board for JLCPCB, for the parts in the BOM of jlc_bom.py.

KiCad and JLCPCB's part library disagree about the zero rotation and the centre
of several parts. The table below corrects that, by LCSC part number. It was
found by matching the pads of JLCPCB's footprints with the pads on the board.

Run with the Python of KiCad, which has pcbnew:
python3 scripts/jlc_positions.py pcb/GameTiger.kicad_pcb fab/jlc/bom.csv fab/jlc/positions.csv
On macOS that is /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3
"""
import csv, math, re, sys
import pcbnew

if len(sys.argv) != 4:
    sys.exit(__doc__)
board_path, bom_path, out_path = sys.argv[1:]
board = pcbnew.LoadBoard(board_path)

# LCSC part: (degrees to add, x, y of JLCPCB's centre in the KiCad footprint, in mm, y down)
CORRECTIONS = {
    "C2988369":  (0, 0, -1.65),    # J1 USB
    "C47647":    (180, 0, 0),      # J2 battery. JLCPCB draws pins and fixing pads the other way round, as "^JST_PH_S",180 in JLCKicadTools
    "C431535":   (0, 0.95, 0),     # J3 headphones. JLCPCB's older footprint needs 90 degrees more
    "C22383473": (0, 0, -2.45),    # J4 microSD
    "C262240":   (0, 0, -0.15),    # J5 LCD
    "C42411119": (180, 0, 0),      # L1. JLCPCB draws the dot at its pad 2, the dot belongs on pad 1 (+1V1)
    "C160404":   (0, 0, -0.06),    # J7 STEMMA
    "C15127":    (180, 0, 0),      # Q1
    "C2687116":  (270, 0, 0),      # U2, U11
    "C44639442": (270, 0, 0),      # U3
    "C2845237":  (0, -0.07, 0),    # U5
    "C97521":    (270, 0, 0),      # U6
    "C261881":   (270, 0, 0),      # U7
    "C401007":   (270, 0, 0),      # U8
    "C179677":   (270, 0, 0),      # U9
    "C176944":   (270, 0, 0),      # U10
    "C465732":   (270, 0, 0),      # U12
}

with open(bom_path, encoding="utf-8-sig") as file:
    parts = {ref.strip(): row["LCSC Part #"] for row in csv.DictReader(file) for ref in row["Designator"].split(",")}

rows = []
for ref in sorted(parts, key=lambda ref: (re.sub(r"\d", "", ref), int(re.sub(r"\D", "", ref)))):
    footprint = board.FindFootprintByReference(ref)
    if footprint is None:
        sys.exit(f"{ref} is in the BOM but not on the board")
    turn, x, y = CORRECTIONS.get(parts[ref], (0, 0, 0))
    bottom = footprint.GetLayer() == pcbnew.B_Cu
    angle = footprint.GetOrientationDegrees()
    if bottom:
        y = -y      # KiCad flips a footprint over its x axis
    sin, cos = math.sin(math.radians(angle)), math.cos(math.radians(angle))
    midX = footprint.GetPosition().x / 1e6 + x * cos + y * sin
    midY = footprint.GetPosition().y / 1e6 - x * sin + y * cos
    rotation = ((180 - angle if bottom else angle) + turn) % 360    # as seen from the side of the part
    rows.append([ref, f"{midX:.4f}", f"{-midY:.4f}", f"{rotation:g}", "bottom" if bottom else "top"])

with open(out_path, "w", newline="") as file:
    writer = csv.writer(file, lineterminator="\n")
    writer.writerow(["Designator", "Mid X", "Mid Y", "Rotation", "Layer"])
    writer.writerows(rows)
print(len(rows), "parts")
