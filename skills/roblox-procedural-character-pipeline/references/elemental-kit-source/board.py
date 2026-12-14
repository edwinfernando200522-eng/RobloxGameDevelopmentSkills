import numpy as np, struct, json
from pathlib import Path

S = 1.99958419477166
T = []


def vertex(x, y, z):
    return (x, (y - 2.76 * S), z)


def tri(a, b, c, col):
    n = np.cross(np.subtract(b, a), np.subtract(c, a))
    n = n / np.linalg.norm(n)
    T.append([(*v, *n, *(np.array(list(bytes.fromhex(col))) / 255)) for v in [a, b, c]])


def strip(a, b, cols):
    for j, col in enumerate(cols):
        tri(a[j], b[j], a[j + 1], col)
        tri(a[j + 1], b[j], b[j + 1], col)


def up(z):
    return 0.034 * max(0, abs(z) - 3.2) ** 2 * (1.22 if z > 0 else 0.45)


def width(t):
    return 1.88 * (
        0.075 + 0.925 * max(0, 1 - abs(t) ** 2.45) ** (0.72 if t >= 0 else 0.32)
    )


gold = "efc17a"
sea = "2bd6e3"
blue = "184ea6"
deep = "0c2248"
ice = "e3fcff"
profile = [
    (-1, -0.11),
    (-0.979, -0.035),
    (-0.93, -0.005),
    (-0.9, 0),
    (-0.8, 0),
    (-0.76, 0),
    (-0.08, 0),
    (-0.036, 0),
    (0, 0),
]
profile += [(-x, y) for x, y in profile[-2::-1]]
profile += [(0.94, -0.19), (0.78, -0.225), (-0.78, -0.225), (-0.94, -0.19), (-1, -0.11)]
colors = [sea, blue, gold, deep, sea, ice, blue, deep]
colors += colors[::-1] + [deep, sea, blue, sea, deep]
for j, t in enumerate(np.linspace(-1, 1, 75)):
    z = 7.2 * t
    row = [vertex(width(t) * x, y + up(z), z) for x, y in profile]
    if j:
        strip(prev, row, colors)
    if j in [0, 74]:
        for k in range(len(row) - 1):
            a, b = row[k : k + 2]
            tri(
                vertex(0, up(z) - 0.13, z), a if j == 0 else b, b if j == 0 else a, deep
            )
    prev = row
for s in (-1, 1):
    for k in range(3):
        z = s * (3.45 + k * 0.56)
        w = width(z / 7.2) * 0.7
        for side in [-1, 1]:
            v = [
                vertex(x, up(h) + 0.026, h)
                for x, h in [
                    (0, z + s * 0.74),
                    (side * w, z),
                    (side * w, z + s * 0.26),
                    (0, z + s * 1.02),
                ]
            ]
            tri(*v[:3], [blue, sea, gold][k])
            tri(v[0], v[2], v[3], [blue, sea, gold][k])
for x in [-0.79, 0, 0.79]:
    z = -5.4 + abs(x)
    v = [
        vertex(x + e, up(z) - 0.17, z + t)
        for e, t in [(-0.066, -0.43), (0.066, -0.43), (0.066, 0.56), (-0.066, 0.56)]
    ]
    for j in range(4):
        tri(
            v[j - 1],
            v[j],
            vertex(x, -1 + abs(x) * 0.3, z - 0.63),
            deep if j % 2 else blue,
        )
v, i = np.unique(np.array(T, "f").reshape(-1, 9), axis=0, return_inverse=True)
data = bytearray()
views = []
acc = []
for j, w in enumerate([v[:, :3], v[:, 3:6], v[:, 6:] ** 2.2, i.flatten().astype("H")]):
    views.append(
        dict(
            buffer=0,
            byteOffset=len(data),
            byteLength=w.nbytes,
            target=34963 if j == 3 else 34962,
        )
    )
    data.extend(w.tobytes())
    data.extend(bytes(-len(data) % 4))
    acc.append(
        dict(
            bufferView=j,
            componentType=5123 if j == 3 else 5126,
            count=len(w),
            type="SCALAR" if j == 3 else "VEC3",
        )
    )
acc[0].update(min=v[:, :3].min(0).tolist(), max=v[:, :3].max(0).tolist())
doc = dict(
    asset=dict(version="2.0"),
    scene=0,
    scenes=[dict(nodes=[0])],
    nodes=[dict(name="Tideboard", mesh=0)],
    meshes=[
        dict(
            primitives=[
                dict(
                    attributes=dict(POSITION=0, NORMAL=1, COLOR_0=2),
                    indices=3,
                    material=0,
                )
            ]
        )
    ],
    materials=[
        dict(
            doubleSided=True,
            pbrMetallicRoughness=dict(metallicFactor=0.08, roughnessFactor=0.58),
        )
    ],
    accessors=acc,
    bufferViews=views,
    buffers=[dict(byteLength=len(data))],
)
js = json.dumps(doc).encode()
js += b" " * (-len(js) % 4)
Path("outputs/Fighters_v4/Tideboard.glb").write_bytes(
    struct.pack("<4s4I", b"glTF", 2, 28 + len(js) + len(data), len(js), 0x4E4F534A)
    + js
    + struct.pack("<I4s", len(data), b"BIN\0")
    + data
)
