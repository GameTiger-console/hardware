# Exports the board as GLB, with the origin in its center of mass (all parts taken as equally dense).
# Fails if a 3D model of a part is missing, except for the references in NO_MODEL (separated by spaces).
# python3 scripts/export_glb.py pcb/GameTiger.kicad_pcb fab/3d/GameTiger.glb
# KICAD_CLI chooses kicad-cli, as in scripts/fab.sh.
import array, json, os, pathlib, struct, subprocess, sys, tempfile
if len(sys.argv) != 3:
    sys.exit("usage: export_glb.py board.kicad_pcb output.glb")
BOARD, OUT = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
CLI = os.environ.get("KICAD_CLI", "kicad-cli")
ID = [1,0,0,0, 0,1,0,0, 0,0,1,0, 0,0,0,1]

def load(d):
    n = struct.unpack("<I", d[12:16])[0]
    return json.loads(d[20:20+n]), d[20+n:]        # the rest starts with the header of the binary chunk
def mul(a, b): return [sum(a[k*4+r]*b[c*4+k] for k in range(4)) for c in range(4) for r in range(4)]
def local(n):
    if "matrix" in n: return n["matrix"]
    x, y, z, w = n.get("rotation", (0, 0, 0, 1)); s = n.get("scale", (1, 1, 1)); t = n.get("translation", (0, 0, 0))
    r = [1-2*(y*y+z*z), 2*(x*y+z*w), 2*(x*z-y*w), 2*(x*y-z*w), 1-2*(x*x+z*z), 2*(y*z+x*w), 2*(x*z+y*w), 2*(y*z-x*w), 1-2*(x*x+y*y)]
    return [r[0]*s[0], r[1]*s[0], r[2]*s[0], 0, r[3]*s[1], r[4]*s[1], r[5]*s[1], 0, r[6]*s[2], r[7]*s[2], r[8]*s[2], 0, *t, 1]
def measure(j, rest):
    data = rest[8:]
    def read(i):
        a = j["accessors"][i]; v = j["bufferViews"][a["bufferView"]]
        kind, size = {5121: ("B", 1), 5123: ("H", 2), 5125: ("I", 4), 5126: ("f", 4)}[a["componentType"]]
        per = 3 if a["type"] == "VEC3" else 1; assert v.get("byteStride", per*size) == per*size
        o = v.get("byteOffset", 0)+a.get("byteOffset", 0); r = array.array(kind); r.frombytes(data[o:o+a["count"]*per*size]); return r
    done, total, moment, lo, hi = {}, 0, [0]*3, [9e9]*3, [-9e9]*3
    def mesh(i):                                   # volume and moment, from tetrahedra to a corner of the mesh
        if i in done: return done[i]
        vol, m, o, l, h = 0, [0]*3, None, [9e9]*3, [-9e9]*3
        for p in j["meshes"][i]["primitives"]:
            if p.get("mode", 4) != 4: continue
            P = read(p["attributes"]["POSITION"]); I = read(p["indices"]); o = o or P[:3]; x0, y0, z0 = o
            for k in range(3): l[k] = min(l[k], min(P[k::3])); h[k] = max(h[k], max(P[k::3]))
            X = [v-x0 for v in P[0::3]]; Y = [v-y0 for v in P[1::3]]; Z = [v-z0 for v in P[2::3]]
            for a, b, c in zip(I[0::3], I[1::3], I[2::3]):
                v = X[a]*(Y[b]*Z[c]-Z[b]*Y[c])-Y[a]*(X[b]*Z[c]-Z[b]*X[c])+Z[a]*(X[b]*Y[c]-Y[b]*X[c])
                vol += v; m[0] += v*(X[a]+X[b]+X[c]); m[1] += v*(Y[a]+Y[b]+Y[c]); m[2] += v*(Z[a]+Z[b]+Z[c])
        done[i] = vol/6, [m[k]/24+vol/6*o[k] for k in range(3)] if o else m, l, h
        return done[i]
    def walk(i, M):
        nonlocal total
        n = j["nodes"][i]; M = mul(M, local(n))
        at = lambda p, w: [M[r]*p[0]+M[4+r]*p[1]+M[8+r]*p[2]+M[12+r]*w for r in range(3)]
        if "mesh" in n:
            v, m, l, h = mesh(n["mesh"])
            det = M[0]*(M[5]*M[10]-M[6]*M[9])-M[4]*(M[1]*M[10]-M[2]*M[9])+M[8]*(M[1]*M[6]-M[2]*M[5])
            total += v*abs(det)
            for r, x in enumerate(at(m, v)): moment[r] += x*abs(det)
            if l[0] < 9e8:
                for c in range(8):
                    for r, x in enumerate(at([(h if c>>k&1 else l)[k] for k in range(3)], 1)): lo[r] = min(lo[r], x); hi[r] = max(hi[r], x)
        for c in n.get("children", []): walk(c, M)
    for r in j["scenes"][j.get("scene", 0)]["nodes"]: walk(r, ID)
    return total, [m/total for m in moment], lo, hi

with tempfile.TemporaryDirectory() as t:
    raw = pathlib.Path(t)/"board.glb"
    r = subprocess.run([CLI, "pcb", "export", "glb", "--subst-models", "--force", "--include-tracks", "--include-pads", "--include-zones",
        "--include-silkscreen", "--include-soldermask", "-o", raw, BOARD], capture_output=True, text=True)
    allowed = {f"Could not add 3D model for {ref}." for ref in os.environ.get("NO_MODEL", "").split()}
    missing = [l for l in r.stdout.splitlines() if "Could not" in l and l.strip() not in allowed]
    if missing or not raw.exists(): sys.exit("\n".join(missing) or r.stdout+r.stderr)
    j, rest = load(raw.read_bytes())
show = lambda v: [round(x*1000, 2) for x in v]
_, center, _, _ = measure(j, rest); print("center of mass before, mm", show(center))
scene = j["scenes"][j.get("scene", 0)]
j["nodes"].append({"name": "centered", "translation": [-c for c in center], "children": scene["nodes"]})
scene["nodes"] = [len(j["nodes"])-1]
text = json.dumps(j, separators=(",", ":")).encode(); text += b" "*(-len(text) % 4)
OUT.write_bytes(struct.pack("<4sII", b"glTF", 2, 20+len(text)+len(rest))+struct.pack("<I4s", len(text), b"JSON")+text+rest)
v, center, lo, hi = measure(*load(OUT.read_bytes()))
print("written", OUT, "volume mm3", round(v*1e9), "center of mass", show(center), "from", show(lo), "to", show(hi))
