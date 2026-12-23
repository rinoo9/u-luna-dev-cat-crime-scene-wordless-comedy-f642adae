#!/usr/bin/env python3
"""Wordless comedy: a proud cat, an overturned flowerpot, muddy paw prints.

Pure standard library rasterizer. Writes entry.png into MAKEFUN_OUTPUT_DIR
(falling back to /output). Deterministic: same bytes on every run.
"""
import math
import os
import random
import struct
import zlib

W = H = 1024
rng = random.Random(20261223)
buf = bytearray(W * H * 3)


def blend(x, y, color, alpha=1.0):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        if alpha >= 1.0:
            buf[i], buf[i + 1], buf[i + 2] = color
        elif alpha > 0.0:
            keep = 1.0 - alpha
            buf[i] = int(buf[i] * keep + color[0] * alpha)
            buf[i + 1] = int(buf[i + 1] * keep + color[1] * alpha)
            buf[i + 2] = int(buf[i + 2] * keep + color[2] * alpha)


def gradient_rect(x0, y0, x1, y1, top, bottom):
    for y in range(max(0, y0), min(H, y1)):
        t = (y - y0) / max(1, (y1 - y0 - 1))
        c = tuple(int(top[k] + (bottom[k] - top[k]) * t) for k in range(3))
        row = bytes(c) * (min(W, x1) - max(0, x0))
        start = (y * W + max(0, x0)) * 3
        buf[start:start + len(row)] = row


def ellipse(cx, cy, rx, ry, color, alpha=1.0, rot=0.0):
    reach = int(max(rx, ry)) + 2
    cos_r, sin_r = math.cos(rot), math.sin(rot)
    for y in range(int(cy) - reach, int(cy) + reach + 1):
        for x in range(int(cx) - reach, int(cx) + reach + 1):
            dx, dy = x - cx, y - cy
            u = dx * cos_r + dy * sin_r
            v = -dx * sin_r + dy * cos_r
            d = (u / rx) ** 2 + (v / ry) ** 2
            if d <= 1.0:
                edge = min(1.0, (1.0 - math.sqrt(d)) * min(rx, ry) / 2.0 + 0.5)
                blend(x, y, color, alpha * edge)


def ring(cx, cy, rx, ry, width, color, alpha=1.0, rot=0.0):
    reach = int(max(rx, ry)) + width + 2
    cos_r, sin_r = math.cos(rot), math.sin(rot)
    for y in range(int(cy) - reach, int(cy) + reach + 1):
        for x in range(int(cx) - reach, int(cx) + reach + 1):
            dx, dy = x - cx, y - cy
            u = dx * cos_r + dy * sin_r
            v = -dx * sin_r + dy * cos_r
            d = math.sqrt((u / rx) ** 2 + (v / ry) ** 2)
            band = abs(d - 1.0) * min(rx, ry)
            if band <= width:
                blend(x, y, color, alpha * min(1.0, (width - band) / 2.0 + 0.5))


def polygon(points, color, alpha=1.0):
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    for y in range(max(0, int(min(ys))), min(H, int(max(ys)) + 1)):
        nodes = []
        for i in range(len(points)):
            x1, y1 = points[i]
            x2, y2 = points[(i + 1) % len(points)]
            if (y1 <= y < y2) or (y2 <= y < y1):
                nodes.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            for x in range(max(0, int(nodes[i])), min(W, int(nodes[i + 1]) + 1)):
                blend(x, y, color, alpha)


def thick_line(x1, y1, x2, y2, width, color, alpha=1.0):
    reach = int(width) + 2
    length2 = (x2 - x1) ** 2 + (y2 - y1) ** 2 or 1.0
    for y in range(int(min(y1, y2)) - reach, int(max(y1, y2)) + reach + 1):
        for x in range(int(min(x1, x2)) - reach, int(max(x1, x2)) + reach + 1):
            t = max(0.0, min(1.0, ((x - x1) * (x2 - x1) + (y - y1) * (y2 - y1)) / length2))
            px, py = x1 + t * (x2 - x1), y1 + t * (y2 - y1)
            dist = math.hypot(x - px, y - py)
            if dist <= width:
                blend(x, y, color, alpha * min(1.0, (width - dist) / 2.0 + 0.5))


def bezier(points, width, color, alpha=1.0):
    steps = 90
    prev = None
    for s in range(steps + 1):
        t = s / steps
        mt = 1.0 - t
        x = (mt ** 3 * points[0][0] + 3 * mt * mt * t * points[1][0]
             + 3 * mt * t * t * points[2][0] + t ** 3 * points[3][0])
        y = (mt ** 3 * points[0][1] + 3 * mt * mt * t * points[1][1]
             + 3 * mt * t * t * points[2][1] + t ** 3 * points[3][1])
        if prev is not None:
            thick_line(prev[0], prev[1], x, y, width, color, alpha)
        prev = (x, y)


def leaf(cx, cy, size, rot, color):
    cos_r, sin_r = math.cos(rot), math.sin(rot)
    for y in range(int(cy - size), int(cy + size) + 1):
        for x in range(int(cx - size), int(cx + size) + 1):
            dx, dy = x - cx, y - cy
            u = dx * cos_r + dy * sin_r
            v = -dx * sin_r + dy * cos_r
            taper = 1.0 - abs(u) / size
            if abs(u) <= size and abs(v) <= size * 0.34 * taper:
                blend(x, y, color)
    thick_line(cx - size * cos_r, cy - size * sin_r,
               cx + size * cos_r, cy + size * sin_r, 2.2,
               tuple(max(0, c - 45) for c in color), 0.65)


def paw_print(cx, cy, scale, rot, color, alpha=0.92):
    ellipse(cx, cy, 17 * scale, 13 * scale, color, alpha, rot)
    cos_r, sin_r = math.cos(rot), math.sin(rot)
    for ox, oy in ((-20, -16), (-7, -23), (7, -23), (20, -16)):
        tx = cx + (ox * cos_r - oy * sin_r) * scale
        ty = cy + (ox * sin_r + oy * cos_r) * scale
        ellipse(tx, ty, 6.5 * scale, 8.5 * scale, color, alpha, rot)


def speckles(cx, cy, rx, ry, count, colors, r_lo=1.5, r_hi=5.0, alpha=0.8):
    for _ in range(count):
        ang = rng.uniform(0, math.tau)
        rad = math.sqrt(rng.uniform(0, 1))
        x, y = cx + math.cos(ang) * rad * rx, cy + math.sin(ang) * rad * ry
        r = rng.uniform(r_lo, r_hi)
        ellipse(x, y, r, r * rng.uniform(0.5, 0.9), rng.choice(colors), alpha)


# ---------------------------------------------------------------- scene
INK = (74, 44, 30)
ORANGE = (238, 145, 58)
ORANGE_D = (203, 105, 38)
ORANGE_L = (252, 183, 102)
CREAM = (255, 240, 214)
SOIL = (84, 55, 36)
SOIL_D = (58, 37, 24)

# wall and floor
gradient_rect(0, 0, W, 655, (250, 231, 199), (238, 205, 160))
for x in range(0, W, 128):
    thick_line(x, 0, x, 640, 2, (232, 196, 148), 0.55)
gradient_rect(0, 640, W, H, (176, 118, 74), (128, 80, 48))
for i, y in enumerate(range(668, H, 58)):
    thick_line(0, y, W, y + 8, 3, (104, 64, 38), 0.8)
    for x in range((i * 173) % 340, W, 340):
        thick_line(x, y, x - 26, y + 58, 3, (104, 64, 38), 0.55)
gradient_rect(0, 622, W, 652, (255, 246, 226), (226, 198, 158))
thick_line(0, 652, W, 652, 4, (150, 108, 70), 0.8)

# sun patch through an unseen window
polygon([(60, 655), (430, 655), (610, 1024), (0, 1024)], (255, 224, 150), 0.20)
polygon([(120, 655), (300, 655), (430, 1024), (180, 1024)], (255, 232, 170), 0.16)

# window on the left wall, curtain swaying from the commotion
polygon([(74, 84), (356, 84), (356, 404), (74, 404)], (120, 76, 44))
polygon([(92, 102), (338, 102), (338, 386), (92, 386)], (170, 214, 228))
ellipse(150, 164, 42, 42, (252, 220, 130))
ellipse(262, 176, 58, 26, (255, 252, 244), 0.95)
ellipse(300, 158, 40, 22, (255, 252, 244), 0.95)
polygon([(92, 386), (190, 282), (262, 386)], (120, 176, 140))
polygon([(196, 386), (286, 300), (338, 386)], (96, 154, 122))
thick_line(215, 102, 215, 386, 7, (120, 76, 44))
thick_line(92, 244, 338, 244, 7, (120, 76, 44))
polygon([(74, 84), (150, 84), (128, 404), (74, 404)], (196, 92, 84))
polygon([(356, 84), (286, 84), (322, 330), (356, 404)], (196, 92, 84))
for x in (96, 118):
    thick_line(x, 92, x - 12, 396, 5, (164, 70, 64), 0.8)
for x in (318, 338):
    thick_line(x, 92, x + 8, 360, 5, (164, 70, 64), 0.8)
polygon([(58, 404), (372, 404), (372, 428), (58, 428)], (150, 102, 64))

# crooked picture frame on the wall, with a muddy print beside it
polygon([(782, 96), (962, 128), (940, 308), (760, 276)], (120, 76, 44))
polygon([(800, 118), (942, 144), (924, 286), (782, 260)], (168, 205, 190))
ellipse(862, 196, 52, 52, (250, 214, 120))
polygon([(790, 262), (862, 176), (934, 288)], (104, 156, 118))
paw_print(448, 300, 0.9, 0.5, SOIL, 0.8)
paw_print(500, 392, 0.8, 0.9, SOIL, 0.7)

# rug
ellipse(520, 918, 470, 118, (165, 72, 58))
ellipse(520, 912, 430, 102, (188, 92, 66))
ring(520, 912, 372, 84, 7, (238, 198, 140), 0.9)
ring(520, 912, 300, 64, 5, (146, 62, 52), 0.9)
for ang in range(0, 360, 24):
    x = 520 + 335 * math.cos(math.radians(ang))
    y = 912 + 74 * math.sin(math.radians(ang))
    ellipse(x, y, 10, 6, (238, 198, 140), 0.85)

# ------------------------------------------------------ overturned pot
ellipse(268, 872, 238, 42, (90, 52, 32), 0.35)          # shadow
# spilled soil mound reaching toward the cat
ellipse(392, 858, 196, 52, SOIL)
ellipse(330, 838, 150, 48, (102, 68, 42))
ellipse(470, 872, 120, 34, SOIL_D, 0.85)
speckles(380, 850, 210, 46, 260, [SOIL_D, (124, 86, 52), (70, 46, 30)], 2, 7)
# pot body lying on its side, mouth facing right
polygon([(118, 742), (330, 700), (368, 838), (168, 884)], INK)
polygon([(128, 750), (326, 710), (360, 830), (176, 874)], (196, 96, 58))
polygon([(128, 750), (326, 710), (338, 762), (150, 800)], (222, 122, 74))
polygon([(150, 800), (338, 762), (360, 830), (176, 874)], (172, 80, 48))
ellipse(344, 770, 34, 70, INK, 1.0, -0.18)               # rim
ellipse(344, 770, 27, 61, (224, 132, 80), 1.0, -0.18)
ellipse(346, 770, 18, 48, SOIL_D, 1.0, -0.18)            # soil inside mouth
speckles(346, 770, 16, 44, 60, [SOIL, (124, 86, 52)], 2, 5)
ellipse(150, 812, 26, 66, (150, 70, 42), 1.0, 0.22)      # pot base
ring(238, 792, 96, 62, 6, (150, 70, 42), 0.55, -0.35)    # thrown-clay bands
ring(262, 784, 74, 48, 5, (232, 150, 96), 0.5, -0.35)
# broken shard
polygon([(428, 906), (486, 884), (502, 918), (452, 932)], (196, 96, 58))
polygon([(428, 906), (486, 884), (492, 902), (448, 918)], (226, 140, 92))
# the plant, sprawled out of the pot
bezier([(350, 770), (440, 720), (500, 760), (556, 716)], 7, (74, 128, 66))
bezier([(350, 786), (430, 806), (486, 846), (548, 838)], 6, (64, 114, 58))
for cx, cy, size, rot in [(452, 724, 52, -0.5), (512, 742, 58, 0.25),
                          (556, 706, 46, -0.9), (470, 824, 50, 0.6),
                          (536, 842, 54, -0.15), (410, 776, 40, 1.1),
                          (586, 782, 38, 0.9), (300, 902, 34, 0.4),
                          (612, 896, 30, -0.6)]:
    leaf(cx, cy, size, rot, (86, 152, 76))
    leaf(cx, cy, size * 0.62, rot, (116, 184, 96))
# wide flowerpot rim so the tipped pot reads instantly
ellipse(348, 768, 42, 82, INK, 1.0, -0.18)
ellipse(348, 768, 35, 73, (232, 142, 88), 1.0, -0.18)
ellipse(350, 768, 23, 56, SOIL_D, 1.0, -0.18)
speckles(350, 768, 20, 50, 70, [SOIL, (140, 98, 60)], 2, 6)
# big flopped leaves fanning up from the mouth
bezier([(350, 760), (400, 660), (470, 640), (520, 668)], 8, (74, 128, 66))
bezier([(350, 790), (420, 820), (470, 870), (520, 862)], 7, (64, 114, 58))
for cx, cy, size, rot in [(438, 648, 66, -0.45), (512, 664, 60, 0.15),
                          (392, 700, 54, -1.0), (486, 856, 58, 0.35),
                          (540, 800, 44, -0.7)]:
    leaf(cx, cy, size, rot, (82, 150, 74))
    leaf(cx, cy, size * 0.6, rot, (122, 190, 100))
# soil spilled across the rug in front, where nobody can miss it
ellipse(330, 916, 190, 40, SOIL, 0.95)
ellipse(260, 900, 120, 34, (102, 68, 42), 0.95)
speckles(330, 912, 200, 38, 300, [SOIL_D, (140, 98, 60), (70, 46, 30)], 2, 7)
for cx, cy, size, rot in [(180, 946, 36, 0.5), (420, 950, 32, -0.4),
                          (96, 902, 28, 1.0)]:
    leaf(cx, cy, size, rot, (86, 152, 76))
# muddy paw-print trail: pot -> cat
for cx, cy, rot in [(452, 914, 1.35), (512, 886, 1.1), (566, 922, 1.45),
                    (622, 892, 1.15)]:
    paw_print(cx, cy, 0.95, rot, SOIL, 0.9)
paw_print(408, 962, 1.05, 1.5, SOIL_D, 0.9)
paw_print(520, 958, 1.0, 1.25, SOIL_D, 0.85)

# ------------------------------------------------------------------ cat
ellipse(688, 922, 238, 44, (90, 52, 32), 0.38)           # shadow
# tail curled around the front, striped, cream tip
bezier([(842, 852), (920, 922), (760, 972), (596, 946)], 34, INK)
bezier([(842, 852), (920, 922), (760, 972), (596, 946)], 29, ORANGE)
for cx, cy, rot in [(884, 908, 0.9), (824, 944, 0.4), (748, 958, 0.05),
                    (672, 954, -0.25)]:
    ellipse(cx, cy, 13, 30, ORANGE_D, 0.9, rot)
ellipse(588, 944, 34, 27, CREAM, 1.0, -0.2)
# haunches and proud chest
ellipse(688, 716, 216, 238, INK)
ellipse(688, 712, 206, 228, ORANGE)
ellipse(640, 648, 168, 178, ORANGE_L, 0.75)
ellipse(764, 756, 128, 172, ORANGE_D, 0.45)
ellipse(688, 742, 118, 168, CREAM)                       # chest bib
ellipse(688, 700, 92, 128, (255, 248, 232))
speckles(688, 742, 96, 150, 90, [(246, 226, 196), (255, 252, 244)], 2, 5, 0.5)
# mud smear on the chest
ellipse(742, 812, 30, 20, SOIL, 0.85, 0.5)
ellipse(716, 832, 18, 12, SOIL_D, 0.8, -0.4)
# side stripes
for cx, cy, rot in [(520, 668, 0.7), (512, 736, 0.85), (856, 668, -0.7),
                    (864, 736, -0.85), (548, 806, 1.0), (828, 806, -1.0)]:
    ellipse(cx, cy, 15, 44, ORANGE_D, 0.85, rot)
# standing front leg (viewer right) with a muddy paw
ellipse(768, 838, 44, 104, INK)
ellipse(768, 834, 37, 97, ORANGE)
ellipse(768, 922, 52, 30, INK)
ellipse(768, 918, 45, 24, CREAM)
ellipse(744, 930, 18, 11, SOIL, 0.9)
ellipse(786, 932, 16, 10, SOIL_D, 0.85)
for dx in (-24, 0, 24):
    thick_line(768 + dx, 902, 768 + dx, 922, 3, ORANGE_D, 0.8)
# raised front leg (viewer left): paw up beside the face, pads muddy
bezier([(596, 720), (520, 700), (492, 632), (508, 566)], 40, INK)
bezier([(596, 720), (520, 700), (492, 632), (508, 566)], 34, ORANGE)
bezier([(560, 692), (516, 650), (504, 606), (510, 570)], 20, ORANGE_L, 0.8)
ellipse(512, 538, 56, 62, INK)
ellipse(512, 534, 49, 55, CREAM)
ellipse(512, 556, 27, 22, (196, 110, 96))                # main pad, mud-stained
ellipse(512, 556, 27, 22, SOIL, 0.45)
for dx, dy in ((-34, -26), (-12, -38), (12, -38), (34, -26)):
    ellipse(512 + dx, 534 + dy, 11, 14, (214, 128, 110))
    ellipse(512 + dx, 534 + dy + 4, 9, 9, SOIL, 0.55)
# ears
for sign in (-1, 1):
    base_x = 688 + sign * 118
    polygon([(base_x - sign * 66, 300), (base_x + sign * 30, 158),
             (base_x + sign * 84, 316)], INK)
    polygon([(base_x - sign * 56, 296), (base_x + sign * 28, 176),
             (base_x + sign * 72, 308)], ORANGE)
    polygon([(base_x - sign * 30, 292), (base_x + sign * 28, 206),
             (base_x + sign * 52, 300)], (244, 168, 160))
# head
ellipse(688, 402, 182, 168, INK)
ellipse(688, 396, 172, 158, ORANGE)
ellipse(640, 350, 138, 116, ORANGE_L, 0.35)
ellipse(792, 448, 92, 108, ORANGE_D, 0.4)
ellipse(596, 478, 86, 66, ORANGE_L, 0.85)                # cheeks
ellipse(780, 478, 86, 66, ORANGE_L, 0.7)
# forehead stripes
for dx, rot in ((-58, 0.25), (-20, 0.08), (20, -0.08), (58, -0.25)):
    ellipse(688 + dx, 282, 11, 40, ORANGE_D, 0.9, rot)
for sign in (-1, 1):
    ellipse(688 + sign * 158, 420, 12, 42, ORANGE_D, 0.8, sign * 1.25)
# muzzle
ellipse(688, 492, 92, 62, CREAM)
ellipse(688, 478, 70, 44, (255, 248, 232))
# mud spot on one cheek
ellipse(574, 452, 26, 18, SOIL, 0.85, 0.6)
ellipse(592, 470, 14, 10, SOIL_D, 0.8, -0.3)
# big innocent eyes, looking up at the viewer
for sign in (-1, 1):
    ex = 688 + sign * 72
    ellipse(ex, 404, 46, 54, (255, 252, 246))
    ellipse(ex, 398, 38, 47, (86, 168, 92))
    ellipse(ex, 398, 38, 47, (52, 128, 70), 0.45)
    ellipse(ex, 394, 17, 34, (26, 24, 22))
    ellipse(ex - 13, 372, 11, 14, (255, 255, 255))
    ellipse(ex + 12, 420, 6, 8, (255, 255, 255), 0.9)
    bezier([(ex - 46, 392), (ex - 20, 352), (ex + 24, 350), (ex + 46, 390)],
           6, INK)
    # raised innocent brows
    bezier([(ex - 38, 332), (ex - 12, 314), (ex + 18, 312), (ex + 40, 328)],
           5, ORANGE_D, 0.9)
# nose and tiny mouth
polygon([(668, 472), (708, 472), (688, 496)], (214, 104, 104))
ellipse(688, 476, 20, 9, (232, 132, 128))
bezier([(688, 496), (688, 512), (672, 522), (656, 516)], 4.5, INK)
bezier([(688, 496), (688, 512), (704, 522), (720, 516)], 4.5, INK)
# whiskers
for sign in (-1, 1):
    for dy, tilt in ((-14, -26), (2, -4), (18, 20)):
        thick_line(688 + sign * 58, 486 + dy, 688 + sign * 218, 486 + dy + tilt,
                   3, (255, 252, 244), 0.95)
# blush
ellipse(566, 500, 30, 16, (244, 150, 128), 0.45)
ellipse(810, 500, 30, 16, (244, 150, 128), 0.45)
# fur texture strokes
for _ in range(420):
    ang = rng.uniform(0, math.tau)
    rad = math.sqrt(rng.uniform(0.25, 1.0))
    x = 688 + math.cos(ang) * rad * 196
    y = 712 + math.sin(ang) * rad * 218
    if y < 600 or (abs(x - 688) < 122 and y > 580):
        continue
    thick_line(x, y, x + rng.uniform(-4, 4), y + rng.uniform(10, 20), 2.4,
               rng.choice([ORANGE_D, ORANGE_L]), 0.28)
# tilted halo: pure innocence
ellipse(688, 168, 118, 34, (255, 226, 130), 0.28, -0.10)
ring(688, 168, 104, 27, 10, (250, 196, 72), 1.0, -0.10)
ring(688, 168, 104, 27, 4, (255, 238, 170), 1.0, -0.10)
for dx, dy in ((-150, 120), (150, 104), (-118, 210), (128, 224)):
    cx, cy = 688 + dx, dy
    polygon([(cx, cy - 16), (cx + 5, cy - 5), (cx + 16, cy), (cx + 5, cy + 5),
             (cx, cy + 16), (cx - 5, cy + 5), (cx - 16, cy), (cx - 5, cy - 5)],
            (250, 214, 110), 0.95)

# gentle vignette + paper grain
for y in range(H):
    for x in range(W):
        d = math.hypot(x - 512, y - 500) / 760.0
        if d > 0.72:
            blend(x, y, (70, 42, 26), min(0.30, (d - 0.72) * 0.55))
for _ in range(26000):
    x, y = rng.randrange(W), rng.randrange(H)
    blend(x, y, rng.choice([(255, 248, 232), (96, 64, 40)]), 0.10)


def write_png(path):
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        raw += buf[y * W * 3:(y + 1) * W * 3]

    def chunk(kind, data):
        return (struct.pack(">I", len(data)) + kind + data
                + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)
    os.chmod(path, 0o644)


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    write_png(os.path.join(out_dir, "entry.png"))


if __name__ == "__main__":
    main()
