# 3D model of the Alps SKRW tactile switch (SKRWANE030), from the drawing on the Alps product page
# Run with a Python that has cadquery: python skrw_model.py output.step
# Origin at the centre of the switch, Z = 0 is the board. The J-lead terminals are on the left and right (X), as in the footprint.
import sys, cadquery as cq
S, H = 3.7, 0.35                     # outline and height
BASE = 0.20                          # black housing below the film
OCT = 3.07                           # the film is an octagon: 3.07 between the corners of each side
def octagon(w, c, z0, z1):
    h = w / 2
    pts = [(-h + c, -h), (h - c, -h), (h, -h + c), (h, h - c), (h - c, h), (-h + c, h), (-h, h - c), (-h, -h + c)]
    return cq.Workplane("XY", origin=(0, 0, z0)).polyline(pts).close().extrude(z1 - z0)
housing = cq.Workplane("XY").box(S, S, BASE, centered=(True, True, False))
for sx in (-1, 1):                   # notches where the terminals wrap around the edge
    for sy in (-1, 1):
        housing = housing.cut(cq.Workplane("XY").box(0.12, 0.5, BASE + 0.1, centered=(True, True, False)).translate((sx * (S / 2 - 0.05), sy * 1.375, -0.05)))
film = octagon(S - 0.1, (S - 0.1 - OCT) / 2 + 0.25, BASE, H - 0.02)
knob = cq.Workplane("XY", origin=(0, 0, H - 0.02)).circle(0.35).extrude(0.02)
terminals = None
for sx in (-1, 1):
    for sy in (-1, 1):
        x0 = sx * (S / 2)                                         # J-lead: under the housing, then up its side
        foot = cq.Workplane("XY").box(0.45, 0.4, 0.06, centered=(True, True, False)).translate((x0 - sx * 0.2, sy * 1.375, 0))
        side = cq.Workplane("XY").box(0.06, 0.4, 0.18, centered=(True, True, False)).translate((x0 - sx * 0.03, sy * 1.375, 0))
        t = foot.union(side)
        terminals = t if terminals is None else terminals.union(t)
a = cq.Assembly(name="SW_Alps_SKRW")
a.add(housing, name="housing", color=cq.Color(0.08, 0.08, 0.08))
a.add(film.union(knob), name="film", color=cq.Color(0.72, 0.62, 0.20))
a.add(terminals, name="terminals", color=cq.Color(0.80, 0.80, 0.82))
a.export(sys.argv[1])
for n, o in (("housing", housing), ("film", film.union(knob)), ("terminals", terminals)):
    b = o.val().BoundingBox(); print(n, "valid", o.val().isValid(), [round(v, 2) for v in (b.xmin, b.xmax, b.ymin, b.ymax, b.zmin, b.zmax)])
