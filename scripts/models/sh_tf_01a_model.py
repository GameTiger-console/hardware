# 3D model of the microSD holder SHOU HAN SH-TF-01A, from the drawing in its datasheet
# Run with a Python that has cadquery: python sh_tf_01a_model.py output.step
# X as in the footprint (card switch at -6.55), Y up, rear with the pins at +7.25. Z = 0 is the board.
# Sizes with a number in the drawing are used exactly. The rest is measured in the drawing.
import sys, cadquery as cq
W, D, R = 14.75, 14.5, 7.25               # width, depth, rear edge
TOP, STEEL, BASE = 2.00, 0.15, 0.05       # highest allowed height, sheet, gap below the housing
Y = lambda depth: R - depth
def box(x0, x1, d0, d1, z0, z1):
    return cq.Workplane("XY").box(x1-x0, d1-d0, z1-z0, centered=False).translate((x0, Y(d1), z0))
def poly(p, z0, z1):
    return cq.Workplane("XY", origin=(0, 0, z0)).polyline([(x, Y(d)) for x, d in p]).close().extrude(z1-z0)
def group(parts): return cq.Workplane(obj=cq.Compound.makeCompound([p.val() for p in parts]))
hw = W/2
# outline: the front edge is 0.7 further back where the card is held
def outline(inset, front):
    x = hw-inset
    return [(-x, 0), (6.31, 0), (6.31, 1.49), (x, 1.49), (x, D-front), (4.25, D-front), (3.05, 14.15-front), (1.8, 13.92-front), (0.65, 13.80-front), (-x, 13.80-front)]
SLOT0 = BASE+0.70                         # the card lies on this
under = TOP-STEEL
housing = poly(outline(STEEL, 0), BASE, under)
housing = housing.cut(box(-6.75, 4.88, 1.2, 15, SLOT0, 3))          # card
housing = housing.cut(box(4.87, 5.9, 4.2, 13.7, SLOT0+0.25, 3))     # slider of the push-push lock
housing = housing.cut(box(3.60, 5.00, 0.80, 4.20, 0, 1.5))          # spring, 3.40 long
housing = housing.cut(box(5.01, 5.82, 6.30, 13.70, 0, SLOT0))       # groove below
PINS = [2.25-1.1*i for i in range(8)]     # 1 to 8
for x in PINS: housing = housing.cut(box(x-0.31, x+0.31, 1.99, 6.50, 0, SLOT0+0.01))
housing = housing.cut(box(-6.95, -6.08, 5.19, 6.21, 0, SLOT0+0.01))
for x in (-4.95, 3.05):                   # pegs, 0.8 wide, 0.60 below the board surface, 10.50 from the rear
    housing = housing.union(cq.Workplane("XY", origin=(x, Y(10.5), -0.60)).circle(0.4).extrude(0.60+BASE+0.05).faces("<Z").chamfer(0.1))
# steel cover, ends 0.27 before the front edge of the housing
cover = poly(outline(0, 0.27), 0.13, TOP)
cover = cover.cut(box(-hw+STEEL, hw-STEEL, -1, 16, 0, under))
cover = cover.edges("|Y and >Z").edges("<X or >X").chamfer(0.12)
Z0, Z1 = TOP-0.45, TOP+1
cover = cover.cut(poly([(-8, 0.75), (-7.30, 0.75), (-6.46, 1.55), (-6.46, 5.39), (-8, 5.39)], Z0, Z1))   # window of the card switch
X = lambda px: (px-667.5)/58.4
Q = lambda px: (px-315)/58.4
cover = cover.cut(poly([(X(a), Q(b)) for a, b in [(949,785),(1085,785),(1085,1062),(970,1062),(970,890),(949,868)]], Z0, Z1))
cover = cover.union(poly([(X(a), Q(b)) for a, b in [(966,775),(1054,775),(1054,835),(1014,905),(1003,1050),(990,1050),(990,905),(966,875)]], under, TOP-0.02))
for s in (-1, 1):                         # openings in the sides, where the housing clicks in
    a, b = sorted((s*7.0, s*8.0))
    for d in (2.12, 12.10): cover = cover.cut(box(a, b, d, d+1.06, 0.35, 1.05))
    cover = cover.cut(box(a, b, 6.93, 7.55, 0, 1.0))
cover = cover.union(box(-5.20, 4.25, -0.22, 0.05, 0.90, TOP-0.12))
for x0, x1, d0, d1 in ((-hw-0.70, -hw+STEEL, 0, 1.00), (-hw-0.70, -hw+STEEL, 9.30, 10.90), (hw-STEEL, hw+0.70, 9.30, 10.90), (6.16, 7.27, 0, 1.00)):
    cover = cover.union(box(x0, x1, d0, d1, 0, STEEL))   # solder tabs
cover = cover.union(box(6.16, 6.31, 0, 1.00, 0, TOP-0.02))
cover = cover.clean()
tails = [box(x-0.15, x+0.15, -0.55, 0.31, 0, 0.15).edges("|Z and >Y").fillet(0.08) for x in PINS+[-6.55]]
springs = [cq.Workplane("YZ", origin=(x-0.15, 0, 0)).polyline([(Y(2.0),0.45),(Y(3.6),0.60),(Y(4.35),BASE+1.25),(Y(5.05),0.95),(Y(5.05),0.83),(Y(4.35),BASE+1.13),(Y(3.7),0.48),(Y(2.0),0.33)]).close().extrude(0.30) for x in PINS]
housing = housing.cut(cover)
for t in tails: housing = housing.cut(t)
coil = cq.Workplane("XZ", origin=(4.30, Y(0.80), 0.85)).circle(0.55).circle(0.40).extrude(3.40)
a = cq.Assembly(name="MicroSD_SHOUHAN_SH-TF-01A")
for n, o, c in (("housing", housing, (0.03,0.03,0.035)), ("cover", cover, (0.62,0.62,0.60)), ("pins", group(tails), (0.70,0.70,0.72)), ("contacts", group(springs), (0.80,0.60,0.20)), ("spring", coil, (0.5,0.5,0.5))):
    a.add(o, name=n, color=cq.Color(*c))
    b = o.val().BoundingBox(); print(n, "solids", o.solids().size(), "valid", o.val().isValid(), [round(v, 2) for v in (b.xmin, b.xmax, b.ymin, b.ymax, b.zmin, b.zmax)])
a.export(sys.argv[1])
b = a.toCompound().BoundingBox(); print("all", [round(v, 2) for v in (b.xmin, b.xmax, b.ymin, b.ymax, b.zmin, b.zmax)])
