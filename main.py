#!/usr/bin/env python3
"""One Image: The Cat Is Innocent.

Draws a serene orange cat sitting bolt upright, eyes closed, paws folded
neatly, halo overhead -- beside an empty fish plate. The only problem:
a large pink salmon tail is sticking out from underneath the cat, where
the fish from the plate is being sat on. Pure stdlib: a small scanline
rasterizer at 2x supersampling plus a hand-rolled PNG encoder.
"""

import math
import os
import struct
import zlib

W = H = 1024
SS = 2                      # supersample factor for smooth edges
SW, SH = W * SS, H * SS
canvas = bytearray(SW * SH * 3)


def hx(s):
    return (int(s[1:3], 16), int(s[3:5], 16), int(s[5:7], 16))


def put_row(y, x0, x1, rgb):
    """Fill pixels [x0, x1) on supersampled row y with rgb."""
    if y < 0 or y >= SH:
        return
    x0 = max(0, int(x0))
    x1 = min(SW, int(x1))
    if x1 <= x0:
        return
    i = (y * SW + x0) * 3
    canvas[i:i + (x1 - x0) * 3] = bytes(rgb) * (x1 - x0)


def rect(x, y, w, h, rgb):
    for yy in range(int(y * SS), int((y + h) * SS)):
        put_row(yy, x * SS, (x + w) * SS, rgb)


def ellipse(cx, cy, rx, ry, rgb):
    for yy in range(int((cy - ry) * SS), int((cy + ry) * SS) + 1):
        t = ((yy + 0.5) / SS - cy) / ry
        if abs(t) >= 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        put_row(yy, (cx - dx) * SS, (cx + dx) * SS, rgb)


def polygon(points, rgb):
    ys = [p[1] for p in points]
    n = len(points)
    for yy in range(int(min(ys) * SS), int(max(ys) * SS) + 1):
        y = (yy + 0.5) / SS
        xs = []
        for i in range(n):
            x1, y1 = points[i]
            x2, y2 = points[(i + 1) % n]
            if (y1 <= y < y2) or (y2 <= y < y1):
                xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            put_row(yy, xs[i] * SS, xs[i + 1] * SS, rgb)


def disc(cx, cy, r, rgb):
    ellipse(cx, cy, r, r, rgb)


def rot_ellipse(cx, cy, rx, ry, deg, rgb):
    """Ellipse rotated by deg degrees, drawn as a fine polygon."""
    a = math.radians(deg)
    pts = []
    for i in range(72):
        t = 2 * math.pi * i / 72
        ex, ey = rx * math.cos(t), ry * math.sin(t)
        pts.append((cx + ex * math.cos(a) - ey * math.sin(a),
                    cy + ex * math.sin(a) + ey * math.cos(a)))
    polygon(pts, rgb)


def thick_line(x1, y1, x2, y2, width, rgb):
    """Capsule: stamp discs along the segment."""
    dist = math.hypot(x2 - x1, y2 - y1)
    steps = max(2, int(dist * SS))
    for i in range(steps + 1):
        t = i / steps
        disc(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, width / 2, rgb)


def arc(cx, cy, rx, ry, a0, a1, width, rgb):
    """Elliptical arc stroke, angles in degrees (0 = right, CCW positive
    in math coords; screen y is flipped, so we negate the sine)."""
    steps = max(8, int(abs(a1 - a0) * 2))
    prev = None
    for i in range(steps + 1):
        a = math.radians(a0 + (a1 - a0) * i / steps)
        p = (cx + rx * math.cos(a), cy - ry * math.sin(a))
        if prev:
            thick_line(prev[0], prev[1], p[0], p[1], width, rgb)
        prev = p


# ---------------------------------------------------------------- palette
WALL   = hx("#1e5568")   # deep teal wall
WALL_D = hx("#184655")
FLOOR  = hx("#12333f")
RUG    = hx("#e9b44c")   # warm mustard rug
RUG_D  = hx("#d69c33")
CAT    = hx("#f6a13c")   # orange cat
CAT_D  = hx("#dd7f1f")   # stripes / shading
CREAM  = hx("#fff0d4")
PINK   = hx("#ff9db0")
NOSE   = hx("#e85d75")
INK    = hx("#3a2415")
HALO   = hx("#ffd94d")
PLATE  = hx("#f7fafc")
PLATE_D = hx("#c3d2dd")
GHOST  = hx("#d7e4ec")   # barely-there outline of the fish that was here
SALMON = hx("#ff6b81")   # the evidence
SALMON_D = hx("#e0445f")
SALMON_L = hx("#ffa3b1")


def draw():
    # ---- room: wall, floor band, rug
    rect(0, 0, W, H, WALL)
    rect(0, 760, W, H - 760, FLOOR)
    rect(0, 748, W, 14, WALL_D)
    ellipse(512, 872, 470, 118, RUG_D)
    ellipse(512, 862, 470, 118, RUG)
    ellipse(512, 862, 388, 90, RUG_D)
    ellipse(512, 862, 372, 84, RUG)

    # soft spotlight behind the cat
    ellipse(430, 470, 330, 380, hx("#256a80"))

    # ---- empty plate (right), with the ghost of the fish
    ellipse(848, 806, 146, 46, hx("#0d2831"))          # shadow
    ellipse(848, 796, 146, 48, PLATE_D)
    ellipse(848, 788, 146, 48, PLATE)
    ellipse(848, 788, 106, 34, PLATE_D)
    ellipse(848, 786, 102, 32, hx("#eef4f8"))
    # faint fish silhouette where the salmon used to lie
    ellipse(836, 786, 58, 15, GHOST)
    polygon([(888, 786), (920, 770), (920, 802)], GHOST)
    disc(796, 782, 4, PLATE)

    # ---- THE EVIDENCE: a whole salmon poking out from under the cat.
    # Drawn before the cat so the fish's head end disappears beneath the
    # body; the fat pink body and forked tail stick far out to the right.
    # forked tail fin with curved lobes (drawn first, body overlaps base)
    polygon([(762, 812), (832, 718), (874, 696), (862, 788),
             (836, 844), (864, 900), (878, 992), (836, 970),
             (764, 878)], SALMON)
    polygon([(778, 824), (834, 754), (856, 740), (846, 804),
             (824, 844), (848, 886), (856, 948), (832, 934),
             (780, 868)], SALMON_L)
    for (x2, y2) in [(860, 718), (842, 802), (824, 844),
                     (846, 890), (862, 968)]:
        thick_line(776, 846, x2, y2, 7, SALMON_D)
    # fat body sliding out from under the haunch
    rot_ellipse(656, 850, 172, 70, -6, SALMON)
    rot_ellipse(666, 872, 154, 46, -6, SALMON_L)   # pale belly
    # little side fin
    polygon([(688, 874), (746, 910), (700, 924), (668, 896)], SALMON_D)
    # scale arcs along the flank
    for (sx, sy) in [(622, 826), (668, 820), (714, 818),
                     (646, 856), (692, 852)]:
        arc(sx, sy, 21, 15, 195, 345, 6, SALMON_D)

    # ---- cat shadow
    ellipse(420, 886, 250, 46, hx("#c98f2b"))

    # ---- tail curling primly around the left side
    arc(420, 800, 238, 96, 150, 262, 52, CAT)
    arc(420, 800, 238, 96, 168, 196, 52, CAT_D)   # tail stripe
    arc(420, 800, 238, 96, 214, 240, 52, CAT_D)   # tail stripe

    # ---- body: upright pear
    ellipse(420, 660, 196, 238, CAT)
    ellipse(420, 720, 150, 168, CAT)
    # cream belly
    ellipse(420, 716, 104, 150, CREAM)
    # haunches
    ellipse(268, 806, 92, 84, CAT)
    ellipse(572, 806, 92, 84, CAT)
    # back stripes peeking at the sides
    for (x, y) in [(252, 620), (244, 686), (588, 620), (596, 686)]:
        thick_line(x - 26, y, x + 26, y + 10, 15, CAT_D)

    # ---- front legs, perfectly parallel, paws together like an angel
    for cx in (382, 458):
        ellipse(cx, 742, 34, 118, CAT)
        ellipse(cx, 852, 40, 26, CAT)            # paw
        thick_line(cx - 12, 838, cx - 12, 862, 5, CAT_D)  # toe lines
        thick_line(cx + 12, 838, cx + 12, 862, 5, CAT_D)

    # ---- head
    # ears
    polygon([(286, 330), (306, 168), (408, 262)], CAT)
    polygon([(554, 330), (534, 168), (432, 262)], CAT)
    polygon([(312, 300), (324, 212), (382, 268)], PINK)
    polygon([(528, 300), (516, 212), (458, 268)], PINK)
    ellipse(420, 368, 168, 146, CAT)
    # forehead stripes
    for dx in (-52, 0, 52):
        thick_line(420 + dx, 238, 420 + dx, 292, 15, CAT_D)
    # cheek stripes
    thick_line(268, 392, 318, 402, 13, CAT_D)
    thick_line(572, 392, 522, 402, 13, CAT_D)
    # cream muzzle
    ellipse(420, 446, 92, 62, CREAM)

    # closed, beatific eyes (downward arcs)
    arc(352, 372, 34, 26, 195, 345, 11, INK)
    arc(488, 372, 34, 26, 195, 345, 11, INK)
    # serene brows
    arc(352, 330, 30, 18, 30, 150, 7, CAT_D)
    arc(488, 330, 30, 18, 30, 150, 7, CAT_D)
    # nose + tiny contented mouth
    polygon([(402, 428), (438, 428), (420, 450)], NOSE)
    arc(402, 452, 18, 14, 180, 330, 7, INK)
    arc(438, 452, 18, 14, 210, 360, 7, INK)
    # blush
    ellipse(306, 440, 30, 17, PINK)
    ellipse(534, 440, 30, 17, PINK)
    # whiskers, perfectly tidy
    for sgn in (-1, 1):
        for dy, tilt in ((-16, -14), (2, 0), (20, 14)):
            thick_line(420 + sgn * 78, 438 + dy,
                       420 + sgn * 196, 438 + dy + tilt, 6, CREAM)

    # ---- halo, floating at a saintly tilt
    arc(420, 128, 104, 30, 0, 360, 17, HALO)
    arc(420, 128, 104, 30, 200, 320, 17, hx("#f2b93b"))


def downsample():
    """Box-downsample the supersampled canvas to W x H RGB bytes."""
    out = bytearray(W * H * 3)
    n = SS * SS
    for y in range(H):
        for x in range(W):
            r = g = b = 0
            for dy in range(SS):
                base = ((y * SS + dy) * SW + x * SS) * 3
                for dx in range(SS):
                    i = base + dx * 3
                    r += canvas[i]
                    g += canvas[i + 1]
                    b += canvas[i + 2]
            o = (y * W + x) * 3
            out[o] = r // n
            out[o + 1] = g // n
            out[o + 2] = b // n
    return bytes(out)


def write_png(path, rgb):
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)  # filter: none
        raw += rgb[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    draw()
    rgb = downsample()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    size = write_png(path, rgb)
    print(f"wrote {path}: {W}x{H}, {size} bytes")


if __name__ == "__main__":
    main()
