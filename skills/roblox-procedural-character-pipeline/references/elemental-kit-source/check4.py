from pathlib import Path
import struct, json, numpy as np, zipfile, xml.etree.ElementTree as E

D = Path("outputs/Fighters_v4")
S = D / "Studio"


def read(f):
    raw = f.read_bytes()
    l = struct.unpack_from("<I", raw, 12)[0]
    doc = json.loads(raw[20 : 20 + l])
    binary = raw[28 + l :]

    def get(a):
        v = doc["bufferViews"][doc["accessors"][a]["bufferView"]]
        return binary[v["byteOffset"] : v["byteOffset"] + v["byteLength"]]

    sig = [doc["nodes"][:17], get(doc["skins"][0]["inverseBindMatrices"])]
    assert len(doc["animations"]) == 15
    for a in doc["animations"]:
        for s in a["samplers"]:
            t = np.frombuffer(get(s["input"]), "f")
            assert len(t) == 181 and (np.diff(t) > 0).all()
            sig.extend([get(s["input"]), get(s["output"])])
        marks = a["extras"]["events"]
        seq = E.parse(S / (a["name"] + ".rbxmx"))
        keys = seq.findall(".//Item[@class='Keyframe']")
        assert len(keys) == 181
        for m in marks:
            key = keys[m["frame"]]
            assert abs(float(key.find("Properties/float").text) - m["time"]) < 1e-6
            marker = key.find("Item[@class='KeyframeMarker']")
            assert [z.text for z in marker.findall("Properties/string")] == [
                m["name"],
                m["value"],
            ]
        sig.append(marks)
    assert len(doc["meshes"]) == (30 if "Caged" in f.name else 15)
    for m in doc["meshes"][:15]:
        p = m["primitives"][0]
        w = np.frombuffer(get(p["attributes"]["WEIGHTS_0"]), "f").reshape(-1, 4)
        assert np.allclose(w.sum(1), 1) and (w >= 0).all()
    return sig


ref = read(D / "Air.glb")
for f in D.rglob("*.glb"):
    assert f.name == "Tideboard.glb" or read(f) == ref
assert len(list(D.rglob("*.glb"))) == 9
print("Fighter checks passed")
