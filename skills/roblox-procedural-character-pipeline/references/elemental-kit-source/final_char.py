import numpy as np, os, math, io, struct, json, random, sys
from math import sin, cos, pi, tau, sqrt
from PIL import Image
from scipy.spatial.transform import Rotation
from scipy.interpolate import PchipInterpolator
from collections import defaultdict
from pathlib import Path

D = Path("outputs/Fighters")
D.mkdir(exist_ok=True)
C = D / "Studio"
C.mkdir(exist_ok=True)
A = np.array
types = ["Air", "Water", "Fire", "Ground"]
scale = 1 / 100


def world(v):
    return (A(v) - [0, 220, 0]) * [scale, -scale, scale]


joints = []
par = []
rest = []
motor = []


def joint(name, parent, x, y, z, m):
    joints.append(name)
    par.append(joints.index(parent) if parent else -1)
    rest.append(world([x, y, z]))
    motor.append(m)


joint("Root", None, 0, 220, 0, "")
joint("HumanoidRootNode", "Root", 0, 220, 0, "")
joint("LowerTorso", "HumanoidRootNode", 0, 220, 0, "Root")
joint("UpperTorso", "LowerTorso", 0, 185, 0, "Waist")
joint("Head", "UpperTorso", 0, 86, 0, "Neck")
sides = [(1, "Left"), (-1, "Right")]
for s, b in sides:
    joint(b + "UpperArm", "UpperTorso", s * 53, 111, 0, b + "Shoulder")
    joint(b + "LowerArm", b + "UpperArm", s * 78, 179, -3, b + "Elbow")
    joint(b + "Hand", b + "LowerArm", s * 94, 235, 7, b + "Wrist")
    joint(b + "UpperLeg", "LowerTorso", s * 25, 223, 0, b + "Hip")
    joint(b + "LowerLeg", b + "UpperLeg", s * 39, 347, 5, b + "Knee")
    joint(b + "Foot", b + "LowerLeg", s * 49, 456, 0, b + "Ankle")
rest = A(rest)
offset = rest.copy()
for j in range(1, 17):
    offset[j] -= rest[par[j]]


def sat(x):
    return min(1, max(0, x))


def smooth(x):
    x = sat(x)
    return x * x * (3 - 2 * x)


def weight(p):
    x, y, z = p
    key = part
    if key == "UpperTorso" or key == "LowerTorso":
        u = smooth((y - 169) / 32)
        return (3, 2, 1 - u)
    if key == "Head":
        return (4, 3, 1)
    n = 5 if key.startswith("Left") else 11
    if key.endswith(("Arm", "Hand")):
        if y < 121:
            return (n, 3, 0.82 + 0.18 * smooth((y - 94) / 27))
        if y < 206:
            return (n, n + 1, 1 - smooth((y - 162) / 35))
        return (n + 1, n + 2, 1 - smooth((y - 226) / 18))
    if y < 262:
        return (n + 3, 2, smooth((y - 208) / 48))
    if y < 413:
        return (n + 3, n + 4, 1 - smooth((y - 327) / 42))
    return (n + 4, n + 5, 1 - smooth((y - 443) / 23))


def uv(c):
    if c not in colors:
        j = len(colors)
        x = 8 + (j % 50) * 20
        y = 528 + j // 50 * 20
        atlas.paste("#" + c, (x - 7, y - 7, x + 8, y + 8))
        colors[c] = (x / 2048, y / 1024)
    return colors[c]


def tri(p, q, r, tex, back=False, w=None):
    pts = [p, q, r]
    u = (
        [uv(tex)] * 3
        if isinstance(tex, str)
        else [tuple(np.array(tex(v, back)) / [2048, 1024]) for v in pts]
    )
    geo[part].append(
        [(*world(v), *t, *(weight(v) if w == None else w(v))) for v, t in zip(pts, u)]
    )


def strip(p, q, c, w=None):
    for k in range(len(p)):
        j = k - 1
        back = cos(tau * (k - 0.5) / len(p)) < 0
        t = c[k % len(c)] if isinstance(c, list) else c
        tri(p[j], q[j], p[k], t, back, w)
        tri(p[k], q[j], q[k], t, back, w)


def cap(p, c, invert=False, w=None):
    if invert:
        p = p[::-1]
    for k in range(2, len(p)):
        tri(p[0], p[k - 1], p[k], c, False, w)


def loft(rows, c, n=14, fun=None, w=None):
    old = None
    for j, (y, x, z, rx, rz) in enumerate(rows):
        p = []
        for i in range(n):
            a = tau * i / n
            v = (x + rx * sin(a), y, z + rz * cos(a))
            p.append(fun(v, a, j) if fun else v)
        if old is not None:
            strip(old, p, c, w)
        else:
            cap(p, c[0] if isinstance(c, list) else c, False, w)
        old = p
    cap(p, c[0] if isinstance(c, list) else c, True, w)


def ellipse(x, y, z, rx, ry, rz, c, n=9):
    loft(
        [
            (y + ry * v, x, z, rx * r, rz * r)
            for v, r in [
                (-0.99, 0.17),
                (-0.55, 0.86),
                (0.21, 1),
                (0.75, 0.65),
                (0.99, 0.16),
            ]
        ],
        c,
        n,
    )


def unit(a):
    return a / np.linalg.norm(a)


def cord(points, r, c, n=6, w=None, flat=1):
    old = None
    for j, v in enumerate(points):
        d = unit(A(points[min(j + 1, len(points) - 1)], float) - points[max(0, j - 1)])
        if old is None:
            axis = [0, 0, 1] if abs(d[2]) < 0.85 else [1, 0, 0]
        u = unit(np.cross(d, axis))
        axis = np.cross(u, d)
        rad = r[j] if type(r) == list else r
        p = [
            A(v) + rad * (u * sin(tau * k / n) + axis * flat * cos(tau * k / n))
            for k in range(n)
        ]
        if old is not None:
            strip(old, p, c, w)
        else:
            cap(p, c[0] if isinstance(c, list) else c, False, w)
        old = p
    cap(p, c[0] if isinstance(c, list) else c, True, w)


def band(x, y, z, rx, rz, h, c, n=12, lean=0):
    loft(
        [(y - h / 2, x, z, rx * 0.99, rz * 0.99), (y + h / 2, x + lean, z, rx, rz)],
        c,
        n,
    )


def build(id):
    global geo, atlas, colors, part
    random.seed(391 + id)
    R = random.uniform
    geo = defaultdict(list)
    colors = {}
    atlas = Image.new("RGB", (2048, 1024), "#222234")
    atlas.paste(
        Image.open("assets/" + types[id].lower() + "_character_turnaround.png").convert(
            "RGB"
        )
    )

    def pick(*v):
        return v[id]

    X = pick(191, 176, 190, 173)
    B = pick(635, 610, 639, 612)
    H = pick(55, 59, 56, 58)
    U = pick(190, 188, 194, 206)
    black = "161422"
    leather = "252333"
    ink = "0f0e19"
    metal = pick("b1b1d3", "608ed7", "98404a", "b69a74")
    trim = pick("f2f4ff", "5cd9ff", "ff902c", "f0cb85")
    accent = pick("bbc7fd", "1268ff", "f21720", "bb853c")
    coat = pick("dcddf8", "182f63", "261624", "746041")
    shade = pick("888eb8", "0a183a", "45141e", "453730")
    hair = pick("d4d9fe", "101838", "170f1b", "472e29")
    hi = pick("f5f7ff", "243973", "4e1521", "74513e")
    lo = pick("898ebd", "090e22", "0d0c14", "271b1b")
    skin = "e6b29f"
    facefile = Image.open("assets/heads.png")
    hx = pick(334, 950, 334, 950)
    hy = id // 2 * 627
    atlas.paste(
        facefile.crop((hx - 310, hy, hx + 310, hy + 620)).resize(
            (570, 570), Image.Resampling.LANCZOS
        ),
        (1465, 15),
    )
    gx = pick(236, 669, 1096, 1534)
    atlas.paste(
        Image.open("assets/outfits.png").crop((gx - 213, 0, gx + 213, 887)), (1027, 0)
    )

    def outfit(x, y):
        return (1240 + x, y)

    def body(v, b):
        x, y, z = v
        if not b:
            return outfit(
                x
                * np.interp(
                    y,
                    [86, 112, 142, 178, 201, 225],
                    [1.51, 1.46, 1.28, 1.24, 1.23, 1.29],
                ),
                np.interp(
                    y, [86, 110, 180, 200, 220, 245], [151, 193, 307, 337, 375, 414]
                ),
            )
        return (
            B - x * 0.82 if b else X + x * 0.88 + (pick(1, 0, -2, -5)),
            np.interp(
                y,
                [72, 109, 195, 231, 345, 400, 497],
                [77, 111, U, U + 36, 345, 400, 493],
            ),
        )

    def scarf(v, b):
        x, y, z = v
        if not b:
            return outfit(x * 1.46, 141 + (y - 74) * 1.72)
        return (
            B - x * 0.83 if b else X + x * 0.85,
            pick(76, 79, 73, 78) + (y - 75) * pick(0.91, 1.11, 1.02, 1.18),
        )

    part = "Head"

    def portrait(v, b=False):
        x, y, z = v
        px = 6.4 * x
        py = np.interp(
            y, [0, 10, 32, 53, 65, 73, 83], [13, 67, 221, 375, 466, 516, 570]
        )
        limit = np.interp(
            py,
            [0, 70, 120, 220, 310, 390, 465, 500, 530, 574],
            [40, 135, 185, 213, 206, 169, 119, 99, 57, 7],
        )
        px = np.clip(px, -limit, limit)
        return (1750 + px * 0.92, 15 + py * 0.92)

    def facepaint(v, b):
        x, y, z = v
        if z > 10 and not b and abs(x) < 22:
            return portrait(v)
        if y < 47:
            return (1750 + x * 3.7, 153 + y)
        return (1750 + x * 1.9, 456 + (y - 59) * 0.7)

    loft(
        [
            (12, 0, -4, 9, 11),
            (21, 0, -4, 25, 24),
            (37, 0, -3, 30, 29),
            (47, 0, 0, 29, 29.5),
            (53, 0, 1, 28, 29),
            (59, 0, 2, 26, 28),
            (65, 0, 3, 23, 28),
            (71, 0, 6, 19, 23),
            (77, 0, 10, 12, 17),
            (81, 0, 14, 6, 12),
            (83, 0, 16, 2, 7),
        ],
        facepaint,
        36,
        lambda v, a, j: (
            v[0],
            v[1],
            v[2] + (2.0 * max(0, cos(a)) ** 48 if j == 6 else 0),
        ),
    )
    for s, b in sides:
        ellipse(s * 27.8, 59, -1, 4, 8, 4, skin)

    def haircap(v, a, j):
        x, y, z = v
        return (x, y + max(0, cos(a)) ** 1.45 * min(0, 39 - y), z)

    def hairtex(v, b):
        x, y, z = v
        if z > 10 and y <= 54 and abs(x) < 21:
            return portrait(v)
        return (
            1750 + min(148, max(-148, x * 3.9)),
            max(106, 138 + y * 1.53 + z * 0.84),
        )

    loft(
        [
            (7, 0, -6, 7, 8),
            (12, 0, -5, 23, 24),
            (25, 0, -5, 32, 32),
            (39, 0, -5, 35, 35),
            (56, 0, -7, 33, 31),
            (70, 0, -9, 24, 22),
            (75, 0, -13, 14, 13),
        ],
        hairtex,
        24,
        haircap,
    )

    def lock(pts, r, front=False):
        def tex(v, b):
            x, y, z = v
            if front and abs(pts[2][0]) < 20:
                return portrait(v)
            return (
                1750 + np.clip(x * 4.45 + z * 0.86, -152, 152),
                117 + max(0, y - 12) * 2.35,
            )

        cord(pts, r, tex, 8, flat=0.53)

    for layer, (h, n) in enumerate([(9, 14), (19, 16), (32, 17), (45, 15)]):
        for k in range(n):
            a = (k + layer * 0.38) * tau / n
            if cos(a) > 0.54:
                continue

            def hp(t, r, y):
                return [sin(t) * r, y, cos(t) * r - 5]

            v = R(-0.24, 0.24)
            l = R(37, 49) if layer < 3 else R(31, 42)
            pts = [
                hp(a + 0.6, 11 if not layer else 25, h),
                hp(a + 0.32, 24 if not layer else 32, h + 4),
                hp(a + v, 33 if not layer else 36, h + 11),
                hp(a + v - 0.12, l * 0.89, h + 16),
                hp(a + v - 0.23, l, h + R(9, 18)),
            ]
            lock(pts, [4, 8, 6.5, 3.5, 0.15])
    for s in [-1, 1]:
        for j in range(4):
            y = 10 + 9 * j
            lock(
                [
                    (s * 6, y, 20),
                    (s * 18, y + 6, 25),
                    (s * 27, y + 13, 20),
                    (s * 35, y + 16, 14),
                    (s * R(42, 48), y + 9, 10),
                ],
                [4, 9, 7, 4, 0.12],
                True,
            )
        for j in range(3):
            x = 22 + j * 3
            lock(
                [
                    (s * 14, 23, 18),
                    (s * x, 32, 25 - j * 3),
                    (s * (x + 3), 48, 21 - j * 4),
                    (s * x, 57 + j * 2, 21 - j * 4),
                    (s * (x - 4), 64 + j * 1.3, 22 - j * 3),
                ],
                [4, 6, 5, 3, 0.1],
                True,
            )
        lock(
            [(0, 15, 0), (s * 7, 10, 6), (s * 14, 8, 5), (s * 18, 3, 4)], [3, 5, 3, 0.2]
        )
        lock(
            [(0, 20, 11), (s * 5, 9, 6), (s * 8, 3, 4), (s * 15, 1, 1)], [4, 4, 2, 0.14]
        )
    for s in [-1, 1]:
        lock(
            [
                (0, 14, 8),
                (6 * s, 7, 10),
                (13 * s, 4, 8),
                (19 * s, 2, 6),
                (23 * s, -3, 5),
            ],
            [4, 6, 4, 2, 0.13],
        )
        lock(
            [(3 * s, 16, 4), (12 * s, 10, 8), (23 * s, 9, 6), (30 * s, 6, 2)],
            [4, 6, 3, 0.13],
        )
    for k, (x, e, y) in enumerate(
        [
            (-20, -25, 58),
            (-16, -20, 52),
            (-13, -15, 45),
            (-7, -6, 55),
            (2, 6, 60),
            (9, 14, 44),
            (14, 23, 48),
            (23, 24, 57),
        ]
    ):
        lock(
            [
                (x * 0.18, 12, 13),
                (x * 0.61, 20, 26 - abs(x) * 0.3),
                (x, 34, 36 - abs(x) * 0.46),
                ((x + e) * 0.5, 42, 36 - abs(x) * 0.43),
                (e, y, 35 - abs(e) * 0.44),
            ],
            [4, 8, 7.5, 5, 0.16],
            True,
        )
    part = "UpperTorso"
    band(0, 85, 0, 14, 14, 34, skin)
    loft(
        [
            (89, 0, 0, 24, 18),
            (97, 0, 0, 52, 25),
            (113, 0, 0, 59, 29),
            (131, 0, 0, 53, 31),
            (151, 0, 0, 46, 27),
            (169, 0, 0, 41, 26),
            (189, 0, 0, 41, 26),
            (197, 0, 0, 39, 25),
        ],
        body,
        24,
    )
    for s, b in sides:
        cord(
            [
                (s * 36, 100, 19),
                (s * 34, 128, 24),
                (s * 32, 155, 20),
                (s * 33, 189, 18),
            ],
            [8, 7, 6, 4],
            body,
            6,
            flat=0.55,
        )
        cord(
            [
                (s * 29, 108, 24),
                (s * 28, 132, 27),
                (s * 27, 160, 23),
                (s * 29, 184, 20),
            ],
            0.77,
            metal,
        )
        for y in (120, 144, 170):
            ellipse(s * 33, y, 26 if y < 146 else 22, 1.6, 1.6, 1.5, metal, 6)
    cord(
        [
            (30, 102, 25),
            (17, 123, 31.5),
            (0, 144, 30.2),
            (-17, 164, 26),
            (-30, 180, 21),
        ],
        [6, 6, 5, 5, 4],
        body,
        6,
        flat=0.32,
    )
    for x, y, z in [(5, 138, 32.5), (-1, 145, 32)]:
        cord([(x - 4, y - 3, z), (x + 4, y + 3, z)], 0.95, metal, 5)

    def drape(v, a, j):
        x, y, z = v
        return (
            x,
            y
            + (max(0, -cos(a)) * 24 + max(0, cos(a)) * pick(7, 9, 10, 23)) * j / 4
            + 4 * sin(a * 2 + j),
            z,
        )

    loft(
        [
            (77, 0, -2, 43, 36),
            (82, 0, -2, 48, 39),
            (91, 0, -1, 44, 38),
            (100, 0, -1, 49, 36),
            (108, 0, -2, 29, 31),
        ],
        scarf,
        24,
        drape,
    )
    loft(
        [
            (87, 0, -19, 41, 19),
            (103, 0, -24, 47, 23),
            (121, 0, -26, 37, 21),
            (139, 0, -31, 7, 7),
        ],
        lambda v, b: (B - v[0] * 0.86, v[1]),
        16,
    )
    part = "LowerTorso"
    loft(
        [
            (181, 0, 0, 39, 25),
            (204, 0, 0, 46, 29),
            (224, 0, 0, 49, 30),
            (244, 0, 0, 40, 25),
        ],
        body,
        20,
    )
    for y, r, h, c in [
        (187, 45, 5, leather),
        (193, 46, 3, metal),
        (201, 47, 12, black),
        (209, 46, 2, accent),
    ]:
        band(0, y, 0, r, r * 0.68, h, body, 24)
    for side in [-1, 1]:
        cord([(side * 10, 194, 33), (side * 10, 207, 33)], 1.8, metal)
        cord([(-10, 200 + side * 6, 33), (10, 200 + side * 6, 33)], 1.7, metal)
        for k in range(3):
            ellipse(side * (17 + 8 * k), 201, 31 - k * 3, 1.8, 1.8, 2, metal, 6)
    ellipse(0, 201, 33, 3, 3, 2, metal, 7)
    for s, b in sides:
        part = b + "UpperArm"

        def arm(v, back):
            x, y, z = v
            xx = abs(x)
            cx = np.interp(y, [95, 120, 179, 232, 277], [51, 57, 78, 94, 91])
            ax = np.interp(y, [90, 120, 178, 233, 277], [42, 52, 69, 81, 82])
            if not back:
                ay = np.interp(
                    y,
                    [90, 112, 140, 165, 180, 195, 212, 234, 257],
                    [173, 203, 244, 293, 312, 341, 365, 401, 447],
                )
                armx = np.interp(
                    y,
                    [90, 112, 140, 165, 180, 195, 212, 234, 257],
                    [69, 79, 92, 106, 109, 119, 129, 139, 141],
                )
                mx = np.interp(
                    ay,
                    [173, 191, 210, 231, 248, 268, 293, 307, 329, 348, 373, 399, 426],
                    [69, 81, 89, 98, 103, 109, 122, 133, 129, 128, 137, 150, 151],
                )
                return outfit(
                    s
                    * min(
                        mx,
                        armx
                        + (xx - cx)
                        * np.interp(
                            y,
                            [95, 120, 155, 180, 195, 223],
                            [0.82, 0.91, 1.08, 1.1, 0.82, 0.81],
                        ),
                    ),
                    ay,
                )
            return (B - s * (ax + (xx - cx) * 0.69), y)

        loft(
            [
                (94, s * 52, 0, 11, 12),
                (99, s * 53, 0, 21, 21),
                (113, s * 54, 0, 24, 24),
                (135, s * 62, -1, 21, 21),
                (162, s * 72, -3, 19, 20),
                (176, s * 77, -3, 21, 21),
                (186, s * 79, -2, 17, 17),
            ],
            arm,
        )
        loft(
            [
                (95, s * 51, 0, 12, 14),
                (102, s * 54, 0, 22, 24),
                (117, s * 56, 0, 26, 25),
                (124, s * 60, 0, 25, 24),
            ],
            arm,
            12,
        )
        band(s * 60, 123, 0, 26, 25, 4, arm, 12, 2 * s)
        for t in [-0.8, 0, 0.8]:
            ellipse(s * (60 + 24 * sin(t)), 122, 24 * cos(t), 1.9, 1.9, 2, metal, 6)
        if id == 0:
            loft(
                [
                    (126, s * 61, 0, 22, 22),
                    (143, s * 65, 0, 27, 26),
                    (168, s * 73, -2, 32, 30),
                    (182, s * 78, -1, 27, 27),
                ],
                arm,
                14,
            )
            band(s * 75, 170, -1, 33, 31, 7, arm, 14, 2 * s)
        if id == 3:
            for k in range(4):
                ellipse(
                    s * (55 + k * 6),
                    104 + k * 6,
                    13 - k * 3,
                    11,
                    10,
                    11,
                    ["614938", "8d6a50", "443631"],
                    6,
                )
        part = b + "LowerArm"
        loft(
            [
                (168, s * 74, -3, 16, 17),
                (181, s * 79, -3, 20, 20),
                (191, s * 82, 0, 19, 18),
                (207, s * 86, 3, 14, 15),
                (224, s * 91, 6, 12, 13),
                (240, s * 94, 7, 10, 11),
            ],
            arm,
        )
        for y, r, h, c in [
            (190, 21, 6, ink),
            (196, 19, 4, metal),
            (211, 16, 14, leather),
            (225, 15, 5, black),
            (229, 14, 2, accent),
        ]:
            band(
                s * (81 + (y - 190) * 0.29),
                y,
                (y - 190) * 0.17,
                r,
                r,
                h,
                arm,
                12,
                s * h * 0.26,
            )
        if id == 3:
            for j in range(3):
                ellipse(
                    s * (91 + j * 3),
                    190 + j * 13,
                    9,
                    12 - j,
                    11,
                    10,
                    ["483731", "886448", "6a5140"],
                    6,
                )
        else:
            for k in range(2):
                pts = []
                for t in np.linspace(0, 1, 17):
                    a = s * t * 5.5 + k * pi
                    pts.append(
                        (
                            s * (80 + 10 * t) + (22 - 3 * t) * sin(a),
                            184 + 32 * t + 4 * sin(a * 2),
                            2 + (23 - 3 * t) * cos(a),
                        )
                    )
                cord(
                    pts,
                    [0.35 + sin(t * pi / 16) * 2.75 for t in range(17)],
                    [accent, trim, accent, metal],
                    5,
                    flat=0.64,
                )
                if id == 2:
                    for l in [2, 5, 9, 14]:
                        x, y, z = pts[l]
                        cord(
                            [
                                (x, y, z),
                                (x + s * 3, y - 5, z + 1),
                                (x + s * 1, y - 12, z + 1),
                            ],
                            [2.9, 2, 0.17],
                            ["ff5e11", "ff2311", "ffbf34"],
                            5,
                        )
        if id in [0, 1, 2]:
            for h in range(2):
                pts = []
                for f in np.linspace(0, 1, 18):
                    a = tau * f * 0.76 + h * 2.9
                    radius = 20 + 9 * sin(f * pi)
                    pts.append(
                        (
                            s * (85 + radius * cos(a)),
                            221 - f * pick(63, 72, 71, 70) + 5 * sin(2 * a),
                            radius * sin(a),
                        )
                    )
                cord(
                    pts,
                    [
                        0.14 + sin(f * pi) ** 1.5 * pick(2.1, 2.8, 3, 4)
                        for f in np.linspace(0, 1, 18)
                    ],
                    [accent, trim, accent, metal, accent],
                    5,
                    flat=0.43,
                )
                for j in (4, 8, 14):
                    x, y, z = pts[j]
                    cord(
                        [
                            (x, y, z),
                            (x + s * 4, y - 5, z),
                            (x + s * 2, y - pick(8, 9, 19, 10), z + 2),
                        ],
                        [1, 3, 0.12],
                        [accent, trim, accent],
                        4,
                    )
        else:
            for k in range(3):
                x = s * (116 + R(-4, 9))
                y = 165 + 25 * k
                cord(
                    [(x, y + 9, 5), (x + s * 2, y, 3), (x, y - 11, 4)],
                    [0.34, 6, 0.22],
                    ["5e493b", "997b5b", "b8966f", "422e29"],
                    5,
                )
        part = b + "Hand"
        loft(
            [
                (231, s * 93, 7, 10, 10),
                (243, s * 96, 8, 10, 13),
                (257, s * 96, 8, 9, 12),
                (261, s * 95, 8, 8, 11),
            ],
            leather,
            10,
        )
        for j in range(4):
            z = 17 - j * 5.7
            h = [274, 277, 275, 271][j]
            cord(
                [
                    (s * 97, 254, z),
                    (s * 97, 263, z),
                    (s * 94, h - 3, z),
                    (s * 91, h, z),
                ],
                [3.3, 3, 2.6, 1.8],
                skin,
                6,
            )
            cord([(s * 97, 255, z), (s * 97, 265, z)], [3.45, 3.15], ink, 6)
        cord(
            [(s * 90, 244, 14), (s * 86, 252, 19), (s * 86, 260, 20)], [5, 4, 2.7], skin
        )
        cord([(s * 90, 244, 14), (s * 86, 253, 19)], [5.6, 4.4], black)

        part = b + "UpperLeg"

        def leg(v, back):
            x, y, z = v
            ax = np.interp(y, [210, 258, 343, 393, 451, 495], [22, 26, 35, 41, 46, 56])
            cx = np.interp(y, [210, 347, 456, 495], [25, 39, 49, 55])
            if not back:
                py = np.interp(
                    y,
                    [210, 275, 342, 381, 404, 440, 462, 493],
                    [357, 477, 581, 649, 687, 744, 788, 841],
                )
                px = np.interp(
                    y, [210, 260, 342, 401, 450, 493], [35, 42, 53, 70, 77, 91]
                )
                return outfit(
                    s
                    * (
                        px
                        + (abs(x) - cx)
                        * np.interp(
                            y, [210, 335, 401, 463, 493], [1.15, 1.55, 1.38, 1.37, 1.51]
                        )
                    ),
                    py,
                )
            return (B - s * (ax + (abs(x) - cx) * 0.76), min(490, y - 2))

        def folds(v, a, j):
            x, y, z = v
            return (x, y + sin(3 * a + j * 2) * min(5, j * 1.4), z + 2 * sin(a * 4 + j))

        loft(
            [
                (213, s * 24, 0, 21, 24),
                (229, s * 25, 0, 26, 28),
                (261, s * 28, 2, 27, 30),
                (290, s * 32, 2, 29, 32),
                (315, s * 35, 4, 30, 34),
                (328, s * 37, 5, 33, 34),
                (340, s * 38, 6, 29, 29),
                (352, s * 40, 4, 30, 30),
                (361, s * 41, 4, 25, 27),
            ],
            leg,
            16,
            folds,
        )
        part = b + "LowerLeg"
        loft(
            [
                (336, s * 38, 5, 25, 26),
                (353, s * 39, 4, 31, 32),
                (362, s * 40, 3, 35, 33),
                (372, s * 41, 2, 26, 27),
                (384, s * 43, 1, 31, 31),
                (398, s * 44, 1, 23, 25),
                (404, s * 44, 1, 17, 17),
                (424, s * 46, 0, 16, 16),
                (457, s * 49, 0, 14, 15),
                (464, s * 49, 1, 14, 16),
            ],
            leg,
            14,
            folds,
        )
        for y, r, h, c in [
            (400, 23, 7, black),
            (406, 22, 5, metal),
            (413, 18, 9, leather),
            (433, 18, 6, coat),
            (448, 19, 6, ink),
            (452, 18, 3, metal),
        ]:
            band(s * (44 + (y - 400) * 0.09), y, 0, r, r, h, leg)
        if id == 3:
            for j in range(3):
                ellipse(
                    s * (46 + j * 5),
                    379 + 11 * j,
                    23 - j,
                    14,
                    17,
                    11,
                    ["765b45", "483833", "976f52"],
                    6,
                )
        else:
            cord(
                [(s * 45, 407, 21), (s * 46, 417, 20), (s * 48, 429, 16)],
                [2, 10, 0.7],
                [metal, accent, shade, metal],
                4,
                flat=0.46,
            )
        part = b + "Foot"
        loft(
            [
                (447, s * 48, 0, 15, 16),
                (456, s * 49, 0, 18, 19),
                (464, s * 50, 5, 19, 25),
                (475, s * 53, 12, 21, 34),
                (484, s * 55, 14, 22, 39),
                (492, s * 55, 14, 22, 39),
            ],
            leg,
            16,
        )
        band(s * 55, 492, 14, 23, 40, 8, ink, 16)
        band(s * 55, 487, 14, 23, 40, 3, leg, 16)
        for j in range(3):
            y = 461 + j * 6
            z = 24 + j * 9
            cord(
                [
                    (s * 51 - 10, y, z - 3),
                    (s * 51, y + 2, z + 2),
                    (s * 51 + 10, y, z - 3),
                ],
                1.1,
                metal,
                5,
            )
        part = b + "UpperLeg"

        def coatweight(v):
            return (2, joints.index(part), 1 - 0.85 * smooth((v[1] - 209) / 112))

        for panel in range(3):
            n = 8
            prev = None
            start = 0.27 + panel * 1.01
            for j in range(10):
                t = j / 9
                row = []
                for k in range(n + 1):
                    f = k / n
                    a = start + f * 1.09 + 0.19 * t + 0.11 * sin(t * 4.6 + panel)
                    L = pick(179, 178, 178, 153) + (panel - 1) * 19
                    length = L * (0.89 - 0.17 * f + 0.068 * sin(2 * pi * f + panel)) * (
                        0.94 if s == 1 and panel == 0 else 1.06
                    ) + (R(-14, 15) if j == 9 and id in [2, 3] else 0)
                    y = 207 + t * length
                    rx = (
                        46
                        + 25 * t
                        + pick(29, 30, 35, 31) * t * t
                        + 6 * sin(a * 9 + t * 3) * t
                    )
                    rz = 33 + 22 * t + 18 * t * t + 6 * sin(9 * a - 3 * t)
                    x = s * rx * sin(a)
                    z = rz * cos(a) - 17 * t * t
                    row.append((x, y, z))
                if prev:

                    def cloth(v, bk):
                        x, y, z = v
                        t = sat((y - 207) / L)
                        q = (abs(x) - 42 * t) / (46 + 24 * t)
                        w = pick(32, 31, 29, 28) + t * pick(38, 33, 34, 36) + q * 12
                        sy = U + 17 + t * pick(165, 159, 152, 128)
                        return (
                            (X + s * w if panel != 2 else B - s * (abs(x) * 0.73)),
                            sy,
                        )

                    for k in range(n):
                        p, q, r, l = prev[k], prev[k + 1], row[k], row[k + 1]
                        mapping = {
                            p: (k, j - 1),
                            q: (k + 1, j - 1),
                            r: (k, j),
                            l: (k + 1, j),
                        }

                        def cloth(v, bk):
                            uu, vv = mapping[v]
                            if panel == 0:
                                h = vv / 9
                                return outfit(
                                    s * (28 + 55 * h + (uu / n) * (25 + h * 31)),
                                    357 + h * pick(284, 238, 184, 196),
                                )
                            return (
                                16 + 434 * (panel - 1 + uu / n) / 2,
                                576 + 434 * vv / 9,
                            )

                        if s < 0:
                            p, q, r, l = q, p, l, r
                        tri(p, r, q, cloth, False, coatweight)
                        tri(q, r, l, cloth, False, coatweight)
                if j == 0:
                    edge = []
                edge.append(row[0])
                prev = row
            cord(edge, 0.66, metal if panel == 0 else accent, 5, coatweight)
            cord(row, 0.42, shade, 5, coatweight)
        if s == 1 or id == 1:
            path = [
                (s * 20, 205, 34),
                (s * 25, 221, 38),
                (s * 24, 241, 41),
                (s * 30, 259, 44),
                (s * 30, 273, 46),
            ]
            cord(path, 2.4, metal, 6, coatweight)
            cord(
                [(s * 30, 268, 46), (s * 30, 277, 47), (s * 30, 289, 48)],
                [1, 6, 0.4],
                [trim, accent, metal, accent],
                5,
                coatweight,
            )
    textile = Image.open("assets/fabric.png")
    x = (id % 2) * 627
    y = (id // 2) * 627
    atlas.paste(
        textile.crop((x + 5, y + 5, x + 622, y + 622)).resize(
            (442, 442), Image.Resampling.LANCZOS
        ),
        (12, 572),
    )
    return geo, atlas


events = {
    "Idle": [(12, "Breath", "In"), (102, "Breath", "Out")],
    "Walk": [
        (0, "Footstep", "Left"),
        (16, "ToeOff", "Right"),
        (90, "Footstep", "Right"),
        (106, "ToeOff", "Left"),
    ],
    "Run": [
        (0, "Footstep", "Left"),
        (61, "ToeOff", "Left"),
        (90, "Footstep", "Right"),
        (151, "ToeOff", "Right"),
    ],
    "Jump": [
        (10, "Anticipation", "Jump"),
        (34, "Takeoff", "Both"),
        (90, "Apex", "Jump"),
        (144, "Land", "Both"),
        (177, "Recovered", "Jump"),
    ],
    "Knockdown": [
        (1, "Stagger", "Back"),
        (70, "Impact", "Back"),
        (106, "Settle", "Ground"),
        (165, "Downed", "Hold"),
    ],
}


def markers(name):
    return [
        dict(frame=k, time=k * durations[name] / 180, name=m, value=v)
        for k, m, v in events[name]
    ]


durations = dict(Idle=3.2, Walk=1.2, Run=0.7, Jump=1.1, Knockdown=1.6)


def pose(name, t):
    ang = np.zeros((17, 3))
    d = np.zeros(3)
    a = t * tau

    def curve(*vals):
        return PchipInterpolator(*zip(*vals))(t).item()

    if name == "Idle":
        d[1] = -0.014 * (1 - cos(a))
        d[0] = 0.026 * sin(a)
        ang[2] = [0, 5 + 2 * sin(a), 0]
        ang[3] = [3 + 2 * cos(a), 6 + 2 * sin(a), 1.1 * sin(a)]
        ang[4] = [-3 - 1.6 * cos(a - 0.45), -11 + 3 * sin(a - 0.65), -1.2 * sin(a)]
        for s, n in [(1, 5), (-1, 11)]:
            ang[n] = [8 + s * 4 + 2 * sin(a - 0.4), s * 6, s * (-3 + 2 * cos(a))]
            ang[n + 1] = [-19 + s * 6 - 3 * cos(a), 0, 0]
            ang[n + 3] = [-4 + 1.3 * cos(a), s * 4 - 5, 0]
            ang[n + 4, 0] = -ang[n + 3, 0] * 2
            ang[n + 5, 0] = ang[n + 3, 0]
    elif name in ["Run", "Walk"]:
        run = name == "Run"
        travel = 1.19 if run else 0.94
        stance = 0.34 if run else 0.59
        d[1] = (
            (-0.139 - 0.114 * cos(2 * a - 2 * pi * stance))
            if run
            else (-0.074 - 0.032 * cos(2 * a - 0.65))
        )
        d[0] = (0.021 if run else 0.043) * sin(a)
        ang[2] = [0, (-9 if run else -5) * cos(a), 0]
        ang[3] = [16 if run else 6, (22 if run else 14) * cos(a - 0.22), -3 * sin(a)]
        ang[4] = [-12 if run else -4, (-11 if run else -7) * cos(a - 0.22), 2 * sin(a)]
        for s, n in [(1, 5), (-1, 11)]:
            u = (t + (0 if s == 1 else 0.5)) % 1
            ph = tau * u
            ang[n] = [
                (43 if run else 23) * cos(ph - 0.42) + (21 if run else 5),
                s * 7,
                s * (-3 + 3 * sin(ph)),
            ]
            ang[n + 1] = [
                (-71 if run else -22) + (18 if run else 9) * cos(ph - 0.9),
                0,
                0,
            ]
            ang[n + 2] = [4 * sin(ph), 0, s * 4]
            v = max(0, (u - stance) / (1 - stance))
            z = (
                travel * (0.5 - u / stance)
                if u < stance
                else travel * (-0.5 + smooth(v))
                - (0.45 if run else 0.135) * sin(tau * v)
            )
            lift = (0.85 if run else 0.28) * sin(v * pi) ** 2 * (1 + 0.43 * cos(pi * v))
            drop = 2.33 + d[1] - lift
            r = math.sqrt(z * z + drop * drop)
            k = math.acos(
                np.clip((r * r - 1.241**2 - 1.091**2) / (2 * 1.241 * 1.091), -1, 1)
            )
            hip = -math.atan2(z, drop) - math.atan2(
                1.091 * sin(k), 1.241 + 1.091 * cos(k)
            )
            h = math.degrees(hip) + 2.31
            kn = math.degrees(k) - 4.94
            ang[n + 3] = [h, -ang[2, 1] + s * 2, -s * 2.8 - d[0] * 22]
            ang[n + 4, 0] = kn
            ang[n + 5, 0] = -h - kn + (46 if run else 25) * sin(v * pi) * (1 - v) * 1.7
    elif name == "Jump":
        bend = curve(
            (0, 0),
            (0.14, 1),
            (0.26, 0.04),
            (0.5, 0.63),
            (0.71, 0.15),
            (0.84, 1),
            (1, 0),
        )
        rise = curve(
            (0, 0), (0.19, 0), (0.33, 0.7), (0.5, 1), (0.67, 0.7), (0.8, 0), (1, 0)
        )
        d[1] = 1.24 * rise - 0.39 * bend
        ang[3, 0] = bend * 21
        ang[4, 0] = -bend * 16
        for s, n in [(1, 5), (-1, 11)]:
            ang[n] = [
                curve(
                    (0, 0), (0.14, 49), (0.34, -106), (0.54, -71), (0.84, 34), (1, 0)
                ),
                0,
                s * rise * 30,
            ]
            ang[n + 1, 0] = -bend * 22 - rise * 15
            ang[n + 3, 0] = -33 * bend - 25 * rise + s * rise * 23
            ang[n + 4, 0] = 69 * bend + 31 * rise
            ang[n + 5, 0] = -37 * bend + rise * 19
    else:
        fall = curve(
            (0, 0),
            (0.11, 14),
            (0.25, 36),
            (0.39, 83),
            (0.43, 92),
            (0.52, 80),
            (0.65, 89),
            (1, 89),
        )
        d[1] = curve(
            (0, 0),
            (0.1, -0.09),
            (0.21, -0.52),
            (0.32, -1.59),
            (0.39, -2.31),
            (0.48, -2.17),
            (0.59, -2.35),
            (1, -2.35),
        )
        d[2] = curve((0, 0), (0.22, -0.54), (0.4, -1.1), (0.59, -1.18), (1, -1.18))
        ang[2, 0] = -fall
        ang[3, 0] = curve(
            (0, 0), (0.14, -10), (0.32, 20), (0.45, 3), (0.56, 10), (0.7, 0), (1, 0)
        )
        ang[4, 0] = curve(
            (0, 0), (0.1, -15), (0.33, 28), (0.43, 8), (0.55, 20), (0.75, 5), (1, 5)
        )
        for s, n in [(1, 5), (-1, 11)]:
            ang[n] = [
                curve(
                    (0, 0), (0.24, -53), (0.39, -6), (0.47, -22), (0.67, -5), (1, -5)
                ),
                s * 8,
                s * (0.45 * fall + 7) * (0.91 + s * 0.19),
            ]
            ang[n + 1, 0] = curve((0, 0), (0.28, -48), (0.45, -30), (0.76, -8), (1, -8))
            kn = curve(
                (0, 0),
                (0.24, 43),
                (0.39, 67 + s * 12),
                (0.54, 28),
                (0.78, 12 + s * 6),
                (1, 12 + s * 6),
            )
            ang[n + 3] = [-kn * 0.62 - 25 * sin(t * pi) ** 2, 0, s * 3]
            ang[n + 4, 0] = kn
            ang[n + 5, 0] = 12 * t
    if name in ("Idle", "Walk", "Run", "Jump"):
        rots = Rotation.from_euler("xyz", ang, degrees=True).as_matrix()
        fk = rest.copy()
        for k in range(2, 17):
            fk[k] = fk[par[k]] + rots[par[k]] @ offset[k]
            rots[k] = rots[par[k]] @ rots[k]
        sole = min(
            fk[k, 1] + (rots[k] @ np.array([0.06 * s, -0.4, z]))[1]
            for k, s in [(10, 1), (16, -1)]
            for z in [-0.26, 0.54]
        )
        if name == "Jump":
            d[1] = (-2.76 - sole) * (1 - rise) + 1.28 * rise
        elif name == "Idle":
            d[1] = -2.76 - sole
        else:
            d[1] = max(d[1], -2.76 - sole - 0.012)
    return d, Rotation.from_euler("xyz", ang, degrees=True).as_quat()


motions = {}
for name, duration in durations.items():
    times = np.linspace(0, duration, 181)
    vals = [pose(name, t) for t in times / duration]
    motions[name] = (times, A([v[0] for v in vals]), A([v[1] for v in vals]))


def cages():
    raw = np.load("assets/cage.npz")

    def fit(n, p):
        x, y, z = p
        s = 1 if x >= 0 else -1

        def f(key, values):
            return np.interp(y, key, values)

        if n == "Head":
            key = [1.58, 1.72, 1.83, 2.04, 2.28, 2.51]
            return (
                x * f(key, [150, 190, 199, 192, 185, 160]),
                f(key, [93, 78, 67, 43, 14, -6]),
                (z - f(key, [0.02, 0.09, 0.14, 0.15, 0.1, 0.1]))
                * f(key, [175, 140, 119, 132, 133, 122])
                - 4,
            )
        if "Arm" in n or "Hand" in n:
            a = [-0.33, -0.14, 0.11, 0.32, 0.56, 0.8, 1.08, 1.28, 1.53]
            mid = f(a, [1.56, 1.475, 1.35, 1.22, 1.04, 0.872, 0.679, 0.56, 0.51])
            depth = f(a, [0.27, 0.28, 0.18, 0.125, 0.048, 0.015, 0.015, 0.015, 0.012])
            dx = abs(x) - mid
            return (
                s
                * (
                    f(a, [96, 96, 94, 89, 83, 77, 67, 57, 52])
                    + dx * f(a, [128, 146, 188, 205, 183, 178, 157, 143, 114])
                ),
                f(a, [284, 259, 235, 218, 198, 179, 146, 119, 89]) + dx * 52,
                (z - depth) * f(a, [99, 104, 200, 222, 208, 231, 194, 162, 139])
                + f(a, [9, 8, 7, 5, 0, -3, -1, 0, 0]),
            )
        if "Leg" in n or "Foot" in n:
            a = [
                -3,
                -2.87,
                -2.75,
                -2.49,
                -2.18,
                -1.89,
                -1.63,
                -1.43,
                -1.05,
                -0.68,
                -0.3,
                0,
            ]
            mid = f(
                a,
                [
                    0.685,
                    0.669,
                    0.645,
                    0.636,
                    0.606,
                    0.57,
                    0.53,
                    0.5,
                    0.456,
                    0.359,
                    0.307,
                    0.272,
                ],
            )
            depth = f(
                a,
                [
                    0.106,
                    0.103,
                    -0.073,
                    -0.087,
                    -0.064,
                    -0.048,
                    -0.009,
                    0.012,
                    0.064,
                    0.082,
                    0.065,
                    0.055,
                ],
            )
            return (
                s
                * (
                    f(a, [55, 52, 49, 47, 45, 43, 41, 39, 35, 30, 26, 25])
                    + (abs(x) - mid)
                    * f(a, [190, 191, 178, 201, 195, 218, 227, 212, 183, 149, 130, 117])
                ),
                f(a, [501, 481, 456, 433, 405, 389, 365, 347, 314, 276, 241, 214]),
                (z - depth)
                * f(a, [127, 134, 160, 182, 196, 245, 253, 225, 194, 167, 140, 126])
                + f(a, [14, 11, 0, 0, 0, 3, 5, 5, 4, 2, 0, 0]),
            )
        a = [-0.3, 0, 0.3, 0.7, 1.08, 1.36, 1.52, 1.71]
        return (
            x * f(a, [115, 114, 120, 124, 130, 125, 118, 153]),
            f(a, [253, 218, 186, 157, 132, 110, 91, 73]),
            (z - f(a, [0.037, 0.05, 0.08, 0.1, 0.08, 0.04, 0.001, 0.01]))
            * f(a, [131, 119, 114, 119, 122, 152, 177, 206]),
        )

    common = defaultdict(list)
    parts = {}
    for n in joints[2:]:
        key = n + "_OuterCage"
        v = raw[key + "v"]
        for p in v:
            common[tuple(p.round(5))].append(fit(n, p))
        parts[key] = v
    for key, v in parts.items():
        pos = world([np.mean(common[tuple(p.round(5))], axis=0) for p in v])
        idx = raw[key + "i"]
        uv = raw[key + "u"][raw[key + "j"]].copy()
        uv[:, 1] = 1 - uv[:, 1]
        ix = []
        for a, count in raw[key + "f"]:
            for j in range(2, count):
                ix.extend([a, a + j - 1, a + j])
        ts = pos[idx[ix]].reshape(-1, 3, 3)
        norm = np.cross(ts[:, 1] - ts[:, 0], ts[:, 2] - ts[:, 0])
        nr = np.zeros_like(pos)
        for k in range(3):
            np.add.at(nr, idx[ix[k::3]], norm)
        nr /= np.linalg.norm(nr, axis=1)[:, None]
        verts, unique = np.unique(
            np.hstack([pos[idx], nr[idx], uv]), axis=0, return_inverse=True
        )
        yield key, verts, unique.flatten()[ix]


def export(id, geo, atlas, caged=False):
    data = bytearray()
    views = []
    access = []
    meshes = []
    skins = []
    anims = []
    nodes = []
    roots = [0]

    def view(raw, target=None):
        i = len(views)
        v = dict(buffer=0, byteOffset=len(data), byteLength=len(raw))
        if target:
            v.update(target=target)
        views.append(v)
        data.extend(raw)
        data.extend(bytes(-len(data) % 4))
        return i

    def ac(a, typ, fmt="f", target=None, bounds=False):
        a = A(a, dtype=fmt)
        v = dict(
            bufferView=view(a.tobytes(), target),
            componentType={"f": 5126, "H": 5123, "B": 5121}[fmt],
            count=len(a),
            type=typ,
        )
        if bounds:
            v.update(
                min=a.min(axis=0).reshape(-1).tolist(),
                max=a.max(axis=0).reshape(-1).tolist(),
            )
        access.append(v)
        return len(access) - 1

    for i, n in enumerate(joints):
        node = dict(name=n, translation=offset[i].tolist())
        ch = [k for k in range(17) if par[k] == i]
        if ch:
            node["children"] = ch
        nodes.append(node)
    ib = np.repeat(np.eye(4)[None], 17, 0)
    ib[:, 3, :3] = -rest
    skins = [
        dict(
            name="Elemental_R15",
            skeleton=0,
            joints=list(range(17)),
            inverseBindMatrices=ac(ib, "MAT4"),
        )
    ]

    def add(n, v, ix, skinned):
        attrs = dict(
            POSITION=ac(v[:, :3], "VEC3", target=34962, bounds=True),
            NORMAL=ac(v[:, 3:6], "VEC3", target=34962),
            TEXCOORD_0=ac(v[:, 6:8], "VEC2", target=34962),
        )
        node = dict(name=n, mesh=len(meshes))
        p = dict(attributes=attrs, indices=ac(ix, "SCALAR", "H", 34963))
        if skinned:
            w = np.zeros((len(v), 4))
            w[:, 0] = v[:, 10]
            w[:, 1] = 1 - w[:, 0]
            j = np.zeros_like(w)
            j[:, :2] = v[:, 8:10]
            j[w == 0] = 0
            attrs.update(
                JOINTS_0=ac(j, "VEC4", "B", 34962),
                WEIGHTS_0=ac(w, "VEC4", target=34962),
            )
            node["skin"] = 0
            p["material"] = 0
        roots.append(len(nodes))
        nodes.append(node)
        meshes.append(dict(name=n, primitives=[p]))

    for n in joints[2:]:
        t = A(geo[n])
        p = t[:, :, :3]
        norm = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
        l = np.linalg.norm(norm, axis=1)
        assert l.min() > 1e-10, (n, l.min())
        norm = norm / l[:, None]
        # Smooth fabric contours while keeping hard creases
        flat = np.hstack(
            [p.reshape(-1, 3), np.repeat(norm, 3, axis=0), t[:, :, 3:].reshape(-1, 5)]
        )
        groups = defaultdict(list)
        for k, x in enumerate(flat[:, :3].round(6)):
            groups[tuple(x)].append(k)
        for indices in groups.values():
            ns = flat[indices, 3:6]
            mask = (ns @ ns.T) > 0.65
            sm = mask @ ns
            flat[indices, 3:6] = sm / np.linalg.norm(sm, axis=1)[:, None]
        v, ix = np.unique(flat.astype("f"), axis=0, return_inverse=True)
        add(n + "_Geo", v, ix.flatten(), True)
    if caged:
        for n, v, ix in cages():
            add(n, v, ix, False)
    for name, (times, d, q) in motions.items():
        ti = ac(times, "SCALAR", bounds=True)
        channels = []
        samplers = []
        for i in range(1, 17):
            path = "translation" if i == 1 else "rotation"
            channels.append(
                dict(target=dict(node=max(i, 2), path=path), sampler=len(samplers))
            )
            samplers.append(
                dict(
                    input=ti,
                    output=ac(d, "VEC3") if i == 1 else ac(q[:, i, :], "VEC4"),
                    interpolation="LINEAR",
                )
            )
        anims.append(
            dict(
                name=name,
                channels=channels,
                samplers=samplers,
                extras={
                    "events": markers(name),
                    "loop": name in ("Run", "Walk", "Idle"),
                },
            )
        )
    buf = io.BytesIO()
    atlas.save(buf, "PNG")
    img = view(buf.getvalue())
    doc = dict(
        asset=dict(version="2.0", generator="Four Winds / R15"),
        scene=0,
        scenes=[dict(nodes=roots)],
        nodes=nodes,
        skins=skins,
        meshes=meshes,
        animations=anims,
        materials=[
            dict(
                name=types[id] + "_Silk",
                doubleSided=True,
                pbrMetallicRoughness=dict(
                    baseColorTexture=dict(index=0),
                    metallicFactor=0,
                    roughnessFactor=0.84,
                ),
            )
        ],
        textures=[dict(source=0)],
        images=[dict(bufferView=img, mimeType="image/png")],
        buffers=[dict(byteLength=len(data))],
        bufferViews=views,
        accessors=access,
    )
    js = json.dumps(doc, separators=(",", ":")).encode()
    js += b" " * (-len(js) % 4)
    path = (C if caged else D) / (types[id] + ("_Caged" if caged else "") + ".glb")
    path.write_bytes(
        struct.pack("<4s4I", b"glTF", 2, 28 + len(js) + len(data), len(js), 0x4E4F534A)
        + js
        + struct.pack("<I4s", len(data), b"BIN\0")
        + data
    )
    print(path, len(data), sum(len(x) for x in geo.values()))


if __name__ == "__main__":
    for i in range(4):
        geo, atlas = build(i)
        export(i, geo, atlas)
        if "cages" in globals():
            export(i, geo, atlas, True)
