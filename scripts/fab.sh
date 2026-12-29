#!/bin/sh
# Checks the board and makes the files for its manufacture.
#
#   scripts/fab.sh [folder]      default: fab
#
# Needs KiCad 10: kicad-cli, and a Python that has pcbnew. On macOS both come
# from KiCad.app, in CI from the Docker image kicad/kicad. KICAD_CLI and
# KICAD_PYTHON choose others.
#
# All steps run, also after a failed check, and the script fails at the end
# if any check failed.
set -u
cd "$(dirname "$0")/.." || exit 1
ROOT=$(pwd)
OUT=${1:-fab}
mkdir -p "$OUT" && OUT=$(cd "$OUT" && pwd) || exit 1
NAME=GameTiger
SCH=$ROOT/pcb/$NAME.kicad_sch
PCB=$ROOT/pcb/$NAME.kicad_pcb
APP=/Applications/KiCad/KiCad.app/Contents
if [ -z "${KICAD_CLI:-}" ]; then
    if [ -x "$APP/MacOS/kicad-cli" ]; then KICAD_CLI=$APP/MacOS/kicad-cli; else KICAD_CLI=kicad-cli; fi
fi
if [ -z "${KICAD_PYTHON:-}" ]; then
    if [ -x "$APP/Frameworks/Python.framework/Versions/Current/bin/python3" ]; then
        KICAD_PYTHON=$APP/Frameworks/Python.framework/Versions/Current/bin/python3
    else
        KICAD_PYTHON=python3
    fi
fi
export KICAD_CLI
# A new user of KiCad, as in CI, has no global library tables, and the checks
# then miss the libraries of KiCad: copy the tables of the installation.
CONF=${KICAD_CONFIG_HOME:-${XDG_CONFIG_HOME:-$HOME/.config}/kicad/10.0}
for table in sym-lib-table fp-lib-table; do
    if [ ! -f "$CONF/$table" ] && [ -f "/usr/share/kicad/template/$table" ]; then
        mkdir -p "$CONF" && cp "/usr/share/kicad/template/$table" "$CONF/$table"
    fi
done
# Parts that may have no 3D model: KiCad's library has none for the XKB TS-1187A switch.
NO_MODEL="SW2 SW3"
export NO_MODEL

FAILED=0
step() { echo; echo "== $*"; }
fail() {
    FAILED=1
    if [ -n "${GITHUB_ACTIONS:-}" ]; then echo "::error::$*"; else echo "FAILED: $*"; fi
}

rm -rf "$OUT/checks" "$OUT/gerbers" "$OUT/jlc" "$OUT/3d" "$OUT/docs" "$OUT/$NAME-gerbers.zip"
mkdir -p "$OUT/checks" "$OUT/gerbers" "$OUT/jlc" "$OUT/3d" "$OUT/docs"
"$KICAD_CLI" version

step "Electrical rules (ERC)"
if ! "$KICAD_CLI" sch erc --severity-all --exit-code-violations -o "$OUT/checks/erc.rpt" "$SCH"; then
    cat "$OUT/checks/erc.rpt"
    fail "ERC found violations, see checks/erc.rpt"
fi

step "Design rules and schematic parity (DRC)"
if ! "$KICAD_CLI" pcb drc --schematic-parity --severity-all --exit-code-violations -o "$OUT/checks/drc.rpt" "$PCB"; then
    cat "$OUT/checks/drc.rpt"
    fail "DRC found violations, see checks/drc.rpt"
fi

step "Zone fills"
# Gerbers come from the zones as they are saved. If KiCad would fill them
# differently now, the saved fills are out of date.
ZONES=$(mktemp -d)
if "$KICAD_CLI" pcb export gerbers --board-plot-params -o "$ZONES/saved/" "$PCB" >/dev/null &&
   "$KICAD_CLI" pcb export gerbers --board-plot-params --check-zones -o "$ZONES/filled/" "$PCB" >/dev/null; then
    "$KICAD_PYTHON" scripts/check_zones.py "$ZONES/saved" "$ZONES/filled" ||
        fail "Zone fills are out of date: fill all zones (B) in the PCB editor and save"
else
    fail "Could not plot the zones"
fi
rm -rf "$ZONES"

step "Gerber and drill files"
"$KICAD_CLI" pcb export gerbers --board-plot-params -o "$OUT/gerbers/" "$PCB" || fail "Gerber export failed"
"$KICAD_CLI" pcb export drill --format excellon --excellon-units mm --excellon-separate-th \
    -o "$OUT/gerbers/" "$PCB" || fail "Drill export failed"
(cd "$OUT/gerbers" && "$KICAD_PYTHON" -m zipfile -c "$OUT/$NAME-gerbers.zip" *) || fail "Could not zip the Gerber files"

step "BOM and positions for JLCPCB"
"$KICAD_PYTHON" scripts/jlc_bom.py "$SCH" "$OUT/jlc/bom.csv" || fail "BOM failed"
"$KICAD_PYTHON" scripts/jlc_positions.py "$PCB" "$OUT/jlc/bom.csv" "$OUT/jlc/positions.csv" || fail "Positions failed"

step "3D models: STEP and GLB"
"$KICAD_CLI" pcb export step --subst-models --force -o "$OUT/3d/$NAME.step" "$PCB" >"$OUT/checks/step.log" 2>&1 || fail "STEP export failed"
MISSING=$(grep "Could not" "$OUT/checks/step.log" | while read -r line; do
    ok=; for r in $NO_MODEL; do [ "$line" = "Could not add 3D model for $r." ] && ok=1; done
    [ -n "$ok" ] && echo "Without a 3D model, as expected: ${line#Could not add 3D model for }" >&2 || echo "$line"
done)
if [ -n "$MISSING" ]; then echo "$MISSING"; fail "3D models are missing, see checks/step.log"; fi
"$KICAD_PYTHON" scripts/export_glb.py "$PCB" "$OUT/3d/$NAME.glb" || fail "GLB export failed"

step "Schematic and board as PDF"
"$KICAD_CLI" sch export pdf -o "$OUT/docs/$NAME-schematic.pdf" "$SCH" || fail "Schematic PDF failed"
"$KICAD_CLI" pcb export pdf --mode-multipage --include-border-title \
    --layers F.Cu,In1.Cu,In2.Cu,B.Cu,F.Silkscreen,B.Silkscreen,F.Fab,B.Fab --common-layers Edge.Cuts \
    -o "$OUT/docs/$NAME-board.pdf" "$PCB" || fail "Board PDF failed"

echo
if [ "$FAILED" -ne 0 ]; then echo "Some checks failed. The files are in $OUT"; exit 1; fi
echo "All checks passed. The files are in $OUT"
