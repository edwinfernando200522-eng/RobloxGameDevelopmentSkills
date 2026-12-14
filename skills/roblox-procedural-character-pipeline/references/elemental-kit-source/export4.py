from move4 import *
import copy


def adapt(path):
    raw = path.read_bytes()
    size = struct.unpack_from("<I", raw, 12)[0]
    doc = json.loads(raw[20 : 20 + size])
    data = bytearray(raw[28 + size :])
    acc = doc["accessors"]
    views = doc["bufferViews"]

    def buf(i):
        a = acc[i]
        v = views[a["bufferView"]]
        return np.frombuffer(data, "<f", v["byteLength"] // 4, v["byteOffset"]).reshape(
            a["count"], -1
        )

    for m in doc["meshes"]:
        j = m["primitives"][0]["attributes"]["POSITION"]
        p = buf(j)
        p[:] *= S
        acc[j].update(min=p.min(0).tolist(), max=p.max(0).tolist())
    del p
    for n in doc["nodes"][:17]:
        n["translation"] = (np.array(n["translation"]) * S).tolist()
    buf(doc["skins"][0]["inverseBindMatrices"])[:, 12:15] *= S
    base = doc["animations"][0]
    doc["animations"].extend(copy.deepcopy(base) for _ in range(len(durations) - 5))
    for a, name in zip(doc["animations"], durations):
        a.update(name=name, extras=dict(events=markers(name), loop=name in loops))
        times, d, q = motions[name]

        def use(j, x):
            if name == "Surf" or name in extra:
                item = copy.deepcopy(acc[j])
                v = views[item["bufferView"]].copy()
                v.update(byteOffset=len(data))
                item.update(bufferView=len(views))
                views.append(v)
                acc.append(item)
                j = len(acc) - 1
                data.extend(x.astype("<f").tobytes())
            else:
                buf(j)[:] = x.reshape(len(x), -1)
            if x.ndim == 1:
                acc[j].update(min=[0], max=[float(np.float32(x[-1]))])
            return j

        ti = use(a["samplers"][0]["input"], times)
        for ch in a["channels"]:
            sm = a["samplers"][ch["sampler"]]
            tg = ch["target"]
            x = d if tg["path"] == "translation" else q[:, tg["node"]]
            sm.update(input=ti, output=use(sm["output"], x))
    doc["buffers"][0]["byteLength"] = len(data)
    js = json.dumps(doc, separators=(",", ":")).encode()
    js += b" " * (-len(js) % 4)
    out = D / path.relative_to(src)
    out.write_bytes(
        struct.pack("<4s4I", b"glTF", 2, 28 + len(js) + len(data), len(js), 0x4E4F534A)
        + js
        + struct.pack("<I4s", len(data), b"BIN\0")
        + data
    )


for path in src.rglob("*.glb"):
    adapt(path)
print(S, H)
