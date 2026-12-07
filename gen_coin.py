"""Build tide_coin.glb from the exact TIDE symbol geometry (stdlib only). Face points +Z."""
import json, math, struct

SEG, R, H = 240, 1.0, 0.11          # edge segments (reeded), coin radius, half thickness
RI, ZF, ZM = 0.86, 0.06, 0.12        # inner face radius, face depth, mark top
K = RI / 100                         # 200x200 logo grid -> coin units (logo circle r=100 == inner face)
# symbol in logo grid (y down), split into convex pieces
MARK = [[(68, 33), (100, 33), (100, 65), (68, 65)],
        [(100, 65), (132, 65), (132, 97), (100, 97)],
        [(68, 86), (100, 86), (100, 104), (68, 104)],
        [(68, 104), (132, 104), (132, 136), (86, 136), (68, 118)]]


class Mesh:
    def __init__(s): s.p, s.n, s.i = [], [], []
    def tri(s, a, b, c, n):
        k = len(s.p); s.p += [a, b, c]; s.n += [n] * 3; s.i += [k, k + 1, k + 2]
    def quad(s, a, b, c, d, n): s.tri(a, b, c, n); s.tri(a, c, d, n)


def unit(v):
    l = math.sqrt(sum(x * x for x in v)); return tuple(x / l for x in v)


def ring(m, r0, r1, z):              # flat annulus (r0=0 -> disc) facing +Z
    for j in range(SEG):
        a, b = 2 * math.pi * j / SEG, 2 * math.pi * (j + 1) / SEG
        p = lambda r, t: (r * math.cos(t), r * math.sin(t), z)
        if r0 == 0: m.tri((0, 0, z), p(r1, a), p(r1, b), (0, 0, 1))
        else: m.quad(p(r0, a), p(r1, a), p(r1, b), p(r0, b), (0, 0, 1))


def wall(m, r, z0, z1, inward=False, reed=0.0):
    for j in range(SEG):
        a, b = 2 * math.pi * j / SEG, 2 * math.pi * (j + 1) / SEG
        rr = r - (reed if j % 2 else 0)
        pa, pb = (rr * math.cos(a), rr * math.sin(a)), (rr * math.cos(b), rr * math.sin(b))
        n = unit((math.cos((a + b) / 2), math.sin((a + b) / 2), 0))
        q = [(*pa, z0), (*pb, z0), (*pb, z1), (*pa, z1)]
        if inward: m.quad(q[3], q[2], q[1], q[0], tuple(-x for x in n))
        else: m.quad(*q, n)


def prism(m, poly, z0, z1):
    pts = [((x - 100) * K, (100 - y) * K) for x, y in poly]
    if sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(pts, pts[1:] + pts[:1])) < 0: pts.reverse()  # CCW
    for t in range(1, len(pts) - 1): m.tri((*pts[0], z1), (*pts[t], z1), (*pts[t + 1], z1), (0, 0, 1))
    for a, b in zip(pts, pts[1:] + pts[:1]):
        m.quad((*a, z0), (*b, z0), (*b, z1), (*a, z1), unit((b[1] - a[1], a[0] - b[0], 0)))


def both_sides(build):               # back face = front rotated 180deg about Y, so the mark reads correctly
    m = Mesh(); build(m)
    m.p += [(-x, y, -z) for x, y, z in m.p]; m.n += [(-x, y, -z) for x, y, z in m.n]
    m.i += [i + len(m.p) // 2 for i in m.i]
    return m


silver = both_sides(lambda m: (ring(m, RI, R, H), wall(m, RI, ZF, H, inward=True)))
wall(silver, R, -H, H, reed=0.012)
black = both_sides(lambda m: ring(m, 0, RI, ZF))
teal = both_sides(lambda m: [prism(m, poly, ZF, ZM) for poly in MARK])

MATS = [
    {"name": "silver", "pbrMetallicRoughness": {"baseColorFactor": [0.86, 0.88, 0.91, 1], "metallicFactor": 1, "roughnessFactor": 0.22}},
    {"name": "black", "pbrMetallicRoughness": {"baseColorFactor": [0.015, 0.02, 0.025, 1], "metallicFactor": 0.5, "roughnessFactor": 0.3}},
    {"name": "teal", "pbrMetallicRoughness": {"baseColorFactor": [0.1, 0.9, 0.78, 1], "metallicFactor": 0.1, "roughnessFactor": 0.35},
     "emissiveFactor": [0.04, 0.45, 0.38]},
]

blob, views, accs, prims = b"", [], [], []
def add(data, target):
    global blob
    views.append({"buffer": 0, "byteOffset": len(blob), "byteLength": len(data), "target": target})
    blob += data + b"\0" * (-len(data) % 4)
    return len(views) - 1
for mi, m in enumerate([silver, black, teal]):
    pv = add(b"".join(struct.pack("<3f", *v) for v in m.p), 34962)
    nv = add(b"".join(struct.pack("<3f", *v) for v in m.n), 34962)
    iv = add(struct.pack(f"<{len(m.i)}I", *m.i), 34963)
    accs += [{"bufferView": pv, "componentType": 5126, "count": len(m.p), "type": "VEC3",
              "min": [min(v[k] for v in m.p) for k in range(3)], "max": [max(v[k] for v in m.p) for k in range(3)]},
             {"bufferView": nv, "componentType": 5126, "count": len(m.n), "type": "VEC3"},
             {"bufferView": iv, "componentType": 5125, "count": len(m.i), "type": "SCALAR"}]
    a = len(accs) - 3
    prims.append({"attributes": {"POSITION": a, "NORMAL": a + 1}, "indices": a + 2, "material": mi})

gltf = {"asset": {"version": "2.0", "generator": "gen_coin.py"}, "scene": 0, "scenes": [{"nodes": [0]}],
        "nodes": [{"mesh": 0, "name": "TIDE_COIN"}], "meshes": [{"primitives": prims}], "materials": MATS,
        "buffers": [{"byteLength": len(blob)}], "bufferViews": views, "accessors": accs}
js = json.dumps(gltf, separators=(",", ":")).encode(); js += b" " * (-len(js) % 4)
glb = struct.pack("<III", 0x46546C67, 2, 12 + 8 + len(js) + 8 + len(blob))
glb += struct.pack("<II", len(js), 0x4E4F534A) + js + struct.pack("<II", len(blob), 0x004E4942) + blob
open("tide_coin.glb", "wb").write(glb)
assert len(glb) % 4 == 0 and all(len(m.p) == len(m.n) and max(m.i) < len(m.p) for m in (silver, black, teal))
print(f"tide_coin.glb {len(glb)} bytes")
