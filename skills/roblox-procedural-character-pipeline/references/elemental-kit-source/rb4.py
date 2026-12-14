from move4 import *
import xml.etree.ElementTree as et
import itertools

counter = itertools.count()


def add(el, typ, **attrs):
    return et.SubElement(el, typ, attrs)


def prop(parent, kind, name, v):
    add(parent[0], kind, name=name).text = str(v)


def item(el, kind, name):
    obj = add(el, "Item", **{"class": kind, "referent": "RBX%08d" % next(counter)})
    add(obj, "Properties")
    prop(obj, "string", "Name", name)
    return obj


flip = np.diag([-1, 1, -1])
names = joints.copy()
names[1] = "HumanoidRootPart"
manifest = {}
for name, (times, d, q) in motions.items():
    r = et.Element("roblox", version="4")
    seq = item(r, "KeyframeSequence", name)
    prop(seq, "bool", "Loop", str(name in ("Idle", "Walk", "Run", "Surf")).lower())
    prop(
        seq,
        "token",
        "Priority",
        {"Idle": 0, "Walk": 1, "Run": 1, "Jump": 2, "Knockdown": 3, "Surf": 2}.get(
            name, 3 if name.startswith("Hit") else 2
        ),
    )
    for k, t in enumerate(times):
        key = item(seq, "Keyframe", "End" if k == 180 else "Keyframe")
        prop(key, "float", "Time", "%.9g" % t)
        for ev, label, value in events[name]:
            if ev == k:
                prop(item(key, "KeyframeMarker", label), "string", "Value", value)
        poses = [key]
        for j in range(1, 17):
            p = item(poses[par[j]], "Pose", names[j])
            poses.append(p)
            cf = add(p[0], "CoordinateFrame", name="CFrame")
            mat = flip @ Rotation.from_quat(q[k, j]).as_matrix() @ flip
            for tag, val in zip(
                ["X", "Y", "Z"]
                + ["R%d%d" % (a, b) for a in range(3) for b in range(3)],
                np.r_[flip @ d[k] if j == 2 else np.zeros(3), mat.flatten()],
            ):
                add(cf, tag).text = "%.8g" % val
            prop(p, "float", "Weight", 1)
    path = C / (name + ".rbxmx")
    et.ElementTree(r).write(path, encoding="utf-8")
    root = et.parse(path)
    assert len(root.findall(".//Item[@class='Keyframe']")) == 181
    assert len(root.findall(".//Item[@class='Pose']")) == 181 * 16
    assert len(root.findall(".//Item[@class='KeyframeMarker']")) == len(events[name])
    manifest[name] = dict(duration=times[-1], frames=len(times), events=markers(name))
(C / "Events.json").write_text(json.dumps(manifest, indent=2))
spec = []
for j in range(2, 17):
    x, y, z = flip @ rest[j] * S
    spec.append(
        '    {"%s","%s","%s",Vector3.new(%.6g,%.6g,%.6g)},'
        % (names[par[j]], names[j], motor[j], x, y, z)
    )
(C / "BuildRig.luau").write_text(
    Path("scripts/build3.luau").read_text().replace("SPEC_ROWS", "\n".join(spec))
)
