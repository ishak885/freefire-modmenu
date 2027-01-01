#!/usr/bin/env python3
"""IL2CPP v31 metadata dumper for FreeFire 1.135.1 (Unity 2018.4.12f1).
Parses global-metadata.dat header (30 offset/count pairs), string heap,
typeDefinitions, fields, methods, parameters, images. Emits dump.cs-style
text + JSON index. Struct layouts per IL2CPP v29-31 (Il2CppDumper reference).
"""
import struct, json, pathlib, sys

META = pathlib.Path(r"ipa_extract/Payload/FreeFire.app/Data/Managed/Metadata/global-metadata.dat")
OUT_CS = pathlib.Path(r"decompressed/dump.cs")
OUT_JSON = pathlib.Path(r"decompressed/dump_index.json")

data = META.read_bytes()
sanity, ver = struct.unpack_from("<II", data, 0)
assert sanity == 0xFAB11BAF and ver == 31, (hex(sanity), ver)

NAMES = ['stringLiteral','string','events','properties','methods','parameterDefaultValues',
 'fieldDefaultValues','fieldAndParameterDefaultValueData','fieldMarshaledSizes','parameters',
 'fields','genericParameters','genericParameterConstraints','genericContainers','nestedTypes',
 'interfaces','vtableMethods','interfaceOffsets','typeDefinitions','rgctxEntries','images',
 'assemblies','metadataUsageLists','metadataUsagePairs','fieldRefs','attributeDataRanges',
 'attributeData','unused','fieldRefRanges','windowsRuntimeTypeNames']
P = {}
for i, n in enumerate(NAMES):
    P[n] = struct.unpack_from("<ii", data, 8 + i * 8)

def get_str(idx):
    if idx < 0: return ""
    base = P['string'][0] + idx
    end = data.find(b"\x00", base)
    if end < 0: return ""
    return data[base:end].decode("utf-8", errors="replace")

# v31 struct sizes (bytes)
TYPE_SIZE = 88      # Il2CppTypeDefinition v31
FIELD_SIZE = 12     # nameIndex i32, typeIndex i32, token u32
METHOD_SIZE = 36    # v29+ : nameIndex, declaringType, returnType, parameterStart, genericContainerIndex, token, flags... (36 in v31 dumpers)
PARAM_SIZE = 12     # nameIndex, token, typeIndex
IMAGE_SIZE = 40     # nameIndex, assemblyIndex, typeStart, typeCount, exportedTypeStart, exportedTypeCount, entryPointIndex, token

def rd(fmt, off): return struct.unpack_from(fmt, data, off)

# --- images ---
images = []
ioff, isize = P['images']
nimg = isize // IMAGE_SIZE
for i in range(nimg):
    b = ioff + i * IMAGE_SIZE
    name_idx, asm_idx, tstart, tcount, estart, ecount, ep_idx, token = rd("<iiiiiiI4x".replace("4x",""), b) if False else struct.unpack_from("<iiiiiifI", data, b)[:8] if False else (0,)*8
    # robust: nameIndex int32 @0, assemblyIndex @4, padding...
    name_idx = rd("<i", b)[0]; asm_idx = rd("<i", b+4)[0]
    tstart = rd("<i", b+8)[0]; tcount = rd("<i", b+12)[0]
    images.append((get_str(name_idx), asm_idx, tstart, tcount))
print(f"images: {len(images)} first={images[0] if images else None}")

def image_for_type(tidx):
    for name, asm, ts, tc in images:
        if ts <= tidx < ts + tc:
            return name
    return "?"

# --- types ---
toff, tsize = P['typeDefinitions']
ntypes = tsize // TYPE_SIZE
print(f"typeDefinitions: {ntypes} (bytes {tsize})")

# fields / methods / params bases
foff, fsize = P['fields']; moff, msize = P['methods']; poff, psize = P['parameters']

def field_info(fidx):
    b = foff + fidx * FIELD_SIZE
    ni, ti, tok = rd("<iiI", b)
    return get_str(ni), ti, tok

def param_info(pidx):
    b = poff + pidx * PARAM_SIZE
    ni, tok, ti = rd("<iIi", b)
    return get_str(ni), ti

types_out = []
interesting = ("Weapon","Player","Damage","HeadShot","Camera","Aim","Cheat","Fire","Bullet","Health","Character")
hits = []
for i in range(ntypes):
    b = toff + i * TYPE_SIZE
    name_idx = rd("<i", b)[0]
    ns_idx = rd("<i", b+4)[0]
    # v31 layout: nameIndex, namespaceIndex, byvalTypeIndex, byrefTypeIndex, declaringTypeIndex,
    # parentIndex, elementTypeIndex, rgctxStartIndex, rgctxCount, genericContainerIndex,
    # flags(u32), field_start(i32), method_start(i32), event_start, property_start,
    # nested_type_start, interface_start, num_interfaces(u16), num_fields(u16),
    # method_count(u16), event_count(u16), property_count(u16), nested_type_count(u16), vtable_count(u16), token(u32)
    byval, byref, decl, parent = rd("<iiii", b+8)
    fstart = rd("<i", b+44)[0]
    mstart = rd("<i", b+48)[0]
    num_fields = rd("<H", b+68)[0]
    method_count = rd("<H", b+72)[0]
    tname = get_str(name_idx); ns = get_str(ns_idx)
    fields = []
    for f in range(num_fields):
        if fstart < 0: break
        try: fields.append(field_info(fstart + f))
        except Exception: break
    methods = []
    for m in range(method_count):
        if mstart < 0: break
        try:
            mb = moff + (mstart + m) * METHOD_SIZE
            mni = rd("<i", mb)[0]
            methods.append(get_str(mni))
        except Exception: break
    rec = {"index": i, "namespace": ns, "name": tname, "image": image_for_type(i),
           "parentIndex": parent, "fields": fields, "methods": methods,
           "fieldStart": fstart, "methodStart": mstart, "numFields": num_fields, "methodCount": method_count}
    types_out.append(rec)
    full = f"{ns}.{tname}" if ns else tname
    if any(k.lower() in full.lower() for k in interesting):
        hits.append(rec)

# --- emit dump.cs ---
lines = []
lines.append("// FreeFire TH 1.135.1 (com.dts.freefireth) — IL2CPP v31 dump")
lines.append("// Unity 2018.4.12f1 | metadata: global-metadata.dat | engine binary: UnityFramework (arm64)")
lines.append(f"// types={ntypes} images={len(images)} fields={fsize//FIELD_SIZE} methods={msize//METHOD_SIZE}")
lines.append("")
for t in types_out:
    full = f"{t['namespace']}.{t['name']}" if t['namespace'] else t['name']
    lines.append(f"// TypeDefIndex: {t['index']}  Image: {t['image']}  ParentIndex: {t['parentIndex']}")
    lines.append(f"public class {t['name']}")
    lines.append("{")
    for fname, ftype, tok in t['fields']:
        lines.append(f"\t// 0x??? field typeIndex={ftype} token=0x{tok:08X}")
        lines.append(f"\tpublic var {fname};")
    for mname in t['methods']:
        lines.append(f"\tpublic void {mname}();")
    lines.append("}")
    lines.append("")
OUT_CS.write_text("\n".join(lines), encoding="utf-8")

idx = {"version": "1.135.1", "unity": "2018.4.12f1", "metadataVersion": 31,
       "types": ntypes, "images": [im[0] for im in images],
       "interesting": [{"ns": h['namespace'], "name": h['name'], "image": h['image'],
                        "fields": [f[0] for f in h['fields']], "methods": h['methods']} for h in hits]}
OUT_JSON.write_text(json.dumps(idx, indent=1), encoding="utf-8")
print(f"wrote {OUT_CS} ({OUT_CS.stat().st_size} bytes) and {OUT_JSON}")
print(f"interesting matches: {len(hits)}")
for h in hits[:30]:
    print(f"  {h['namespace']}.{h['name']} fields={len(h['fields'])} methods={len(h['methods'])} image={h['image']}")
