#!/usr/bin/env python3
"""GLOW & DRIFT No. 3 - a jellyfish lamp shop.

Pure-stdlib procedural illustration, 600x800 portrait.
The building is a giant glowing jellyfish: its bell is the roof,
its tentacles are the pillars, and the shop windows are stocked
with little jellyfish lamps. Rendered at 2x and downscaled for
clean edges, then written as a PNG with zlib/struct only.
"""
import math
import os
import struct
import sys
import zlib

SS = 2                      # supersample factor
W, H = 600 * SS, 800 * SS   # internal canvas
PX = bytearray(W * H * 3)


def clamp(v, lo=0, hi=255):
    return lo if v < lo else hi if v > hi else int(v)


def lerp(a, b, t):
    return tuple(clamp(a[i] + (b[i] - a[i]) * t) for i in range(3))


def hspan(y, x0, x1, color, alpha=1.0):
    """Fill one horizontal span in 600x800 coordinates."""
    yi = int(round(y * SS))
    if yi < 0 or yi >= H:
        return
    xa = max(0, int(round(x0 * SS)))
    xb = min(W - 1, int(round(x1 * SS)))
    if xb < xa:
        return
    r, g, b = color
    base = yi * W * 3
    if alpha >= 0.999:
        row = bytes((r, g, b)) * (xb - xa + 1)
        PX[base + xa * 3: base + (xb + 1) * 3] = row
    else:
        ia = 1.0 - alpha
        for x in range(xa, xb + 1):
            i = base + x * 3
            PX[i] = clamp(PX[i] * ia + r * alpha)
            PX[i + 1] = clamp(PX[i + 1] * ia + g * alpha)
            PX[i + 2] = clamp(PX[i + 2] * ia + b * alpha)


def rect(x0, y0, x1, y1, color, alpha=1.0):
    y = y0
    while y <= y1:
        hspan(y, x0, x1, color, alpha)
        y += 1.0 / SS


def grad_rect(x0, y0, x1, y1, top, bottom):
    steps = max(1, int((y1 - y0) * SS))
    for i in range(steps + 1):
        t = i / steps
        hspan(y0 + (y1 - y0) * t, x0, x1, lerp(top, bottom, t))


def ellipse(cx, cy, rx, ry, color, alpha=1.0, y_top=None, y_bot=None,
            grad=None):
    """Filled ellipse, optionally clipped and/or vertically graded."""
    y0 = cy - ry if y_top is None else max(cy - ry, y_top)
    y1 = cy + ry if y_bot is None else min(cy + ry, y_bot)
    steps = max(1, int((y1 - y0) * SS))
    for i in range(steps + 1):
        y = y0 + (y1 - y0) * i / steps
        k = 1.0 - ((y - cy) / ry) ** 2
        if k < 0:
            continue
        dx = rx * math.sqrt(k)
        c = color
        if grad is not None:
            c = lerp(grad[0], grad[1], (y - (cy - ry)) / (2 * ry))
        hspan(y, cx - dx, cx + dx, c, alpha)


def circle(cx, cy, r, color, alpha=1.0):
    ellipse(cx, cy, r, r, color, alpha)


def rrect(x0, y0, x1, y1, rad, color, alpha=1.0, grad=None):
    steps = max(1, int((y1 - y0) * SS))
    for i in range(steps + 1):
        y = y0 + (y1 - y0) * i / steps
        inset = 0.0
        for cy in (y0 + rad, y1 - rad):
            dy = abs(y - cy)
            if (y < y0 + rad or y > y1 - rad) and dy < rad:
                inset = rad - math.sqrt(max(0.0, rad * rad - dy * dy))
        c = color if grad is None else lerp(grad[0], grad[1],
                                            (y - y0) / (y1 - y0))
        hspan(y, x0 + inset, x1 - inset, c, alpha)


def polygon(points, color, alpha=1.0):
    ys = [p[1] for p in points]
    y0, y1 = min(ys), max(ys)
    steps = max(1, int((y1 - y0) * SS))
    n = len(points)
    for i in range(steps + 1):
        y = y0 + (y1 - y0) * i / steps
        xs = []
        for j in range(n):
            ax, ay = points[j]
            bx, by = points[(j + 1) % n]
            if (ay <= y < by) or (by <= y < ay):
                xs.append(ax + (bx - ax) * (y - ay) / (by - ay))
        xs.sort()
        for k in range(0, len(xs) - 1, 2):
            hspan(y, xs[k], xs[k + 1], color, alpha)


def thick_line(ax, ay, bx, by, width, color, alpha=1.0):
    dist = math.hypot(bx - ax, by - ay)
    steps = max(1, int(dist * SS * 1.5))
    for i in range(steps + 1):
        t = i / steps
        circle(ax + (bx - ax) * t, ay + (by - ay) * t,
               width / 2.0, color, alpha)


def polyline(points, width, color, alpha=1.0, closed=False):
    pts = list(points) + ([points[0]] if closed else [])
    for a, b in zip(pts, pts[1:]):
        thick_line(a[0], a[1], b[0], b[1], width, color, alpha)


def arc(cx, cy, rx, ry, a0, a1, width, color, alpha=1.0):
    steps = max(8, int(abs(a1 - a0) * max(rx, ry) * SS / 3))
    prev = None
    for i in range(steps + 1):
        a = a0 + (a1 - a0) * i / steps
        p = (cx + rx * math.cos(a), cy + ry * math.sin(a))
        if prev is not None:
            thick_line(prev[0], prev[1], p[0], p[1], width, color, alpha)
        prev = p


# ---------------------------------------------------------------- font
# Neon-tube stroke glyphs on a 4x6 grid.
GLYPHS = {
    'G': [[(4, 1), (2.8, 0), (1.2, 0), (0, 1.5), (0, 4.5), (1.2, 6),
           (3, 6), (4, 5), (4, 3.4), (2.4, 3.4)]],
    'L': [[(0, 0), (0, 6), (4, 6)]],
    'O': [[(1.2, 0), (2.8, 0), (4, 1.4), (4, 4.6), (2.8, 6), (1.2, 6),
           (0, 4.6), (0, 1.4), (1.2, 0)]],
    'W': [[(0, 0), (0.8, 6), (2, 2.2), (3.2, 6), (4, 0)]],
    '&': [[(3.8, 6), (1.2, 3.4), (0.7, 1.5), (1.7, 0), (3, 0.5),
           (3.1, 2), (0.2, 5), (1, 6), (2.4, 5.5), (4, 3.6)]],
    'D': [[(0, 6), (0, 0), (2.2, 0), (4, 1.6), (4, 4.4), (2.2, 6),
           (0, 6)]],
    'R': [[(0, 6), (0, 0), (2.6, 0), (4, 1), (3.6, 2.6), (2.4, 3.2),
           (0, 3.2)], [(2.2, 3.2), (4, 6)]],
    'I': [[(2, 0), (2, 6)], [(0.6, 0), (3.4, 0)], [(0.6, 6), (3.4, 6)]],
    'F': [[(4, 0), (0, 0), (0, 6)], [(0, 3), (3.2, 3)]],
    'T': [[(0, 0), (4, 0)], [(2, 0), (2, 6)]],
    'J': [[(4, 0), (4, 4.6), (3, 6), (1, 6), (0, 4.8)]],
    'E': [[(4, 0), (0, 0), (0, 6), (4, 6)], [(0, 3), (3.2, 3)]],
    'Y': [[(0, 0), (2, 2.6), (4, 0)], [(2, 2.6), (2, 6)]],
    'S': [[(4, 1), (2.8, 0), (1.2, 0), (0, 1.2), (0.6, 2.8), (3.4, 3.4),
           (4, 4.8), (2.8, 6), (1, 6), (0, 5)]],
    'H': [[(0, 0), (0, 6)], [(4, 0), (4, 6)], [(0, 3), (4, 3)]],
    'A': [[(0, 6), (2, 0), (4, 6)], [(0.9, 4), (3.1, 4)]],
    'M': [[(0, 6), (0, 0), (2, 3), (4, 0), (4, 6)]],
    'P': [[(0, 6), (0, 0), (2.8, 0), (4, 1.2), (3.4, 2.8), (0, 3)]],
    'C': [[(4, 1.2), (2.8, 0), (1.2, 0), (0, 1.6), (0, 4.4), (1.2, 6),
           (2.8, 6), (4, 4.8)]],
    'N': [[(0, 6), (0, 0), (4, 6), (4, 0)]],
    '3': [[(0.6, 0.6), (2.6, 0), (4, 1.2), (3, 2.8), (1.4, 3)],
          [(1.4, 3), (3, 3.2), (4, 4.6), (2.8, 6), (0.8, 6), (0, 5)]],
    ' ': [],
}


def text_width(s, height, spacing):
    adv = height * 0.62 + spacing
    return adv * len(s) - spacing


def draw_text(s, cx, top, height, color, spacing=None, glow=None):
    if spacing is None:
        spacing = height * 0.22
    adv = height * 0.62 + spacing
    x = cx - text_width(s, height, spacing) / 2.0
    gw = height * 0.62
    for ch in s:
        for stroke in GLYPHS.get(ch, []):
            pts = [(x + gx / 4.0 * gw, top + gy / 6.0 * height)
                   for gx, gy in stroke]
            if glow is not None:
                polyline(pts, height * 0.34, glow, alpha=0.28)
            polyline(pts, height * 0.17, color)
            polyline(pts, height * 0.07, (255, 255, 246))
        x += adv


# ---------------------------------------------------------------- scene
INK = (34, 18, 52)
CREAM = (255, 243, 214)
GOLD = (255, 196, 86)


def sparkle(cx, cy, r, color, alpha=0.9):
    polygon([(cx, cy - r), (cx + r * 0.22, cy - r * 0.22),
             (cx + r, cy), (cx + r * 0.22, cy + r * 0.22),
             (cx, cy + r), (cx - r * 0.22, cy + r * 0.22),
             (cx - r, cy), (cx - r * 0.22, cy - r * 0.22)], color, alpha)


def mini_jelly(cx, cy, r, bell, tent):
    """A little jellyfish lamp: glowing bell + wavy tentacles."""
    circle(cx, cy, r * 1.55, bell, alpha=0.20)
    ellipse(cx, cy, r, r * 0.92, bell, y_bot=cy + r * 0.18)
    ellipse(cx - r * 0.34, cy - r * 0.38, r * 0.30, r * 0.20,
            (255, 255, 240), alpha=0.55)
    for k, off in enumerate((-0.62, -0.22, 0.22, 0.62)):
        pts = []
        for i in range(13):
            t = i / 12.0
            pts.append((cx + off * r + math.sin(t * 5.2 + k * 1.7) * r * 0.16,
                        cy + r * 0.15 + t * r * 1.25))
        polyline(pts, max(2.4, r * 0.16), tent)


def tentacle(x0, y0, y1, amp, phase, width, color):
    pts = []
    for i in range(41):
        t = i / 40.0
        pts.append((x0 + math.sin(t * 4.6 + phase) * amp * (0.35 + t),
                    y0 + (y1 - y0) * t))
    polyline(pts, width + 9, INK)
    polyline(pts, width, color)
    hi = [(x - width * 0.22, y) for x, y in pts]
    polyline(hi, width * 0.30, lerp(color, (255, 255, 255), 0.45),
             alpha=0.55)


def draw():
    # ---- sky / street backdrop
    grad_rect(0, 0, 600, 672, (17, 23, 66), (11, 78, 92))
    # moon, top right
    circle(514, 84, 34, (255, 241, 196))
    circle(500, 74, 30, (24, 34, 78))
    # stars and rising bubbles (fixed pseudo-random layout)
    seed = 1234567
    for _ in range(90):
        seed = (seed * 1103515245 + 12345) % (2 ** 31)
        x = 14 + seed % 572
        seed = (seed * 1103515245 + 12345) % (2 ** 31)
        y = 14 + seed % 600
        if 70 < x < 530 and 60 < y < 690:
            continue
        r = 1.4 + (seed % 3)
        circle(x, y, r, (210, 240, 255), alpha=0.75)
    for x, y, r in [(52, 210, 9), (38, 300, 6), (66, 392, 7),
                    (548, 250, 8), (562, 348, 6), (536, 452, 9),
                    (44, 500, 6), (560, 540, 7)]:
        arc(x, y, r, r, 0, math.tau, 2.2, (170, 235, 245), alpha=0.65)
        circle(x - r * 0.35, y - r * 0.35, r * 0.22, (255, 255, 255),
               alpha=0.8)
    sparkle(70, 120, 13, (255, 230, 160))
    sparkle(540, 168, 11, (170, 240, 255))
    sparkle(48, 612, 10, (255, 190, 220))

    # ---- pavement
    grad_rect(0, 668, 600, 800, (74, 58, 96), (38, 30, 58))
    rect(0, 668, 600, 676, (255, 196, 86))
    rect(0, 676, 600, 680, INK)
    for y, a in [(706, 0.35), (740, 0.30), (778, 0.25)]:
        rect(0, y, 600, y + 3, (20, 16, 38), alpha=a)
    for x_top, x_bot in [(60, -40), (170, 90), (300, 300),
                         (430, 510), (540, 640)]:
        thick_line(x_top, 680, x_bot, 800, 3, (20, 16, 38), alpha=0.30)
    # warm light pool + puddle reflections under the shop
    ellipse(300, 712, 238, 40, (255, 170, 90), alpha=0.20)
    ellipse(300, 752, 196, 30, (24, 60, 96), alpha=0.55)
    for i, (x, c) in enumerate([(196, (255, 120, 170)),
                                (248, (255, 196, 86)),
                                (300, (255, 150, 110)),
                                (352, (120, 230, 220)),
                                (404, (255, 120, 170))]):
        for k in range(3):
            yy = 736 + k * 12
            wob = math.sin(i * 2.1 + k * 1.6) * 7
            thick_line(x + wob - 22 + k * 4, yy, x + wob + 22 - k * 4,
                       yy, 4.5, c, alpha=0.32)

    # ---- tentacle pillars (behind the shop body)
    tentacle(112, 408, 676, 17, 0.4, 30, (255, 110, 170))
    tentacle(150, 420, 672, 13, 2.2, 24, (146, 96, 232))
    tentacle(450, 420, 672, 13, 4.0, 24, (45, 205, 200))
    tentacle(488, 408, 676, 17, 5.5, 30, (255, 146, 96))

    # ---- shop body (glass front under the bell)
    rrect(132, 496, 468, 676, 22, INK)
    rrect(140, 504, 460, 668, 17, (13, 74, 88))
    rrect(140, 504, 460, 668, 17, (20, 110, 122), alpha=0.35)
    # plinth
    rect(132, 648, 468, 676, INK)
    rect(140, 648, 460, 668, (90, 40, 104))
    for x in range(162, 460, 42):
        circle(x, 658, 4, GOLD)

    # display windows with jellyfish lamps for sale
    for wx0 in (156, 348):
        wx1 = wx0 + 96
        rrect(wx0 - 6, 518, wx1 + 6, 644, 26, INK)
        rrect(wx0, 524, wx1, 638, 21, (255, 190, 96),
              grad=((255, 226, 150), (255, 150, 84)))
        # shelf under the lower row of lamps
        rect(wx0 + 6, 624, wx1 - 6, 629, (120, 52, 70))
        mini_jelly(wx0 + 27, 558, 17, (255, 110, 170), (146, 60, 140))
        mini_jelly(wx0 + 69, 550, 20, (64, 205, 220), (30, 110, 140))
        mini_jelly(wx0 + 26, 600, 12, (168, 120, 255), (100, 70, 180))
        mini_jelly(wx0 + 72, 604, 10, (255, 150, 110), (180, 80, 60))
        # glass shine + mullions
        polygon([(wx0 + 12, 638), (wx0 + 44, 524), (wx0 + 62, 524),
                 (wx0 + 30, 638)], (255, 255, 255), alpha=0.16)
        rect(wx0 + 45, 524, wx0 + 51, 638, INK)
        rect(wx0, 578, wx1, 583, INK)

    # ---- arched door, number 3 plaque on it
    rrect(256, 512, 344, 676, 40, INK)
    rrect(263, 519, 337, 670, 34, (104, 42, 116),
          grad=((128, 54, 140), (78, 30, 96)))
    # door panels
    arc(300, 566, 24, 24, 0, math.tau, 5, GOLD)
    circle(300, 566, 21, (255, 214, 130))
    mini_jelly(300, 560, 11, (255, 110, 170), (146, 60, 140))
    rect(276, 604, 324, 609, (60, 22, 72))
    circle(326, 612, 5.5, GOLD)
    circle(326, 612, 2.2, INK)
    # big number plaque at the door
    circle(300, 640, 25, INK)
    circle(300, 640, 21.5, GOLD)
    circle(300, 640, 17.5, (22, 26, 62))
    draw_text("3", 300, 626, 28, CREAM, spacing=0, glow=(255, 170, 80))
    # step
    polygon([(248, 676), (352, 676), (366, 694), (234, 694)], (96, 78, 120))
    polygon([(248, 676), (352, 676), (366, 694), (234, 694)], INK, alpha=0.0)
    thick_line(234, 694, 366, 694, 4, INK)

    # ---- the great bell (roof)
    ellipse(300, 288, 228, 214, INK, y_bot=424)
    ellipse(300, 288, 220, 206, (255, 130, 170), y_bot=420,
            grad=((255, 112, 178), (255, 166, 92)))
    # inner bell shading: concentric arcs + spots + highlight
    for rx, ry, c, a in [(188, 176, (255, 214, 170), 0.26),
                         (152, 142, (214, 70, 140), 0.20),
                         (112, 104, (255, 226, 180), 0.24)]:
        arc(300, 292, rx, ry, math.pi * 1.04, math.pi * 1.96, 11, c,
            alpha=a)
    for x, y, r in [(196, 196, 17), (404, 188, 14), (300, 140, 12),
                    (150, 288, 12), (452, 292, 13), (238, 250, 9),
                    (368, 256, 10), (300, 330, 15)]:
        circle(x, y, r, (255, 240, 210), alpha=0.32)
    ellipse(212, 190, 66, 96, (255, 255, 255), alpha=0.16)
    ellipse(196, 168, 30, 52, (255, 255, 255), alpha=0.20)
    # lamps hanging inside the bell on cords: one grand, two
    # companions, two pendant orbs, and translucent oral-arm
    # ribbons drifting from the grand lamp down to the rim
    circle(300, 348, 92, (255, 236, 190), alpha=0.13)
    for x0, phase, c in [(268, 0.0, (255, 214, 170)),
                         (300, 1.8, (255, 170, 200)),
                         (332, 3.6, (255, 214, 170))]:
        pts = [(x0 + math.sin(t * 4.4 + phase) * 13, 306 + t * 122)
               for t in (i / 24.0 for i in range(25))]
        polyline(pts, 17, c, alpha=0.32)
    for x, y, r, c in [(214, 384, 7, (255, 226, 150)),
                       (386, 384, 7, (255, 226, 150))]:
        thick_line(x, y - 58, x, y - r, 2.4, (146, 60, 110), alpha=0.55)
        circle(x, y, r * 1.9, c, alpha=0.22)
        circle(x, y, r, c)
        circle(x - r * 0.3, y - r * 0.3, r * 0.32, (255, 255, 246))
    for x, top, bell_top in [(186, 262, 303), (414, 262, 303),
                             (300, 176, 230)]:
        thick_line(x, top, x, bell_top, 2.6, (146, 60, 110), alpha=0.6)
    mini_jelly(186, 322, 21, (168, 120, 255), (110, 70, 190))
    mini_jelly(414, 322, 21, (64, 205, 220), (30, 110, 140))
    mini_jelly(300, 262, 34, (255, 226, 150), (214, 90, 120))
    # scalloped rim with string lights
    rim_cols = [(255, 110, 170), (255, 166, 92), (64, 205, 220),
                (168, 120, 255)]
    for i, x in enumerate(range(104, 497, 32)):
        circle(x, 424, 21, INK)
        circle(x, 424, 17.5, rim_cols[i % 4])
        circle(x - 5, 417, 5, (255, 255, 240), alpha=0.65)

    # ---- fascia sign
    rrect(92, 434, 508, 512, 20, INK)
    rrect(99, 441, 501, 505, 15, (20, 24, 62),
          grad=((28, 32, 84), (16, 20, 52)))
    # gold corner screws, clear of the lettering
    for x, y in [(112, 452), (488, 452), (112, 494), (488, 494)]:
        circle(x, y, 4, GOLD)
        circle(x, y, 1.6, INK)
    draw_text("GLOW & DRIFT", 300, 446, 38, CREAM, spacing=7,
              glow=(255, 140, 170))
    draw_text("JELLYFISH LAMPS", 300, 488, 15, (140, 240, 235),
              spacing=5, glow=(60, 200, 210))

    # ---- flanking jelly-lamp posts on the pavement
    for x, bell, tent in [(66, (64, 205, 220), (30, 110, 140)),
                          (534, (255, 150, 190), (190, 70, 130))]:
        polygon([(x - 20, 690), (x + 20, 690), (x + 13, 656),
                 (x - 13, 656)], (90, 40, 104))
        thick_line(x - 20, 690, x + 20, 690, 4, INK)
        rect(x - 3, 600, x + 3, 660, INK)
        mini_jelly(x, 574, 24, bell, tent)
        ellipse(x, 700, 34, 8, (0, 0, 0), alpha=0.25)

    sparkle(96, 96, 12, (255, 230, 160))
    sparkle(508, 330, 10, (255, 200, 230))


def downscale():
    out = bytearray(600 * 800 * 3)
    for y in range(800):
        for x in range(600):
            i = (y * 600 + x) * 3
            j = ((y * SS) * W + x * SS) * 3
            for c in range(3):
                out[i + c] = (PX[j + c] + PX[j + 3 + c] +
                              PX[j + W * 3 + c] +
                              PX[j + W * 3 + 3 + c] + 2) // 4
    return bytes(out)


def write_png(path, rgb):
    raw = bytearray()
    stride = 600 * 3
    for y in range(800):
        raw.append(0)
        raw += rgb[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data +
                struct.pack(">I", zlib.crc32(tag + data) & 0xffffffff))

    png = (b"\x89PNG\r\n\x1a\n" +
           chunk(b"IHDR", struct.pack(">IIBBBBB", 600, 800, 8, 2, 0, 0, 0)) +
           chunk(b"IDAT", zlib.compress(bytes(raw), 9)) +
           chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    draw()
    rgb = downscale()
    out = sys.argv[1] if len(sys.argv) > 1 else "/output/entry.png"
    try:
        os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
        n = write_png(out, rgb)
    except OSError:
        out = "entry.png"
        n = write_png(out, rgb)
    print(f"wrote {out} 600x800 {n} bytes")


if __name__ == "__main__":
    main()
