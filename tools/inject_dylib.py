#!/usr/bin/env python3
"""Inject @rpath/ModMenu.dylib into UnityFramework Mach-O (append LC_LOAD_DYLIB).
Usage: python tools/inject_dylib.py <ModMenu.dylib> [ipa]
- Copies dylib into Payload/FreeFire.app/Frameworks/
- Appends LC_LOAD_DYLIB to UnityFramework header (checks header slack first)
- Repacks FreeFireTH_1.135.1_injected.ipa ready for ESIGN auto-sign.
"""
import struct, pathlib, shutil, zipfile, sys

DYLIB_NAME = "FFRender.dylib"
LC_LOAD_DYLIB = 0xC

def inject(macho: pathlib.Path):
    data = bytearray(macho.read_bytes())
    magic, cputype, sub, filetype, ncmds, sizeofcmds, flags, res = struct.unpack_from("<IIIIIIII", data, 0)
    hdr = 32
    # find slack: end of load commands vs first section offset
    off = hdr; first_sect = len(data)
    for _ in range(ncmds):
        cmd, cmdsize = struct.unpack_from("<II", data, off)
        if cmd == 0x19:  # LC_SEGMENT_64
            nsects = struct.unpack_from("<I", data, off + 64)[0]
            for s in range(nsects):
                soff = struct.unpack_from("<I", data, off + 72 + s * 80 + 32)[0]
                if soff: first_sect = min(first_sect, soff)
        off += cmdsize
    name = f"@rpath/{DYLIB_NAME}".encode() + b"\x00"
    total = 24 + ((len(name) + 7) // 8) * 8
    need = hdr + sizeofcmds + total
    print(f"header end={hdr+sizeofcmds} first_section={first_sect} need={need} slack={first_sect-need}")
    if need > first_sect:
        raise SystemExit("ERROR: no slack in Mach-O header for new load command — use optool/insert_dylib on macOS CI instead.")
    lc = struct.pack("<IIIIII", LC_LOAD_DYLIB, total, 24, 2, 0x10000, 0) + name
    lc = lc.ljust(total, b"\x00")
    data[hdr + sizeofcmds:hdr + sizeofcmds + total] = lc
    struct.pack_into("<I", data, 16, ncmds + 1)          # ncmds
    struct.pack_into("<I", data, 20, sizeofcmds + total) # sizeofcmds
    macho.write_bytes(bytes(data))
    print(f"injected LC_LOAD_DYLIB -> @rpath/{DYLIB_NAME} into {macho.name}")

def main():
    dylib = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else pathlib.Path("ModMenu.dylib")
    if not dylib.exists():
        raise SystemExit(f"dylib not found: {dylib}\nBuild it via GitHub Actions workflow first, then pass its path.")
    app = pathlib.Path("ipa_extract/Payload/FreeFire.app")
    shutil.copy(dylib, app / "Frameworks" / DYLIB_NAME)
    inject(app / "Frameworks/UnityFramework.framework/UnityFramework")
    out = pathlib.Path("FreeFireTH_1.135.1_injected.ipa")
    src = pathlib.Path("ipa_extract")
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for p in src.rglob("*"):
            if p.is_file():
                z.write(p, p.relative_to(src))
    print(f"wrote {out} ({out.stat().st_size} bytes) — sign it in ESIGN and install.")

if __name__ == "__main__":
    main()
