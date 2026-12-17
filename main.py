#!/usr/bin/env python3
"""The Feather Did Nothing.

A frantic twin-bell alarm clock leans in on tiptoe and tickles an
impossibly sleepy orange cat under the nose with an oversized feather.
The cat does not care at all.

Pure Python standard library only (math, os, struct, zlib).
Renders a 1024x1024 caption-free PNG to /output/entry.png
(override with the ENTRY_PNG environment variable).
No text, letters or numerals appear anywhere in the picture;
the clock face carries plain tick dots only.
"""

import math
import os
import struct
import zlib

SIZE = 1024
SS = 2  # supersampling factor for anti-aliasing


def col(hexstr):
    h = hexstr.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


# Palette
OUTLINE = col("#3A2A20")
CAT = col("#F59A3C")
CAT_DARK = col("#D96F1E")
CAT_SHADE = col("#E8842A")
CREAM = col("#FFF3DC")
PINK = col("#F28BA8")
PINK_DARK = col("#E56B8F")
TEAL = col("#1F8A8C")
TEAL_DARK = col("#14666B")
TEAL_LIGHT = col("#3FA8A6")
BRASS = col("#E8B84B")
BRASS_DARK = col("#C9932E")
FACE = col("#FFF6E2")
FEATHER = col("#FFFFFF")
FEATHER_SHADE = col("#DCE8F2")
FEATHER_LINE = col("#C9DCEC")
RUG = col("#5E7FA6")
RUG_DARK = col("#4A678C")
RUG_RING = col("#8A6FA8")
SWEAT = col("#7FC8E8")
MOUTH = col("#7A2E2E")
BUBBLE = col("#EAF6FF")


class Canvas:
    """Tiny scanline rasterizer on a supersampled RGB buffer."""

    def __init__(self, size, ss):
        self.ss = ss
        self.w = size * ss
        self.h = size * ss
        self.rows = [bytearray(self.w * 3) for _ in range(self.h)]

    # -- low level -----------------------------------------------------
    def span(self, y, x0, x1, color):
        if y < 0 or y >= self.h:
            return
        x0 = max(0, int(math.floor(x0)))
        x1 = min(self.w, int(math.ceil(x1)))
        if x1 <= x0:
            return
        self.rows[y][x0 * 3:x1 * 3] = bytes(color) * (x1 - x0)

    def gradient(self, top, bottom, y0=0.0, y1=float(SIZE)):
        for yy in range(self.h):
            t = (yy / self.ss - y0) / max(1.0, (y1 - y0))
            t = min(1.0, max(0.0, t))
            c = tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3))
            self.rows[yy][:] = bytes(c) * self.w

    # -- shapes (all coordinates in 1024-space) ------------------------
    def ellipse(self, cx, cy, rx, ry, color, rot=0.0):
        s = self.ss
        cx, cy, rx, ry = cx * s, cy * s, rx * s, ry * s
        if rot == 0.0:
            for y in range(int(cy - ry), int(cy + ry) + 1):
                dy = (y + 0.5 - cy) / ry
                if abs(dy) >= 1.0:
                    continue
                dx = rx * math.sqrt(1.0 - dy * dy)
                self.span(y, cx - dx, cx + dx, color)
            return
        a = math.radians(rot)
        c, sn = math.cos(a), math.sin(a)
        ex = math.sqrt((rx * c) ** 2 + (ry * sn) ** 2)
        ey = math.sqrt((rx * sn) ** 2 + (ry * c) ** 2)
        qa = (c / rx) ** 2 + (sn / ry) ** 2
        for y in range(int(cy - ey), int(cy + ey) + 1):
            dy = y + 0.5 - cy
            qb = 2.0 * dy * c * sn * (1.0 / rx ** 2 - 1.0 / ry ** 2)
            qc = dy * dy * ((sn / rx) ** 2 + (c / ry) ** 2) - 1.0
            disc = qb * qb - 4.0 * qa * qc
            if disc < 0:
                continue
            root = math.sqrt(disc)
            self.span(y, cx + (-qb - root) / (2 * qa),
                      cx + (-qb + root) / (2 * qa), color)

    def circle(self, cx, cy, r, color):
        self.ellipse(cx, cy, r, r, color)

    def outlined_ellipse(self, cx, cy, rx, ry, color, ow=6.0, rot=0.0):
        self.ellipse(cx, cy, rx + ow, ry + ow, OUTLINE, rot)
        self.ellipse(cx, cy, rx, ry, color, rot)

    def polygon(self, points, color):
        s = self.ss
        pts = [(x * s, y * s) for x, y in points]
        ys = [p[1] for p in pts]
        n = len(pts)
        for y in range(int(min(ys)), int(max(ys)) + 1):
            yy = y + 0.5
            nodes = []
            for i in range(n):
                x1, y1 = pts[i]
                x2, y2 = pts[(i + 1) % n]
                if (y1 <= yy < y2) or (y2 <= yy < y1):
                    nodes.append(x1 + (yy - y1) * (x2 - x1) / (y2 - y1))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                self.span(y, nodes[i], nodes[i + 1], color)

    def outlined_polygon(self, points, color, ow=6.0):
        self.polygon(points, color)
        self.polyline(points, ow, OUTLINE, closed=True)

    def capsule(self, x1, y1, x2, y2, r, color):
        """Thick segment with round caps, scanline intervals."""
        s = self.ss
        x1, y1, x2, y2, r = x1 * s, y1 * s, x2 * s, y2 * s, r * s
        dx, dy = x2 - x1, y2 - y1
        length = math.hypot(dx, dy)
        if length < 1e-6:  # duplicate point: just a round dot
            self.ellipse(x1 / s, y1 / s, r / s, r / s, color)
            return
        ux, uy = dx / length, dy / length
        nx, ny = -uy, ux
        for y in range(int(min(y1, y2) - r), int(max(y1, y2) + r) + 1):
            yy = y + 0.5
            intervals = []
            for ex, ey in ((x1, y1), (x2, y2)):
                ddy = yy - ey
                if abs(ddy) < r:
                    ddx = math.sqrt(r * r - ddy * ddy)
                    intervals.append((ex - ddx, ex + ddx))
            # strip: projection in [0, length], perpendicular dist <= r
            lo, hi = -1e18, 1e18
            ok = True
            for a_coef, b_coef, low, high in (
                    (ux, (yy - y1) * uy - x1 * ux, 0.0, length),
                    (nx, (yy - y1) * ny - x1 * nx, -r, r)):
                if abs(a_coef) < 1e-9:
                    if not (low <= b_coef <= high):
                        ok = False
                    continue
                t1 = (low - b_coef) / a_coef
                t2 = (high - b_coef) / a_coef
                lo = max(lo, min(t1, t2))
                hi = min(hi, max(t1, t2))
            if ok and hi >= lo:
                intervals.append((lo, hi))
            if not intervals:
                continue
            intervals.sort()
            cur0, cur1 = intervals[0]
            for a0, a1 in intervals[1:]:
                if a0 <= cur1:
                    cur1 = max(cur1, a1)
                else:
                    self.span(y, cur0, cur1, color)
                    cur0, cur1 = a0, a1
            self.span(y, cur0, cur1, color)

    def polyline(self, points, width, color, closed=False):
        pts = list(points)
        if closed:
            pts.append(pts[0])
        for i in range(len(pts) - 1):
            self.capsule(pts[i][0], pts[i][1], pts[i + 1][0],
                         pts[i + 1][1], width / 2.0, color)

    def outlined_capsule(self, x1, y1, x2, y2, r, color, ow=5.0):
        self.capsule(x1, y1, x2, y2, r + ow, OUTLINE)
        self.capsule(x1, y1, x2, y2, r, color)

    def arc(self, cx, cy, r, a0, a1, width, color, ry=None):
        ry = r if ry is None else ry
        steps = max(8, int(abs(a1 - a0) * max(r, ry) / 6.0))
        pts = []
        for i in range(steps + 1):
            a = math.radians(a0 + (a1 - a0) * i / steps)
            pts.append((cx + r * math.cos(a), cy + ry * math.sin(a)))
        self.polyline(pts, width, color)

    def bezier(self, p0, p1, p2, width, color):
        pts = []
        for i in range(25):
            t = i / 24.0
            mt = 1.0 - t
            pts.append((mt * mt * p0[0] + 2 * mt * t * p1[0] + t * t * p2[0],
                        mt * mt * p0[1] + 2 * mt * t * p1[1] + t * t * p2[1]))
        self.polyline(pts, width, color)

    def bezier_points(self, p0, p1, p2, steps=20):
        pts = []
        for i in range(steps + 1):
            t = i / steps
            mt = 1.0 - t
            pts.append((mt * mt * p0[0] + 2 * mt * t * p1[0] + t * t * p2[0],
                        mt * mt * p0[1] + 2 * mt * t * p1[1] + t * t * p2[1]))
        return pts

    def sparkle(self, cx, cy, r, color):
        pts = []
        for i in range(8):
            a = math.pi / 4 * i - math.pi / 2
            rad = r if i % 2 == 0 else r * 0.32
            pts.append((cx + rad * math.cos(a), cy + rad * math.sin(a)))
        self.polygon(pts, color)

    def teardrop(self, cx, cy, r, color, tilt=0.0):
        a = math.radians(tilt)
        ca, sa = math.cos(a), math.sin(a)

        def place(px, py):
            return (cx + px * ca - py * sa, cy + px * sa + py * ca)

        tip, left = place(0, -1.9 * r), place(-r, 0.1 * r)
        bottom, right = place(0, 1.05 * r), place(r, 0.1 * r)
        pts = self.bezier_points(tip, place(-0.55 * r, -0.9 * r), left)
        pts += self.bezier_points(left, place(-0.95 * r, 0.85 * r), bottom)
        pts += self.bezier_points(bottom, place(0.95 * r, 0.85 * r), right)
        pts += self.bezier_points(right, place(0.55 * r, -0.9 * r), tip)
        self.outlined_polygon(pts, color, ow=4.0)
        hx, hy = place(-0.32 * r, 0.3 * r)
        self.circle(hx, hy, 0.26 * r, col("#FFFFFF"))

    def downsample(self):
        """Average SSxSS blocks down to SIZE x SIZE rows of RGB bytes."""
        s = self.ss
        out = []
        for y in range(SIZE):
            row = bytearray(SIZE * 3)
            src = [self.rows[y * s + k] for k in range(s)]
            for x in range(SIZE):
                base = x * s * 3
                for ch in range(3):
                    total = 0
                    for k in range(s):
                        r = src[k]
                        for j in range(s):
                            total += r[base + j * 3 + ch]
                    row[x * 3 + ch] = total // (s * s)
            out.append(bytes(row))
        return out


def draw_scene(cv):
    # ---- background: warm dawn gradient, floor, rug ------------------
    cv.gradient(col("#FFD9B0"), col("#FFF3DC"))
    cv.ellipse(850, 140, 330, 230, col("#FFE2B8"))          # dawn glow
    cv.ellipse(850, 140, 240, 165, col("#FFE9C8"))
    cv.ellipse(512, 1060, 760, 300, col("#F2C894"))          # floor
    cv.outlined_ellipse(545, 815, 470, 140, RUG, ow=6)
    cv.ellipse(545, 815, 405, 112, RUG_RING)
    cv.ellipse(545, 815, 340, 88, RUG)
    cv.ellipse(700, 845, 300, 62, RUG_DARK)                  # cat shadow
    cv.ellipse(255, 825, 175, 40, RUG_DARK)                  # clock shadow

    # ---- cat tail (behind body), curled along the rug ----------------
    tail = [(525, 740), (465, 790), (440, 845), (465, 888), (545, 905),
            (640, 892)]
    cv.polyline(tail, 78, OUTLINE)
    cv.polyline(tail, 65, CAT)
    for tx, ty, ang in ((452, 838, 20), (495, 888, 55), (565, 900, 82)):
        a = math.radians(ang)
        cv.capsule(tx - 26 * math.cos(a), ty - 26 * math.sin(a),
                   tx + 26 * math.cos(a), ty + 26 * math.sin(a),
                   10, CAT_DARK)
    cv.capsule(612, 896, 640, 892, 30, CREAM)                # tail tip

    # ---- cat body: huge, sprawled, belly up --------------------------
    cv.outlined_ellipse(715, 672, 282, 188, CAT, ow=7, rot=-7)
    cv.ellipse(760, 720, 230, 130, CAT_SHADE, rot=-7)        # cel shade
    cv.outlined_ellipse(722, 688, 185, 128, CREAM, ow=5, rot=-7)  # belly
    for sx, sy, ang in ((520, 600, 65), (565, 655, 75), (905, 600, -55),
                        (935, 665, -70)):
        a = math.radians(ang)
        cv.capsule(sx - 34 * math.cos(a), sy - 34 * math.sin(a),
                   sx + 34 * math.cos(a), sy + 34 * math.sin(a),
                   12, CAT_DARK)

    # raised hind paw with pink toe beans
    cv.outlined_capsule(875, 720, 938, 625, 52, CAT, ow=6)
    cv.outlined_ellipse(950, 592, 56, 72, CREAM, ow=6, rot=18)
    cv.ellipse(950, 618, 26, 20, PINK, rot=18)
    for bx, by in ((918, 552), (950, 540), (982, 554)):
        cv.ellipse(bx, by, 13, 17, PINK)

    # front paw resting on the belly
    cv.outlined_capsule(610, 640, 690, 725, 40, CAT, ow=6)
    cv.outlined_ellipse(700, 738, 48, 36, CREAM, ow=5, rot=-20)
    for tx in (-13, 11):
        cv.capsule(700 + tx, 722, 696 + tx, 740, 3.5, OUTLINE)

    # ---- cat head -----------------------------------------------------
    # ears (right one twitching)
    cv.outlined_polygon([(585, 330), (565, 205), (690, 265)], CAT, ow=6)
    cv.polygon([(598, 305), (588, 238), (655, 272)], PINK)
    cv.outlined_polygon([(790, 262), (885, 185), (905, 330)], CAT, ow=6)
    cv.polygon([(812, 272), (868, 222), (880, 305)], PINK)
    cv.arc(905, 215, 42, -70, 35, 7, OUTLINE)                # ear twitch
    cv.arc(918, 215, 66, -60, 28, 7, OUTLINE)

    cv.outlined_ellipse(725, 418, 188, 168, CAT, ow=7)
    cv.ellipse(790, 480, 130, 105, CAT_SHADE)                # cheek shade
    cv.ellipse(725, 418, 188, 168, CAT)                      # repaint top
    cv.ellipse(725, 335, 150, 80, CAT)                       # keep shade low
    for sx in (675, 725, 775):                               # forehead stripes
        cv.capsule(sx, 262, sx, 312, 11, CAT_DARK)
    for sx, sy, ang in ((880, 458, -20),):                   # cheek stripe
        a = math.radians(ang)
        cv.capsule(sx - 30 * math.cos(a), sy - 30 * math.sin(a),
                   sx + 30 * math.cos(a), sy + 30 * math.sin(a),
                   10, CAT_DARK)

    # muzzle, nose, blissful mouth, tongue tip
    cv.outlined_ellipse(668, 505, 98, 68, CREAM, ow=5)
    cv.outlined_ellipse(625, 486, 26, 19, PINK_DARK, ow=4)
    cv.circle(617, 479, 6, col("#FFFFFF"))
    cv.bezier((625, 505), (640, 528), (668, 522), 6, OUTLINE)
    cv.bezier((668, 522), (692, 530), (706, 512), 6, OUTLINE)
    cv.outlined_ellipse(672, 548, 24, 30, PINK, ow=4)       # tongue tip
    cv.capsule(672, 532, 672, 562, 3.5, PINK_DARK)
    # whiskers
    for wy, tilt in ((500, -14), (522, 2), (544, 18)):
        cv.capsule(590, wy, 505, wy + tilt, 3.5, OUTLINE)
    # one tiny nose-wrinkle line (the feather is working... barely)
    cv.arc(618, 458, 26, 215, 300, 5, OUTLINE)

    # closed blissful eyes (one peeking out from under the draped paw)
    cv.arc(628, 420, 36, 25, 155, 9, OUTLINE)
    cv.arc(806, 448, 34, 25, 155, 9, OUTLINE)
    # rosy cheeks
    cv.ellipse(588, 472, 26, 16, col("#F7B27A"))
    cv.ellipse(852, 482, 28, 17, col("#F7B27A"))

    # paw draped over the eyes, flopped down from the top of the head
    cv.outlined_capsule(878, 302, 768, 382, 40, CAT, ow=6)
    cv.capsule(822, 322, 798, 362, 11, CAT_DARK)
    cv.outlined_ellipse(736, 400, 52, 38, CAT, ow=6, rot=24)
    for tx in (-20, 2):
        cv.capsule(736 + tx, 382, 728 + tx, 404, 3.5, OUTLINE)

    # ---- clock legs (tiptoe, one foot off the ground) -----------------
    cv.outlined_capsule(175, 660, 152, 782, 17, TEAL_DARK, ow=5)
    cv.outlined_ellipse(150, 798, 52, 22, BRASS, ow=5, rot=-8)
    cv.outlined_capsule(345, 655, 392, 728, 17, TEAL_DARK, ow=5)
    cv.outlined_ellipse(408, 738, 50, 21, BRASS, ow=5, rot=24)

    # winding key on the left side, spinning
    cv.capsule(88, 545, 48, 545, 11, OUTLINE)
    cv.capsule(88, 545, 48, 545, 6, BRASS_DARK)
    cv.outlined_ellipse(38, 512, 24, 34, BRASS, ow=5)
    cv.outlined_ellipse(38, 580, 24, 34, BRASS, ow=5)
    cv.arc(40, 546, 78, 130, 215, 6, OUTLINE)
    cv.arc(40, 546, 100, 140, 205, 6, OUTLINE)

    # ---- clock bells + hammer (shaking) -------------------------------
    cv.capsule(185, 385, 145, 332, 13, OUTLINE)
    cv.capsule(330, 385, 372, 332, 13, OUTLINE)
    cv.outlined_ellipse(132, 315, 84, 57, BRASS, ow=6, rot=-38)
    cv.ellipse(110, 294, 30, 15, col("#F6D488"), rot=-38)
    cv.outlined_ellipse(386, 315, 84, 57, BRASS, ow=6, rot=38)
    cv.ellipse(408, 294, 30, 15, col("#F6D488"), rot=38)
    cv.capsule(258, 360, 258, 300, 9, OUTLINE)               # hammer stem
    cv.circle(258, 290, 26, OUTLINE)
    cv.circle(258, 290, 20, BRASS_DARK)
    cv.arc(258, 290, 44, 200, 250, 6, OUTLINE)               # hammer blur
    cv.arc(258, 290, 44, 290, 340, 6, OUTLINE)
    cv.arc(132, 315, 108, 145, 225, 7, OUTLINE)              # bell shake arcs
    cv.arc(386, 315, 108, -45, 35, 7, OUTLINE)

    # ---- clock body ----------------------------------------------------
    cv.outlined_ellipse(258, 518, 182, 182, TEAL, ow=7)
    cv.ellipse(258, 600, 160, 105, TEAL_DARK)                # casing shade
    cv.ellipse(258, 518, 182, 150, TEAL)
    cv.outlined_ellipse(258, 518, 152, 152, FACE, ow=6)
    # strain cracks on the casing
    cv.polyline([(108, 440), (132, 468), (118, 492)], 5, TEAL_DARK)
    cv.polyline([(398, 585), (376, 608), (390, 632)], 5, TEAL_DARK)
    cv.polyline([(150, 655), (172, 638), (196, 652)], 5, TEAL_DARK)
    # plain tick dots only -- no numerals
    for i in range(12):
        a = math.radians(i * 30 - 90)
        r = 128
        cv.circle(258 + r * math.cos(a), 518 + r * math.sin(a),
                  9 if i % 3 == 0 else 6, TEAL_DARK)
    # little hands, both pointing at the cat's side of the morning
    cv.capsule(258, 518, 294, 542, 8, OUTLINE)
    cv.capsule(258, 518, 258, 474, 8, OUTLINE)
    cv.circle(258, 518, 13, BRASS_DARK)
    cv.circle(258, 518, 13, OUTLINE)
    cv.circle(258, 518, 8, BRASS)

    # panicked bulging eyes, staring at the cat
    for ex, ey in ((198, 448), (302, 442)):
        cv.circle(ex, ey, 42, OUTLINE)
        cv.circle(ex, ey, 36, col("#FFFFFF"))
        cv.circle(ex + 16, ey + 2, 15, OUTLINE)
        cv.circle(ex + 21, ey - 4, 5, col("#FFFFFF"))
    cv.arc(198, 428, 46, 205, 320, 8, OUTLINE)               # raised brows
    cv.arc(302, 422, 46, 220, 335, 8, OUTLINE)
    # screaming open mouth
    cv.outlined_ellipse(252, 600, 46, 58, MOUTH, ow=6)
    cv.ellipse(252, 632, 30, 24, PINK_DARK)
    cv.polygon([(226, 550), (278, 550), (272, 574), (232, 574)],
               col("#FFFFFF"))                               # top teeth
    cv.ellipse(168, 545, 24, 15, col("#F2A65A"))             # strained cheeks
    cv.ellipse(342, 540, 24, 15, col("#F2A65A"))

    # sweat drops flying
    cv.teardrop(62, 382, 19, SWEAT, tilt=-42)
    cv.teardrop(478, 398, 17, SWEAT, tilt=38)
    cv.teardrop(66, 470, 14, SWEAT, tilt=-58)

    # ---- the oversized feather ----------------------------------------
    base = (382, 624)
    tip = (612, 502)
    ax, ay = tip[0] - base[0], tip[1] - base[1]
    alen = math.hypot(ax, ay)
    nx, ny = -ay / alen, ax / alen
    upper, lower = [], []
    for i in range(41):
        t = i / 40.0
        # fluffy plume: narrow at the quill, widest past the middle,
        # tapering to the soft point that touches the cat's nose
        wdt = 92 * math.sin(math.pi * (0.06 + 0.88 * t)) ** 0.8
        wdt *= 1.0 - 0.30 * t
        if i == 40:
            wdt = 0.0
        px, py = base[0] + ax * t, base[1] + ay * t
        upper.append((px + nx * wdt, py + ny * wdt))
        lower.append((px - nx * wdt * 0.78, py - ny * wdt * 0.78))
    plume = upper + lower[::-1]
    cv.polygon(plume, FEATHER)
    # thin pale blue-grey shade strip along the bottom edge only
    # (the +normal side of the plume faces down-right)
    inner = [(upper[i][0] - nx * 15, upper[i][1] - ny * 15)
             for i in range(41)]
    cv.polygon(inner + upper[::-1], FEATHER_SHADE)
    # barbs: fine curved fibres sweeping from the shaft toward the tip
    for i in range(5, 37, 4):
        t = i / 40.0
        px, py = base[0] + ax * t, base[1] + ay * t
        for edge in (upper[i], lower[i]):
            ex = px + (edge[0] - px) * 0.78 + ax / alen * 52
            ey = py + (edge[1] - py) * 0.78 + ay / alen * 52
            mx = (px + ex) / 2 + ax / alen * 16
            my = (py + ey) / 2 + ay / alen * 16
            cv.bezier((px, py), (mx, my), (ex, ey), 3.2, FEATHER_LINE)
    cv.polyline(plume, 6, OUTLINE, closed=True)
    # shaft, extending past the plume base as the quill; it stops
    # short of the soft tip so the plume itself tickles the nose
    shaft_end = (base[0] + ax * 0.78, base[1] + ay * 0.78)
    cv.capsule(352, 638, shaft_end[0], shaft_end[1], 7, OUTLINE)
    cv.capsule(352, 638, shaft_end[0], shaft_end[1], 4, col("#E8D9B8"))

    # sparkles where the feather meets the nose
    cv.sparkle(658, 452, 17, BRASS)
    cv.sparkle(596, 532, 12, BRASS)

    # ---- clock arms straining to hold the feather ----------------------
    cv.outlined_capsule(405, 555, 455, 592, 13, TEAL_DARK, ow=5)
    cv.outlined_capsule(392, 645, 425, 630, 13, TEAL_DARK, ow=5)
    # mitten hands gripping the shaft
    for hx, hy in ((460, 590), (426, 628)):
        cv.outlined_ellipse(hx, hy, 27, 22, col("#FFFFFF"), ow=5, rot=-28)
        for fx in (-10, 8):
            cv.capsule(hx + fx, hy - 12, hx + fx + 5, hy + 5, 3.5, OUTLINE)

    # ---- sleep bubbles drifting up from the cat ------------------------
    for bx, by, br in ((742, 228, 22), (838, 148, 33), (940, 76, 46)):
        cv.circle(bx, by, br, OUTLINE)
        cv.circle(bx, by, br - 4, BUBBLE)
        cv.circle(bx - br * 0.35, by - br * 0.35, br * 0.26,
                  col("#FFFFFF"))


def write_png(path, rows):
    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    raw = b"".join(b"\x00" + row for row in rows)
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9))
           + chunk(b"IEND", b""))
    parent = os.path.dirname(os.path.abspath(path))
    os.makedirs(parent, exist_ok=True)
    with open(path, "wb") as fh:
        fh.write(png)


def main():
    cv = Canvas(SIZE, SS)
    draw_scene(cv)
    out = os.environ.get("ENTRY_PNG", "/output/entry.png")
    write_png(out, cv.downsample())


if __name__ == "__main__":
    main()
