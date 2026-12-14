import json, zipfile, struct, numpy as np, xml.etree.ElementTree as E
from pathlib import Path

D = Path("outputs/Fighters_v4")
C = D / "Studio"
ev = json.loads((C / "Events.json").read_text())
new = list(ev)[6:]
assert len(new) == 9


def keys(xml):
    return xml.findall(".//Item[@class='Keyframe']")


one = E.parse(C / "FlipJump.rbxmx")
two = E.parse(C / "FlipLand.rbxmx")
seq = one.find("Item")
seq.find("Properties/string").text = "FlipJumpLand"
jump = keys(one)
land = keys(two)


def mat(k):
    return np.array([[float(v.text) for v in cf] for cf in k.iter("CoordinateFrame")])


assert np.allclose(mat(jump[-1]), mat(land[0]), atol=1e-6)
for child in jump:
    seq.remove(child)
combined = []
for name, frames, count, off in [
    ("FlipJump", jump, 160, 0),
    ("FlipLand", land, 80, 1.2),
]:
    idx = np.rint(np.linspace(0, 180, count + 1)).astype(int)
    for marker in ev[name]["events"]:
        i = marker["frame"]
        idx[np.abs(idx - i).argmin()] = i
    assert np.all(np.diff(idx) > 0)
    for j in idx:
        if j == 0 and off:
            continue
        child = frames[j]
        if off == 0:
            child.find("Properties/string").text = "Keyframe"
        time = child.find("Properties/float")
        time.text = "%.9g" % (float(time.text) + off)
        seq.append(child)
        for m in child.findall("Item[@class='KeyframeMarker']"):
            combined.append(
                dict(
                    frame=len(keys(one)) - 1,
                    time=float(time.text),
                    name=m[0][0].text,
                    value=m[0][1].text,
                )
            )
assert len(keys(one)) == 241 and len(combined) == 10
one.write(C / "FlipJumpLand.rbxmx", encoding="utf-8")
ev["FlipJumpLand"] = dict(duration=1.8, frames=241, events=combined)
(C / "Events.json").write_text(json.dumps(ev, indent=2))
for n in new + ["FlipJumpLand"]:
    print(
        n, " ".join(m["name"] + "=" + str(round(m["time"], 4)) for m in ev[n]["events"])
    )

(C / "NewClips.json").write_text(
    json.dumps({n: ev[n] for n in new + ["FlipJumpLand"]}, indent=2)
)
