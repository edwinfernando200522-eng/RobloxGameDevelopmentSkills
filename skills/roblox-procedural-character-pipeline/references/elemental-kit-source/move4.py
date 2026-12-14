from move3 import *
from functools import lru_cache

D = Path("outputs/Fighters_v4")
C = D / "Studio"
C.mkdir(exist_ok=True, parents=True)
extra = {
    "FlipJump": 1.2,
    "FlipLand": 0.6,
    "CastLeft": 0.8,
    "CastRight": 0.85,
    "CastBoth": 1.15,
    "HitLeft": 0.5,
    "HitRight": 0.5,
    "HitBody": 0.65,
    "HitStagger": 0.9,
}
durations.update(extra)
events.update(
    {
        "FlipJump": [
            (6, "Anticipation", "Flip"),
            (42, "Takeoff", "Both"),
            (71, "Tuck", "Front"),
            (119, "Apex", "Flip"),
            (156, "Open", "Flip"),
            (178, "PrepareLand", "Flip"),
        ],
        "FlipLand": [
            (30, "Land", "Both"),
            (59, "Compress", "Flip"),
            (121, "Control", "Return"),
            (176, "Recovered", "Flip"),
        ],
        "CastLeft": [
            (8, "Charge", "Left"),
            (57, "Sweep", "Left"),
            (84, "Release", "Left"),
            (121, "EndCast", "Left"),
            (171, "Recovered", "Left"),
        ],
        "CastRight": [
            (9, "Charge", "Right"),
            (58, "Sweep", "Right"),
            (89, "Release", "Right"),
            (128, "EndCast", "Right"),
            (172, "Recovered", "Right"),
        ],
        "CastBoth": [
            (8, "Charge", "Both"),
            (68, "Gather", "Both"),
            (107, "Release", "Both"),
            (137, "EndCast", "Both"),
            (174, "Recovered", "Both"),
        ],
    }
)
for typ, k in zip(["Left", "Right", "Body", "Stagger"], [32, 35, 45, 49]):
    events["Hit" + typ] = [
        (1, "Hit", typ),
        (k, "Recoil", typ),
        (110, "Control", typ),
        (175, "Recovered", typ),
    ]
events["HitStagger"].insert(2, (76, "Footstep", "Right"))


@lru_cache(None)
def interp(rows):
    return PchipInterpolator(*zip(*rows))


def pose4(name, t):
    f = t * 180
    d = np.zeros(3)
    q = np.tile(np.eye(3), (17, 1, 1))

    def k(*rows):
        return float(interp(rows)(f))

    # stationary starting guard, same support points as Idle
    def trunk(pel, ch, head):
        nonlocal chest
        q[2] = rot(*pel)
        chest = rot(*ch)
        q[3] = q[2].T @ chest
        q[4] = chest.T @ rot(*head)

    chest = np.eye(3)

    def shoulder(n, s, p, b, out, yaw=-9, sweep=14, flex=-4, twist=0):
        upper = rot(0, yaw) @ rot(p, 0, s * out) @ A([0.0, -1, 0])
        fore = rot(0, yaw - s * sweep) @ rot(p - b, 0, s * 4) @ A([0.0, -1, 0])
        ra = aim(offset[n + 1], upper, axis(yaw))
        rb = aim(offset[n + 2], fore, axis(yaw - s * sweep))
        q[n] = chest.T @ ra
        q[n + 1] = ra.T @ rb
        q[n + 2] = rot(flex, -7 * s, -s * 4)
        if name.startswith("Cast") and (both or s == side):
            # Extend the palm normal toward the target, twisting through forearm pronation
            power = k(
                (0, 0),
                (r - 37, 0),
                (r - 12, 0.53),
                (r + 1, 1),
                (r + 13, 0.93),
                (r + 49, 0),
                (180, 0),
            )
            rollaxis = unit(offset[n + 2])
            rollarm = Rotation.from_rotvec(rollaxis * (s * power * 1.06)).as_matrix()
            q[n + 1] = q[n + 1] @ rollarm
            tgt = (
                rb
                @ rot(0, -7 * s * (1 - power), s * (85 * power - 4))
                @ rot(-74 * power + flex * 0.32 * (1 - power))
            )
            q[n + 2] = (rb @ rollarm).T @ tgt

    def support(n, s, x, z, y=0.4, p=0, yaw=None):
        h = n + 3
        if yaw is None:
            yaw = 6 if s > 0 else -29
        v = A([x, y - 2.76, z]) - d - q[2] @ offset[h]
        a, b = offset[h + 1 : h + 3]
        l, r = map(np.linalg.norm, (a, b))
        dist = np.linalg.norm(v)
        if dist > l + r:
            errors.append((name, t, dist - l - r))
        dist = min(l + r - 0.0002, dist)
        u = unit(v)
        side = 9 if s > 0 else -23
        front = rot(0, side)[:, 2]
        ad = (l * l - r * r + dist * dist) / (2 * dist)
        mid = ad * u + unit(front - u * (u @ front)) * sqrt(max(0, l * l - ad * ad))
        ra = aim(a, mid, axis(side))
        rb = aim(b, dist * u - mid, axis(side))
        q[h] = q[2].T @ ra
        q[h + 1] = ra.T @ rb
        q[h + 2] = rb.T @ rot(p, yaw)

    pair = [(5, 1), (11, -1)]
    # Quantities measured relative to the unscaled solver rig
    if name.startswith("Flip"):
        f = 180 * t if name == "FlipJump" else 180 + 90 * t
        # Solve the crouch in the rider frame, then rotate the entire body about the hips
        u = sat((f - 42) / 153)
        lift = 13.2 * u * (1 - u)
        tuck = k(
            (0, 0),
            (45, 0),
            (65, 0.12),
            (87, 0.89),
            (112, 1),
            (138, 0.93),
            (160, 0.38),
            (180, 0.036),
            (195, 0),
            (270, 0),
        )
        spin = k(
            (0, 0),
            (39, 0),
            (56, 16),
            (76, 51),
            (106, 137),
            (128, 220),
            (151, 302),
            (174, 352),
            (189, 360),
            (270, 360),
        )
        squat = k(
            (0, 0),
            (11, 0.12),
            (26, 1),
            (42, 0),
            (192, 0),
            (210, 1),
            (223, 0.63),
            (245, 0.09),
            (270, 0),
        )
        drive = k(
            (0, 0),
            (30, 0),
            (42, 1),
            (62, 0.68),
            (85, 0),
            (142, 0),
            (173, 0.55),
            (195, 1),
            (204, 0),
            (270, 0),
        )
        ankle = k(
            (0, 0),
            (29, 0),
            (42, 32),
            (65, 48),
            (122, 26),
            (163, 36),
            (195, 22),
            (206, 0),
            (270, 0),
        )
        d[:] = [
            0.02 * (1 - tuck),
            -0.114 - 0.64 * squat + 0.195 * drive - 0.43 * tuck,
            -0.02 - 0.19 * squat,
        ]
        if 26 <= f < 42:
            d[1] = curve([(26, -0.754, 0), (42, 0.081, 13.2 / 153)])(f)
        if 195 <= f < 210:
            d[1] = curve([(195, 0.081, -13.2 / 153), (210, -0.754, 0)])(f)
        trunk(
            (2 + 7 * squat + 9 * tuck, -13 * (1 - drive) * (1 - tuck), 0),
            (
                7 + 32 * squat + 33 * tuck - 6 * drive,
                -17 * (1 - tuck) * (1 - drive),
                2 * tuck,
            ),
            (4 + 14 * squat + 48 * tuck - 9 * drive, 1, 0),
        )
        for n, s in pair:
            p = k(
                (0, 10 - 9 * s),
                (21, 47),
                (41, -63),
                (56, -125),
                (68, -108),
                (91, -23),
                (125, -17),
                (155, -46),
                (178, -18),
                (195, 23),
                (212, 55),
                (235, 3),
                (270, 10 - 9 * s),
            )
            b = k(
                (0, 57 + 10 * s),
                (25, 18),
                (50, 16),
                (77, 30),
                (99, 53),
                (134, 52),
                (170, 26),
                (205, 15),
                (235, 48),
                (270, 57 + 10 * s),
            )
            shoulder(n, s, p, b, 17 + 21 * drive + 14 * squat - 4 * tuck, -s * 7, 9, -6)
            rise = k(
                (0, 0),
                (42, 0),
                (63, 0.19),
                (96, 0.65),
                (141, 0.66),
                (176, 0.10),
                (195, 0),
                (270, 0),
            )
            y, z = roll(ankle)
            support(
                n,
                s,
                s * (0.485 - 0.22 * tuck),
                s * 0.294 * (1 - tuck) + z - 0.39 * tuck,
                y + rise + 0.24 * tuck,
                ankle,
                (6 if s > 0 else -29) * (1 - tuck),
            )
        q[2] = rot(spin) @ q[2]
        d[1] += lift + 0.48 * tuck
    elif name.startswith("Cast"):
        both = name == "CastBoth"
        side = 1 if name == "CastLeft" else -1
        r = {"CastLeft": 83, "CastRight": 87, "CastBoth": 101}[name]
        load = k(
            (0, 0),
            (r * 0.28, 0.29),
            (r * 0.62, 1),
            (r * 0.8, 0.80),
            (r + 4, 0),
            (180, 0),
        )
        release = k(
            (0, 0),
            (r * 0.62, 0),
            (r - 13, 0.38),
            (r + 3, 1),
            (r + 20, 0.77),
            (r + 47, 0.29),
            (180, 0),
        )
        settle = k((0, 0), (r, 0), (r + 24, 1), (r + 51, 0.36), (180, 0))
        lead = 0 if both else side
        d[:] = [
            0.02 + lead * (-0.117 * load + 0.12 * release),
            -0.114 - load * (0.32 if both else 0.19) - 0.047 * release - 0.092 * settle,
            -0.02 - 0.19 * load + 0.214 * release,
        ]
        twist = lead * (29 * load - 26 * release - 7 * settle)
        trunk(
            (
                2 + 4 * load + 3 * release,
                -13 + 0.51 * twist + 9 * release,
                3 * lead * load,
            ),
            (
                7 + 3 * load + 9 * release + 3 * settle,
                -17 + twist + 13 * release + lead * 11 * load,
                lead * (-7 * load + 6 * release),
            ),
            (4 - 4 * load + 3 * release, 2 + 0.08 * twist, -lead * 2 * release),
        )
        for n, s in pair:
            support(n, s, s * 0.485, s * 0.294)
            if both:
                fan = k((0, 0), (32, 1), (58, 0.53), (74, 0), (180, 0))
                gather = k((0, 0), (27, 0.15), (68, 1), (82, 0.83), (104, 0), (180, 0))
                shoulder(
                    n,
                    s,
                    9
                    - 9 * s
                    - 37 * fan
                    - 14 * gather
                    - (76 - 9 * s) * release
                    - 11 * settle,
                    57
                    + 10 * s
                    - 21 * fan
                    + 40 * gather
                    - (45 + 10 * s) * release
                    - 11 * settle,
                    17 + 43 * fan + 13 * gather - 12 * release + 15 * settle,
                    -9 + 9 * release + s * (16 * fan - 4 * release),
                    14 + 26 * gather - 8 * release,
                    -4 + 18 * gather - 48 * release,
                    49 * release,
                )
            elif s == side:
                left = s == 1

                def seq(*vals):
                    return k(
                        *tuple(
                            zip(
                                (0, 20, r * 0.59, r - 14, r, r + 17, r + 40, 158, 180),
                                vals,
                            )
                        )
                    )

                p = (
                    seq(0, -22, -45, -69, -81, -69, -30, -5, 0)
                    if left
                    else seq(18, 39, 51, 6, -73, -107, -63, 14, 18)
                )
                flex = (
                    seq(67, 87, 43, 23, 12, 21, 42, 68, 67)
                    if left
                    else seq(47, 37, 31, 40, 18, 16, 39, 56, 47)
                )
                spread = (
                    seq(17, 31, 57, 34, 5, 6, 13, 20, 17)
                    if left
                    else seq(17, 22, 29, 34, 6, 12, 34, 21, 17)
                )
                yaw = (
                    seq(-9, -14, 33, 25, -9, -36, -40, -12, -9)
                    if left
                    else seq(-9, -17, -42, -37, 15, 26, 9, -13, -9)
                )
                shoulder(
                    n,
                    s,
                    p,
                    flex,
                    spread,
                    yaw,
                    seq(14, 24, 10, 4, 7, 6, 20, 15, 14),
                    seq(-4, 12, 23, 10, -44, -28, 9, 0, -4),
                    seq(0, 12, -10, 0, 51, 36, 13, 0, 0),
                )
            else:
                shoulder(
                    n,
                    s,
                    9 - 9 * s - 23 * load + 33 * release,
                    57 + 10 * s + 20 * load + 13 * release,
                    17 + 12 * load + 9 * release,
                    -9 + 12 * lead * release,
                    14 + 9 * load,
                    -4 - 9 * release,
                )
    else:
        # Vary where the reaction begins and how the spine catches up
        side = {"HitLeft": 1, "HitRight": -1, "HitBody": 0, "HitStagger": 0}[name]
        gut = name == "HitBody"
        heavy = name == "HitStagger"
        peak = events[name][1][0]

        def recoil(delay, amt=1):
            return amt * k(
                (0, 0),
                (1 + delay, 0),
                (peak * 0.53 + delay, 0.64),
                (peak + delay, 1),
                (peak + 26 + delay, 0.74),
                (115 + delay, -0.09),
                (151, 0.05),
                (180, 0),
            )

        chestkick = recoil(0)
        neck = recoil(7)
        hip = recoil(12)
        spring = k((0, 0), (peak, 0), (peak + 29, 1), (129, 0.3), (180, 0))
        if side:
            d[:] = [
                0.02 - side * 0.143 * hip,
                -0.114 - 0.085 * hip - 0.11 * spring,
                -0.02 - 0.14 * hip,
            ]
            pitch = -11 if side > 0 else 7
            trunk(
                (2, -13 + side * 10 * hip, side * 4 * hip),
                (
                    7 + pitch * chestkick,
                    -17 + side * 33 * chestkick,
                    side * 17 * chestkick,
                ),
                (4 + (pitch - 11) * neck, 2 + side * 48 * neck, side * 24 * neck),
            )
        elif gut:
            d[:] = [0.02 + 0.067 * spring, -0.114 - 0.34 * hip, -0.02 - 0.24 * hip]
            trunk(
                (2 + 11 * hip, -13 - 6 * hip, 4 * hip),
                (7 + 42 * chestkick, -17 - 9 * chestkick, 8 * chestkick),
                (4 + 54 * neck, -12 * neck, 6 * neck),
            )
        else:
            back = k(
                (0, 0),
                (18, 0.07),
                (60, 0.62),
                (84, 0.78),
                (111, 0.62),
                (160, 0.06),
                (180, 0),
            )
            d[:] = [
                0.02 - 0.125 * hip,
                -0.114 - 0.21 * hip - 0.24 * spring,
                -0.02 - back,
            ]
            trunk(
                (2 - 7 * hip, -13 - 16 * hip, -6 * hip),
                (
                    7 - 34 * chestkick + 10 * spring,
                    -17 - 16 * chestkick,
                    -9 * chestkick,
                ),
                (4 - 47 * neck + 11 * spring, -17 * neck, -13 * neck),
            )
        for n, s in pair:
            z = s * 0.294
            y = 0.4
            if heavy and s < 0:
                z -= k((0, 0), (21, 0), (76, 0.86), (102, 0.86), (161, 0), (180, 0))
                y += k(
                    (0, 0),
                    (21, 0),
                    (49, 0.34),
                    (76, 0),
                    (105, 0),
                    (132, 0.2),
                    (161, 0),
                    (180, 0),
                )
            support(n, s, s * 0.485, z, y)
            lag = recoil(8 + 3 * s)
            if gut:
                shoulder(
                    n,
                    s,
                    9 - 9 * s + 29 * lag,
                    57 + 10 * s + 48 * lag,
                    17 + 7 * lag,
                    -9,
                    14 + 29 * lag,
                    -4,
                )
            else:
                kicked = 1 if s == side else -1
                shoulder(
                    n,
                    s,
                    9 - 9 * s + ((16 * kicked - 13) if side else -48) * lag,
                    57 + 10 * s - (23 if heavy else 17 * kicked) * lag,
                    17 + (21 + 13 * kicked if side else 31) * lag,
                    -9 + side * 18 * lag,
                    14 - 6 * lag,
                    -4 + 18 * lag,
                )
    # Ease into/out of the exact Idle reference pose
    f = t * 180
    mix = 1
    if name != "FlipLand":
        mix *= smooth(f / (8 if name.startswith("Hit") else 14))
    if name != "FlipJump":
        mix *= smooth((180 - f) / 17)
    if mix < 1:
        d0, q0 = base
        d = (1 - mix) * d0 + mix * d
        B = Rotation.from_quat(q0).as_matrix()
        q = (
            B
            @ Rotation.from_rotvec(
                Rotation.from_matrix(B.transpose(0, 2, 1) @ q).as_rotvec() * mix
            ).as_matrix()
        )
    return d, Rotation.from_matrix(q).as_quat()


base = frame("Idle", 0)
errors = []
for name, dur in extra.items():
    ds, qs = map(A, zip(*(pose4(name, i / 180) for i in range(181))))
    for i in range(1, 181):
        qs[i, (qs[i] * qs[i - 1]).sum(1) < 0] *= -1
    for j in [3, 4, 5, 6, 7, 11, 12, 13]:
        filt = gaussian_filter1d(
            qs[:, j], 2.3 if name.startswith("Cast") else 1.8, axis=0, mode="nearest"
        )
        filt /= np.linalg.norm(filt, axis=1)[:, None]
        w = np.minimum(1, np.minimum(np.arange(181), np.arange(180, -1, -1)) / 8)[
            :, None
        ]
        qs[:, j] = qs[:, j] * (1 - w) + filt * w
    qs /= np.linalg.norm(qs, axis=2)[:, :, None]
    motions[name] = (np.linspace(0, dur, 181), ds * S, qs)
    if __name__ == "__main__":
        print(
            name,
            "step",
            np.round(np.max(np.linalg.norm(np.diff(qs, axis=0), axis=2)) * 115, 2),
            "reach",
            max([a[2] for a in errors if a[0] == name] + [0]),
        )
assert np.allclose(motions["FlipJump"][1][-1], motions["FlipLand"][1][0])
assert np.allclose(abs(motions["FlipJump"][2][-1]), abs(motions["FlipLand"][2][0]))
