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


from scipy.interpolate import CubicHermiteSpline, CubicSpline
from scipy.ndimage import gaussian_filter1d
import shutil

D = Path("outputs/Fighters_v3")
C = D / "Studio"
C.mkdir(parents=True, exist_ok=True)
src = Path("outputs/Fighters")
H = np.float64(9.979578478442193)
S = H / 4.990826845169067
durations = {
    "Idle": 4.0,
    "Walk": 1.1,
    "Run": 0.65,
    "Jump": 1.2,
    "Knockdown": 1.7,
    "Surf": 3.6,
}
events = {
    "Idle": [(8, "Breath", "In"), (84, "Breath", "Out"), (136, "WeightShift", "Rear")],
    "Walk": [
        (0, "Footstep", "Left"),
        (16, "ToeOff", "Right"),
        (90, "Footstep", "Right"),
        (106, "ToeOff", "Left"),
    ],
    "Run": [
        (0, "Footstep", "Left"),
        (55, "ToeOff", "Left"),
        (90, "Footstep", "Right"),
        (145, "ToeOff", "Right"),
    ],
    "Jump": [
        (10, "Anticipation", "Jump"),
        (39, "Takeoff", "Both"),
        (87, "Apex", "Jump"),
        (135, "Land", "Both"),
        (175, "Recovered", "Jump"),
    ],
    "Knockdown": [
        (4, "Stagger", "Back"),
        (63, "Impact", "Hip"),
        (74, "Impact", "Back"),
        (107, "Settle", "Ground"),
        (161, "Downed", "Hold"),
    ],
    "Surf": [
        (14, "Carve", "ToeSide"),
        (53, "Compress", "Wave"),
        (99, "Carve", "HeelSide"),
        (143, "Extend", "Rise"),
    ],
}


def markers(n):
    return [
        dict(frame=k, time=k * durations[n] / 180, name=m, value=v)
        for k, m, v in events[n]
    ]


def unit(v):
    return v / np.linalg.norm(v)


def rot(x=0, y=0, z=0):
    return Rotation.from_euler("xyz", [x, y, z], degrees=True).as_matrix()


def basis(a, b):
    x = unit(a)
    z = unit(np.cross(a, b))
    return np.column_stack((x, np.cross(z, x), z))


def aim(a, b, side):
    return basis(b, side) @ basis(a, A([1.0, 0, 0])).T


def axis(y):
    return rot(0, y)[:, 0]


def curve(rows):
    return CubicHermiteSpline(*zip(*rows))


def key(t, *rows):
    return float(PchipInterpolator(*zip(*rows))(t))


def roll(p):
    t = math.radians(p)
    z = 0.54 if p >= 0 else -0.26
    return A([0.4 * cos(t) + z * sin(t), z * (1 - cos(t)) + 0.4 * sin(t)])


def setup(run):
    c = (55 if run else 106) / 180
    v = 5.55 if run else 2.8
    start = 0.58 if run else 0.70
    angle = curve(
        [
            (0, 0, 0),
            (0.125, 0, 0),
            (0.222, 13, 210),
            (c, 37, 264),
            (0.445, 75, 116),
            (0.56, 75, -113),
            (0.736, 27, -271),
            (0.923, -3, 0),
            (1, 0, 0),
        ]
        if run
        else [
            (0, -11, 0),
            (0.104, 0, 0),
            (0.408, 0, 0),
            (0.518, 11, 198),
            (c, 27, 178),
            (0.676, 33, 0),
            (0.76, 23, -176),
            (0.92, -5, -107),
            (1, -11, 0),
        ]
    )

    def contact(u):
        return roll(float(angle(u))) + [0, start - u * v]

    y, z = contact(c)
    dy, dz = (contact(c + 0.0001) - contact(c - 0.0001)) / 0.0002
    ye, ze = contact(1)
    ze += v
    if run:
        py = curve(
            [
                (c, y, dy),
                (0.398, 1.06, 5.55),
                (0.535, 1.64, 1.38),
                (0.595, 1.676, 0),
                (0.767, 1.19, -4.7),
                (0.918, 0.576, -3.4),
                (1, ye, 0),
            ]
        )
        pz = curve(
            [
                (c, z, dz),
                (0.415, -1.208, 0),
                (0.575, -0.637, 6.72),
                (0.763, 0.655, 5.04),
                (0.902, 0.927, 0),
                (1, ze, -v),
            ]
        )
    else:
        py = curve(
            [
                (c, y, dy),
                (0.681, 0.794, 0),
                (0.81, 0.568, -1.54),
                (0.933, 0.485, -0.41),
                (1, ye, 0),
            ]
        )
        pz = curve(
            [
                (c, z, dz),
                (0.625, -0.683, 0),
                (0.81, 0.228, 6.41),
                (0.94, 0.71, 0),
                (1, ze, -v),
            ]
        )

    def foot(u):
        y, z = contact(u) if u < c else (float(py(u)), float(pz(u)))
        return y, z, float(angle(u))

    return foot


walk, run = setup(False), setup(True)
loops = ["Idle", "Walk", "Run", "Surf"]


def frame(name, t):
    torso = None
    a = t * tau
    d = np.zeros(3)
    q = np.tile(np.eye(3), (17, 1, 1))
    f = t * 180

    def body(pelvis, chest, head):
        nonlocal torso
        q[2] = rot(*pelvis)
        torso = rot(*chest)
        q[3] = q[2].T @ torso
        q[4] = torso.T @ rot(*head)

    def arm(n, s, p, b, out, yaw=0, drift=0, hand=0):
        R = rot(0, yaw)
        upper = R @ rot(p, 0, s * out) @ A([0, -1, 0])
        lower = R @ rot(0, -s * drift) @ rot(p - b, 0, s * 4) @ A([0, -1, 0])
        r1 = aim(offset[n + 1], upper, axis(yaw))
        r2 = aim(offset[n + 2], lower, axis(yaw - s * drift))
        q[n] = torso.T @ r1
        q[n + 1] = r1.T @ r2
        q[n + 2] = rot(hand, -7 * s, -s * 4)

    def leg(n, s, x, y, z, p, yaw=0, kneeYaw=0):
        h = n + 3
        hip = d + q[2] @ offset[h]
        v = A([x, y - 2.76, z]) - hip
        dist = np.linalg.norm(v)
        u, w = offset[h + 1 : h + 3]
        l, r = map(np.linalg.norm, (u, w))
        if dist > l + r + 0.001:
            over.append((name, t, dist - l - r))
        dist = min(dist, l + r - 0.0008)
        v = unit(v) * dist
        along = (l * l - r * r + dist * dist) / (2 * dist)
        front = rot(-min(83, f * 1.08) if name == "Knockdown" else 0, kneeYaw)[:, 2]
        direction = unit(v)
        knee = direction * along + unit(front - direction * (direction @ front)) * sqrt(
            max(0, l * l - along * along)
        )
        right = axis(kneeYaw)
        th = aim(u, knee, right)
        sh = aim(w, v - knee, right)
        q[h] = q[2].T @ th
        q[h + 1] = th.T @ sh
        q[h + 2] = sh.T @ rot(p, yaw)

    sides = [(5, 1), (11, -1)]
    if name == "Idle":
        breath = sin(a - 0.8) + 0.17 * sin(2 * a + 0.9)
        shift = sin(a + 0.35)
        d[:] = [0.059 * shift, -0.099 + 0.019 * breath, 0.032 * shift - 0.027]
        body(
            (2, -14 + 2 * shift, 1.6 * shift),
            (6 - 1.65 * breath, -18 + 3 * sin(a - 0.18), -2.4 * shift),
            (
                3 - 0.85 * sin(a - 1.2),
                3 * sin(a + 0.88) + 1.3 * sin(2 * a),
                -1.2 * shift,
            ),
        )
        for n, s in sides:
            leg(
                n,
                s,
                s * 0.485,
                0.4,
                s * 0.294,
                0,
                6 if s == 1 else -29,
                9 if s == 1 else -23,
            )
            arm(
                n,
                s,
                9 - 9 * s + 2 * breath,
                57 + 10 * s + 3 * sin(a + 0.44 * s),
                18 + 3 * sin(a - 0.55),
                -9,
                14,
                -4,
            )
    elif name in ("Walk", "Run"):
        sprint = name == "Run"
        b = 2 * a
        if sprint:
            d[:] = [
                0.042 * sin(a + 0.62),
                -0.159 - 0.092 * cos(b - 1.48),
                0.016 * sin(b - 0.68),
            ]
            body(
                (5, -7.4 * cos(a + 0.36), -2.6 * sin(a + 0.06)),
                (
                    15.7 + 1.56 * sin(b - 0.48),
                    10.4 * cos(a + 0.22),
                    -2.4 * sin(a - 0.12),
                ),
                (
                    5.7 + 1.22 * sin(b - 1.32) + 0.27 * sin(2 * b),
                    1.1 * cos(a - 0.5),
                    -1.1 * sin(a - 0.41),
                ),
            )
        else:
            d[:] = [
                0.092 * sin(a + 0.12),
                -0.115 - 0.043 * cos(b - 1.02),
                0.014 * sin(b),
            ]
            body(
                (1.7, -7.8 * cos(a + 0.02), -3.3 * sin(a)),
                (5 + 0.94 * sin(b - 0.48), 6.4 * cos(a - 0.16), 2.6 * sin(a - 0.48)),
                (2 + 0.6 * sin(b - 1), 1.4 * cos(a - 0.2), 0.95 * sin(a - 0.8)),
            )
        for n, s in sides:
            u = (t + (0.5 if s < 0 else 0)) % 1
            ph = u * tau
            y, z, p = (run if sprint else walk)(u)
            if sprint:
                arm(
                    n,
                    s,
                    18 + 46 * cos(ph + 0.47) + 3.1 * sin(2 * ph),
                    85 - 14 * cos(ph + 0.05) + 4 * sin(2 * ph),
                    13 + 3 * cos(ph + 0.6),
                    -s * 5,
                    13,
                    -6 + 3 * sin(ph),
                )
                leg(
                    n,
                    s,
                    s * (0.19 + 0.1 * sin(pi * max(0, u - 0.305) / 0.695) ** 2),
                    y,
                    z,
                    p,
                    0,
                    s * 6,
                )
            else:
                arm(
                    n,
                    s,
                    6 + 24 * cos(ph - 0.045),
                    25 - 10 * cos(ph - 0.55),
                    15 + 1.6 * sin(ph),
                    -s * 3,
                    5,
                    -1 + 4 * sin(ph - 0.46),
                )
                leg(
                    n,
                    s,
                    s * (0.27 + 0.072 * sin(pi * max(0, u - 0.589) / 0.411) ** 2),
                    y,
                    z,
                    p,
                    s * 2,
                    s * 7,
                )
    elif name == "Surf":
        sway = sin(a + 0.16)
        pump = sin(2 * a - 1.1)
        carve = sin(a - 0.38)
        d[:] = [
            0.168 * sway + 0.032 * sin(3 * a),
            -0.475 - 0.136 * pump - 0.055 * carve,
            0.132 * sin(a + 0.72) + 0.031 * pump,
        ]
        body(
            (4 + 3 * pump, -67 + 7 * sway, 6 * carve),
            (8 + 4.6 * pump, -38 + 12 * sin(a + 0.47), -8 * sway + 2.5 * pump),
            (3 + 2 * sin(2 * a - 1.7), -5 + 11 * sin(a + 0.9), -3 * sin(a - 0.74)),
        )
        for n, s in sides:
            leg(
                n,
                s,
                0.10 * s,
                0.4,
                0.84 * s,
                0,
                -43 if s > 0 else -85,
                -39 if s > 0 else -58,
            )
            yaw = -57 + 10 * sin(a - 0.33)
            upper = rot(0, yaw) @ unit(
                A(
                    [
                        s * (0.85 + 0.11 * sway),
                        -0.62 + 0.17 * s - 0.16 * s * carve + 0.14 * pump,
                        0.29 + 0.15 * s,
                    ]
                )
            )
            fore = rot(0, yaw + 8 * s) @ unit(
                A([s * 0.86, -0.27 - 0.18 * s * sin(a - 0.41) + 0.16 * pump, 0.55])
            )
            side = rot(0, yaw)[:, 2] * (-s)
            ra = aim(offset[n + 1], upper, side)
            rb = aim(offset[n + 2], fore, side)
            q[n] = torso.T @ ra
            q[n + 1] = ra.T @ rb
            q[n + 2] = rot(11 + 6 * pump, 0, -s * 7)
    elif name == "Jump":

        def k(*vals):
            return key(
                f, *list(zip([0, 12, 27, 39, 57, 87, 116, 135, 148, 168, 180], vals))
            )

        air = max(0, 1 - ((f - 87) / 48) ** 2)
        crouch = k(0, 0.25, 1, 0.04, 0.1, 0.24, 0.08, 0.05, 1, 0.1, 0)
        d[:] = [
            0.038 * air,
            k(-0.08, -0.2, -0.68, 0.104, 0.95, 1.49, 0.98, 0.095, -0.65, -0.14, -0.08),
            -0.182 * crouch + 0.067 * air,
        ]
        if 39 <= f <= 135:
            d[1] = 0.10 + 1.39 * air
        body(
            (3 + 8 * crouch, -8 - 13 * air, 3 * air),
            (6 + 27 * crouch + 6 * air, 6 + 16 * air, -6 * air),
            (3 + 9 * crouch - 7 * air, 3 * air, -2 * air),
        )
        for n, s in sides:
            p = k(0, 0, 0, 25, 37, 31, 24, 24, 0, 0, 0) + s * air * 11
            fy = (
                k(0.4, 0.4, 0.4, 0.595, 1.62, 2.52, 1.60, 0.605, 0.4, 0.4, 0.4)
                + s * 0.14 * air
                + 0.065 * max(0, 1 - ((f - 126) / 10) ** 2)
            )
            fy = max(fy, roll(p)[0])
            leg(
                n,
                s,
                s * (0.38 - 0.088 * air),
                fy,
                s * (0.13 + 0.55 * air) - 0.14 * air,
                p,
                s * 5,
                s * 12,
            )
            arm(
                n,
                s,
                k(6, 31, 46, 1, -91, -65, -23, 9, 36, 3, 6) - s * 22 * air,
                k(34, 29, 25, 41, 37, 29, 18, 22, 32, 42, 34),
                16 + air * 29 + crouch * 6,
                -s * 8,
                9,
                -7 * air,
            )
    else:

        def k(*vals):
            return key(
                f, *list(zip([0, 5, 16, 32, 48, 63, 74, 85, 107, 136, 180], vals))
            )

        tilt = k(0, 2, -7, -22, -43, -65, -90, -81, -88, -88, -88)
        drop = k(
            -0.08, -0.07, -0.18, -0.57, -1.36, -2.31, -2.29, -2.23, -2.31, -2.32, -2.32
        )
        d[:] = [
            k(0, 0, 0.04, 0.11, 0.18, 0.21, 0.23, 0.24, 0.24, 0.24, 0.24),
            drop,
            k(0, 0, -0.22, -0.65, -1.07, -1.39, -1.57, -1.63, -1.72, -1.73, -1.73),
        ]
        body(
            (tilt, k(0, 1, 10, 15, 13, 6, 2, 3, 1, 0, 0), 0),
            (
                k(5, 4, -26, -27, -33, -50, -91, -76, -89, -88, -89),
                k(0, 0, 17, 19, 17, 8, 1, 4, 1, 0, 0),
                k(0, 0, 4, 9, 9, 5, 0, 1, 0, 0, 0),
            ),
            (
                k(3, 2, -28, -16, -9, -20, -77, -56, -78, -81, -82),
                k(0, 0, 7, 10, 13, 11, 1, 1, 0, 0, 0),
                k(0, 0, 3, 4, 4, 6, 10, 11, 16, 18, 18),
            ),
        )
        for n, s in sides:
            h = n + 3
            # Heel rolls up, the soles leave the floor and settle after the back hits.
            pitch = k(0, 0, -4, -15, -34, -52, -72, -85, -90, -88, -87)
            lift = k(
                0, 0, 0.015, 0.025, 0.06, 0.21, 0.46, 0.18, 0.005, 0.015, 0.0
            ) + s * k(0, 0, 0.01, 0.018, 0.035, 0.135, 0.195, 0.14, 0.003, 0.01, 0)
            z = k(
                0.15, 0.15, 0.12, 0.12, 0.18, 0.23, 0.36, 0.468, 0.536, 0.54, 0.54
            ) + s * k(
                0.15, 0.15, 0.16, 0.17, 0.18, 0.22, 0.105, 0.055, 0.03, 0.006, 0.0
            )
            leg(
                n,
                s,
                0.16 * min(1, f / 61) + s * (0.403 + 0.125 * min(1, f / 86)),
                roll(pitch)[0] + lift,
                z,
                pitch,
                s * 6,
                s * 9,
            )
            arm(
                n,
                s,
                k(6, 5, -11, -46, -79, -75, -84, -103, -89, -89, -89),
                k(34, 36, 54, 18, 19, 22, 12, 18, 10, 8, 8),
                k(15, 16, 23, 38, 52, 56, 53, 49, 43, 42, 42)
                + s * k(0, 0, 4, 9, 13, 12, 12, 11, 9, 8, 8),
                0,
                6,
            )
    return d, Rotation.from_matrix(q).as_quat()


motions = {}
over = []
for name, duration in durations.items():
    times = np.linspace(0, duration, 181)
    ds, qs = map(A, zip(*(frame(name, t / 180) for t in range(181))))
    for i in range(1, 181):
        qs[i, (qs[i] * qs[i - 1]).sum(1) < 0] *= -1
    if name in loops:
        assert np.allclose(qs[0], qs[-1], atol=0.0001), name
        for n in [8, 14]:
            if name not in ["Run", "Walk"]:
                continue
            phase = (np.arange(180) / 180 + (0.5 if n == 14 else 0)) % 1
            w = (
                1
                - np.clip(
                    np.minimum(phase, (0.3056 if name == "Run" else 0.589) - phase)
                    * 22,
                    0,
                    1,
                )
            )[:, None, None]
            g = qs[:-1, n : n + 3]
            g[:] = g * (1 - w) + gaussian_filter1d(g, 2.15, axis=0, mode="wrap") * w
        qs[-1] = qs[0]
        ds[-1] = ds[0]
    else:
        qs = gaussian_filter1d(qs, 1.5, axis=0, mode="nearest")
        ds = gaussian_filter1d(ds, 1.4, axis=0, mode="nearest")
    qs /= np.linalg.norm(qs, axis=2)[:, :, None]
    motions[name] = times, ds * S, qs
for name in durations:
    rows = [o for o in over if o[0] == name]
    if rows:
        print("reach", name, len(rows), max(rows, key=lambda v: v[2]))
