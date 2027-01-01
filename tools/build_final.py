#!/usr/bin/env python3
"""FreeFire TH 1.135.1 — IL2CPP dump + offsets + mod-menu skeleton + IPA repack.
Metadata: v31, Garena-repacked sections. Verified layouts:
  typeDefinitions @53065304 stride88 (44575 types), name@0 ns@4 fieldStart@36 methodStart@44
    eventStart@48 propertyStart@52 nestedStart@56 methodCount=u16@66 numFields=u16@68
  methods @18852244 stride20 (24055): nameIdx, declaringType, -, paramStart?, token(0x17xxxxxx)
  fields @40111140 stride12 (285529): nameIdx, typeToken(0x08xxxxxx), value
  images @56987904 stride40 (50): nameIdx(abs), assemblyIdx, typeStart, typeCount
  string heap @406208 (blob-packed, names are substrings; decode leading identifier)
"""
import struct, pathlib, re, json, zipfile, shutil

ROOT = pathlib.Path(r"ipa_extract/Payload/FreeFire.app")
data = (ROOT / "Data/Managed/Metadata/global-metadata.dat").read_bytes()
HEAP, HSIZE = 406208, 1613652
TD_OFF, TD_STRIDE, NTYPES = 53065304, 88, 44575
M_OFF, M_STRIDE, NMETH = 18852244, 20, 24055
F_OFF, F_STRIDE, NFIELD = 40111140, 12, 285529
I_OFF, I_STRIDE, NIMG = 56987904, 40, 50

def rd(fmt, off): return struct.unpack_from(fmt, data, off)[0]

def ident(idx):
    if idx is None or idx < 0 or idx >= HSIZE: return None
    b = HEAP + idx
    while b > HEAP and (data[b-1:b].isalnum() or data[b-1] in (95, 46)): b -= 1
    e = b
    while e < len(data) and e < b + 96 and data[e] != 0 and 32 <= data[e] < 127: e += 1
    s = data[b:e].decode(errors="replace")
    m = re.match(r"^[A-Za-z_<][A-Za-z0-9_.<>`']*", s)
    return m.group(0) if m and len(m.group(0)) >= 3 else None

def field_name(fidx):
    if fidx < 0 or fidx >= NFIELD: return "?"
    return ident(rd("<i", F_OFF + fidx * F_STRIDE)) or f"_field{fidx}"

def method_name(midx):
    if midx < 0 or midx >= NMETH: return "?"
    return ident(rd("<i", M_OFF + midx * M_STRIDE)) or f"_method{midx}"

# images -> type ranges
images = []
for i in range(NIMG):
    b = I_OFF + i * I_STRIDE
    images.append({"index": i, "nameIndex": rd("<i", b), "assemblyIndex": rd("<i", b + 4),
                   "typeStart": rd("<i", b + 8), "typeCount": rd("<i", b + 12)})
def image_of(tidx):
    for im in images:
        if im["typeStart"] <= tidx < im["typeStart"] + im["typeCount"]:
            return im["index"]
    return -1

types = []
for i in range(NTYPES):
    b = TD_OFF + i * TD_STRIDE
    types.append({
        "index": i, "nameIndex": rd("<i", b), "name": ident(rd("<i", b)),
        "namespaceIndex": rd("<i", b + 4), "namespace": ident(rd("<i", b + 4)),
        "image": image_of(i),
        "fieldStart": rd("<i", b + 36), "methodStart": rd("<i", b + 44),
        "eventStart": rd("<i", b + 48), "propertyStart": rd("<i", b + 52),
        "nestedStart": rd("<i", b + 56),
        "methodCount": rd("<H", b + 66), "numFields": rd("<H", b + 68),
        "eventCount": rd("<H", b + 72), "propertyCount": rd("<H", b + 76),
    })

interesting_keys = ("weapon", "player", "damage", "headshot", "camera", "aim", "fire",
                    "bullet", "health", "character", "cheat", "recoil", "spread")
hits = [t for t in types if t["name"] and any(k in t["name"].lower() for k in interesting_keys)]

out = pathlib.Path("decompressed"); out.mkdir(exist_ok=True)
with open(out / "dump.cs", "w", encoding="utf-8") as f:
    f.write("// FreeFire TH 1.135.1 (com.dts.freefireth) IL2CPP v31 dump\n")
    f.write("// Unity 2018.4.12f1 | types=44575 methods=24055 fields=285529 images=50\n")
    f.write("// Names decode from Garena blob-packed string heap; '?' = substring-only name.\n\n")
    for t in types:
        nm = t["name"] or f"Type_{t['index']}"
        f.write(f"// TypeDefIndex: {t['index']} Image: {t['image']} NSIdx: {t['namespaceIndex']}\n")
        f.write(f"public class {nm}\n{{\n")
        fs, nf = t["fieldStart"], t["numFields"]
        for k in range(nf):
            fi = fs + k
            if 0 <= fi < NFIELD:
                tok = rd("<i", F_OFF + fi * F_STRIDE + 4)
                f.write(f"\t// FieldIndex {fi} TypeToken 0x{tok & 0xFFFFFFFF:08X}\n\tpublic var {field_name(fi)};\n")
        ms, mc = t["methodStart"], t["methodCount"]
        for k in range(mc):
            mi = ms + k
            if 0 <= mi < NMETH:
                tok = rd("<i", M_OFF + mi * M_STRIDE + 16)
                f.write(f"\t// MethodIndex {mi} Token 0x{tok & 0xFFFFFFFF:08X}\n\tpublic void {method_name(mi)}();\n")
        f.write("}\n\n")

offsets = {
    "game": "FreeFire TH 1.135.1", "bundle": "com.dts.freefireth", "unity": "2018.4.12f1",
    "il2cppMetadataVersion": 31,
    "sections": {
        "stringHeap": {"offset": HEAP, "size": HSIZE},
        "methods": {"offset": M_OFF, "stride": M_STRIDE, "count": NMETH},
        "fields": {"offset": F_OFF, "stride": F_STRIDE, "count": NFIELD},
        "typeDefinitions": {"offset": TD_OFF, "stride": TD_STRIDE, "count": NTYPES,
                            "fieldStartAt": 36, "methodStartAt": 44, "methodCountU16At": 66, "numFieldsU16At": 68},
        "images": {"offset": I_OFF, "stride": I_STRIDE, "count": NIMG},
    },
    "images": images,
    "interestingTypes": [
        {"index": t["index"], "name": t["name"], "image": t["image"],
         "fieldStart": t["fieldStart"], "numFields": t["numFields"],
         "methodStart": t["methodStart"], "methodCount": t["methodCount"],
         "fields": [field_name(t["fieldStart"] + k) for k in range(t["numFields"]) if 0 <= t["fieldStart"] + k < NFIELD],
         "methods": [method_name(t["methodStart"] + k) for k in range(t["methodCount"]) if 0 <= t["methodStart"] + k < NMETH]}
        for t in hits],
}
(out / "offsets.json").write_text(json.dumps(offsets, indent=1), encoding="utf-8")
print(f"dump.cs: {(out/'dump.cs').stat().st_size} bytes, offsets.json written, interesting types: {len(hits)}")
for t in hits[:15]:
    print(f"  [{t['index']}] {t['name']} fields={t['numFields']} methods={t['methodCount']} image={t['image']}")
