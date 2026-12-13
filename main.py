#!/usr/bin/env python3
"""One Image: The Cat Is Innocent.

A prim orange cat sits beside a raided birthday cake, eyes closed in
perfect serenity, while a trail of frosting pawprints leads straight
from the cake to its paws. Pure Python stdlib; renders a deterministic
1024x1024 PNG with a hand-rolled rasterizer (2x supersampled).
"""

import math
import os
import struct
import zlib

SS = 2                 # supersampling factor
SIZE = 1024            # final image size
W = H = SIZE * SS      # canvas size
buf = bytearray(W * H * 3)


def C(hexstr):
    h = hexstr.lstrip("#")
    return bytes((int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)))


def lerp_color(a, b, t):
    return bytes(round(a[i] + (b[i] - a[i]) * t) for i in range(3))


def span(y, x0, x1, col):
    """Fill horizontal run [x0, x1) on row y (canvas coords)."""
    if y < 0 or y >= H:
        return
    x0 = max(0, int(x0))
    x1 = min(W, int(x1))
    if x1 <= x0:
        return
    start = (y * W + x0) * 3
    buf[start:start + (x1 - x0) * 3] = col * (x1 - x0)


def rect(x, y, w, h, col):
    for yy in range(int(y * SS), int((y + h) * SS)):
        span(yy, x * SS, (x + w) * SS, col)


def ellipse(cx, cy, rx, ry, col):
    y0, y1 = int((cy - ry) * SS), int((cy + ry) * SS)
    for yy in range(y0, y1 + 1):
        dy = ((yy + 0.5) / SS - cy) / ry
        if abs(dy) >= 1:
            continue
        dx = rx * math.sqrt(1 - dy * dy)
        span(yy, (cx - dx) * SS, (cx + dx) * SS, col)


def circle(cx, cy, r, col):
    ellipse(cx, cy, r, r, col)


def poly(points, col):
    ys = [p[1] for p in points]
    y0, y1 = int(min(ys) * SS), int(max(ys) * SS)
    n = len(points)
    for yy in range(y0, y1 + 1):
        y = (yy + 0.5) / SS
        xs = []
        for i in range(n):
            x1, y1p = points[i]
            x2, y2p = points[(i + 1) % n]
            if (y1p <= y < y2p) or (y2p <= y < y1p):
                xs.append(x1 + (y - y1p) * (x2 - x1) / (y2p - y1p))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            span(yy, xs[i] * SS, xs[i + 1] * SS, col)


def thick_line(p1, p2, width, col):
    dist = math.hypot(p2[0] - p1[0], p2[1] - p1[1])
    steps = max(2, int(dist / max(1.0, width * 0.25)))
    for i in range(steps + 1):
        t = i / steps
        circle(p1[0] + (p2[0] - p1[0]) * t,
               p1[1] + (p2[1] - p1[1]) * t, width / 2, col)


def arc(cx, cy, rx, ry, a0, a1, width, col):
    steps = max(8, int(abs(a1 - a0) * max(rx, ry) / 4))
    prev = None
    for i in range(steps + 1):
        a = a0 + (a1 - a0) * i / steps
        p = (cx + rx * math.cos(a), cy + ry * math.sin(a))
        if prev is not None:
            thick_line(prev, p, width, col)
        prev = p


def rounded_rect(x, y, w, h, r, col):
    rect(x + r, y, w - 2 * r, h, col)
    rect(x, y + r, w, h - 2 * r, col)
    for cx, cy in ((x + r, y + r), (x + w - r, y + r),
                   (x + r, y + h - r), (x + w - r, y + h - r)):
        circle(cx, cy, r, col)


def rellipse(cx, cy, rx, ry, angle, col):
    """Filled ellipse rotated by angle (radians), scanline by quadratic."""
    ca, sa = math.cos(angle), math.sin(angle)
    ext = math.hypot(rx, ry)
    for yy in range(int((cy - ext) * SS), int((cy + ext) * SS) + 1):
        dy = (yy + 0.5) / SS - cy
        # u = dx*ca + dy*sa, v = -dx*sa + dy*ca; (u/rx)^2 + (v/ry)^2 = 1
        a = (ca / rx) ** 2 + (sa / ry) ** 2
        b = 2 * dy * sa * ca * (1 / rx ** 2 - 1 / ry ** 2)
        c = (dy * sa / rx) ** 2 + (dy * ca / ry) ** 2 - 1
        disc = b * b - 4 * a * c
        if disc < 0:
            continue
        root = math.sqrt(disc)
        span(yy, (cx + (-b - root) / (2 * a)) * SS,
             (cx + (-b + root) / (2 * a)) * SS, col)


def pawprint(cx, cy, size, angle, col):
    """One frosting pawprint: one pad plus four separated toe beans."""
    ca, sa = math.cos(angle), math.sin(angle)

    def rot(dx, dy):
        return cx + dx * ca - dy * sa, cy + dx * sa + dy * ca

    px, py = rot(0, size * 0.14)
    rellipse(px, py, 0.32 * size, 0.24 * size, angle, col)
    for dx, dy in ((-0.44, -0.16), (-0.15, -0.30), (0.15, -0.30),
                   (0.44, -0.16)):
        qx, qy = rot(dx * size, dy * size)
        rellipse(qx, qy, 0.12 * size, 0.16 * size, angle, col)


# ---------------------------------------------------------------- palette
WALL_TOP, WALL_BOT = C("#155e63"), C("#2b8a84")
FLOOR_TOP, FLOOR_BOT = C("#8a5a3b"), C("#6e452a")
PLANK = C("#5d3a22")
BUNTING = [C("#ff7d9c"), C("#ffd166"), C("#fff3d6"), C("#7fd1c0")]
CAT = C("#f59a3c")
CAT_DARK = C("#d97a24")
CAT_DEEP = C("#b95f14")
CREAM = C("#fff1dc")
INK = C("#3a2415")
PINK = C("#ff8fab")
PINK_DEEP = C("#f2668b")
FROST = C("#fff7ea")
SPONGE = C("#ffd98a")
CHERRY = C("#d62839")
GOLD = C("#ffd166")
SHADOW = C("#54331d")
BLUSH = C("#ffb08a")


def draw():
    # ---- room: teal wall, wooden floor --------------------------------
    for yy in range(H):
        y = yy / SS
        if y < 706:
            col = lerp_color(WALL_TOP, WALL_BOT, y / 706)
        else:
            col = lerp_color(FLOOR_TOP, FLOOR_BOT, (y - 706) / 318)
        span(yy, 0, W, col)
    rect(0, 692, 1024, 16, C("#0f4a4e"))            # baseboard
    for i, fx in enumerate(range(-200, 1300, 190)):  # floor planks
        thick_line((fx, 1024), (fx + 130, 708), 5, PLANK)

    # ---- birthday bunting across the top ------------------------------
    for seg in range(3):
        x0 = seg * 341
        pts = []
        for i in range(21):
            t = i / 20
            pts.append((x0 + 341 * t, 18 + 66 * math.sin(math.pi * t)))
        for a, b in zip(pts, pts[1:]):
            thick_line(a, b, 4, C("#0f4a4e"))
        for i in range(4):
            t = (i + 0.5) / 4
            fx = x0 + 341 * t
            fy = 18 + 66 * math.sin(math.pi * t)
            poly([(fx - 27, fy), (fx + 27, fy), (fx, fy + 62)],
                 BUNTING[(seg * 6 + i) % len(BUNTING)])

    # ---- soft shadows --------------------------------------------------
    ellipse(265, 842, 215, 34, SHADOW)
    ellipse(712, 908, 262, 26, SHADOW)

    # ---- the raided birthday cake (left, on the floor) ----------------
    ellipse(262, 822, 205, 36, C("#e8eef2"))        # plate
    ellipse(262, 814, 205, 36, C("#ffffff"))
    rounded_rect(108, 656, 308, 148, 26, PINK_DEEP)  # bottom layer
    rounded_rect(108, 656, 308, 40, 20, FROST)       # frosting band
    for dx in range(128, 410, 34):                   # drips
        ellipse(dx, 694 + (dx * 7) % 20, 13, 22, FROST)
    rounded_rect(140, 540, 244, 132, 24, PINK)       # top layer
    rounded_rect(140, 540, 244, 44, 22, FROST)
    for dx in range(160, 380, 32):
        ellipse(dx, 580 + (dx * 5) % 18, 11, 19, FROST)
    # sprinkles on the surviving frosting
    for i, (sx, sy) in enumerate(((175, 560), (215, 552), (255, 562),
                                  (150, 640), (200, 760), (300, 742),
                                  (160, 730), (350, 770))):
        thick_line((sx, sy), (sx + 13, sy + 6), 6, BUNTING[i % 4])
    # cherries that survived
    for cx, cy in ((185, 534), (250, 528)):
        circle(cx, cy, 17, CHERRY)
        circle(cx - 6, cy - 6, 5, C("#ff8fa3"))
        thick_line((cx, cy - 14), (cx + 8, cy - 30), 4, C("#5d3a22"))
    # candles: two standing, one knocked sideways
    for cx, tilt in ((205, 0), (268, 0)):
        rounded_rect(cx - 9, 452, 18, 76, 6, C("#7fd1c0"))
        for sy in range(462, 522, 18):
            thick_line((cx - 9, sy), (cx + 9, sy + 8), 6, FROST)
        ellipse(cx, 434, 10, 17, C("#ffb703"))
        ellipse(cx, 440, 5, 9, C("#fff3d6"))
    # (the third candle is simply gone -- evidence, presumably eaten)

    # THE GOUGE: a huge clawed-out chunk carved INTO the side facing
    # the cat -- exposed sponge inside the cake's own silhouette, a
    # torn frosting rim, and three claw grooves raking down it.
    # irregular scalloped scoop of exposed sponge
    for gx, gy, gr in ((318, 580, 42), (346, 612, 40), (312, 634, 36),
                       (342, 562, 30)):
        circle(gx, gy, gr, SPONGE)
    for gx, gy, gr in ((312, 576, 28), (338, 606, 26)):
        circle(gx, gy, gr, C("#ffe7b0"))
    # three short claw scratches raked through the sponge
    for x0, y0, x1, y1 in ((298, 572, 326, 618), (324, 562, 352, 608),
                           (350, 578, 372, 618)):
        thick_line((x0, y0), (x1, y1), 11, C("#e8a94e"))
        thick_line((x0, y0), (x1, y1), 5, C("#c97f2e"))
    for bx, by, br in ((282, 552, 15), (276, 598, 13), (284, 644, 14),
                       (304, 538, 13)):
        circle(bx, by, br, FROST)                    # torn frosting rim
    # a torn-off frosting slab slumped at the cake's base
    ellipse(424, 812, 42, 18, FROST)
    ellipse(408, 800, 28, 15, FROST)
    circle(458, 822, 12, FROST)
    # pink crumbs scattered toward the cat
    for cx, cy, r in ((452, 764, 9), (486, 796, 7), (430, 838, 8),
                      (505, 838, 6), (468, 726, 6)):
        circle(cx, cy, r, PINK_DEEP)

    # ---- the cat: prim, upright, blameless ----------------------------
    cx = 712
    # haunches and torso
    ellipse(cx, 815, 252, 106, CAT)
    ellipse(cx, 648, 188, 238, CAT)
    ellipse(cx, 692, 118, 178, CREAM)               # chest / belly
    # tail curled neatly around the front of the haunches
    arc(cx, 828, 240, 72, math.radians(172), math.radians(8), 48, CAT_DARK)
    for a_deg in (148, 118, 62, 32):
        a = math.radians(a_deg)
        tx, ty = cx + 240 * math.cos(a), 828 + 72 * math.sin(a)
        thick_line((tx - 5, ty - 18), (tx + 5, ty + 18), 14, CAT_DEEP)
    circle(cx - 238, 828 + 72 * math.sin(math.radians(172)), 15, CREAM)
    # side stripes
    for sy in (560, 626, 692):
        arc(cx - 168, sy, 44, 26, -1.1, 1.1, 15, CAT_DARK)
        arc(cx + 168, sy, 44, 26, math.pi - 1.1, math.pi + 1.1, 15,
            CAT_DARK)
    # front legs pressed together like a statue, paws side by side
    rounded_rect(cx - 74, 606, 66, 292, 30, CAT)
    rounded_rect(cx + 8, 606, 66, 292, 30, CAT)
    thick_line((cx, 640), (cx, 876), 7, CAT_DEEP)   # seam between legs
    ellipse(cx - 41, 896, 50, 33, CAT_DEEP)          # paw outlines
    ellipse(cx + 41, 896, 50, 33, CAT_DEEP)
    ellipse(cx - 41, 894, 45, 29, CAT)
    ellipse(cx + 41, 894, 45, 29, CAT)
    for px in (cx - 41, cx + 41):                   # toe lines
        for off in (-16, 0, 16):
            thick_line((px + off, 884), (px + off, 902), 5, CAT_DEEP)
    # frosting still coating the left paw (the smoking gun's twin)
    ellipse(cx - 52, 892, 28, 19, FROST)
    circle(cx - 76, 904, 11, FROST)

    # ears
    poly([(cx - 148, 316), (cx - 168, 150), (cx - 34, 226)], CAT)
    poly([(cx + 148, 316), (cx + 168, 150), (cx + 34, 226)], CAT)
    poly([(cx - 132, 288), (cx - 144, 190), (cx - 62, 238)], PINK)
    poly([(cx + 132, 288), (cx + 144, 190), (cx + 62, 238)], PINK)
    # head
    ellipse(cx, 348, 172, 156, CAT)
    ellipse(cx, 408, 104, 78, CREAM)                # muzzle
    # forehead stripes
    for off in (-52, 0, 52):
        thick_line((cx + off, 212), (cx + off, 258), 15, CAT_DARK)
    for sx, sy in ((cx - 150, 360), (cx + 150, 360)):
        thick_line((sx, sy - 26), (sx + (18 if sx < cx else -18), sy + 8),
                   13, CAT_DARK)
    # halo of innocence, floating above
    arc(cx, 138, 86, 24, 0, 2 * math.pi, 15, GOLD)
    # serene closed eyes: total innocence
    arc(cx - 72, 340, 40, 30, math.radians(15), math.radians(165), 11, INK)
    arc(cx + 72, 340, 40, 30, math.radians(15), math.radians(165), 11, INK)
    # nose and tiny smug mouth
    poly([(cx - 17, 398), (cx + 17, 398), (cx, 420)], PINK_DEEP)
    arc(cx - 20, 424, 20, 15, math.radians(10), math.radians(150), 7, INK)
    arc(cx + 20, 424, 20, 15, math.radians(30), math.radians(170), 7, INK)
    # blush
    ellipse(cx - 122, 414, 30, 17, BLUSH)
    ellipse(cx + 122, 414, 30, 17, BLUSH)
    # whiskers
    for i, dy in enumerate((-14, 4, 22)):
        thick_line((cx - 88, 404 + dy), (cx - 212, 386 + dy * 2), 5, CREAM)
        thick_line((cx + 88, 404 + dy), (cx + 212, 386 + dy * 2), 5, CREAM)
    # frosting smear on the cheek facing the cake, still on the whiskers
    ellipse(cx - 108, 424, 32, 23, FROST)
    circle(cx - 134, 434, 15, FROST)
    circle(cx - 88, 442, 13, FROST)
    circle(cx - 146, 412, 10, FROST)
    thick_line((cx - 88, 404), (cx - 212, 404), 5, CREAM)  # whisker redraw

    # ---- THE CLUE: frosting pawprints across the floor, cake -> cat --
    # Three big upright prints on the brown boards, alternating tilt,
    # marching from the cake plate to the cat's frosting-coated paw.
    trail = ((372, 926, 78, -0.32), (488, 956, 84, 0.28),
             (600, 956, 88, -0.22))
    for px, py, size, ang in trail:
        pawprint(px + 4, py + 6, size, ang, SHADOW)  # soft shadow
        pawprint(px, py, size, ang, FROST)


def downsample():
    """Box-downsample the supersampled canvas to SIZE x SIZE RGB rows."""
    rows = []
    stride = W * 3
    for y in range(SIZE):
        top = (2 * y) * stride
        bot = top + stride
        row = bytearray(SIZE * 3)
        for x in range(SIZE):
            i = x * 6
            o = x * 3
            for ch in range(3):
                row[o + ch] = (buf[top + i + ch] + buf[top + i + 3 + ch] +
                               buf[bot + i + ch] +
                               buf[bot + i + 3 + ch] + 2) // 4
        rows.append(bytes(row))
    return rows


def write_png(path, rows):
    raw = b"".join(b"\x00" + r for r in rows)

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data +
                struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n" +
           chunk(b"IHDR", struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2, 0, 0, 0)) +
           chunk(b"IDAT", zlib.compress(raw, 9)) +
           chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)


def main():
    draw()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.makedirs(out_dir, exist_ok=True)
    write_png(os.path.join(out_dir, "entry.png"), downsample())


if __name__ == "__main__":
    main()
