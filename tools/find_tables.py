#!/usr/bin/env python3
"""Find real IL2CPP table bases/strides in Garena-shuffled global-metadata.dat (v31).
Anchor method: known method-name strings -> heap-relative int32 refs in file.
Refs to the same table share (pos - field_offset) mod stride == base mod stride.
Vote over candidate strides using many anchors.
"""
import struct, pathlib, collections

META = pathlib.Path(r"ipa_extract/Payload/FreeFire.app/Data/Managed/Metadata/global-metadata.dat")
data = META.read_bytes()
HEAP = 406208          # string heap base (verified: plain strings live here)
HSIZE = 1613652

def refs_for(sname: bytes):
    pos = data.find(sname)
    if pos < 0: return []
    rel = pos - HEAP
    needle = struct.pack("<i", rel)
    out, start = [], 0
    while True:
        i = data.find(needle, start)
        if i < 0: break
        out.append(i); start = i + 1
    return out

anchors = [b"OnRealFire", b"WeaponFireComponent", b"MonoBehaviour", b"get_transform",
           b"Start", b"Awake", b"Update", b"OnEnable", b"__Register", b".ctor", b"ToString",
           b"GetComponent", b"Instantiate", b"Destroy", b"Find", b"LogError", b"LogWarning"]
allrefs = {}
for a in anchors:
    r = refs_for(a)
    if r: allrefs[a] = r
    print(a, r)

positions = sorted({p for v in allrefs.values() for p in v})
print("total distinct ref positions:", len(positions))

# For each candidate stride, cluster positions by pos % stride.
# A real table: many positions share one residue class over a contiguous run.
print("\n--- stride residue clusters (count>=8 within 2MB window) ---")
for stride in range(16, 97, 4):
    byres = collections.defaultdict(list)
    for p in positions:
        byres[p % stride].append(p)
    for res, ps in byres.items():
        if len(ps) >= 8:
            span = max(ps) - min(ps)
            if span < 4_000_000:
                print(f"stride={stride} residue={res} count={len(ps)} span={span} min={min(ps)} max={max(ps)}")

# Direct run test: for each stride, slide base candidates derived from anchors:
# base ≡ pos (mod stride) for some anchor pos in a region; test run of N records
# where first int32 decodes to printable heap string.
def ok(idx):
    if idx < 0 or idx >= HSIZE: return False
    b = HEAP + idx
    e = data.find(b"\x00", b, b + 120)
    if e < 0: return False
    s = data[b:e]
    return len(s) >= 2 and all(32 <= c < 127 for c in s)

def run_score(base, stride, n=80, field=0):
    return sum(1 for i in range(n) if ok(struct.unpack_from("<i", data, base + i * stride + field)[0]))

print("\n--- anchored run test (methods: nameIndex@0) ---")
best = []
for a, ps in allrefs.items():
    for p in ps:
        for stride in (24, 28, 32, 36, 40, 44, 48, 52, 56, 60, 64, 68, 72, 76, 80, 84, 88):
            for back in (0, 1, 2, 3, 5, 10, 50, 100, 500, 1000):
                base = p - back * stride
                if base < 0: continue
                sc = run_score(base, stride)
                if sc >= 60:
                    best.append((sc, stride, base, a))
                    print(f"HIT score={sc}/80 stride={stride} base={base} anchor={a} back={back}")
print("best:", sorted(best, reverse=True)[:10])
