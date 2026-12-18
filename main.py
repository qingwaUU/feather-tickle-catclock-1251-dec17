#!/usr/bin/env python3
"""Clear! — a hopeless alarm clock has given up on noise and gone
full emergency medicine: it leans its whole body into two
defibrillator paddles pressed on a sleeping orange cat's belly,
bells shaking, lightning crackling, the cat's fur puffed up with
static — and the cat sleeps on in total bliss, tongue out, paws
curled, sleep bubbles drifting up. No text anywhere.

Pure Python standard library only (math, os, random, struct, zlib):
a small hand-written rasteriser draws the scene at 2048x2048, the
image is box-downsampled to 1024x1024 for anti-aliasing, and the
PNG is encoded by hand. Fully deterministic: every run writes
identical bytes to /output/entry.png.
"""

import math
import os
import random
import struct
import zlib

SS = 2                 # supersampling factor
W = 1024               # final size
S = W * SS             # render size

# ---------------------------------------------------------------- canvas


class Canvas:
    def __init__(self, size):
        self.size = size
        self.px = bytearray(size * size * 3)

    def span(self, x0, x1, y, color, alpha=255):
        """Fill a horizontal run [x0, x1] on row y (render coords)."""
        if y < 0 or y >= self.size:
            return
        x0 = max(0, x0)
        x1 = min(self.size - 1, x1)
        if x1 < x0:
            return
        i = (y * self.size + x0) * 3
        n = x1 - x0 + 1
        if alpha >= 255:
            self.px[i:i + n * 3] = bytes(color) * n
        else:
            tables = _blend_tables(color, alpha)
            px = self.px
            for ch in range(3):
                seg = bytes(px[i + ch:i + n * 3:3])
                px[i + ch:i + n * 3:3] = seg.translate(tables[ch])


_TABLE_CACHE = {}


def _blend_tables(color, alpha):
    key = (color, alpha)
    tables = _TABLE_CACHE.get(key)
    if tables is None:
        inv = 255 - alpha
        tables = tuple(
            bytes((c * alpha + v * inv) // 255 for v in range(256))
            for c in color)
        _TABLE_CACHE[key] = tables
    return tables


def _scale(points):
    return [(x * SS, y * SS) for x, y in points]


def poly(cv, points, color, alpha=255):
    """Scanline polygon fill; points in 1024-space."""
    pts = _scale(points)
    ys = [p[1] for p in pts]
    y0 = max(0, int(math.floor(min(ys))))
    y1 = min(cv.size - 1, int(math.ceil(max(ys))))
    n = len(pts)
    for y in range(y0, y1 + 1):
        yc = y + 0.5
        xs = []
        for i in range(n):
            ax, ay = pts[i]
            bx, by = pts[(i + 1) % n]
            if (ay <= yc < by) or (by <= yc < ay):
                xs.append(ax + (yc - ay) * (bx - ax) / (by - ay))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            cv.span(int(round(xs[i])), int(round(xs[i + 1])), y,
                    color, alpha)


def ellipse_pts(cx, cy, rx, ry, rot=0.0, n=72):
    pts = []
    cr, sr = math.cos(rot), math.sin(rot)
    for i in range(n):
        t = 2 * math.pi * i / n
        ex, ey = rx * math.cos(t), ry * math.sin(t)
        pts.append((cx + ex * cr - ey * sr, cy + ex * sr + ey * cr))
    return pts


def ellipse(cv, cx, cy, rx, ry, color, alpha=255, rot=0.0):
    poly(cv, ellipse_pts(cx, cy, rx, ry, rot), color, alpha)


def circle(cv, cx, cy, r, color, alpha=255):
    ellipse(cv, cx, cy, r, r, color, alpha)


def ring(cv, cx, cy, r, width, color, alpha=255,
         a0=0.0, a1=2 * math.pi):
    """Arc stroke: stamp small circles along the arc."""
    steps = max(8, int(abs(a1 - a0) * r / max(2.0, width * 0.4)))
    for i in range(steps + 1):
        t = a0 + (a1 - a0) * i / steps
        circle(cv, cx + r * math.cos(t), cy + r * math.sin(t),
               width / 2, color, alpha)


def line(cv, ax, ay, bx, by, width, color, alpha=255):
    """Thick segment with round caps."""
    dist = math.hypot(bx - ax, by - ay)
    steps = max(1, int(dist / max(2.0, width * 0.35)))
    for i in range(steps + 1):
        t = i / steps
        circle(cv, ax + (bx - ax) * t, ay + (by - ay) * t,
               width / 2, color, alpha)


def stroke(cv, points, width, color, alpha=255):
    for i in range(len(points) - 1):
        line(cv, points[i][0], points[i][1],
             points[i + 1][0], points[i + 1][1], width, color, alpha)


def bezier(cv, p0, p1, p2, p3, width, color, alpha=255):
    pts = []
    for i in range(41):
        t = i / 40
        u = 1 - t
        x = (u ** 3 * p0[0] + 3 * u * u * t * p1[0]
             + 3 * u * t * t * p2[0] + t ** 3 * p3[0])
        y = (u ** 3 * p0[1] + 3 * u * u * t * p1[1]
             + 3 * u * t * t * p2[1] + t ** 3 * p3[1])
        pts.append((x, y))
    stroke(cv, pts, width, color, alpha)


def rounded_rect_pts(x, y, w, h, r):
    pts = []
    for cx, cy, a0 in ((x + w - r, y + r, -math.pi / 2),
                       (x + w - r, y + h - r, 0.0),
                       (x + r, y + h - r, math.pi / 2),
                       (x + r, y + r, math.pi)):
        for i in range(13):
            t = a0 + (math.pi / 2) * i / 12
            pts.append((cx + r * math.cos(t), cy + r * math.sin(t)))
    return pts


def spiky_ellipse_pts(cx, cy, rx, ry, spikes, depth, phase=0.0):
    """Ellipse outline with triangular fur spikes pointing outward."""
    pts = []
    for i in range(spikes * 2):
        t = phase + math.pi * i / spikes
        f = 1.0 + (depth if i % 2 == 0 else -depth * 0.35)
        pts.append((cx + rx * f * math.cos(t),
                    cy + ry * f * math.sin(t)))
    return pts


def bolt_pts(cx, cy, h, w, rot=0.0):
    """Classic lightning-bolt polygon centred at (cx, cy)."""
    raw = [(0.18, -0.5), (-0.32, 0.08), (-0.02, 0.08), (-0.18, 0.5),
           (0.34, -0.10), (0.02, -0.10)]
    cr, sr = math.cos(rot), math.sin(rot)
    pts = []
    for fx, fy in raw:
        x, y = fx * w, fy * h
        pts.append((cx + x * cr - y * sr, cy + x * sr + y * cr))
    return pts


def heart_pts(cx, cy, s):
    pts = []
    for i in range(49):
        t = 2 * math.pi * i / 48
        x = 16 * math.sin(t) ** 3
        y = (13 * math.cos(t) - 5 * math.cos(2 * t)
             - 2 * math.cos(3 * t) - math.cos(4 * t))
        pts.append((cx + x * s / 16, cy - y * s / 16))
    return pts


def lerp(a, b, t):
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3))


# ---------------------------------------------------------------- palette

NIGHT_TOP = (16, 34, 64)
NIGHT_BOT = (38, 74, 104)
HALO = (255, 214, 150)
MOON = (250, 232, 170)
STAR = (220, 235, 255)
MATTRESS = (86, 128, 168)
MATTRESS_D = (62, 98, 136)
BLANKET = (64, 160, 158)
BLANKET_D = (44, 124, 124)
PILLOW = (238, 240, 248)
PILLOW_D = (198, 206, 226)
CAT = (244, 146, 52)
CAT_D = (214, 110, 34)
CAT_DD = (176, 82, 26)
CREAM = (255, 228, 190)
PINK = (244, 140, 150)
INK = (46, 30, 34)
CLOCK_RED = (216, 54, 60)
CLOCK_D = (168, 34, 44)
FACE = (255, 246, 224)
BRASS = (246, 190, 74)
BRASS_D = (206, 148, 42)
STEEL = (176, 188, 200)
STEEL_D = (110, 124, 140)
BOLT = (255, 214, 64)
BOLT_D = (244, 164, 32)
SWEAT = (140, 210, 250)
BUBBLE = (190, 224, 252)
SHADOW = (10, 22, 44)


# ---------------------------------------------------------------- scene


def draw_background(cv, rng):
    for y in range(W):
        t = y / (W - 1)
        cv.span(0, S - 1, y * SS, lerp(NIGHT_TOP, NIGHT_BOT, t))
        cv.span(0, S - 1, y * SS + 1, lerp(NIGHT_TOP, NIGHT_BOT, t))
    # warm spotlight halo behind the pair (many faint steps, no bands)
    for i in range(16):
        r = 480 - i * 13
        ellipse(cv, 520, 500, r, r * 0.82, HALO, 7)
    # crescent moon, top right
    circle(cv, 902, 118, 52, MOON)
    circle(cv, 930, 100, 46, lerp(NIGHT_TOP, NIGHT_BOT, 0.08))
    # stars
    for _ in range(90):
        x = rng.uniform(16, 1008)
        y = rng.uniform(14, 430)
        r = rng.uniform(1.6, 3.6)
        circle(cv, x, y, r, STAR, rng.randint(90, 210))
    for x, y in ((120, 90), (300, 60), (560, 110), (740, 70)):
        line(cv, x - 11, y, x + 11, y, 4, STAR, 200)
        line(cv, x, y - 11, x, y + 11, 4, STAR, 200)


def draw_bed(cv):
    # floor shadow + mattress block
    ellipse(cv, 512, 952, 470, 46, SHADOW, 120)
    poly(cv, rounded_rect_pts(36, 742, 952, 196, 44), MATTRESS)
    poly(cv, rounded_rect_pts(36, 742, 952, 60, 44), MATTRESS_D)
    ellipse(cv, 512, 748, 476, 40, lerp(MATTRESS, PILLOW, 0.25))
    # blanket folded across the foot of the bed
    poly(cv, [(36, 856), (988, 830), (988, 894), (36, 920)], BLANKET)
    poly(cv, [(36, 856), (988, 830), (988, 852), (36, 878)], BLANKET_D)
    for x in range(90, 980, 88):
        line(cv, x, 862 - (x - 36) * 0.027, x + 34, 906 - (x - 36) * 0.027,
             7, BLANKET_D, 130)
    # pillow under the cat's head (right)
    poly(cv, rounded_rect_pts(700, 646, 292, 128, 58), PILLOW_D)
    poly(cv, rounded_rect_pts(692, 632, 292, 128, 58), PILLOW)
    ellipse(cv, 838, 668, 118, 30, (255, 255, 255), 150)


def draw_cat(cv):
    # tail curling up at the left end of the body, tip twitching
    bezier(cv, (408, 690), (300, 700), (252, 600), (300, 520),
           46, CAT_D)
    bezier(cv, (408, 690), (300, 700), (252, 600), (300, 520),
           34, CAT)
    circle(cv, 300, 516, 27, CREAM)
    for t in (0.25, 0.5, 0.75):
        x = 408 + (300 - 408) * t - 26 * math.sin(t * math.pi)
        y = 690 + (520 - 690) * t
        line(cv, x - 16, y - 8, x + 16, y + 8, 10, CAT_DD, 180)
    # static-puffed fur silhouette behind body and head
    poly(cv, spiky_ellipse_pts(612, 618, 252, 148, 46, 0.10, 0.2),
         CAT_D)
    poly(cv, spiky_ellipse_pts(806, 548, 150, 138, 40, 0.09, 0.7),
         CAT_D)
    # body on its back, belly up
    ellipse(cv, 612, 622, 248, 146, CAT, rot=-0.06)
    ellipse(cv, 600, 648, 176, 104, CREAM, rot=-0.06)      # belly
    ellipse(cv, 560, 610, 120, 62, (255, 240, 214), 170, rot=-0.06)
    # body stripes along the flanks
    for x, y, a in ((452, 560, 0.5), (500, 532, 0.35), (700, 528, -0.3),
                    (752, 556, -0.5), (430, 640, 0.9), (776, 648, -0.9)):
        line(cv, x, y, x + 34 * math.sin(a), y + 40 * math.cos(a),
             13, CAT_DD, 200)
    # hind paws kicked up in the air, toe beans showing
    for cx, cy, rot in ((452, 452, -0.35), (548, 428, 0.15)):
        ellipse(cv, cx, cy + 66, 34, 78, CAT, rot=rot)      # leg
        ellipse(cv, cx, cy, 46, 40, CAT, rot=rot)           # paw
        ellipse(cv, cx, cy + 8, 20, 15, PINK, rot=rot)      # main pad
        for dx, dy in ((-26, -18), (0, -26), (26, -18)):
            circle(cv, cx + dx, cy + dy, 9, PINK)
    # front paws curled against the chest
    for cx, cy in ((716, 566), (668, 600)):
        ellipse(cv, cx, cy, 40, 30, CAT, rot=0.5)
        ellipse(cv, cx - 6, cy - 4, 24, 17, CREAM, rot=0.5)
        for dx in (-14, 0, 14):
            line(cv, cx + dx, cy - 16, cx + dx, cy - 4, 5, CAT_DD, 170)
    # head: big, serene, sunk into the pillow
    for sx in (-1, 1):                                       # ears
        ex = 806 + sx * 96
        poly(cv, [(ex - 44, 452), (ex + sx * 30, 356), (ex + 52, 470)],
             CAT_D)
        poly(cv, [(ex - 24, 450), (ex + sx * 22, 386), (ex + 34, 462)],
             PINK)
    ellipse(cv, 806, 548, 148, 136, CAT)
    ellipse(cv, 806, 592, 96, 74, CREAM)                     # muzzle
    for dx in (-52, 0, 52):                                  # forehead
        line(cv, 806 + dx, 430, 806 + dx * 1.15, 478, 13, CAT_DD, 210)
    for sx in (-1, 1):                                       # cheeks
        for dy in (0, 26):
            line(cv, 806 + sx * 118, 548 + dy, 806 + sx * 142,
                 560 + dy, 11, CAT_DD, 190)
        # blissfully closed eye: a deep contented arc
        ring(cv, 806 + sx * 58, 528, 30, 11, INK,
             a0=math.radians(15), a1=math.radians(165))
        circle(cv, 806 + sx * 92, 588, 24, PINK, 110)        # blush
        # whiskers, drooping with sleep
        for dy, bend in ((-8, -16), (10, 4), (28, 26)):
            bezier(cv, (806 + sx * 66, 580 + dy),
                   (806 + sx * 118, 572 + dy),
                   (806 + sx * 152, 584 + dy + bend),
                   (806 + sx * 178, 600 + dy + bend * 1.6),
                   6, (255, 250, 240), 220)
    poly(cv, [(788, 566), (824, 566), (806, 588)], PINK)     # nose
    # small open smile with tongue lolling out
    ellipse(cv, 806, 612, 34, 24, (146, 58, 66))
    ellipse(cv, 818, 634, 20, 26, PINK, rot=0.25)
    line(cv, 818, 618, 822, 648, 5, (214, 96, 110), 200)
    ring(cv, 772, 596, 22, 8, INK,
         a0=math.radians(20), a1=math.radians(140))
    ring(cv, 840, 596, 22, 8, INK,
         a0=math.radians(40), a1=math.radians(160))
    # sleep bubbles drifting up from the nose
    for cx, cy, r, a in ((748, 500, 13, 190), (716, 448, 19, 170),
                         (672, 384, 27, 150), (618, 306, 37, 125)):
        circle(cv, cx, cy, r, BUBBLE, a)
        circle(cv, cx - r * 0.35, cy - r * 0.35, r * 0.32,
               (255, 255, 255), 220)



def draw_clock(cv):
    cx, cy, r = 262, 478, 140
    # braced legs, whole body thrown into the push
    line(cv, cx - 52, cy + 118, cx - 118, cy + 262, 30, CLOCK_D)
    line(cv, cx + 58, cy + 116, cx + 122, cy + 248, 30, CLOCK_D)
    ellipse(cv, cx - 132, cy + 270, 44, 20, INK)             # shoes
    ellipse(cv, cx + 140, cy + 256, 44, 20, INK)
    # twin bells, shaking hard
    for sx in (-1, 1):
        bx, by = cx + sx * 104, cy - 138
        ellipse(cv, bx, by, 66, 50, BRASS_D, rot=sx * 0.55)
        ellipse(cv, bx - sx * 6, by - 8, 58, 42, BRASS, rot=sx * 0.55)
        ellipse(cv, bx - sx * 22, by - 24, 26, 14, (255, 232, 170),
                 200, rot=sx * 0.55)
        line(cv, cx + sx * 62, cy - 104, bx, by + 18, 16, STEEL_D)
        for k in range(3):                                   # shake arcs
            ring(cv, bx, by, 84 + k * 26, 8, BOLT, 235 - k * 60,
                 a0=math.radians(200 if sx < 0 else -80),
                 a1=math.radians(300 if sx < 0 else 20))
    # hammer between the bells, mid-swing
    line(cv, cx, cy - 128, cx + 34, cy - 196, 14, STEEL_D)
    circle(cv, cx + 40, cy - 202, 22, STEEL)
    circle(cv, cx, cy - 128, 15, STEEL_D)
    # body and face
    circle(cv, cx, cy, r + 10, CLOCK_D)
    circle(cv, cx, cy, r, CLOCK_RED)
    circle(cv, cx, cy, r - 26, FACE)
    ellipse(cv, cx - 52, cy - 66, 62, 34, (255, 255, 255), 120,
            rot=-0.5)
    for i in range(12):                                      # tick marks
        t = 2 * math.pi * i / 12
        big = i % 3 == 0
        line(cv, cx + (r - 48) * math.sin(t), cy - (r - 48) * math.cos(t),
             cx + (r - (34 if big else 40)) * math.sin(t),
             cy - (r - (34 if big else 40)) * math.cos(t),
             10 if big else 6, INK, 220)
    # hands: short, tucked between the eyes at wake-up time
    line(cv, cx, cy - 6, cx - 4, cy - 58, 13, INK)
    line(cv, cx, cy - 6, cx + 40, cy - 34, 10, CLOCK_D)
    circle(cv, cx, cy - 6, 10, INK)
    # screaming face: squeezed-shut eyes, angled brows, open mouth
    for sx in (-1, 1):
        ex = cx + sx * 46
        line(cv, ex - sx * 24, cy - 44, ex + sx * 20, cy - 26, 11, INK)
        line(cv, ex - sx * 24, cy - 8, ex + sx * 20, cy - 26, 11, INK)
        line(cv, ex - sx * 28, cy - 74, ex + sx * 24, cy - 54, 13, INK)
        circle(cv, cx + sx * 78, cy + 26, 20, PINK, 130)
    ellipse(cv, cx, cy + 52, 36, 44, (146, 58, 66))          # open mouth
    ellipse(cv, cx, cy + 76, 24, 18, PINK)
    poly(cv, [(cx - 30, cy + 16), (cx + 30, cy + 16), (cx + 24, cy + 34),
              (cx - 24, cy + 34)], (255, 255, 255))          # teeth
    # sweat flying off
    for x, y, s in ((cx - 168, cy - 60, 1.0), (cx - 196, cy + 30, 0.8),
                    (cx + 170, cy - 96, 0.9), (cx - 140, cy - 150, 0.7)):
        poly(cv, [(x, y - 26 * s), (x + 15 * s, y + 12 * s),
                  (x - 15 * s, y + 12 * s)], SWEAT)
        circle(cv, x, y + 12 * s, 15 * s, SWEAT)
        circle(cv, x - 5 * s, y + 6 * s, 5 * s, (255, 255, 255), 220)


def draw_paddles(cv):
    # defibrillator box on the bed, heart badge, dials (no text)
    poly(cv, rounded_rect_pts(66, 792, 196, 128, 26), STEEL_D)
    poly(cv, rounded_rect_pts(58, 782, 196, 128, 26), (226, 84, 84))
    poly(cv, heart_pts(118, 838, 34), (255, 240, 230))
    for i, col in enumerate((BOLT, (120, 220, 140), SWEAT)):
        circle(cv, 182 + i * 34, 820, 12, col)
    ring(cv, 214, 874, 24, 7, (255, 240, 230),
         a0=math.radians(160), a1=math.radians(380))
    line(cv, 214, 874, 230, 856, 7, (255, 240, 230))
    # cables snaking from the box to the paddles
    bezier(cv, (240, 830), (360, 880), (420, 760), (500, 664),
           13, INK)
    bezier(cv, (252, 862), (430, 920), (560, 830), (622, 742),
           13, INK)
    # the clock's arms, stretched to breaking point
    bezier(cv, (372, 530), (450, 520), (500, 530), (540, 545),
           30, CLOCK_D)
    bezier(cv, (356, 606), (460, 664), (550, 668), (604, 656),
           30, CLOCK_D)
    # paddles pressed hard into the belly: flat plates, handles up
    for px, py, rot in ((548, 630, 0.35), (652, 728, -0.15)):
        cr, sr = math.cos(rot), math.sin(rot)

        def rot_pt(dx, dy, px=px, py=py, cr=cr, sr=sr):
            return (px + dx * cr - dy * sr, py + dx * sr + dy * cr)

        plate = [rot_pt(dx, dy) for dx, dy in
                 ((-58, -30), (58, -30), (66, 6), (44, 34),
                  (-44, 34), (-66, 6))]
        poly(cv, plate, STEEL_D)                             # plate rim
        inner = [rot_pt(dx * 0.86, dy * 0.8) for dx, dy in
                 ((-58, -30), (58, -30), (66, 6), (44, 34),
                  (-44, 34), (-66, 6))]
        poly(cv, inner, STEEL)                               # plate
        hx, hy = rot_pt(-34, -78)
        bx, by = rot_pt(-20, -26)
        line(cv, bx, by, hx, hy, 32, INK)                    # handle
        circle(cv, hx, hy, 31, (255, 250, 240))              # glove
        for dx in (-16, 0, 16):
            line(cv, hx + dx, hy - 23, hx + dx, hy - 7, 6, STEEL_D, 180)
    # lightning crackling between the paddles and through the fur
    for x, y, h, w, rot in ((592, 664, 150, 74, 0.5),
                             (486, 560, 104, 54, -0.5),
                             (700, 640, 110, 56, 0.9),
                             (560, 760, 96, 50, -0.9),
                             (760, 540, 84, 44, 0.4),
                             (452, 700, 88, 46, 1.2)):
        poly(cv, bolt_pts(x, y, h, w, rot), BOLT_D)
        poly(cv, bolt_pts(x, y, h * 0.82, w * 0.66, rot), BOLT)
    for x, y in ((520, 540), (660, 580), (730, 700), (500, 730),
                  (612, 596), (690, 770)):
        circle(cv, x, y, 7, BOLT, 240)
        circle(cv, x, y, 3, (255, 250, 220), 255)


def render():
    rng = random.Random(20261218)
    cv = Canvas(S)
    draw_background(cv, rng)
    draw_bed(cv)
    draw_cat(cv)
    draw_clock(cv)
    draw_paddles(cv)
    # (no vignette: the night gradient already frames the scene)
    # box downsample SS x SS -> 1024
    out = bytearray(W * W * 3)
    px = cv.px
    for y in range(W):
        row = y * W * 3
        base = y * SS * S * 3
        for x in range(W):
            i = base + x * SS * 3
            r = g = b = 0
            for dy in range(SS):
                j = i + dy * S * 3
                for dx in range(SS):
                    k = j + dx * 3
                    r += px[k]
                    g += px[k + 1]
                    b += px[k + 2]
            o = row + x * 3
            n = SS * SS
            out[o] = r // n
            out[o + 1] = g // n
            out[o + 2] = b // n
    return out


def write_png(path, rgb):
    raw = bytearray()
    stride = W * 3
    for y in range(W):
        raw.append(0)
        raw += rgb[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        body = tag + data
        return (struct.pack(">I", len(data)) + body
                + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, W, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)
    return len(png)


def main():
    rgb = render()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    size = write_png(path, rgb)
    print("wrote %s 1024x1024 %d bytes" % (path, size))


if __name__ == "__main__":
    main()
