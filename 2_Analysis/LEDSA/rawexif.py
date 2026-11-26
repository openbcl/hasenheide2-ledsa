# -*- coding: utf-8 -*-
"""Minimaler EXIF-Leser fuer Canon CR3 (CMT1/CMT2-TIFF-Bloecke) und Nikon NEF (TIFF).
Liefert Model, BodySerialNumber, DateTimeOriginal, SubSecTimeOriginal, OffsetTimeOriginal."""
import struct

TAGS = {0x010F: "Make", 0x0110: "Model", 0x0132: "DateTime", 0x9003: "DateTimeOriginal",
        0x9291: "SubSecTimeOriginal", 0x9011: "OffsetTimeOriginal", 0xA431: "BodySerialNumber",
        0x8769: "ExifIFD", 0x829A: "ExposureTime", 0x829D: "FNumber", 0x8827: "ISO"}


def _ifd(buf, off, bo, out, base=0, depth=0):
    if off <= 0 or off + 2 > len(buf) or depth > 3:
        return
    n = struct.unpack(bo + "H", buf[off:off + 2])[0]
    for i in range(min(n, 400)):
        e = off + 2 + 12 * i
        if e + 12 > len(buf):
            return
        tag, typ, cnt = struct.unpack(bo + "HHI", buf[e:e + 8])
        name = TAGS.get(tag)
        if not name:
            continue
        val_raw = buf[e + 8:e + 12]
        size = {1: 1, 2: 1, 3: 2, 4: 4, 5: 8, 7: 1, 10: 8}.get(typ, 1) * cnt
        data = val_raw if size <= 4 else buf[struct.unpack(bo + "I", val_raw)[0]:struct.unpack(bo + "I", val_raw)[0] + size]
        if name == "ExifIFD":
            _ifd(buf, struct.unpack(bo + "I", val_raw)[0], bo, out, depth=depth + 1)
        elif typ == 2:
            out[name] = data.split(b"\x00")[0].decode("latin-1").strip()
        elif typ == 3:
            out[name] = struct.unpack(bo + "H", data[:2])[0]
        elif typ == 4:
            out[name] = struct.unpack(bo + "I", data[:4])[0]
        elif typ in (5, 10) and len(data) >= 8:
            a, b = struct.unpack(bo + ("II" if typ == 5 else "ii"), data[:8])
            out[name] = a / b if b else None


def _tiff(buf, out):
    bo = "<" if buf[:2] == b"II" else ">"
    off = struct.unpack(bo + "I", buf[4:8])[0]
    _ifd(buf, off, bo, out)


def read(path, nbytes=131072):
    with open(path, "rb") as f:
        head = f.read(nbytes)
    out = {}
    if head[4:12] == b"ftypcrx ":
        for box in (b"CMT1", b"CMT2"):
            i = head.find(box)
            if i > 0:
                size = struct.unpack(">I", head[i - 4:i])[0]
                _tiff(head[i + 4:i - 4 + size], out)
    elif head[:2] in (b"II", b"MM"):
        if len(head) < nbytes:
            pass
        _tiff(head, out)
        if "DateTimeOriginal" not in out:          # Exif-IFD evtl. jenseits von nbytes
            with open(path, "rb") as f:
                big = f.read(1 << 20)
            out = {}
            _tiff(big, out)
    return out


if __name__ == "__main__":
    import sys
    for p in sys.argv[1:]:
        print(p, read(p))
