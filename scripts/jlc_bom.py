"""Writes the BOM of the board for JLCPCB.

Parts in the BOM of the schematic that have an LCSC number, one row per LCSC number.
Different values of one part are joined with "/", as in "Power/L/R".
Run: python3 scripts/jlc_bom.py pcb/GameTiger.kicad_sch fab/jlc/bom.csv
"""
import csv, os, re, sys

if len(sys.argv) != 3:
    sys.exit(__doc__)
sch_path, out_path = sys.argv[1:]

def natural(ref):
    return (re.sub(r"\d", "", ref), int(re.sub(r"\D", "", ref) or 0))

sch = open(sch_path, encoding="utf-8").read()
parts, own = {}, set()
for block in re.findall(r"\n\t\(symbol\n\t\t\(lib_id .*?\n\t\)", sch, re.S):
    prop = lambda name: (re.search(rf'\(property "{name}" "((?:[^"\\]|\\.)*)"', block) or [None, ""])[1]
    ref = prop("Reference")
    if ref.startswith("#") or "(in_bom yes)" not in block or "(dnp yes)" in block or not prop("LCSC"):
        continue
    library, _, name = prop("Footprint").rpartition(":")
    parts[ref] = (prop("Value"), name, prop("LCSC"))
    if library == "GameTiger":
        own.add(name)

groups = {}
for ref in sorted(parts, key=natural):
    groups.setdefault(parts[ref][2], []).append(ref)
with open(out_path, "w", newline="") as file:
    writer = csv.writer(file, lineterminator="\r\n")
    writer.writerow(["Comment", "Designator", "Footprint", "LCSC Part #", "Quantity"])
    for lcsc, refs in sorted(groups.items(), key=lambda g: natural(g[1][0])):
        values = list(dict.fromkeys(parts[r][0] for r in refs))
        # One footprint per row: the most common, and on a tie one from KiCad's library.
        # C7 and C8 (C23733) sit on GameTiger:C_0402_WideGap, C9 and C23 on C_0402_1005Metric.
        counts = {}
        for r in refs:
            counts[parts[r][1]] = counts.get(parts[r][1], 0) + 1
        footprint = max(counts, key=lambda f: (counts[f], f not in own))
        writer.writerow(["/".join(values), ",".join(refs), footprint, lcsc, len(refs)])
print(out_path, len(parts), "parts,", len(groups), "rows")
