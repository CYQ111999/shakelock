"""Generate ShakeLock.ico and Go-linkable icon.syso (Win64 COFF resource object).

Pure stdlib. Icon design matches the floating capsule: dark frosted rounded
pill with a thin white lock glyph. No external tools or packages required.
"""
import math
import struct
import zlib
import os

OUT_DIR = os.path.dirname(os.path.abspath(__file__))


def clamp(v, lo, hi):
    return lo if v < lo else (hi if v > hi else v)


def sd_round_rect(px, py, bx, by, r):
    qx = abs(px) - bx + r
    qy = abs(py) - by + r
    return min(max(qx, qy), 0.0) + math.hypot(max(qx, 0.0), max(qy, 0.0)) - r


def dist_seg(px, py, x1, y1, x2, y2):
    vx, vy = x2 - x1, y2 - y1
    wx, wy = px - x1, py - y1
    t = clamp((wx * vx + wy * vy) / (vx * vx + vy * vy), 0.0, 1.0)
    return math.hypot(px - (x1 + t * vx), py - (y1 + t * vy))


def over(base, top):
    oa = top[3] + base[3] * (1 - top[3])
    if oa <= 0:
        return (0.0, 0.0, 0.0, 0.0)
    w = base[3] * (1 - top[3])
    return (
        (top[0] * top[3] + base[0] * w) / oa,
        (top[1] * top[3] + base[1] * w) / oa,
        (top[2] * top[3] + base[2] * w) / oa,
        oa,
    )


def stroke(d, hw):
    return clamp(hw + 0.5 - d, 0.0, 1.0)


def sample(px, py):
    """Unit-space renderer: capsule half-size 17x34, radius 13."""
    dcap = sd_round_rect(px, py, 17.0, 34.0, 13.0)
    ca = clamp(0.5 - dcap, 0.0, 1.0)
    if ca <= 0:
        return (0.0, 0.0, 0.0, 0.0)

    # Solid, high-contrast dark background for tray legibility.
    bg = (0.11, 0.14, 0.19, 0.94)
    border = (0.72, 0.80, 0.92, 0.85)
    col = (bg[0], bg[1], bg[2], bg[3] * ca)
    if dcap > -1.2:
        col = over(col, (border[0], border[1], border[2], border[3] * ca))

    line_a = 0.0
    # body (rounded rect outline)
    body_d = abs(sd_round_rect(px, py - 6.0, 8.5, 6.2, 2.6))
    line_a = max(line_a, stroke(body_d, 1.0))
    # keyhole dash
    line_a = max(line_a, stroke(dist_seg(px, py, -2.4, 6.0, 2.4, 6.0), 0.95))
    # open shackle (left leg + arch opening upper right)
    cx, cy, r = 2.2, -3.2, 5.8
    ang = math.atan2(py - cy, px - cx)
    if ang > 0:
        ang -= 2 * math.pi
    arch_d = abs(math.hypot(px - cx, py - cy) - r)
    if -math.pi <= ang <= -0.35:
        line_a = max(line_a, stroke(arch_d, 1.0))
    line_a = max(line_a, stroke(dist_seg(px, py, cx - r, cy, cx - r, 0.0), 1.0))

    if line_a > 0:
        col = over(col, (1.0, 1.0, 1.0, line_a * ca))
    return col


def render(size):
    """Render square RGBA icon with the capsule centered, using 2x supersampling."""
    ss = 2
    n = size * ss
    # Capsule occupies ~72% of height, ~44% of width.
    scale = 40.0 / n
    out = bytearray(size * size * 4)
    for y in range(size):
        for x in range(size):
            sr = sg = sb = sa = 0.0
            for sy in range(ss):
                py = ((y * ss + sy + 0.5) - n / 2.0) * scale
                for sx in range(ss):
                    px = ((x * ss + sx + 0.5) - n / 2.0) * scale
                    c = sample(px, py)
                    sr += c[0] * c[3]
                    sg += c[1] * c[3]
                    sb += c[2] * c[3]
                    sa += c[3]
            a = sa / (ss * ss)
            i = (y * size + x) * 4
            if a <= 0:
                continue
            out[i] = int(clamp(sr / (ss * ss) * 255, 0, 255))
            out[i + 1] = int(clamp(sg / (ss * ss) * 255, 0, 255))
            out[i + 2] = int(clamp(sb / (ss * ss) * 255, 0, 255))
            out[i + 3] = int(clamp(a * 255, 0, 255))
    return bytes(out)


def png_chunk(tag, data):
    return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)


def encode_png(rgba, size):
    rows = []
    for y in range(size):
        row = rgba[y * size * 4:(y + 1) * size * 4]
        raw = bytearray()
        for x in range(size):
            i = x * 4
            raw.extend((row[i], row[i + 1], row[i + 2], row[i + 3]))
        rows.append(b"\x00" + bytes(raw))
    return (
        b"\x89PNG\r\n\x1a\n"
        + png_chunk(b"IHDR", struct.pack(">IIBBBBB", size, size, 8, 6, 0, 0, 0))
        + png_chunk(b"IDAT", zlib.compress(b"".join(rows), 9))
        + png_chunk(b"IEND", b"")
    )


def encode_dib(rgba, size):
    """32bpp BGRA bottom-up XOR bitmap + 1bpp AND mask (for sizes < 256)."""
    hdr = struct.pack("<IiiHHIIiiII", 40, size, size * 2, 1, 32, 0,
                      size * size * 4 + ((size + 31) // 32) * 4 * size, 0, 0, 0, 0)
    xor = bytearray()
    for y in range(size - 1, -1, -1):
        row = rgba[y * size * 4:(y + 1) * size * 4]
        for x in range(size):
            i = x * 4
            xor.extend((row[i + 2], row[i + 1], row[i], row[i + 3]))
    stride = ((size + 31) // 32) * 4
    and_mask = bytearray()
    for y in range(size - 1, -1, -1):
        row = bytearray(stride)
        for x in range(size):
            if rgba[(y * size + x) * 4 + 3] < 128:
                row[x // 8] |= 0x80 >> (x % 8)
        and_mask.extend(row)
    return hdr + bytes(xor) + bytes(and_mask)


def build_icon(sizes=(16, 32, 48, 256)):
    images = []
    for s in sizes:
        rgba = render(s)
        data = encode_png(rgba, s) if s >= 256 else encode_dib(rgba, s)
        images.append((s, data))

    count = len(images)
    ico = bytearray(struct.pack("<HHH", 0, 1, count))
    offset = 6 + 16 * count
    for s, data in images:
        dim = 0 if s >= 256 else s
        ico.extend(struct.pack("<BBBBHHII", dim, dim, 0, 0, 1, 32, len(data), offset))
        offset += len(data)
    for _, data in images:
        ico.extend(data)

    group = bytearray(struct.pack("<HHH", 0, 1, count))
    for idx, (s, data) in enumerate(images, start=1):
        dim = 0 if s >= 256 else s
        group.extend(struct.pack("<BBBBHHIH", dim, dim, 0, 0, 1, 32, len(data), idx))
    return bytes(ico), bytes(group), images


def align4(n):
    return (n + 3) & ~3


def build_rsrc_section(group, images):
    """Build a .rsrc section: Type -> ID -> Lang -> DataEntry, then raw data."""
    # 2 types: RT_ICON (3) with N ids, RT_GROUP_ICON (14) with 1 id.
    # Layout: root dir (16) + root entries (2*8)
    #         type3 dir (16) + type3 entries (N*8)
    #         type14 dir (16) + type14 entries (1*8)
    #         (N+1) lang dirs (16+8 each)
    #         (N+1) data entries (16 each)
    #         raw data
    n = len(images)
    root = 16 + 2 * 8
    t3 = root + (16 + n * 8)
    t14 = t3 + (16 + n * 8)
    lang_base = t14 + (16 + 8)
    data_entry_base = lang_base + (n + 1) * (16 + 8)
    raw_base = data_entry_base + (n + 1) * 16

    sec = bytearray(raw_base)

    def put(off, data):
        sec[off:off + len(data)] = data

    # root directory
    put(0, struct.pack("<IIHHHH", 0, 0, 0, 0, 0, 2))
    put(16, struct.pack("<II", 3, 0x80000000 | t3))
    put(24, struct.pack("<II", 14, 0x80000000 | t14))

    # RT_ICON type dir
    put(t3, struct.pack("<IIHHHH", 0, 0, 0, 0, 0, n))
    for i, (s, _) in enumerate(images):
        lang_off = lang_base + i * (16 + 8)
        put(t3 + 16 + i * 8, struct.pack("<II", i + 1, 0x80000000 | lang_off))

    # RT_GROUP_ICON type dir
    put(t14, struct.pack("<IIHHHH", 0, 0, 0, 0, 0, 1))
    put(t14 + 16, struct.pack("<II", 1, 0x80000000 | (lang_base + n * (16 + 8))))

    # language dirs + data entries + raw data
    raw_off = raw_base
    for i, (s, data) in enumerate(images):
        lang_off = lang_base + i * (16 + 8)
        de_off = data_entry_base + i * 16
        put(lang_off, struct.pack("<IIHHHH", 0, 0, 0, 0, 0, 1))
        put(lang_off + 16, struct.pack("<II", 0x0409, de_off))
        put(de_off, struct.pack("<IIII", raw_off, len(data), 0, 0))
        put(raw_off, data)
        raw_off = align4(raw_off + len(data))

    lang_off = lang_base + n * (16 + 8)
    de_off = data_entry_base + n * 16
    put(lang_off, struct.pack("<IIHHHH", 0, 0, 0, 0, 0, 1))
    put(lang_off + 16, struct.pack("<II", 0x0409, de_off))
    put(de_off, struct.pack("<IIII", raw_off, len(group), 0, 0))
    put(raw_off, group)
    raw_off = align4(raw_off + len(group))

    return bytes(sec[:raw_off])


def build_syso(rsrc):
    """Minimal COFF amd64 object file containing only .rsrc (no relocations)."""
    coff = struct.pack("<HHIIIHH", 0x8664, 1, 0, 0, 0, 0, 0)
    shdr = struct.pack(
        "<8sIIIIIIHHI",
        b".rsrc\x00\x00\x00",
        0, 0, len(rsrc), 60, 0, 0, 0, 0, 0x40000040,
    )
    return coff + shdr + rsrc


if __name__ == "__main__":
    ico, group, images = build_icon()
    rsrc = build_rsrc_section(group, images)
    syso = build_syso(rsrc)
    with open(os.path.join(OUT_DIR, "ShakeLock.ico"), "wb") as f:
        f.write(ico)
    with open(os.path.join(OUT_DIR, "icon.syso"), "wb") as f:
        f.write(syso)
    print("sizes:", [s for s, _ in images], "ico:", len(ico), "syso:", len(syso))
