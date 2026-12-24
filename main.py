"""Never Touched It: a wordless feline crime scene, standard library only."""

import math as _math
import os as _os
import struct as _struct
import zlib as _zlib

SIZE = 1024
_pixels = bytearray(SIZE * SIZE * 3)


def _blend(x, y, rgb, a):
    if x < 0 or y < 0 or x >= SIZE or y >= SIZE:
        return
    j = (y * SIZE + x) * 3
    _pixels[j] = int(_pixels[j] * (1 - a) + rgb[0] * a)
    _pixels[j + 1] = int(_pixels[j + 1] * (1 - a) + rgb[1] * a)
    _pixels[j + 2] = int(_pixels[j + 2] * (1 - a) + rgb[2] * a)


def _box(x0, y0, x1, y1, rgb, a=1.0):
    for y in range(y0, y1):
        for x in range(x0, x1):
            _blend(x, y, rgb, a)


def _oval(cx, cy, rx, ry, rgb, a=1.0, rot=0.0):
    c, s = _math.cos(rot), _math.sin(rot)
    reach = int(rx if rx > ry else ry) + 2
    for y in range(cy - reach, cy + reach + 1):
        for x in range(cx - reach, cx + reach + 1):
            px, py = x - cx, y - cy
            if ((px * c + py * s) / rx) ** 2 + ((py * c - px * s) / ry) ** 2 <= 1:
                _blend(x, y, rgb, a)


def _poly(pts, rgb, a=1.0):
    top = min(p[1] for p in pts)
    bottom = max(p[1] for p in pts)
    for y in range(top, bottom + 1):
        hits = []
        for n in range(len(pts)):
            ax, ay = pts[n]
            bx, by = pts[(n + 1) % len(pts)]
            if ay != by and min(ay, by) <= y < max(ay, by):
                hits.append(ax + (bx - ax) * (y - ay) / (by - ay))
        hits.sort()
        for n in range(0, len(hits) - 1, 2):
            for x in range(int(hits[n]), int(hits[n + 1]) + 1):
                _blend(x, y, rgb, a)


def _path(pts, thick, rgb, a=1.0):
    for n in range(len(pts) - 1):
        ax, ay = pts[n]
        bx, by = pts[n + 1]
        count = int(_math.dist((ax, ay), (bx, by))) + 1
        for i in range(count + 1):
            _oval(int(ax + (bx - ax) * i / count),
                  int(ay + (by - ay) * i / count), thick, thick, rgb, a)


def _arc(cx, cy, rx, ry, thick, rgb, a=1.0, lo=0.0, hi=6.2832):
    for i in range(241):
        ang = lo + (hi - lo) * i / 240
        _oval(int(cx + rx * _math.cos(ang)), int(cy + ry * _math.sin(ang)),
              thick, thick, rgb, a)


def _room():
    for y in range(SIZE):
        f = y / SIZE
        _box(0, y, SIZE, y + 1,
             (int(38 + 26 * f), int(58 + 30 * f), int(74 + 34 * f)))
    # crooked picture frame
    _poly([(92, 120), (352, 84), (386, 330), (126, 366)], (146, 104, 58))
    _poly([(122, 146), (330, 116), (356, 306), (148, 336)], (188, 204, 196))
    _oval(240, 196, 44, 44, (240, 198, 110))
    _poly([(140, 330), (226, 238), (300, 330)], (96, 138, 112))
    _poly([(226, 336), (302, 262), (352, 306)], (78, 118, 96))
    # window blinds with moonlight slats
    _box(700, 78, 952, 430, (24, 36, 52))
    for y in range(96, 420, 34):
        _box(712, y, 940, y + 15, (150, 184, 204), 0.75)
    _oval(864, 150, 38, 38, (238, 240, 214))
    # floor boards
    _box(0, 668, SIZE, SIZE, (96, 68, 46))
    for y in range(668, SIZE):
        wobble = int(10 * _math.sin(y / 19))
        _box(0, y, SIZE, y + 1, (96 + wobble, 68 + wobble // 2, 46))
    for y in (742, 826, 914):
        _box(0, y, SIZE, y + 5, (62, 42, 28))
    for x in range(70, SIZE, 190):
        _box(x, 668, x + 4, SIZE, (70, 48, 32), 0.7)
    # spotlight cone over the suspect
    _poly([(512, 26), (196, 900), (828, 900)], (255, 240, 188), 0.15)
    _oval(512, 902, 330, 84, (255, 240, 188), 0.20)
    _oval(512, 40, 64, 26, (52, 52, 60))
    _oval(512, 58, 40, 16, (255, 236, 170))


def _evidence():
    chalk = (246, 246, 238)
    # chalk outline of the victim: a fish, belly up
    _arc(238, 792, 104, 40, 5, chalk, 0.92)
    _path([(334, 792), (402, 748)], 5, chalk, 0.92)
    _path([(402, 748), (402, 838)], 5, chalk, 0.92)
    _path([(402, 838), (334, 792)], 5, chalk, 0.92)
    _oval(182, 778, 9, 9, chalk, 0.92)
    _path([(254, 758), (238, 792), (254, 826)], 4, chalk, 0.8)
    # overturned fishbowl and its water
    _oval(792, 884, 196, 52, (110, 170, 196), 0.55)
    _oval(756, 872, 130, 34, (150, 204, 226), 0.55)
    _arc(806, 800, 118, 104, 9, (176, 220, 236), 0.95, 2.7, 6.1)
    _arc(806, 800, 92, 80, 5, (214, 240, 250), 0.8, 3.0, 5.6)
    _path([(700, 736), (760, 690)], 7, (176, 220, 236), 0.9)
    for x, y, r in [(646, 918, 15), (930, 934, 19), (884, 842, 11), (612, 852, 9)]:
        _oval(x, y, r, r // 2 + 3, (130, 190, 216), 0.75)
    # yellow evidence markers, deliberately numberless
    for mx, my in [(150, 764), (906, 740), (646, 962)]:
        _poly([(mx, my - 58), (mx + 46, my), (mx - 46, my)], (246, 196, 52))
        _poly([(mx, my - 58), (mx + 46, my), (mx, my)], (222, 168, 38))
        _box(mx - 5, my - 38, mx + 5, my - 14, (70, 54, 20))
    # paw-print trail from bowl to suspect
    for px, py, rot in [(700, 938, 0.5), (622, 906, -0.4), (700, 852, 0.3),
                        (612, 820, -0.5)]:
        _oval(px, py, 22, 16, (226, 238, 244), 0.75, rot)
        for ox, oy in [(-24, -18), (-8, -27), (10, -27), (25, -16)]:
            _oval(px + ox, py + oy, 8, 11, (226, 238, 244), 0.75, rot)
    # unravelled red yarn
    _oval(140, 936, 58, 50, (196, 58, 66))
    for off in (-30, -12, 8, 26):
        _arc(140, 936 + off // 3, 54, 30, 4, (150, 36, 46), 0.9, 0.2, 3.0)
    _path([(188, 956), (300, 986), (430, 958), (540, 990)], 5, (196, 58, 66))
    # broken vase shards
    for shard in [[(866, 612), (922, 640), (884, 676)],
                  [(918, 664), (968, 646), (952, 700)],
                  [(842, 672), (884, 676), (860, 712)]]:
        _poly(shard, (120, 164, 150))
        _path(shard + shard[:1], 3, (74, 110, 100))


def _suspect():
    grey, darker, pale = (132, 140, 156), (94, 102, 120), (226, 230, 238)
    _arc(430, 884, 196, 66, 30, grey, 1.0, 0.2, 3.3)
    for ang in (0.6, 1.1, 1.6, 2.1, 2.6):
        tx = int(430 + 196 * _math.cos(ang))
        ty = int(884 + 66 * _math.sin(ang))
        _path([(tx - 14, ty - 20), (tx + 14, ty + 20)], 8, darker, 0.9)
    _oval(500, 688, 176, 224, grey)
    _oval(500, 728, 104, 164, pale)
    _oval(368, 826, 82, 96, grey)
    _oval(632, 826, 82, 96, grey)
    for sx, sy in [(356, 622), (346, 696), (646, 622), (656, 696)]:
        _path([(sx - 30, sy), (sx + 30, sy + 14)], 10, darker, 0.85)
    # both paws raised: total surrender, obviously innocent
    _path([(420, 664), (306, 528)], 34, grey)
    _path([(580, 664), (694, 528)], 34, grey)
    for hx, hy in [(296, 514), (704, 514)]:
        _oval(hx, hy, 42, 40, pale)
        for ox, oy in [(-22, -12), (0, -22), (22, -12)]:
            _oval(hx + ox, hy + oy, 10, 13, (238, 158, 162))
        _oval(hx, hy + 12, 18, 14, (238, 158, 162))
    _oval(430, 946, 46, 26, pale)
    _oval(572, 946, 46, 26, pale)
    # ears and head
    _poly([(382, 386), (404, 238), (500, 326)], grey)
    _poly([(618, 386), (596, 238), (500, 326)], grey)
    _poly([(410, 358), (420, 284), (472, 334)], (238, 168, 172))
    _poly([(590, 358), (580, 284), (528, 334)], (238, 168, 172))
    _oval(500, 446, 164, 148, grey)
    _oval(500, 512, 96, 76, pale)
    for sx in (444, 500, 556):
        _path([(sx, 308), (sx, 352)], 11, darker, 0.9)
    # eyes rolled upward toward the ceiling, nowhere near the bowl
    for ex in (436, 564):
        _oval(ex, 440, 40, 46, (255, 255, 252))
        _oval(ex, 414, 20, 25, (64, 118, 88))
        _oval(ex, 412, 9, 17, (22, 22, 26))
        _oval(ex - 7, 402, 6, 6, (255, 255, 255))
        _arc(ex, 440, 40, 46, 5, darker, 0.9, 3.5, 5.9)
    _poly([(486, 504), (514, 504), (500, 522)], (224, 112, 120))
    # the giveaway: a fish tail still sticking out of the mouth
    _poly([(500, 540), (452, 606), (500, 584), (548, 606)], (240, 150, 64))
    _path([(500, 544), (500, 584)], 5, (196, 104, 36))
    _path([(478, 560), (466, 594)], 4, (196, 104, 36))
    _path([(522, 560), (534, 594)], 4, (196, 104, 36))
    _arc(500, 536, 30, 16, 6, (96, 62, 54), 1.0, 0.15, 3.0)
    for wy, tilt in [(504, -16), (526, 2), (548, 20)]:
        _path([(412, wy), (292, wy + tilt)], 4, (246, 248, 250), 0.9)
        _path([(588, wy), (708, wy + tilt)], 4, (246, 248, 250), 0.9)
    # a crooked halo, for the defence
    _arc(500, 224, 92, 24, 10, (250, 216, 96), 0.95)


def _finish():
    state = 1234567
    for _ in range(18000):
        state = (state * 1103515245 + 12345) % 2147483648
        gx, gy = state % SIZE, (state // 1024) % SIZE
        delta = 13 if state % 2 else -13
        j = (gy * SIZE + gx) * 3
        for k in range(3):
            _pixels[j + k] = max(0, min(255, _pixels[j + k] + delta))
    for y in range(SIZE):
        for x in range(0, SIZE, 2):
            dist = _math.hypot(x - 512, y - 500) / 730
            if dist > 0.7:
                factor = 1 - 0.4 * (dist - 0.7) / 0.3
                for ox in (0, 1):
                    j = (y * SIZE + x + ox) * 3
                    for k in range(3):
                        _pixels[j + k] = int(_pixels[j + k] * factor)


def _write_png(destination):
    rows = []
    for y in range(SIZE):
        rows.append(b"\x00" + bytes(_pixels[y * SIZE * 3:(y + 1) * SIZE * 3]))

    def block(tag, payload):
        crc = _zlib.crc32(tag + payload) & 0xFFFFFFFF
        return _struct.pack(">I", len(payload)) + tag + payload + _struct.pack(">I", crc)

    header = _struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2, 0, 0, 0)
    data = (b"\x89PNG\r\n\x1a\n" + block(b"IHDR", header)
            + block(b"IDAT", _zlib.compress(b"".join(rows), 9))
            + block(b"IEND", b""))
    with open(destination, "wb") as stream:
        stream.write(data)
    _os.chmod(destination, 0o644)


def run():
    _room()
    _evidence()
    _suspect()
    _finish()
    folder = _os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    _os.makedirs(folder, exist_ok=True)
    _write_png(_os.path.join(folder, "entry.png"))
    print("Never Touched It")  # wordless: entry.png says it all


run()
