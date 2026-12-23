"""Tiny little-endian NBT reader/writer (Bedrock level.dat and .mcstructure files)."""
import struct


class T:  # typed value: T('byte', 1)
    __slots__ = ("t", "v")

    def __init__(self, t, v):
        self.t, self.v = t, v

    def __repr__(self):
        return f"{self.t}:{self.v!r}"


NAMES = ["end", "byte", "short", "int", "long", "float", "double", "bytes", "string", "list", "compound", "ints", "longs"]
FMT = {"byte": "<b", "short": "<h", "int": "<i", "long": "<q", "float": "<f", "double": "<d"}


def _read(b, p, t):
    if t in FMT:
        n = struct.calcsize(FMT[t])
        return T(t, struct.unpack_from(FMT[t], b, p)[0]), p + n
    if t == "string":
        n = struct.unpack_from("<H", b, p)[0]
        return T(t, b[p + 2 : p + 2 + n].decode("utf8", "surrogateescape")), p + 2 + n
    if t == "bytes":
        n = struct.unpack_from("<i", b, p)[0]
        return T(t, b[p + 4 : p + 4 + n]), p + 4 + n
    if t in ("ints", "longs"):
        n = struct.unpack_from("<i", b, p)[0]
        f, s = ("i", 4) if t == "ints" else ("q", 8)
        return T(t, list(struct.unpack_from(f"<{n}{f}", b, p + 4))), p + 4 + n * s
    if t == "list":
        et = NAMES[b[p]]
        n = struct.unpack_from("<i", b, p + 1)[0]
        p += 5
        out = []
        for _ in range(n):
            v, p = _read(b, p, et)
            out.append(v)
        return T(t, (et, out)), p
    if t == "compound":
        d = {}
        while True:
            k = NAMES[b[p]]
            p += 1
            if k == "end":
                return T(t, d), p
            n = struct.unpack_from("<H", b, p)[0]
            name = b[p + 2 : p + 2 + n].decode("utf8", "surrogateescape")
            v, p = _read(b, p + 2 + n, k)
            d[name] = v
    raise ValueError(t)


def _write(x):
    t, v = x.t, x.v
    if t in FMT:
        return struct.pack(FMT[t], v)
    if t == "string":
        e = v.encode("utf8", "surrogateescape")
        return struct.pack("<H", len(e)) + e
    if t == "bytes":
        return struct.pack("<i", len(v)) + bytes(v)
    if t == "ints":
        return struct.pack(f"<i{len(v)}i", len(v), *v)
    if t == "longs":
        return struct.pack(f"<i{len(v)}q", len(v), *v)
    if t == "list":
        et, items = v
        return bytes([NAMES.index(et)]) + struct.pack("<i", len(items)) + b"".join(_write(i) for i in items)
    if t == "compound":
        out = b""
        for k, i in v.items():
            e = k.encode("utf8", "surrogateescape")
            out += bytes([NAMES.index(i.t)]) + struct.pack("<H", len(e)) + e + _write(i)
        return out + b"\0"
    raise ValueError(t)


def loads(b):
    t = NAMES[b[0]]
    n = struct.unpack_from("<H", b, 1)[0]
    return _read(b, 3 + n, t)[0]


def dumps(root):
    return bytes([NAMES.index(root.t)]) + b"\0\0" + _write(root)


def load_level(path):
    b = open(path, "rb").read()
    ver, _ = struct.unpack_from("<ii", b)
    return ver, loads(b[8:])


def save_level(path, ver, root):
    d = dumps(root)
    open(path, "wb").write(struct.pack("<ii", ver, len(d)) + d)
