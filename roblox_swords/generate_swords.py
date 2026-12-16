"""
Gera 5 espadas low-poly para Roblox usando o Blender (bpy).

Uso:
  - Dentro do Blender: abra a aba Scripting, carregue este arquivo e clique em Run Script.
  - Ou com o módulo bpy:  python generate_swords.py <pasta_de_saida>

Cada espada vira UMA mesh (um MeshPart no Roblox) com UMA textura de paleta
compartilhada (sword_palette.png). 1 unidade do Blender = 1 stud.
Origem de cada espada = centro do cabo (bom para usar como Handle de um Tool).
"""
import bpy, bmesh, math, random, os, sys
from mathutils import Vector, Matrix, Euler

if bpy.app.background and len(sys.argv) > 1 and not sys.argv[-1].endswith(".py"):
    OUT = os.path.abspath(sys.argv[-1])
else:
    OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else os.getcwd(), "export")
os.makedirs(OUT, exist_ok=True)

# ---------------------------------------------------------------- paleta
PAL = [
    ("brass",      ["#4a3212", "#8a6427", "#c99a48", "#f0d58c"]),
    ("copper",     ["#3d1f0e", "#7a3f1d", "#b8693a", "#e09a62"]),
    ("iron",       ["#1c1a18", "#3a3530", "#5e564d", "#857b70"]),
    ("leather",    ["#24150c", "#3f2616", "#5f3a20", "#7d5030"]),
    ("gauge",      ["#cbbd9a", "#efe4c6", "#fff6de"]),
    ("ice",        ["#3f8fd0", "#7cc3ef", "#bfe6ff", "#f4fcff"]),
    ("ice_deep",   ["#163f7a", "#2c6fb4", "#5aa6e0", "#9ad4f7"]),
    ("nebula",     ["#0b0a30", "#1d1866", "#3c2296", "#7a35b8", "#c45ad6", "#6a2ca8", "#26157a", "#0e0b3a"]),
    ("cosmic",     ["#08061c", "#160f3c", "#2a1d62", "#3e2c86"]),
    ("gold",       ["#5c3c0c", "#9c6e1e", "#d6a640", "#f7da82", "#fff2c0"]),
    ("star",       ["#ffffff", "#ffffff"]),
    ("orb",        ["#120a48", "#33208f", "#6a44d0", "#b892f2", "#e8d8ff"]),
    ("lapis",      ["#0a1c4c", "#163a8a", "#2c5fc4", "#5a8ee6"]),
    ("turq",       ["#0e5c60", "#1a8f8c", "#3cc4b8", "#86eadc"]),
    ("rustmetal",  ["#1e2019", "#35372b", "#525340", "#73735a", "#949070"]),
    ("rust",       ["#2c1a0e", "#56321a", "#7f4a24", "#a0622e"]),
    ("darkwrap",   ["#140f0b", "#241a12", "#3a2a1c", "#52402c"]),
    ("toxic",      ["#2bd43a", "#4cff5a", "#a6ff9a", "#e8ffe0"]),
    ("bone",       ["#2e2c22", "#4a473a", "#6e6a58", "#948e78"]),
]
ROWIDX = {n: i for i, (n, _) in enumerate(PAL)}
NSLOT, ROW_H, TW = 32, 16, 256
TH = NSLOT * ROW_H


def hx(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


def sample(stops, u):
    cs = [hx(s) for s in stops]
    n = len(cs) - 1
    x = u * n
    i = min(int(x), n - 1)
    f = x - i
    return tuple(cs[i][c] * (1 - f) + cs[i + 1][c] * f for c in range(3))


def make_palette(path):
    img = bpy.data.images.new("sword_palette", TW, TH, alpha=False)
    px = [0.5, 0.5, 0.5, 1.0] * (TW * TH)
    for r, (_, stops) in enumerate(PAL):
        cols = [sample(stops, (x + 0.5) / TW) for x in range(TW)]
        for y in range(r * ROW_H, (r + 1) * ROW_H):
            for x, c in enumerate(cols):
                o = (y * TW + x) * 4
                px[o], px[o + 1], px[o + 2] = c
    img.pixels.foreach_set(px)
    img.filepath_raw = path
    img.file_format = "PNG"
    img.save()
    return img


def UVc(row, u):
    return (min(max(u, 0.02), 0.98), (ROWIDX[row] + 0.5) * ROW_H / TH)


LIGHT = Vector((0.35, -0.55, 0.76)).normalized()


def shade(n, lo=0.12, hi=0.92):
    return lo + (hi - lo) * (0.5 + 0.5 * n.dot(LIGHT))


def newell(pts):
    n = Vector((0, 0, 0))
    for i in range(len(pts)):
        a, b = pts[i], pts[(i + 1) % len(pts)]
        n.x += (a.y - b.y) * (a.z + b.z)
        n.y += (a.z - b.z) * (a.x + b.x)
        n.z += (a.x - b.x) * (a.y + b.y)
    return n.normalized() if n.length > 1e-12 else Vector((0, 0, 1))


# ---------------------------------------------------------------- construtor de mesh
class MB:
    def __init__(s):
        s.V, s.F, s.UV, s.SM = [], [], [], []

    def add(s, verts, faces, M=None, vn=None):
        M = M or Matrix.Identity(4)
        base = len(s.V)
        M3 = M.to_3x3()
        NM = M3.inverted_safe().transposed()
        flip = M3.determinant() < 0
        W = [M @ Vector(v) for v in verts]
        s.V.extend(W)
        for idx, row, us, sm in faces:
            idx = list(idx)
            if us == "vn":
                us = [shade((NM @ Vector(vn[i])).normalized()) for i in idx]
            elif isinstance(us, (int, float)):
                us = [float(us)] * len(idx)
            if flip:
                idx = idx[::-1]
                us = us[::-1] if isinstance(us, list) else us
            if us is None:
                us = [shade(newell([W[i] for i in idx]))] * len(idx)
            s.F.append([base + i for i in idx])
            s.UV.append([UVc(row, u) for u in us])
            s.SM.append(sm)


def T(loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1)):
    return Matrix.LocRotScale(Vector(loc), Euler([math.radians(a) for a in rot]), Vector(scale))


def align(base, tip):
    b = Vector(base)
    d = Vector(tip) - b
    q = Vector((0, 0, 1)).rotation_difference(d.normalized())
    return Matrix.Translation(b) @ q.to_matrix().to_4x4(), d.length


def lathe(mb, prof, segs, M=None, row="gold", rowfn=None, smooth=True, caps=True, phase=0.0):
    n = len(prof)

    def segn(i):
        (r0, z0), (r1, z1) = prof[i], prof[i + 1]
        dr, dz = r1 - r0, z1 - z0
        L = math.hypot(dr, dz) or 1
        return (dz / L, -dr / L)

    pn = []
    for i in range(n):
        ns = ([segn(i - 1)] if i > 0 else []) + ([segn(i)] if i < n - 1 else [])
        a = sum(x[0] for x in ns) / len(ns)
        b = sum(x[1] for x in ns) / len(ns)
        L = math.hypot(a, b) or 1
        pn.append((a / L, b / L))
    verts, vn, rings = [], [], []
    for i, (r, z) in enumerate(prof):
        if r <= 1e-6:
            verts.append((0, 0, z))
            vn.append((0, 0, 1 if i == n - 1 else -1))
            rings.append([len(verts) - 1] * segs)
        else:
            ring = []
            for k in range(segs):
                a = 2 * math.pi * k / segs + phase
                verts.append((r * math.cos(a), r * math.sin(a), z))
                vn.append((pn[i][0] * math.cos(a), pn[i][0] * math.sin(a), pn[i][1]))
                ring.append(len(verts) - 1)
            rings.append(ring)
    faces = []
    for i in range(n - 1):
        A, B = rings[i], rings[i + 1]
        rw = rowfn(i) if rowfn else row
        for k in range(segs):
            k2 = (k + 1) % segs
            qq = []
            for v in (A[k], A[k2], B[k2], B[k]):
                if v not in qq:
                    qq.append(v)
            if len(qq) >= 3:
                faces.append((qq, rw, "vn" if smooth else None, smooth))
    if caps:
        if prof[0][0] > 1e-6:
            faces.append((rings[0][::-1], rowfn(0) if rowfn else row, None, False))
        if prof[-1][0] > 1e-6:
            faces.append((rings[-1], rowfn(n - 2) if rowfn else row, None, False))
    mb.add(verts, faces, M, vn)


def prism(mb, r, h, segs, M, row, smooth=False, phase=0.0):
    lathe(mb, [(r, -h / 2), (r, h / 2)], segs, M, row, smooth=smooth, phase=phase)


def sphere(mb, r, M, row, segs=10, rings=6):
    prof = [(r * math.sin(math.pi * i / rings), -r * math.cos(math.pi * i / rings)) for i in range(rings + 1)]
    prof[0] = (0, -r)
    prof[-1] = (0, r)
    lathe(mb, prof, segs, M, row, smooth=True)


def crystal(mb, base, tip, r, row, segs=4, back=0.2):
    M, L = align(base, tip)
    lathe(mb, [(0, -back * L), (r, 0), (0, L)], segs, M, row, smooth=False, phase=math.radians(45))


def spike(mb, base, tip, r, row, segs=4):
    M, L = align(base, tip)
    lathe(mb, [(r, 0), (0, L)], segs, M, row, smooth=False, phase=math.radians(45))


def box(mb, c, size, row, M=None):
    sx, sy, sz = [x / 2 for x in size]
    V = [(-sx, -sy, -sz), (sx, -sy, -sz), (sx, sy, -sz), (-sx, sy, -sz),
         (-sx, -sy, sz), (sx, -sy, sz), (sx, sy, sz), (-sx, sy, sz)]
    F = [[0, 3, 2, 1], [4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]]
    mb.add(V, [(f, row, None, False) for f in F], Matrix.Translation(Vector(c)) @ (M or Matrix.Identity(4)))


def _ccw(pts):
    n = len(pts)
    a = sum(pts[i][0] * pts[(i + 1) % n][1] - pts[(i + 1) % n][0] * pts[i][1] for i in range(n))
    return pts if a > 0 else pts[::-1]


def extrude(mb, pts, thick, row, y=0.0, row_side=None, M=None):
    """Polígono no plano XZ, extrudado em Y. Face da frente olha para -Y."""
    pts = _ccw(pts)
    n, h = len(pts), thick / 2
    V = [(x, y - h, z) for x, z in pts] + [(x, y + h, z) for x, z in pts]
    F = [(list(range(n)), row, None, False), (list(range(2 * n - 1, n - 1, -1)), row, None, False)]
    for i in range(n):
        j = (i + 1) % n
        F.append(([i, n + i, n + j, j], row_side or row, None, False))
    mb.add(V, F, M)


def flat(mb, pts, y, side, row, u=0.6):
    """Polígono de uma face só (decalques: estrelas, runas). side=-1 olha -Y, +1 olha +Y."""
    pts = _ccw(pts)
    V = [(x, y, z) for x, z in pts]
    idx = list(range(len(pts)))
    if side > 0:
        idx = idx[::-1]
    mb.add(V, [(idx, row, u, False)])


def bar(mb, a, b, w, y, side, row, u=0.6):
    a, b = Vector((a[0], a[1])), Vector((b[0], b[1]))
    d = (b - a).normalized()
    p = Vector((-d.y, d.x)) * (w / 2)
    a, b = a - d * w * 0.3, b + d * w * 0.3
    flat(mb, [tuple(a - p), tuple(b - p), tuple(b + p), tuple(a + p)], y, side, row, u)


def tube(mb, path, r, segs, row, closed=False, smooth=True, caps=True, rfn=None):
    P = [Vector(p) for p in path]
    n = len(P)
    Tg = []
    for i in range(n):
        a = (P[(i + 1) % n] - P[i - 1]) if closed else (P[min(i + 1, n - 1)] - P[max(i - 1, 0)])
        Tg.append(a.normalized())
    ref = Vector((0, 0, 1)) if abs(Tg[0].z) < 0.9 else Vector((1, 0, 0))
    N = Tg[0].cross(ref).normalized()
    verts, vn, rings = [], [], []
    for i in range(n):
        if i > 0:
            N = Tg[i - 1].rotation_difference(Tg[i]) @ N
            N = (N - Tg[i] * N.dot(Tg[i])).normalized()
        B = Tg[i].cross(N)
        rr = rfn(i / (n - 1)) if rfn else r
        ring = []
        for k in range(segs):
            a = 2 * math.pi * k / segs
            d = N * math.cos(a) + B * math.sin(a)
            verts.append(tuple(P[i] + d * rr))
            vn.append(tuple(d))
            ring.append(len(verts) - 1)
        rings.append(ring)
    faces = []
    for i in range(n if closed else n - 1):
        A, Bv = rings[i], rings[(i + 1) % n]
        for k in range(segs):
            k2 = (k + 1) % segs
            faces.append(([A[k], A[k2], Bv[k2], Bv[k]], row, "vn" if smooth else None, smooth))
    if caps and not closed:
        faces.append((rings[0][::-1], row, None, False))
        faces.append((rings[-1], row, None, False))
    mb.add(verts, faces, None, vn)


def bez(ctrl, n):
    out = []
    for i in range(n + 1):
        t = i / n
        P = [Vector(c) for c in ctrl]
        while len(P) > 1:
            P = [P[j].lerp(P[j + 1], t) for j in range(len(P) - 1)]
        out.append(tuple(P[0]))
    return out


def circle(n, radius, M):
    return [tuple(M @ Vector((radius * math.cos(2 * math.pi * i / n), radius * math.sin(2 * math.pi * i / n), 0)))
            for i in range(n)]


def mirx(pts):
    return [(-p[0],) + tuple(p[1:]) for p in pts]


PROFILES = {
    "diamond": [(1, 0), (0, 1), (-1, 0), (0, -1)],
    "hex": [(1, 0), (0.45, 1), (-0.45, 1), (-1, 0), (-0.45, -1), (0.45, -1)],
    "bevel": [(1, 0), (0.8, 0.55), (0, 1), (-0.8, 0.55), (-1, 0), (-0.8, -0.55), (0, -1), (0.8, -0.55)],
}


def blade(mb, ts, z0, z1, wfn, thfn, xfn, prof, colfn):
    """Lâmina por seções transversais (anéis) + vértice da ponta.
    colfn(faixa, segmento, t) -> (linha_da_paleta, u_vertice_a, u_vertice_b)"""
    P = PROFILES[prof]
    m = len(P)
    verts, rings = [], []
    for t in ts:
        w = wfn(t)
        wp, wn = w if isinstance(w, tuple) else (w, w)
        th, xo, z = thfn(t), xfn(t), z0 + (z1 - z0) * t
        ring = []
        for fx, fy in P:
            verts.append((xo + fx * (wp if fx > 0 else wn), fy * th, z))
            ring.append(len(verts) - 1)
        rings.append(ring)
    verts.append((xfn(1.0), 0, z1))
    tip = len(verts) - 1
    faces = []
    for k in range(len(ts)):
        A = rings[k]
        for i in range(m):
            j = (i + 1) % m
            row, ua, ub = colfn(i, k, ts[k])
            if k == len(ts) - 1:
                _, ta, tb = colfn(i, k, 1.0)
                faces.append(([A[i], A[j], tip], row, [ua, ub, (ta + tb) / 2], False))
            else:
                B = rings[k + 1]
                _, va, vb = colfn(i, k, ts[k + 1])
                faces.append(([A[i], A[j], B[j], B[i]], row, [ua, ub, vb, va], False))
    faces.append((rings[0][::-1], colfn(0, 0, 0)[0], 0.3, False))
    mb.add(verts, faces)


def blade_surface_y(prof, fx, th):
    """altura da superfície da lâmina (lado +Y) numa fração fx da largura."""
    fx = abs(fx)
    pts = sorted([(abs(a), b) for a, b in PROFILES[prof] if b >= 0])
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        if x0 <= fx <= x1:
            f = (fx - x0) / ((x1 - x0) or 1)
            return th * (y0 + (y1 - y0) * f)
    return th


def gear_pts(cx, cz, r_out, r_in, teeth):
    pts = []
    step = 2 * math.pi / teeth
    for i in range(teeth):
        a = i * step
        for da, r in ((-0.28, r_in), (-0.14, r_out), (0.14, r_out), (0.28, r_in)):
            pts.append((cx + r * math.cos(a + da * step), cz + r * math.sin(a + da * step)))
    return pts


def star_pts(cx, cz, ro, ri, n=4, rot=0.0):
    pts = []
    for i in range(2 * n):
        a = math.pi / 2 + rot + i * math.pi / n
        r = ro if i % 2 == 0 else ri
        pts.append((cx + r * math.cos(a), cz + r * math.sin(a)))
    return pts


# ================================================================ 1) Espada steampunk
def sword_steampunk():
    mb = MB()
    z0, z1 = 0.78, 4.15
    role = {0: 0.85, 1: 0.4, 2: 0.4, 3: 0.85, 4: 0.4, 5: 0.4}

    def col(i, k, t):
        if i in (1, 4):
            return ("copper", 0.42 + 0.08 * (k % 2), 0.42 + 0.08 * (k % 2))
        return ("brass", role[i], role[(i + 1) % 6])

    blade(mb, [0, 0.15, 0.35, 0.55, 0.72, 0.84], z0, z1,
          lambda t: 0.22 - 0.03 * t, lambda t: 0.055, lambda t: 0.0, "hex", col)
    # gravuras no sulco
    for z in (1.25, 1.8, 2.35, 2.9, 3.4):
        for s in (-1, 1):
            box(mb, (0, s * 0.06, z), (0.13, 0.016, 0.035), "brass")
            box(mb, (0, s * 0.06, z + 0.12), (0.035, 0.016, 0.1), "brass")
    # bloco do mecanismo
    box(mb, (0, 0, 0.82), (0.36, 0.16, 0.2), "iron")
    box(mb, (0, 0, 0.64), (0.3, 0.2, 0.18), "brass")
    # guarda: cano horizontal + flanges
    tube(mb, [(-0.55, 0, 0.62), (0.55, 0, 0.62)], 0.065, 8, "copper")
    for s in (-1, 1):
        prism(mb, 0.09, 0.07, 8, T((s * 0.57, 0, 0.62), (0, 90, 0)), "brass")
    # engrenagens (frente e verso)
    for y in (-0.12, 0.12):
        extrude(mb, gear_pts(-0.3, 0.5, 0.27, 0.21, 10), 0.05, "brass", y=y)
        prism(mb, 0.075, 0.16, 8, T((-0.3, 0, 0.5), (90, 0, 0)), "iron")
    extrude(mb, gear_pts(0.2, 0.42, 0.14, 0.105, 8), 0.04, "copper", y=-0.11)
    extrude(mb, gear_pts(0.2, 0.42, 0.14, 0.105, 8), 0.04, "copper", y=0.11)
    # manômetro
    tube(mb, [(0.36, 0, 0.66), (0.36, 0, 0.86)], 0.035, 6, "copper")
    prism(mb, 0.13, 0.1, 12, T((0.36, 0, 0.98), (90, 0, 0)), "brass")
    for s in (-1, 1):
        prism(mb, 0.105, 0.012, 12, T((0.36, s * 0.052, 0.98), (90, 0, 0)), "gauge")
        box(mb, (0.36 + 0.025, s * 0.062, 0.98 + 0.03), (0.012, 0.008, 0.08), "iron", T(rot=(0, -40 * s, 0)))
    # cano lateral (arco de proteção)
    tube(mb, bez([(0.55, 0, 0.6), (0.5, 0, 0.15), (0.22, 0, -0.35), (0.09, 0, -0.55)], 9), 0.035, 6, "copper")
    # cabo
    lathe(mb, [(0.07, -0.5), (0.078, -0.3), (0.08, 0.0), (0.078, 0.3), (0.07, 0.55)], 8, None, "leather")
    for z in (-0.32, 0.0, 0.32):
        lathe(mb, [(0.085, z - 0.03), (0.093, z), (0.085, z + 0.03)], 8, None, "brass")
    # pomo: tampa + anel
    lathe(mb, [(0.06, -0.48), (0.1, -0.53), (0.1, -0.6), (0.05, -0.65)], 8, None, "brass")
    tube(mb, circle(12, 0.1, T((0, 0, -0.76), (90, 0, 0))), 0.032, 6, "brass", closed=True)
    return mb


# ================================================================ 2) Espada de gelo
def sword_ice():
    mb = MB()
    z0, z1 = 0.75, 4.25
    step = 0.075
    ts = [i * step for i in range(12)]

    def wfn(t):
        k = round(t / step)
        base = 0.19 - 0.05 * t
        return (base + (0.05 if k % 2 == 1 else 0.0), base + (0.05 if k % 2 == 0 else 0.0))

    def col(i, k, t):
        def ru(v):
            if v in (0, 2):
                return 0.93
            return 0.12 + 0.2 * ((k + i) % 2)
        return ("ice", ru(i), ru((i + 1) % 4))

    blade(mb, ts, z0, z1, wfn, lambda t: 0.075 * (1 - 0.35 * t), lambda t: 0.0, "diamond", col)
    # lascas de cristal na base da lâmina
    for s in (-1, 1):
        crystal(mb, (s * 0.17, 0, 0.82), (s * 0.42, 0, 1.25), 0.05, "ice")
        crystal(mb, (s * 0.14, 0, 0.95), (s * 0.3, 0, 1.55), 0.04, "ice")
    # guarda em estrela de cristais
    c = Vector((0, 0, 0.65))
    for ang, L, r in ((0, 0.62, 0.08), (25, 0.42, 0.06), (-25, 0.5, 0.065), (-60, 0.38, 0.05)):
        for s in (-1, 1):
            a = math.radians(ang)
            d = Vector((s * math.cos(a), 0, math.sin(a)))
            crystal(mb, c + d * 0.05, c + d * L, r, "ice" if ang in (0, -60) else "ice_deep")
    for s in (-1, 1):
        crystal(mb, c, c + Vector((0, s * 0.2, 0)), 0.06, "ice_deep")
    lathe(mb, [(0, 0.47), (0.14, 0.65), (0, 0.83)], 4, None, "ice_deep", smooth=False, phase=math.radians(45))
    # cabo de cristal facetado
    lathe(mb, [(0.06, -0.5), (0.085, -0.38), (0.068, -0.25), (0.085, -0.1), (0.068, 0.05),
               (0.085, 0.2), (0.068, 0.35), (0.075, 0.55)], 6, None, "ice_deep", smooth=False)
    # pomo: espinho para baixo + cristais laterais
    crystal(mb, (0, 0, -0.45), (0, 0, -1.0), 0.1, "ice", segs=5, back=0.05)
    for s in (-1, 1):
        crystal(mb, (s * 0.03, 0, -0.55), (s * 0.2, 0, -0.78), 0.045, "ice_deep")
    return mb


# ================================================================ 3) Espada cósmica
def sword_cosmic():
    mb = MB()
    z0, z1 = 0.82, 4.2
    ts = [0, 0.12, 0.25, 0.38, 0.5, 0.62, 0.74, 0.86]
    gold_strips = {0, 3, 4, 7}
    wfn = lambda t: 0.19 + 0.03 * math.sin(math.pi * t)
    th = lambda t: 0.05

    def col(i, k, t):
        if i in gold_strips:
            ue = {0: 0.85, 4: 0.85}
            return ("gold", ue.get(i, 0.55), ue.get((i + 1) % 8, 0.55))
        u = 0.04 + 0.92 * t
        return ("nebula", u + (0.03 if i in (1, 5) else 0), u + (0.03 if i in (2, 6) else 0))

    blade(mb, ts, z0, z1, wfn, th, lambda t: 0.0, "bevel", col)
    # estrelas + linhas de constelação (decalques nos dois lados)
    rnd = random.Random(7)
    for side in (-1, 1):
        stars = []
        for n in range(13):
            t = 0.06 + 0.78 * n / 12 + rnd.uniform(-0.02, 0.02)
            w = wfn(t)
            fx = rnd.uniform(-0.55, 0.55)
            x, z = fx * w, z0 + (z1 - z0) * t
            y = side * (blade_surface_y("bevel", fx, th(t)) + 0.008)
            s = rnd.uniform(0.025, 0.05)
            flat(mb, star_pts(x, z, s, s * 0.3, 4, rnd.uniform(0, 0.5)), y, side, "star", 0.5)
            stars.append((x, z, y))
        for a, b in ((0, 1), (1, 2), (2, 3), (5, 6), (6, 7), (7, 8), (6, 9), (10, 11), (11, 12)):
            (xa, za, ya), (xb, zb, yb) = stars[a], stars[b]
            bar(mb, (xa, za), (xb, zb), 0.008, side * (max(abs(ya), abs(yb)) + 0.001), side, "orb", 0.95)
    # base dourada da lâmina
    box(mb, (0, 0, 0.8), (0.42, 0.12, 0.06), "gold")
    # orbe + anel planetário
    sphere(mb, 0.16, T((0, 0, 0.66)), "orb", segs=10, rings=6)
    tube(mb, circle(20, 0.3, T((0, 0, 0.66), (72, -18, 0))), 0.028, 5, "gold", closed=True)
    # braços dourados curvos
    for s in (-1, 1):
        pts = bez([(0.12, 0, 0.62), (0.3, 0, 0.52), (0.44, 0, 0.66), (0.4, 0, 0.82)], 8)
        pts = pts if s > 0 else mirx(pts)
        tube(mb, pts, 0.035, 6, "gold")
        sphere(mb, 0.05, T(pts[-1]), "gold", segs=8, rings=4)
    # cabo
    lathe(mb, [(0.065, -0.5), (0.075, -0.25), (0.075, 0.25), (0.065, 0.52)], 8, None, "cosmic")
    for z in (-0.3, 0.0, 0.3):
        lathe(mb, [(0.078, z - 0.025), (0.086, z), (0.078, z + 0.025)], 8, None, "gold")
    # pomo: estrela de 4 pontas
    lathe(mb, [(0.065, -0.48), (0.09, -0.54), (0.04, -0.6)], 8, None, "gold")
    extrude(mb, star_pts(0, -0.72, 0.18, 0.05), 0.06, "gold")
    sphere(mb, 0.045, T((0, 0, -0.72)), "orb", segs=8, rings=4)
    return mb


# ================================================================ 4) Espada egípcia
def sword_egypt():
    mb = MB()
    z0, z1 = 0.8, 4.15
    ts = [0, 0.06, 0.12, 0.18, 0.24, 0.30, 0.36, 0.42, 0.5, 0.6, 0.7, 0.8, 0.88]

    def wfn(t):
        if t < 0.42:
            w = 0.15 + 0.05 * t
            return (w, w)
        f = (t - 0.42) / 0.58
        return (0.171 + 0.12 * math.sin(math.pi * 0.75 * f), 0.171 - 0.06 * f)

    xfn = lambda t: 0.0 if t < 0.45 else -0.26 * ((t - 0.45) / 0.55) ** 2
    role = {0: 0.95, 1: 0.6, 2: 0.6, 3: 0.95, 4: 0.6, 5: 0.6}

    def col(i, k, t):
        if i in (1, 4) and k < 7:
            r = "turq" if k % 4 == 2 else ("lapis" if k % 2 == 0 else "gold")
            return (r, 0.6, 0.6)
        if i in (1, 4):
            return ("gold", 0.5, 0.5)
        return ("gold", role[i], role[(i + 1) % 6])

    blade(mb, ts, z0, z1, wfn, lambda t: 0.045, xfn, "hex", col)
    # "hieróglifos" na parte larga
    for side in (-1, 1):
        y = side * 0.047
        for t, glyph in ((0.55, "eye"), (0.66, "ankh"), (0.77, "line")):
            x, z = xfn(t) + 0.02, z0 + (z1 - z0) * t
            if glyph == "eye":
                bar(mb, (x - 0.06, z), (x + 0.06, z), 0.018, y, side, "lapis", 0.4)
                bar(mb, (x - 0.02, z - 0.06), (x - 0.02, z), 0.014, y, side, "lapis", 0.4)
                bar(mb, (x + 0.06, z), (x + 0.07, z + 0.04), 0.012, y, side, "lapis", 0.4)
            elif glyph == "ankh":
                bar(mb, (x, z - 0.08), (x, z + 0.02), 0.016, y, side, "lapis", 0.4)
                bar(mb, (x - 0.045, z + 0.02), (x + 0.045, z + 0.02), 0.014, y, side, "lapis", 0.4)
                flat(mb, star_pts(x, z + 0.06, 0.035, 0.025, 4, math.pi / 4), y, side, "lapis", 0.4)
            else:
                for dz in (-0.03, 0.0, 0.03):
                    bar(mb, (x - 0.05, z + dz), (x + 0.04, z + dz), 0.01, y, side, "lapis", 0.4)
    # colar da lâmina
    lathe(mb, [(0.12, 0.64), (0.17, 0.7), (0.17, 0.77), (0.12, 0.83)], 8, None,
          rowfn=lambda i: "lapis" if i == 1 else "gold")
    # escaravelho (frente e verso)
    for s in (-1, 1):
        sphere(mb, 1.0, T((0, s * 0.05, 0.52), scale=(0.12, 0.07, 0.15)), "lapis", segs=8, rings=6)
        sphere(mb, 0.05, T((0, s * 0.09, 0.66)), "gold", segs=6, rings=4)
        box(mb, (0, s * 0.12, 0.52), (0.012, 0.01, 0.2), "gold")
    # asas
    wing = [(0.08, 0.48), (0.2, 0.5), (0.33, 0.58), (0.43, 0.74), (0.45, 0.9),
            (0.36, 0.8), (0.26, 0.7), (0.15, 0.63), (0.08, 0.61)]
    stripe1 = [(0.15, 0.55), (0.3, 0.6), (0.38, 0.72), (0.24, 0.64)]
    stripe2 = [(0.13, 0.59), (0.22, 0.62), (0.3, 0.68), (0.2, 0.66)]
    for s in (-1, 1):
        f = (lambda p: p) if s > 0 else (lambda p: [(-x, z) for x, z in p])
        extrude(mb, f(wing), 0.06, "gold")
        for y in (-0.035, 0.035):
            extrude(mb, f(stripe1), 0.012, "lapis", y=y)
            extrude(mb, f(stripe2), 0.012, "turq", y=y)
    # cabo listrado
    prof, z = [], -0.48
    while z <= 0.5:
        prof += [(0.072, z), (0.08, z + 0.02)]
        z += 0.12
    prof.append((0.07, 0.56))
    lathe(mb, prof, 8, None, rowfn=lambda i: "lapis" if (i // 2) % 2 == 0 else "gold")
    # pomo
    lathe(mb, [(0.07, -0.48), (0.1, -0.53), (0.13, -0.6), (0.09, -0.68), (0.0, -0.7)], 8, None,
          rowfn=lambda i: "lapis" if i == 1 else "gold")
    return mb


# ================================================================ 5) Espada corrompida
def sword_corrupt():
    mb = MB()
    z0, z1 = 0.82, 4.25
    n = 14
    ts = [i * 0.9 / (n - 1) for i in range(n)]
    xfn = lambda t: 0.06 * math.sin(math.pi * t) + 0.07 * t

    def wfn(t):
        k = round(t * (n - 1) / 0.9)
        wp = 0.22 + 0.03 * math.sin(t * math.pi) - (0.06 if k in (3, 8) else 0.0)
        wn = 0.2 - 0.05 * t + (0.08 if (k % 2 == 1 and t < 0.75) else 0.0)
        return (wp, wn)

    rnd = random.Random(3)
    rusty = {k for k in range(2, n) if rnd.random() < 0.25}
    role = {0: 0.9, 1: 0.45, 2: 0.45, 3: 0.9, 4: 0.45, 5: 0.45}

    def col(i, k, t):
        if i in (1, 4):
            return ("rust", 0.3, 0.3) if k in rusty else ("rustmetal", 0.35, 0.35)
        return ("rustmetal", role[i], role[(i + 1) % 6])

    th = lambda t: 0.06
    blade(mb, ts, z0, z1, wfn, th, xfn, "hex", col)
    # runas brilhantes (verde tóxico)
    glyphs = [
        [((0, -1), (0, 1)), ((0, 0.3), (0.6, 0.9)), ((0, -0.2), (0.6, 0.4))],
        [((-0.5, 1), (0.5, -1)), ((0.5, 1), (-0.5, -1))],
        [((0, -1), (0, 1)), ((0, 1), (0.55, 0.4)), ((0.55, 0.4), (0, -0.1))],
        [((-0.5, -1), (0, 1)), ((0, 1), (0.5, -1)), ((-0.25, -0.1), (0.25, -0.1))],
        [((0, -1), (0, 1)), ((-0.5, 0.6), (0.5, 0.2)), ((-0.5, -0.2), (0.5, -0.6))],
    ]
    for side in (-1, 1):
        for g, t in zip(glyphs, (0.14, 0.29, 0.44, 0.59, 0.74)):
            cx, cz, sc = xfn(t), z0 + (z1 - z0) * t, 0.07
            for (ax, az), (bx, bz) in g:
                bar(mb, (cx + ax * sc, cz + az * sc), (cx + bx * sc, cz + bz * sc), 0.02,
                    side * (th(t) + 0.006), side, "toxic", 0.3)
    # guarda espinhosa
    box(mb, (0, 0, 0.66), (0.66, 0.16, 0.12), "rustmetal")
    spike(mb, (-0.3, 0, 0.66), (-0.62, 0, 0.46), 0.06, "bone")
    spike(mb, (0.3, 0, 0.66), (0.6, 0, 0.84), 0.06, "bone")
    spike(mb, (-0.18, 0, 0.62), (-0.3, 0, 0.38), 0.04, "bone")
    for s in (-1, 1):
        crystal(mb, (0, s * 0.06, 0.66), (0, s * 0.19, 0.66), 0.09, "toxic", back=0.0)
    # arco de proteção (D-guard) com espinhos
    dg = bez([(0.3, 0, 0.62), (0.62, 0, 0.3), (0.45, 0, -0.3), (0.08, 0, -0.55)], 12)
    tube(mb, dg, 0.04, 6, "rustmetal")
    for i in (3, 6, 9):
        p = Vector(dg[i])
        out = Vector((p.x, 0, p.z - 0.05)).normalized()
        spike(mb, tuple(p), tuple(p + out * 0.16), 0.035, "bone")
    # cabo enrolado
    prof = []
    for i in range(11):
        prof.append((0.07 if i % 2 == 0 else 0.08, -0.5 + i * 0.105))
    lathe(mb, prof, 8, None, rowfn=lambda i: "darkwrap" if i % 2 == 0 else "rust")
    # pomo com espinhos
    lathe(mb, [(0.07, -0.48), (0.1, -0.55), (0.06, -0.62)], 8, None, "rustmetal")
    spike(mb, (0, 0, -0.6), (0, 0, -0.92), 0.06, "bone")
    for s in (-1, 1):
        spike(mb, (s * 0.05, 0, -0.58), (s * 0.22, 0, -0.74), 0.035, "bone")
    return mb


# ================================================================ cena / export
def make_mat(img):
    mat = bpy.data.materials.new("sword_palette")
    try:
        mat.use_nodes = True
    except Exception:
        pass
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    tex.interpolation = "Linear"
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.55
    return mat


def build_obj(name, mb, mat):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in mb.V], [], mb.F)
    uvl = me.uv_layers.new(name="UVMap")
    for p, uvs in zip(me.polygons, mb.UV):
        for k, li in enumerate(p.loop_indices):
            uvl.data[li].uv = uvs[k]
    for p, sm in zip(me.polygons, mb.SM):
        p.use_smooth = sm
    me.materials.append(mat)
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-6)
    bmesh.ops.triangulate(bm, faces=bm.faces[:], quad_method="BEAUTY", ngon_method="BEAUTY")
    bm.to_mesh(me)
    bm.free()
    me.validate()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


SWORDS = [
    ("Sword_Steampunk", sword_steampunk),
    ("Sword_Ice", sword_ice),
    ("Sword_Cosmic", sword_cosmic),
    ("Sword_Egyptian", sword_egypt),
    ("Sword_Corrupted", sword_corrupt),
]


def main():
    if bpy.app.background:
        bpy.ops.wm.read_factory_settings(use_empty=True)
    else:  # dentro do Blender: só remove espadas antigas
        for ob in [o for o in bpy.data.objects if o.name.startswith("Sword_")]:
            bpy.data.objects.remove(ob)
    img = make_palette(os.path.join(OUT, "sword_palette.png"))
    mat = make_mat(img)
    objs = []
    for name, fn in SWORDS:
        ob = build_obj(name, fn(), mat)
        objs.append(ob)
        print(f"{name}: {len(ob.data.polygons)} triangulos, {len(ob.data.vertices)} vertices, "
              f"dimensoes {tuple(round(d, 2) for d in ob.dimensions)}")
    for ob in objs:
        bpy.ops.object.select_all(action="DESELECT")
        ob.select_set(True)
        bpy.context.view_layer.objects.active = ob
        bpy.ops.export_scene.fbx(
            filepath=os.path.join(OUT, ob.name + ".fbx"), use_selection=True, object_types={"MESH"},
            axis_forward="-Z", axis_up="Y", apply_unit_scale=True, apply_scale_options="FBX_SCALE_NONE",
            mesh_smooth_type="FACE", path_mode="COPY", embed_textures=True, add_leaf_bones=False, bake_anim=False)
        bpy.ops.wm.obj_export(
            filepath=os.path.join(OUT, ob.name + ".obj"), export_selected_objects=True,
            forward_axis="NEGATIVE_Z", up_axis="Y", export_materials=True, path_mode="COPY",
            export_triangulated_mesh=True)
    # arquivo .blend com as 5 lado a lado
    for i, ob in enumerate(objs):
        ob.location.x = (i - 2) * 1.6
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "swords.blend"))
    return objs


if __name__ == "__main__":
    main()
