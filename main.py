import math
import os
import struct
import zlib

W = 1024
H = 1024
buf = bytearray(W * H * 3)

# Palette
CREAM_WALL = (245, 232, 205)
FLOOR = (196, 150, 105)
FLOOR_DARK = (170, 126, 84)
RUG = (170, 90, 80)
RUG_IN = (205, 125, 105)
DARK = (42, 38, 48)
TEAL = (30, 90, 100)
TEAL_LIGHT = (90, 180, 190)
PALE = (220, 240, 240)
RED_ORANGE = (238, 82, 42)
GOLD = (245, 183, 49)
GOLD_DARK = (214, 145, 28)
CLOCK_FACE = (255, 250, 235)
WIND = (205, 235, 245)
WIND_WHITE = (250, 253, 255)
GREY = (150, 165, 170)
ORANGE = (240, 140, 45)
ORANGE_DARK = (205, 102, 28)
ORANGE_LIGHT = (252, 178, 92)
CREAM = (255, 240, 215)
PINK = (250, 150, 160)
RED = (205, 55, 55)
RED_DARK = (170, 38, 42)
TEAL_CUSHION = (45, 145, 150)
SWEAT = (110, 195, 240)
WHITE = (255, 255, 255)
BLACK = (30, 28, 36)
PAPER = (255, 248, 220)
LEAF = (120, 190, 110)


def set_px(x, y, color):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        buf[i] = color[0]
        buf[i + 1] = color[1]
        buf[i + 2] = color[2]


def fill_rect(x0, y0, x1, y1, color):
    x0 = max(0, int(x0)); x1 = min(W - 1, int(x1))
    y0 = max(0, int(y0)); y1 = min(H - 1, int(y1))
    for y in range(y0, y1 + 1):
        base = (y * W + x0) * 3
        for x in range(x0, x1 + 1):
            i = base + (x - x0) * 3
            buf[i] = color[0]
            buf[i + 1] = color[1]
            buf[i + 2] = color[2]


def fill_ellipse(cx, cy, rx, ry, color):
    cx = float(cx); cy = float(cy); rx = float(rx); ry = float(ry)
    y0 = max(0, int(cy - ry)); y1 = min(H - 1, int(cy + ry) + 1)
    for y in range(y0, y1 + 1):
        dy = (y - cy) / ry if ry else 0
        if abs(dy) > 1:
            continue
        dx = rx * math.sqrt(max(0.0, 1.0 - dy * dy))
        x0 = max(0, int(cx - dx)); x1 = min(W - 1, int(cx + dx) + 1)
        for x in range(x0, x1 + 1):
            set_px(x, y, color)


def fill_circle(cx, cy, r, color):
    fill_ellipse(cx, cy, r, r, color)


def fill_polygon(points, color):
    if len(points) < 3:
        return
    ys = [p[1] for p in points]
    y0 = max(0, int(min(ys))); y1 = min(H - 1, int(max(ys)) + 1)
    n = len(points)
    for y in range(y0, y1 + 1):
        xs = []
        for i in range(n):
            x1, y1p = points[i]
            x2, y2p = points[(i + 1) % n]
            if (y1p <= y < y2p) or (y2p <= y < y1p):
                if y2p == y1p:
                    continue
                t = (y - y1p) / (y2p - y1p)
                xs.append(x1 + t * (x2 - x1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            xa = max(0, int(xs[i])); xb = min(W - 1, int(xs[i + 1]) + 1)
            for x in range(xa, xb + 1):
                set_px(x, y, color)


def triangle(p1, p2, p3, color):
    fill_polygon([p1, p2, p3], color)


def thick_line(x1, y1, x2, y2, width, color):
    dist = math.hypot(x2 - x1, y2 - y1)
    steps = max(1, int(dist * 1.5))
    r = width / 2.0
    for i in range(steps + 1):
        t = i / steps
        fill_circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, r, color)


def arc(cx, cy, r, a0, a1, width, color):
    span = a1 - a0
    steps = max(8, int(abs(span) * r * 1.5))
    for i in range(steps + 1):
        a = a0 + span * i / steps
        fill_circle(cx + r * math.cos(a), cy + r * math.sin(a), width / 2.0, color)


def ring(cx, cy, r, width, color):
    arc(cx, cy, r, 0, math.tau, width, color)


def wavy_line(x0, x1, y_base, amp, wavelength, width, color, phase=0.0):
    steps = max(10, int((x1 - x0) * 1.2))
    for i in range(steps + 1):
        t = i / steps
        x = x0 + (x1 - x0) * t
        taper = math.sin(math.pi * min(1.0, max(0.0, t))) ** 0.3
        y = y_base + amp * taper * math.sin(phase + (x - x0) / wavelength * math.tau)
        r = (width / 2.0) * (0.55 + 0.45 * taper)
        fill_circle(x, y, r, color)


def rotated_ellipse(cx, cy, rx, ry, angle, color):
    R = max(rx, ry)
    ca = math.cos(-angle); sa = math.sin(-angle)
    for y in range(max(0, int(cy - R)), min(H - 1, int(cy + R) + 1) + 1):
        for x in range(max(0, int(cx - R)), min(W - 1, int(cx + R) + 1) + 1):
            dx = x - cx; dy = y - cy
            lx = dx * ca - dy * sa
            ly = dx * sa + dy * ca
            if (lx / rx) ** 2 + (ly / ry) ** 2 <= 1.0:
                set_px(x, y, color)


def drop(cx, cy, size, color, tilt=0.6):
    fill_circle(cx, cy, size, color)
    tip_x = cx - size * 1.4 * math.cos(tilt)
    tip_y = cy - size * 1.6 * math.sin(tilt) - size * 0.4
    triangle((cx - size * 0.75, cy - size * 0.2),
             (cx + size * 0.75, cy - size * 0.2),
             (tip_x, tip_y), color)
    fill_circle(cx - size * 0.3, cy - size * 0.3, size * 0.28, WHITE)


def write_png(path):
    raw = bytearray()
    row_bytes = W * 3
    for y in range(H):
        raw.append(0)
        raw.extend(buf[y * row_bytes:(y + 1) * row_bytes])
    compressed = zlib.compress(bytes(raw), 9)

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        crc = zlib.crc32(tag + data) & 0xFFFFFFFF
        return c + struct.pack(">I", crc)

    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", ihdr)
           + chunk(b"IDAT", compressed)
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)


def draw_scene():
    # ---- Background: cream wall, floor, baseboard, rug ----
    fill_rect(0, 0, W - 1, 736, CREAM_WALL)
    fill_rect(0, 737, W - 1, H - 1, FLOOR)
    for i, y in enumerate((800, 875, 950)):
        thick_line(0, y, W, y - 18, 5, FLOOR_DARK)
    fill_rect(0, 718, W - 1, 742, (250, 242, 220))
    fill_rect(0, 740, W - 1, 748, DARK)
    # soft wall circles for warmth (very subtle, flat)
    fill_circle(880, 150, 120, (250, 240, 214))
    fill_circle(90, 110, 80, (250, 240, 214))
    # rug
    fill_ellipse(640, 838, 340, 102, DARK)
    fill_ellipse(640, 830, 330, 95, RUG)
    fill_ellipse(640, 830, 268, 70, RUG_IN)
    fill_ellipse(640, 830, 195, 46, RUG)

    # ---- Fan stand (behind clock) ----
    thick_line(300, 580, 205, 838, 24, DARK)
    thick_line(300, 580, 300, 852, 24, DARK)
    thick_line(300, 580, 405, 838, 24, DARK)
    thick_line(300, 580, 205, 838, 13, TEAL)
    thick_line(300, 580, 300, 852, 13, TEAL)
    thick_line(300, 580, 405, 838, 13, TEAL)
    fill_ellipse(198, 842, 34, 13, DARK)
    fill_ellipse(300, 856, 36, 13, DARK)
    fill_ellipse(412, 842, 34, 13, DARK)
    thick_line(300, 770, 300, 545, 34, DARK)
    thick_line(300, 770, 300, 545, 22, TEAL)
    fill_circle(300, 620, 24, DARK)
    fill_circle(300, 620, 16, GOLD)

    # ---- Giant fan head ----
    fx, fy = 310, 400
    # motion arcs around ring (left / top-left)
    arc(fx, fy, 248, math.pi * 0.72, math.pi * 1.28, 13, TEAL_LIGHT)
    arc(fx, fy, 272, math.pi * 0.82, math.pi * 1.18, 10, GREY)
    arc(fx, fy, 248, math.pi * 1.55, math.pi * 1.85, 11, TEAL_LIGHT)
    # outer ring + inner disc
    fill_circle(fx, fy, 228, DARK)
    fill_circle(fx, fy, 215, TEAL)
    fill_circle(fx, fy, 189, PALE)
    # 3 big blades
    for k in range(3):
        ang = -math.pi / 2 + k * math.tau / 3 + 0.35
        bx = fx + 98 * math.cos(ang)
        by = fy + 98 * math.sin(ang)
        rotated_ellipse(bx, by, 118, 64, ang + 0.65, DARK)
        rotated_ellipse(bx, by, 108, 55, ang + 0.65, TEAL_LIGHT)
        rotated_ellipse(bx - 18 * math.cos(ang), by - 18 * math.sin(ang),
                        72, 34, ang + 0.65, (140, 210, 215))
    # grille: concentric rings + spokes
    for r in (70, 120, 170):
        ring(fx, fy, r, 5, GREY)
    for k in range(8):
        a = k * math.tau / 8 + 0.2
        thick_line(fx + 44 * math.cos(a), fy + 44 * math.sin(a),
                   fx + 186 * math.cos(a), fy + 186 * math.sin(a), 5, GREY)
    ring(fx, fy, 189, 7, TEAL)
    # hub
    fill_circle(fx, fy, 50, DARK)
    fill_circle(fx, fy, 42, RED_ORANGE)
    fill_circle(fx - 13, fy - 14, 13, (255, 150, 105))

    # ---- Wind streaks blasting right ----
    wavy_line(470, 955, 300, 22, 210, 26, WIND, 0.4)
    wavy_line(500, 975, 372, 26, 240, 32, WIND_WHITE, 2.1)
    wavy_line(480, 920, 448, 20, 200, 24, WIND, 4.0)
    wavy_line(515, 965, 520, 24, 230, 30, WIND_WHITE, 1.2)
    wavy_line(470, 885, 592, 18, 190, 22, WIND, 3.3)
    wavy_line(540, 800, 650, 14, 170, 18, WIND_WHITE, 5.1)
    # thin echo streaks
    wavy_line(520, 900, 335, 16, 220, 9, TEAL_LIGHT, 1.0)
    wavy_line(540, 930, 485, 16, 220, 9, TEAL_LIGHT, 2.6)
    # curling gust spirals where the blast hits the far wall
    arc(948, 318, 30, math.pi * 0.9, math.pi * 2.5, 11, WIND)
    arc(948, 318, 15, math.pi * 0.9, math.pi * 2.5, 9, WIND_WHITE)
    arc(932, 538, 26, math.pi * 0.9, math.pi * 2.5, 10, WIND)

    # flying papers / leaves
    def paper(cx, cy, s, ang, color):
        pts = []
        for dx, dy in ((-1, -0.7), (1, -0.7), (1, 0.7), (-1, 0.7)):
            rx = dx * s * math.cos(ang) - dy * s * math.sin(ang)
            ry = dx * s * math.sin(ang) + dy * s * math.cos(ang)
            pts.append((cx + rx, cy + ry))
        big = [(cx + (x - cx) * 1.18, cy + (y - cy) * 1.18) for x, y in pts]
        fill_polygon(big, DARK)
        fill_polygon(pts, color)
    paper(690, 330, 42, -0.35, PAPER)
    paper(845, 470, 36, 0.45, WHITE)
    paper(640, 545, 30, 0.9, LEAF)
    paper(905, 600, 26, -0.7, LEAF)

    # ---- Cushion under cat head ----
    fill_ellipse(562, 792, 142, 46, DARK)
    fill_ellipse(562, 784, 132, 40, TEAL_CUSHION)
    fill_ellipse(562, 776, 104, 28, (80, 175, 180))

    # ---- Cat body (curled, asleep) ----
    # tail behind / around front later; body first
    fill_ellipse(700, 768, 228, 128, DARK)
    fill_ellipse(700, 760, 215, 120, ORANGE)
    fill_ellipse(665, 725, 165, 82, ORANGE_LIGHT)
    # back stripes (thick arcs)
    for cx, r in ((610, 95), (675, 108), (745, 112), (812, 100)):
        arc(cx, 800, r, math.pi * 1.18, math.pi * 1.62, 17, ORANGE_DARK)
    # fur tufts swept right along the back
    for tx, ty in ((560, 668), (640, 645), (725, 642), (805, 655), (868, 690)):
        triangle((tx - 16, ty + 18), (tx + 6, ty - 14), (tx + 58, ty + 12), ORANGE)
        triangle((tx - 8, ty + 16), (tx + 8, ty - 6), (tx + 46, ty + 12), ORANGE_DARK)
    # blanket over rear half, corner flapping right
    fill_ellipse(818, 752, 148, 112, DARK)
    fill_ellipse(818, 745, 138, 104, RED)
    fill_ellipse(795, 712, 105, 68, (222, 85, 80))
    for bx in (745, 800, 855):
        arc(bx, 800, 95, math.pi * 1.2, math.pi * 1.55, 12, RED_DARK)
    # flapping corner
    fill_polygon([(872, 668), (998, 602), (952, 706), (888, 726)], DARK)
    fill_polygon([(878, 674), (982, 618), (942, 698), (890, 714)], RED)
    fill_polygon([(900, 668), (982, 618), (930, 690)], (232, 100, 92))
    # tail curving around the front, striped
    arc(690, 790, 185, math.pi * 0.08, math.pi * 0.92, 46, DARK)
    arc(690, 790, 185, math.pi * 0.08, math.pi * 0.92, 34, ORANGE)
    for a in (0.25, 0.45, 0.65, 0.82):
        tx = 690 + 185 * math.cos(math.pi * a)
        ty = 790 + 185 * math.sin(math.pi * a)
        thick_line(tx - 6, ty - 16, tx + 10, ty + 16, 13, ORANGE_DARK)
    fill_ellipse(882, 842, 42, 28, CREAM)

    # ---- Cat head ----
    # ears: left up, right folded flat by wind
    triangle((492, 650), (508, 548), (578, 618), DARK)
    triangle((502, 642), (514, 566), (566, 618), ORANGE)
    triangle((514, 628), (520, 584), (552, 616), PINK)
    triangle((600, 612), (718, 588), (640, 668), DARK)
    triangle((606, 620), (700, 600), (638, 658), ORANGE)
    triangle((620, 626), (678, 612), (640, 648), PINK)
    fill_circle(565, 700, 100, DARK)
    fill_circle(565, 700, 92, ORANGE)
    fill_ellipse(545, 735, 62, 48, ORANGE_LIGHT)
    # forehead stripes
    for sx in (528, 565, 602):
        thick_line(sx, 620, sx + 14, 652, 11, ORANGE_DARK)
    # cheek fur swept right
    triangle((638, 700), (700, 688), (640, 732), ORANGE)
    triangle((632, 740), (688, 742), (628, 766), ORANGE)
    # blissful closed eye (happy arc), nose, tiny mouth
    arc(532, 700, 30, math.pi * 1.08, math.pi * 1.92, 11, DARK)
    arc(612, 694, 24, math.pi * 1.08, math.pi * 1.92, 10, DARK)
    fill_ellipse(572, 728, 15, 10, PINK)
    arc(560, 738, 16, math.pi * 0.1, math.pi * 0.75, 7, DARK)
    arc(588, 738, 16, math.pi * 0.25, math.pi * 0.9, 7, DARK)
    # blush
    fill_ellipse(492, 728, 24, 13, (250, 170, 130))
    fill_ellipse(642, 722, 22, 12, (250, 170, 130))
    # whiskers swept back horizontally (to the right, with the wind)
    for wy, tilt in ((716, -8), (732, 2), (748, 12)):
        thick_line(592, wy, 712, wy + tilt, 6, WHITE)
        thick_line(548, wy, 452, wy + tilt - 4, 6, WHITE)
    # front paws tucked (cream)
    fill_ellipse(540, 812, 62, 30, DARK)
    fill_ellipse(540, 806, 54, 25, CREAM)
    fill_ellipse(648, 820, 58, 28, DARK)
    fill_ellipse(648, 814, 50, 23, CREAM)
    for px in (522, 548, 630, 656):
        thick_line(px, 792, px, 812, 6, ORANGE_DARK)
    # sleep bubbles rising from head
    for bx, by, br in ((492, 592, 17), (452, 532, 23), (404, 458, 31)):
        fill_circle(bx, by, br, (215, 240, 250))
        ring(bx, by, br - 2, 5, (160, 205, 225))
        fill_circle(bx - br * 0.35, by - br * 0.35, br * 0.28, WHITE)

    # ---- Alarm clock character, leaning right into the effort ----
    # legs / feet (braced)
    thick_line(185, 748, 158, 822, 30, DARK)
    thick_line(185, 748, 158, 822, 19, RED_ORANGE)
    thick_line(292, 752, 322, 818, 30, DARK)
    thick_line(292, 752, 322, 818, 19, RED_ORANGE)
    fill_ellipse(146, 832, 46, 20, DARK)
    fill_ellipse(146, 826, 40, 16, GOLD)
    fill_ellipse(336, 828, 46, 20, DARK)
    fill_ellipse(336, 822, 40, 16, GOLD)
    # arm stretched up gripping the fan stand
    thick_line(318, 640, 306, 552, 34, DARK)
    thick_line(318, 640, 306, 552, 22, RED_ORANGE)
    fill_circle(305, 548, 27, DARK)
    fill_circle(305, 548, 20, GOLD)
    for gx in (290, 305, 320):
        thick_line(gx, 532, gx, 562, 7, DARK)
    # other arm pushing right, toward the cat
    thick_line(332, 706, 428, 668, 34, DARK)
    thick_line(332, 706, 428, 668, 22, RED_ORANGE)
    fill_circle(438, 664, 28, DARK)
    fill_circle(438, 664, 21, GOLD)
    for fx2, fy2 in ((452, 646), (460, 664), (452, 682)):
        thick_line(438, 664, fx2, fy2, 11, GOLD)
    # bells + hammer (drawn before body rim overlaps their bases)
    thick_line(168, 578, 138, 530, 16, DARK)
    thick_line(302, 572, 338, 524, 16, DARK)
    rotated_ellipse(132, 522, 62, 40, -0.55, DARK)
    rotated_ellipse(132, 522, 54, 33, -0.55, GOLD)
    rotated_ellipse(118, 510, 30, 16, -0.55, (255, 215, 110))
    rotated_ellipse(346, 516, 62, 40, 0.55, DARK)
    rotated_ellipse(346, 516, 54, 33, 0.55, GOLD)
    rotated_ellipse(332, 504, 30, 16, 0.55, (255, 215, 110))
    thick_line(235, 566, 252, 512, 14, DARK)
    fill_circle(256, 504, 20, DARK)
    fill_circle(256, 504, 14, RED_ORANGE)
    # body: dark rim, cream face, leaning right (features shifted right)
    fill_circle(235, 665, 112, DARK)
    fill_circle(235, 665, 104, RED_ORANGE)
    fill_circle(242, 665, 92, CLOCK_FACE)
    # tick marks
    for k in range(12):
        a = k * math.tau / 12
        r1 = 78 if k % 3 == 0 else 83
        thick_line(242 + r1 * math.cos(a), 665 + r1 * math.sin(a),
                   242 + 88 * math.cos(a), 665 + 88 * math.sin(a),
                   7 if k % 3 == 0 else 5, DARK)
    # hands pointing ~7:00 (minute up, hour down-left), behind face features
    thick_line(242, 672, 242, 600, 10, DARK)
    thick_line(242, 672, 205, 722, 13, DARK)
    # wide panicked eyes, pupils looking right at the cat
    fill_circle(205, 640, 30, DARK)
    fill_circle(205, 640, 25, WHITE)
    fill_circle(282, 636, 32, DARK)
    fill_circle(282, 636, 27, WHITE)
    fill_circle(218, 642, 12, BLACK)
    fill_circle(297, 638, 13, BLACK)
    fill_circle(222, 637, 4, WHITE)
    fill_circle(301, 633, 4, WHITE)
    # raised brows
    arc(205, 618, 30, math.pi * 1.15, math.pi * 1.85, 10, DARK)
    arc(282, 612, 32, math.pi * 1.15, math.pi * 1.85, 10, DARK)
    # open shouting mouth
    fill_ellipse(252, 722, 34, 42, DARK)
    fill_ellipse(252, 728, 25, 33, (120, 30, 40))
    fill_ellipse(252, 746, 17, 13, PINK)
    fill_rect(232, 686, 272, 698, WHITE)
    # sweat drops flying off
    drop(118, 610, 17, SWEAT, 0.9)
    drop(96, 682, 14, SWEAT, 0.4)
    drop(368, 596, 15, SWEAT, 0.2)
    drop(150, 470, 13, SWEAT, 1.1)
    # effort / shout arcs toward the cat
    arc(430, 700, 58, -0.65, 0.65, 10, RED_ORANGE)
    arc(430, 700, 88, -0.55, 0.55, 9, GOLD)


def main():
    draw_scene()
    try:
        os.makedirs("/output", exist_ok=True)
        write_png("/output/entry.png")
    except OSError:
        os.makedirs("./output", exist_ok=True)
        write_png("./output/entry.png")


if __name__ == "__main__":
    main()
