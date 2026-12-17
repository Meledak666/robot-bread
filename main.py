#!/usr/bin/env python3
"""Proud Little Baker: a tiny flour-dusted kitchen robot presenting a
hilariously lopsided sourdough loaf. Pure-stdlib procedural illustration:
signed-distance shapes with anti-aliased edges, soft shading, hand-rolled
PNG writer. Deterministic, no assets, no network."""
import math
import os
import random
import struct
import zlib

W = H = 1024
BUF = bytearray(W * H * 3)


def clamp(v, lo=0.0, hi=1.0):
    return lo if v < lo else hi if v > hi else v


def mix(c1, c2, t):
    return (c1[0] + (c2[0] - c1[0]) * t,
            c1[1] + (c2[1] - c1[1]) * t,
            c1[2] + (c2[2] - c1[2]) * t)


def paint(sdf, box, col, alpha=1.0, aa=1.7, clip=None):
    """Fill {sdf < 0} inside box=(x0,y0,x1,y1); col is an RGB tuple or a
    callable(x, y) -> RGB. Optional clip sdf keeps paint inside a shape."""
    x0 = max(0, int(box[0])); y0 = max(0, int(box[1]))
    x1 = min(W, int(box[2]) + 1); y1 = min(H, int(box[3]) + 1)
    buf = BUF
    fn = col if callable(col) else None
    for y in range(y0, y1):
        row = y * W * 3
        for x in range(x0, x1):
            d = sdf(x, y)
            if d >= aa:
                continue
            if clip is not None and clip(x, y) > -4.0:
                continue
            cov = clamp(0.5 - d / (2.0 * aa)) * alpha
            if cov <= 0.0:
                continue
            r, g, b = fn(x, y) if fn else col
            i = row + x * 3
            buf[i] = int(buf[i] + (r - buf[i]) * cov)
            buf[i + 1] = int(buf[i + 1] + (g - buf[i + 1]) * cov)
            buf[i + 2] = int(buf[i + 2] + (b - buf[i + 2]) * cov)


def vgrad(y0, y1, c_top, c_bot):
    span = float(y1 - y0)
    def f(x, y):
        return mix(c_top, c_bot, clamp((y - y0) / span))
    return f


def circ(cx, cy, r):
    def f(x, y):
        return math.hypot(x - cx, y - cy) - r
    return f


def ell(cx, cy, rx, ry, rot=0.0):
    ca, sa = math.cos(rot), math.sin(rot)
    m = min(rx, ry)
    def f(x, y):
        dx, dy = x - cx, y - cy
        u = (dx * ca + dy * sa) / rx
        v = (-dx * sa + dy * ca) / ry
        return (math.hypot(u, v) - 1.0) * m
    return f


def rbox(cx, cy, hw, hh, r, rot=0.0):
    ca, sa = math.cos(rot), math.sin(rot)
    def f(x, y):
        dx, dy = x - cx, y - cy
        u = abs(dx * ca + dy * sa) - (hw - r)
        v = abs(-dx * sa + dy * ca) - (hh - r)
        return math.hypot(max(u, 0.0), max(v, 0.0)) + min(max(u, v), 0.0) - r
    return f


def cap(x1, y1, x2, y2, r):
    vx, vy = x2 - x1, y2 - y1
    vv = vx * vx + vy * vy
    def f(x, y):
        t = clamp(((x - x1) * vx + (y - y1) * vy) / vv)
        return math.hypot(x - x1 - vx * t, y - y1 - vy * t) - r
    return f


def union(*fs):
    def f(x, y):
        return min(g(x, y) for g in fs)
    return f


def smin_union(k, *fs):
    """Smooth union: melts shapes together like dough / soft clay."""
    def f(x, y):
        d = fs[0](x, y)
        for g in fs[1:]:
            e = g(x, y)
            h = clamp(0.5 + 0.5 * (e - d) / k)
            d = e + (d - e) * h - k * h * (1.0 - h)
        return d
    return f


def sub(a, b):
    def f(x, y):
        return max(a(x, y), -b(x, y))
    return f


def stroke(sdf, w):
    hw = w / 2.0
    def f(x, y):
        return abs(sdf(x, y)) - hw
    return f


def rot_about(sdf, cx, cy, ang):
    ca, sa = math.cos(ang), math.sin(ang)
    def f(x, y):
        dx, dy = x - cx, y - cy
        return sdf(cx + dx * ca + dy * sa, cy - dx * sa + dy * ca)
    return f


def tri(p1, p2, p3):
    """Convex triangle via three half-planes (points counter-clockwise)."""
    edges = []
    for (ax, ay), (bx, by) in ((p1, p2), (p2, p3), (p3, p1)):
        ex, ey = bx - ax, by - ay
        ln = math.hypot(ex, ey)
        edges.append((ax, ay, -ey / ln, ex / ln))
    def f(x, y):
        return max((x - ax) * nx + (y - ay) * ny for ax, ay, nx, ny in edges)
    return f


def heart(cx, cy, s, rot=0.0):
    body = union(circ(cx - 0.42 * s, cy - 0.28 * s, 0.46 * s),
                 circ(cx + 0.42 * s, cy - 0.28 * s, 0.46 * s),
                 rbox(cx, cy + 0.08 * s, 0.58 * s, 0.58 * s, 0.10 * s,
                      math.radians(45)))
    return rot_about(body, cx, cy, rot)


def sparkle(cx, cy, s):
    return union(ell(cx, cy, s * 0.20, s), ell(cx, cy, s, s * 0.20))


# palette
CREAM = (255, 243, 222)
PEACH_TOP = (255, 226, 190)
PEACH_BOT = (250, 199, 156)
ARCH = (255, 240, 203)
ARCH_EDGE = (240, 183, 128)
WOOD_TOP = (196, 128, 78)
WOOD_BOT = (158, 96, 54)
TEAL = (43, 168, 158)
TEAL_DK = (27, 122, 118)
TEAL_LT = (110, 214, 200)
FACE = (255, 248, 235)
INK = (43, 38, 52)
CORAL = (244, 105, 92)
CORAL_DK = (214, 74, 66)
PINK = (252, 164, 150)
CRUST_TOP = (238, 172, 92)
CRUST_MID = (216, 138, 62)
CRUST_BOT = (168, 96, 40)
CRUMB = (252, 228, 182)
FLOUR = (255, 252, 246)
STEEL = (150, 168, 184)
STEEL_DK = (104, 122, 140)
MUSTARD = (246, 190, 72)


FONT = {
    "F": ("111", "100", "110", "100", "100"),
    "L": ("100", "100", "100", "100", "111"),
    "O": ("111", "101", "101", "101", "111"),
    "U": ("101", "101", "101", "101", "111"),
    "R": ("110", "101", "110", "101", "101"),
}


def draw_text(text, x, y, s, col):
    cx = x
    for ch in text:
        for r, row in enumerate(FONT[ch]):
            for c, bit in enumerate(row):
                if bit == "1":
                    paint(rbox(cx + c * s, y + r * s, s * 0.42, s * 0.42, 2),
                          (cx + c * s - s, y + r * s - s,
                           cx + c * s + s, y + r * s + s), col)
        cx += 4 * s


def background():
    for y in range(H):
        c = mix(PEACH_TOP, PEACH_BOT, y / H)
        row = y * W * 3
        BUF[row:row + W * 3] = bytes((int(c[0]), int(c[1]), int(c[2]))) * W
    arch = union(ell(500, 310, 392, 310), rbox(500, 610, 392, 330, 36))
    paint(arch, (90, 0, 910, 950), vgrad(0, 940, (255, 246, 214), ARCH))
    paint(stroke(arch, 14), (90, 0, 910, 950), ARCH_EDGE)
    # morning sun glow, top-left inside the arch
    paint(circ(268, 196, 150), (100, 30, 440, 360), (255, 214, 130),
          alpha=0.35, aa=70)
    paint(circ(268, 196, 74), (180, 110, 360, 290), (255, 224, 150),
          alpha=0.8, aa=30)
    # faint kitchen tiles
    for ty in range(120, 850, 92):
        paint(cap(24, ty, 1000, ty, 2), (0, ty - 4, W, ty + 4),
              (238, 178, 132), alpha=0.16)
    # wooden counter the tiny robot stands on
    paint(rbox(512, 946, 540, 104, 8), (0, 838, W, H),
          vgrad(842, 1024, WOOD_TOP, WOOD_BOT))
    paint(cap(0, 850, W, 850, 5), (0, 842, W, 860), (222, 158, 102))
    for px in (150, 390, 640, 880):
        paint(cap(px, 884, px - 26, 1024, 3), (px - 40, 878, px + 10, H),
              (140, 84, 46), alpha=0.5)
    paint(ell(512, 896, 380, 36), (110, 850, 910, 945), (110, 62, 34),
          alpha=0.38, aa=30)


def props():
    # flour sack, left, clear of the tray
    sack = rbox(96, 796, 68, 88, 18, 0.10)
    paint(sack, (16, 696, 182, 900), vgrad(708, 886, (250, 236, 205),
                                            (226, 200, 158)))
    paint(stroke(sack, 6), (16, 696, 182, 900), (196, 164, 118))
    paint(rbox(90, 720, 60, 20, 9, 0.10), (20, 692, 162, 752),
          (238, 216, 176))
    paint(rbox(98, 802, 56, 36, 8, 0.10), (34, 758, 166, 850), CORAL)
    draw_text("FLOUR", 42, 790, 6, CREAM)
    paint(ell(196, 892, 84, 18), (64, 836, 330, 948), FLOUR, alpha=0.8,
          aa=24)
    # rolling pin resting on the counter, right
    paint(cap(796, 884, 922, 868, 22), (764, 836, 954, 916),
          vgrad(842, 908, (232, 186, 130), (198, 142, 88)))
    paint(cap(760, 890, 800, 884, 10), (742, 868, 816, 910), CORAL_DK)
    paint(cap(918, 869, 958, 863, 10), (902, 844, 976, 888), CORAL_DK)


def robot_body():
    # legs: one planted, one kicked up tiptoe as he counter-leans
    paint(cap(462, 776, 424, 850, 30), (384, 738, 502, 892), TEAL_DK)
    paint(cap(556, 776, 606, 828, 30), (516, 738, 648, 868), TEAL_DK)
    paint(ell(408, 874, 56, 26), (344, 842, 472, 906),
          vgrad(848, 900, CORAL, CORAL_DK))
    paint(ell(632, 842, 54, 25, -0.5), (566, 796, 700, 890),
          vgrad(806, 876, CORAL, CORAL_DK))
    # round enamel body, shoulders peeking past the loaf
    body = ell(500, 672, 188, 166)
    paint(body, (302, 496, 698, 848), vgrad(506, 838, TEAL_LT, TEAL))
    paint(stroke(body, 7), (302, 496, 698, 848), TEAL_DK)
    # cream apron skirt below the tray, flour handprint on it
    paint(rbox(500, 834, 116, 42, 22), (374, 782, 626, 886),
          (240, 220, 188))
    paint(ell(464, 842, 28, 20), (428, 814, 502, 870), FLOUR, alpha=0.95)
    for hx, hy in ((440, 816), (462, 810), (484, 816), (496, 828)):
        paint(ell(hx, hy, 8, 13), (hx - 15, hy - 20, hx + 15, hy + 20),
              FLOUR, alpha=0.95)
    paint(heart(552, 838, 20), (524, 810, 582, 868), CORAL, alpha=0.9)
    # left arm strains under the tray; right arm thrown up in a ta-da
    left = union(cap(356, 616, 258, 686, 35), cap(258, 686, 206, 734, 31),
                 circ(258, 686, 36))
    paint(left, (160, 570, 400, 780), vgrad(580, 780, TEAL, TEAL_DK))
    right = union(cap(636, 584, 742, 498, 35), cap(742, 498, 768, 404, 31),
                  circ(742, 498, 36))
    paint(right, (590, 360, 820, 640), vgrad(380, 630, TEAL, TEAL_DK))


def robot_head():
    for ex in (294, 594):
        paint(circ(ex, 238, 36), (ex - 44, 194, ex + 44, 282), CORAL)
        paint(circ(ex, 238, 19), (ex - 26, 212, ex + 26, 264), TEAL_DK)
        paint(circ(ex, 238, 7), (ex - 12, 226, ex + 12, 250), MUSTARD)
    head = rbox(444, 234, 156, 132, 68)
    paint(head, (280, 94, 608, 374), vgrad(102, 366, TEAL_LT, TEAL))
    paint(stroke(head, 7), (280, 94, 608, 374), TEAL_DK)
    face = rbox(444, 242, 128, 106, 56)
    paint(face, (308, 128, 580, 356), vgrad(136, 348, (255, 252, 242), FACE))
    # chef hat, far too big, slipping sideways
    puffs = smin_union(34, circ(348, 84, 64), circ(434, 60, 80),
                       circ(518, 84, 62), circ(434, 96, 70))
    paint(puffs, (272, -26, 592, 176), vgrad(0, 166, FLOUR, (238, 228, 210)))
    paint(stroke(puffs, 5), (272, -26, 592, 176), (216, 202, 180),
          alpha=0.7)
    band = rbox(432, 132, 134, 30, 14, -0.10)
    paint(band, (290, 92, 578, 176), vgrad(102, 162, FLOUR, (232, 220, 198)))
    paint(stroke(band, 5), (290, 92, 578, 176), (216, 202, 180), alpha=0.8)
    # flour smudges on hat and cheek
    paint(ell(506, 68, 44, 26, -0.4), (432, 12, 580, 128), FLOUR, alpha=0.9,
          aa=14)
    paint(ell(348, 302, 38, 20, 0.5), (280, 252, 420, 356), FLOUR,
          alpha=0.8, aa=16)
    # cheeks
    paint(ell(342, 282, 36, 21), (272, 228, 416, 338), PINK, alpha=0.8,
          aa=18)
    paint(ell(548, 282, 36, 21), (478, 228, 622, 338), PINK, alpha=0.8,
          aa=18)
    # huge glossy eyes under high, happy, proud brows
    for ex in (390, 500):
        paint(ell(ex, 226, 31, 42), (ex - 40, 176, ex + 40, 276), INK)
        paint(circ(ex + 11, 208, 11), (ex - 2, 192, ex + 26, 226), FLOUR)
        paint(circ(ex - 9, 244, 6), (ex - 19, 234, ex + 1, 254), FLOUR,
              alpha=0.9)
        paint(cap(ex - 38, 174, ex, 158, 6), (ex - 50, 144, ex + 12, 186),
              INK)
        paint(cap(ex, 158, ex + 38, 174, 6), (ex - 12, 144, ex + 50, 186),
              INK)
    # open proud grin with one tooth, clear of the loaf
    mouth = sub(ell(445, 306, 44, 34), rbox(445, 280, 60, 22, 4))
    paint(mouth, (392, 270, 502, 348), (122, 52, 48))
    paint(ell(445, 328, 28, 15), (410, 306, 482, 348), (246, 138, 138))
    paint(rbox(430, 306, 13, 11, 3), (412, 290, 448, 322), FLOUR)
    # one earnest sweat drop flying off
    drop = union(circ(640, 196, 17), tri((626, 190), (654, 190), (640, 148)))
    paint(drop, (612, 138, 668, 222), (140, 205, 235), alpha=0.95)


def tray():
    pan = ell(512, 758, 392, 52, -0.02)
    paint(ell(512, 778, 366, 42, -0.02), (136, 728, 894, 828), STEEL_DK)
    paint(pan, (110, 698, 914, 818), vgrad(706, 810, (200, 214, 226), STEEL))
    paint(stroke(pan, 6), (110, 698, 914, 818), STEEL_DK)
    paint(ell(512, 744, 348, 34, -0.02), (154, 700, 874, 788),
          (224, 234, 242), alpha=0.85)
    # contact shadow where the loaf sits
    paint(ell(540, 748, 302, 30), (208, 698, 872, 800), (96, 78, 66),
          alpha=0.4, aa=22)


def loaf():
    """The star: one side ballooned into a proud dome, the other sagging
    and drooping over the tray edge. Smooth-union ellipses, tilted."""
    cx, cy = 540, 602
    local = smin_union(
        40,
        ell(0, 60, 302, 128),        # base, flattened onto the tray
        ell(-138, -62, 188, 158),    # ballooned dome
        ell(32, -36, 188, 128),      # middle
        ell(208, 30, 130, 102),      # sagging shoulder
        ell(222, -52, 78, 66),       # small second bump after the dip
        ell(272, 98, 58, 92),        # droop hanging over the edge
        ell(-262, 18, 84, 94),       # heel
    )
    def shape(x, y):
        return local(x - cx, y - cy)
    dough = rot_about(shape, cx, cy, 0.09)
    box = (170, 330, 900, 820)
    paint(dough, box, vgrad(350, 790, CRUST_TOP, CRUST_MID))
    paint(ell(540, 742, 320, 88), (180, 620, 900, 840), CRUST_BOT,
          alpha=0.55, aa=36, clip=dough)
    paint(ell(372, 452, 170, 86, -0.42), (160, 320, 600, 590),
          (255, 220, 160), alpha=0.32, aa=48, clip=dough)
    paint(stroke(dough, 7), box, (146, 84, 36), alpha=0.85)
    # baked-crust speckle, clipped to the loaf
    rng = random.Random(777)
    for _ in range(130):
        px, py = rng.uniform(230, 860), rng.uniform(380, 770)
        if dough(px, py) < -16:
            r = rng.uniform(2.0, 4.6)
            paint(circ(px, py, r), (px - 8, py - 8, px + 8, py + 8),
                  (156, 92, 40), alpha=rng.uniform(0.25, 0.55))
    # scoring slashes: dark cut, pale crumb, crisp ear along the top edge
    for (x1, y1, x2, y2) in ((310, 478, 424, 424), (446, 520, 562, 466),
                             (586, 556, 686, 516), (262, 552, 350, 512)):
        paint(cap(x1, y1 + 7, x2, y2 + 7, 13), (x1 - 26, y2 - 26, x2 + 26,
              y1 + 34), (146, 84, 36), alpha=0.9, clip=dough)
        paint(cap(x1, y1, x2, y2, 9), (x1 - 26, y2 - 26, x2 + 26,
              y1 + 30), (248, 218, 166), clip=dough)
        paint(cap(x1 + 6, y1 - 12, x2 - 4, y2 - 12, 5), (x1 - 20, y2 - 34,
              x2 + 20, y1 + 6), (196, 118, 50), clip=dough)
    # fold crease where the droop bends over the tray edge
    paint(cap(756, 596, 782, 672, 7), (736, 576, 806, 696), (150, 88, 38),
          alpha=0.6, clip=dough)
    paint(cap(782, 672, 776, 738, 7), (752, 648, 806, 762), (150, 88, 38),
          alpha=0.6, clip=dough)
    # flour dusting across the top
    for (fx, fy, frx, fry) in ((352, 408, 118, 40), (538, 458, 126, 38),
                               (692, 522, 92, 32), (262, 502, 66, 28)):
        paint(ell(fx, fy, frx, fry, -0.18), (fx - frx - 56, fy - fry - 56,
              fx + frx + 56, fy + fry + 56), FLOUR, alpha=0.55, aa=26,
              clip=dough)
    # tiny victory flag planted in the dome
    paint(cap(626, 486, 644, 372, 5), (614, 364, 658, 494), (140, 92, 52))
    paint(tri((644, 372), (644, 416), (718, 394)), (636, 364, 726, 424),
          CORAL)
    paint(circ(644, 370, 9), (630, 356, 660, 386), MUSTARD)


def mitts():
    # left mitt gripping the tray edge
    mx, my = 196, 742
    mitt = smin_union(20, circ(mx, my, 44), circ(mx - 34, my - 26, 24))
    paint(mitt, (mx - 90, my - 80, mx + 60, my + 56),
          vgrad(my - 46, my + 46, CORAL, CORAL_DK))
    paint(stroke(mitt, 6), (mx - 90, my - 80, mx + 60, my + 56),
          (168, 52, 48), alpha=0.8)
    paint(ell(mx, my - 8, 26, 30), (mx - 60, my - 64, mx + 60, my + 48),
          FLOUR, alpha=0.35, aa=18)
    # right mitt high in a proud thumbs-up
    tx, ty = 774, 376
    thumb = smin_union(18, circ(tx, ty, 42), cap(tx - 4, ty - 28, tx - 8,
                                                  ty - 80, 21))
    paint(thumb, (tx - 60, ty - 116, tx + 60, ty + 56),
          vgrad(ty - 96, ty + 46, CORAL, CORAL_DK))
    paint(stroke(thumb, 6), (tx - 60, ty - 116, tx + 60, ty + 56),
          (168, 52, 48), alpha=0.8)
    # curled-finger creases so the mitt reads as a hand, not a pin
    paint(cap(tx - 24, ty - 6, tx + 22, ty - 12, 5), (tx - 38, ty - 26,
          tx + 36, ty + 8), (168, 52, 48), alpha=0.75)
    paint(cap(tx - 22, ty + 16, tx + 20, ty + 10, 5), (tx - 36, ty - 4,
          tx + 34, ty + 30), (168, 52, 48), alpha=0.75)
    paint(ell(tx + 8, ty + 6, 24, 28), (tx - 42, ty - 48, tx + 58, ty + 60),
          FLOUR, alpha=0.35, aa=18)


def finishing():
    # steam hearts rising off the warm crust
    for hx, hy, hs, rot in ((868, 296, 40, 0.16), (886, 408, 28, -0.2),
                            (682, 248, 24, 0.3)):
        paint(heart(hx, hy, hs, rot), (hx - hs - 16, hy - hs - 16,
              hx + hs + 16, hy + hs + 20), (252, 150, 140), alpha=0.85,
              aa=6)
    # proud sparkles around the presentation
    for sx, sy, ss in ((132, 420, 34), (920, 540, 34), (862, 176, 28),
                       (186, 262, 24), (120, 600, 22)):
        paint(sparkle(sx, sy, ss), (sx - ss - 6, sy - ss - 6, sx + ss + 6,
              sy + ss + 6), MUSTARD, alpha=0.95)
    # neck and coral neckerchief peeking over the loaf, joining head to body
    paint(rbox(444, 364, 42, 24, 10), (394, 332, 494, 396), TEAL_DK)
    paint(tri((488, 350), (400, 350), (444, 406)), (392, 342, 496, 414),
          CORAL)
    paint(circ(444, 356, 16), (420, 332, 468, 380), CORAL_DK)
    paint(circ(428, 376, 5), (418, 366, 438, 386), CREAM, alpha=0.9)
    paint(circ(458, 384, 5), (448, 374, 468, 394), CREAM, alpha=0.9)
    # flour puffs at his feet and a dust cloud by the sack
    rng = random.Random(20261217)
    # flour dust settled on the robot himself: hat band, head, shoulders
    for _ in range(52):
        px = rng.gauss(444, 120)
        py = rng.gauss(240, 105)
        if 286 < px < 604 and 96 < py < 372:
            r = rng.uniform(2.0, 5.0)
            paint(circ(px, py, r), (px - 9, py - 9, px + 9, py + 9),
                  FLOUR, alpha=rng.uniform(0.4, 0.95))
    for _ in range(46):
        px = rng.gauss(500, 300)
        py = rng.gauss(560, 270)
        if 60 < px < 964 and 60 < py < 900:
            r = rng.uniform(2.5, 6.5)
            paint(circ(px, py, r), (px - 10, py - 10, px + 10, py + 10),
                  FLOUR, alpha=rng.uniform(0.35, 0.9))
    for fx, fy, fr in ((330, 884, 40), (700, 888, 46), (250, 856, 30)):
        paint(circ(fx, fy, fr), (fx - fr - 76, fy - fr - 76, fx + fr + 76,
              fy + fr + 76), FLOUR, alpha=0.38, aa=34)


def write_png(path):
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw += BUF[y * stride:(y + 1) * stride]
    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data +
                struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))
    png = (b"\x89PNG\r\n\x1a\n" +
           chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)) +
           chunk(b"IDAT", zlib.compress(bytes(raw), 9)) +
           chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)


def main():
    background()
    props()
    robot_body()
    robot_head()
    tray()
    loaf()
    mitts()
    finishing()
    out_dir = os.environ.get("OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    write_png(os.path.join(out_dir, "entry.png"))


if __name__ == "__main__":
    main()
