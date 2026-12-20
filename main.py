#!/usr/bin/env python3
"""Caught Red-Handed: The Guilty Cat.

A wordless interrogation-room gag drawn with a small pure-stdlib
rasterizer and PNG encoder. No third-party packages are required.
"""
import math
import os
import struct
import zlib

W = H = 1024


class Canvas:
    def __init__(self, w, h, color):
        self.w, self.h = w, h
        self.px = bytearray(color * (w * h))

    def blend(self, x, y, color, alpha=255):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            if alpha >= 255:
                self.px[i:i + 3] = bytes(color)
            elif alpha > 0:
                a = alpha / 255.0
                for k in range(3):
                    self.px[i + k] = int(self.px[i + k] * (1 - a) + color[k] * a)

    def shape(self, bbox, test, color, alpha=255):
        x0, y0, x1, y1 = [int(v) for v in bbox]
        for y in range(max(0, y0), min(self.h, y1 + 1)):
            for x in range(max(0, x0), min(self.w, x1 + 1)):
                if test(x, y):
                    self.blend(x, y, color, alpha)

    def rect(self, x0, y0, x1, y1, color, alpha=255):
        self.shape((x0, y0, x1, y1), lambda x, y: True, color, alpha)

    def ellipse(self, cx, cy, rx, ry, color, alpha=255, rot=0.0):
        c, s = math.cos(rot), math.sin(rot)
        r = max(rx, ry) + 2
        def test(x, y):
            dx, dy = x - cx, y - cy
            u, v = dx * c + dy * s, -dx * s + dy * c
            return (u / rx) ** 2 + (v / ry) ** 2 <= 1.0
        self.shape((cx - r, cy - r, cx + r, cy + r), test, color, alpha)

    def circle(self, cx, cy, r, color, alpha=255):
        self.ellipse(cx, cy, r, r, color, alpha)

    def ring(self, cx, cy, rx, ry, width, color, alpha=255, rot=0.0, a0=None, a1=None):
        c, s = math.cos(rot), math.sin(rot)
        r = max(rx, ry) + width + 2
        def test(x, y):
            dx, dy = x - cx, y - cy
            u, v = dx * c + dy * s, -dx * s + dy * c
            d = math.sqrt((u / rx) ** 2 + (v / ry) ** 2)
            if abs(d - 1.0) * min(rx, ry) > width / 2:
                return False
            if a0 is not None:
                ang = math.atan2(v / ry, u / rx)
                # angles supplied in degrees, increasing clockwise in screen space
                deg = math.degrees(ang)
                lo, hi = a0, a1
                while deg < lo:
                    deg += 360
                if deg > hi:
                    return False
            return True
        self.shape((cx - r, cy - r, cx + r, cy + r), test, color, alpha)

    def polygon(self, pts, color, alpha=255):
        xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
        def test(x, y):
            inside = False
            j = len(pts) - 1
            for i in range(len(pts)):
                xi, yi = pts[i]; xj, yj = pts[j]
                if ((yi > y) != (yj > y)) and (x < (xj - xi) * (y - yi) / (yj - yi) + xi):
                    inside = not inside
                j = i
            return inside
        self.shape((min(xs), min(ys), max(xs), max(ys)), test, color, alpha)

    def line(self, x0, y0, x1, y1, width, color, alpha=255):
        r = width / 2 + 2
        dx, dy = x1 - x0, y1 - y0
        length2 = dx * dx + dy * dy or 1
        def test(x, y):
            t = max(0.0, min(1.0, ((x - x0) * dx + (y - y0) * dy) / length2))
            px, py = x0 + t * dx, y0 + t * dy
            return (x - px) ** 2 + (y - py) ** 2 <= (width / 2) ** 2
        self.shape((min(x0, x1) - r, min(y0, y1) - r,
                    max(x0, x1) + r, max(y0, y1) + r), test, color, alpha)

    def polyline(self, pts, width, color, alpha=255):
        for a, b in zip(pts, pts[1:]):
            self.line(a[0], a[1], b[0], b[1], width, color, alpha)
        for x, y in pts:
            self.circle(x, y, width / 2, color, alpha)

    def save_png(self, path):
        raw = bytearray()
        stride = self.w * 3
        for y in range(self.h):
            raw.append(0)
            raw += self.px[y * stride:(y + 1) * stride]
        def chunk(kind, data):
            return (struct.pack(">I", len(data)) + kind + data +
                    struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF))
        png = (b"\x89PNG\r\n\x1a\n" +
               chunk(b"IHDR", struct.pack(">IIBBBBB", self.w, self.h, 8, 2, 0, 0, 0)) +
               chunk(b"IDAT", zlib.compress(bytes(raw), 9)) +
               chunk(b"IEND", b""))
        with open(path, "wb") as fh:
            fh.write(png)


# Palette
INK = (38, 32, 48)
WALL_TOP = (24, 42, 66)
WALL_BOT = (54, 78, 102)
SPOT = (255, 226, 150)
TABLE = (122, 76, 48)
TABLE_DARK = (84, 50, 34)
ORANGE = (244, 145, 52)
ORANGE_DARK = (205, 105, 34)
CREAM = (255, 231, 196)
PINK = (248, 145, 155)
PINK_DARK = (225, 105, 125)
RED = (215, 48, 62)
RED_DARK = (165, 32, 48)
WHITE = (252, 250, 244)
COFFEE = (82, 45, 26)
COFFEE_LIGHT = (128, 76, 40)
BLUE = (105, 200, 245)
YELLOW = (255, 205, 66)


def draw():
    c = Canvas(W, H, WALL_TOP)

    # Wall gradient and faint vertical panels
    for y in range(H):
        t = y / H
        col = tuple(int(WALL_TOP[i] * (1 - t) + WALL_BOT[i] * t) for i in range(3))
        c.rect(0, y, W - 1, y, col)
    for x in range(64, W, 128):
        c.line(x, 0, x, 790, 5, (18, 34, 54), 110)

    # Interrogation spotlight cone
    c.polygon([(512, 128), (128, 820), (896, 820)], SPOT, 62)
    c.polygon([(512, 128), (238, 820), (786, 820)], SPOT, 52)
    c.ellipse(512, 822, 405, 82, SPOT, 70)

    # Table
    c.polygon([(0, 800), (1024, 800), (1024, 1024), (0, 1024)], TABLE)
    c.rect(0, 800, 1024, 830, (150, 98, 60))
    c.line(0, 832, 1024, 832, 7, TABLE_DARK)
    for x, y, ln in [(70, 905, 260), (650, 945, 300), (180, 975, 340), (760, 885, 190)]:
        c.line(x, y, x + ln, y, 6, TABLE_DARK, 90)

    # Soft shadow under cat and mug
    c.ellipse(465, 835, 285, 48, (45, 28, 24), 105)
    c.ellipse(790, 845, 190, 38, (45, 28, 24), 100)

    # Tail curling out to the left, tip twitching up
    c.polyline([(300, 790), (205, 800), (140, 745), (150, 660), (205, 625)],
               58, ORANGE_DARK)
    c.polyline([(300, 790), (205, 800), (140, 745), (150, 660), (205, 625)],
               42, ORANGE)
    for x, y in [(168, 700), (158, 655)]:
        c.line(x - 18, y + 8, x + 20, y - 10, 13, ORANGE_DARK)
    c.circle(205, 625, 27, CREAM)

    # Raised surrender arms (behind head, paws up high)
    c.line(330, 650, 218, 470, 76, ORANGE_DARK)
    c.line(330, 650, 218, 470, 58, ORANGE)
    c.line(600, 650, 712, 470, 76, ORANGE_DARK)
    c.line(600, 650, 712, 470, 58, ORANGE)
    # Paw pads facing the viewer
    for cx, cy, rot in [(205, 440, -0.35), (725, 440, 0.35)]:
        c.ellipse(cx, cy, 58, 68, ORANGE, rot=rot)
        c.ellipse(cx, cy, 58, 68, ORANGE, rot=rot)
        c.ring(cx, cy, 58, 68, 7, ORANGE_DARK, rot=rot)
        c.ellipse(cx, cy + 22, 27, 21, PINK, rot=rot)
        for dx, dy in [(-34, -28), (-12, -42), (12, -42), (34, -28)]:
            c.ellipse(cx + dx, cy + dy, 11, 15, PINK_DARK)

    # Body
    c.ellipse(465, 720, 205, 175, ORANGE)
    c.ring(465, 720, 205, 175, 8, ORANGE_DARK)
    c.ellipse(465, 760, 118, 112, CREAM)
    # Body stripes
    for x0, y0, x1, y1 in [(292, 665, 350, 690), (292, 725, 348, 738),
                           (638, 665, 580, 690), (638, 725, 582, 738)]:
        c.line(x0, y0, x1, y1, 17, ORANGE_DARK)

    # Ears flattened sideways in guilt
    c.polygon([(335, 360), (205, 300), (300, 470)], ORANGE)
    c.polygon([(595, 360), (725, 300), (630, 470)], ORANGE)
    c.polygon([(330, 375), (248, 335), (305, 445)], PINK)
    c.polygon([(600, 375), (682, 335), (625, 445)], PINK)
    c.polyline([(335, 360), (205, 300), (300, 470)], 9, ORANGE_DARK)
    c.polyline([(595, 360), (725, 300), (630, 470)], 9, ORANGE_DARK)

    # Head
    c.ellipse(465, 480, 205, 185, ORANGE)
    c.ring(465, 480, 205, 185, 8, ORANGE_DARK)
    # Cheek fluff
    c.polygon([(285, 520), (235, 565), (300, 575)], ORANGE)
    c.polygon([(645, 520), (695, 565), (630, 575)], ORANGE)
    # Forehead stripes
    for x, ln in [(405, 58), (465, 72), (525, 58)]:
        c.line(x, 318, x, 318 + ln, 18, ORANGE_DARK)
    c.line(320, 405, 378, 425, 15, ORANGE_DARK)
    c.line(610, 405, 552, 425, 15, ORANGE_DARK)

    # Muzzle
    c.ellipse(465, 575, 118, 78, CREAM)
    c.ellipse(408, 560, 58, 48, CREAM)
    c.ellipse(522, 560, 58, 48, CREAM)

    # Huge eyes glancing hard toward the mug (to the viewer's right)
    for cx in (385, 545):
        c.ellipse(cx, 468, 62, 72, WHITE)
        c.ring(cx, 468, 62, 72, 7, INK)
        # iris + pupil pushed right and slightly down: caught looking at it
        c.circle(cx + 30, 486, 27, (62, 140, 92))
        c.ellipse(cx + 34, 486, 11, 22, INK)
        c.circle(cx + 40, 474, 8, WHITE)
        c.circle(cx + 24, 496, 4, WHITE)
    # Raised worried brows
    c.line(322, 382, 438, 362, 15, INK)
    c.line(492, 362, 608, 382, 15, INK)

    # Nose and wobbly guilty grimace with clenched teeth
    c.polygon([(438, 538), (492, 538), (465, 568)], PINK_DARK)
    c.line(465, 568, 465, 582, 7, INK)
    # teeth block
    c.rect(408, 592, 522, 634, WHITE)
    c.rect(408, 592, 522, 634, WHITE)
    for x in range(408, 523, 19):
        c.line(x, 592, x, 634, 4, INK)
    c.line(408, 613, 522, 613, 4, INK)
    # wobbly mouth outline over teeth
    pts = []
    for i in range(25):
        x = 402 + i * (126 / 24)
        y = 590 + (7 if i % 2 else -3)
        pts.append((x, y))
    c.polyline(pts, 8, INK)
    pts = [(402 + i * (126 / 24), 636 + (-6 if i % 2 else 3)) for i in range(25)]
    c.polyline(pts, 8, INK)
    c.line(402, 590, 402, 636, 8, INK)
    c.line(528, 590, 528, 636, 8, INK)

    # Whiskers, drooping
    for x0, y0, x1, y1 in [(360, 555, 225, 535), (360, 580, 232, 592),
                           (365, 605, 255, 645), (570, 555, 705, 535),
                           (570, 580, 698, 592), (565, 605, 675, 645)]:
        c.line(x0, y0, x1, y1, 6, WHITE, 220)

    # Sweat drops flying off
    for cx, cy, s in [(268, 395, 1.0), (662, 395, 1.0), (300, 300, 0.75), (630, 300, 0.75)]:
        c.polygon([(cx, cy - 34 * s), (cx - 20 * s, cy + 14 * s),
                   (cx + 20 * s, cy + 14 * s)], BLUE)
        c.circle(cx, cy + 14 * s, 20 * s, BLUE)
        c.circle(cx - 7 * s, cy + 8 * s, 6 * s, WHITE, 200)

    # Trembling motion arcs around the raised paws and head: pure panic
    for cx, cy, r, a0, a1 in [(205, 440, 92, 150, 245), (205, 440, 116, 165, 230),
                               (725, 440, 92, 295, 390), (725, 440, 116, 310, 375)]:
        c.ring(cx, cy, r, r, 9, WHITE, 190, a0=a0, a1=a1)
    # A single guilty blush of shame on both cheeks
    c.ellipse(330, 545, 42, 24, PINK, 130, rot=-0.25)
    c.ellipse(600, 545, 42, 24, PINK, 130, rot=0.25)

    # --- The crime scene: toppled mug on its side, mouth facing viewer-left
    # Coffee puddle first (under mug), with a guilty drip trail toward cat
    c.ellipse(790, 852, 185, 40, COFFEE)
    c.ellipse(720, 838, 120, 30, COFFEE)
    c.ellipse(640, 850, 62, 18, COFFEE)
    c.ellipse(790, 844, 150, 28, COFFEE_LIGHT, 150)
    for cx, cy, rx, ry in [(585, 862, 20, 8), (920, 828, 26, 10),
                           (955, 862, 16, 7), (700, 878, 30, 10)]:
        c.ellipse(cx, cy, rx, ry, COFFEE)

    # Mug handle (behind body, sticking up-right)
    c.ring(905, 742, 52, 62, 26, RED_DARK, rot=0.5)
    c.ring(905, 742, 52, 62, 17, RED, rot=0.5)

    # Mug body lying on its side: a slanted rounded barrel
    c.polygon([(712, 688), (880, 722), (862, 838), (700, 812)], RED)
    c.ellipse(796, 763, 92, 76, RED, rot=0.18)
    c.polygon([(712, 688), (880, 722), (862, 838), (700, 812)], RED)
    # White stripe around the barrel
    c.polygon([(782, 706), (822, 714), (808, 830), (768, 822)], WHITE)
    # Base rim at the far end
    c.ellipse(868, 780, 30, 62, RED_DARK, rot=0.18)
    c.ellipse(868, 780, 20, 50, (240, 120, 125), rot=0.18)
    # Open mouth facing the cat, dark coffee inside, tilted
    c.ellipse(708, 750, 42, 68, WHITE, rot=0.18)
    c.ellipse(708, 750, 33, 57, COFFEE, rot=0.18)
    c.ellipse(700, 728, 16, 26, COFFEE_LIGHT, 170, rot=0.18)
    # Coffee pouring from the mouth onto the table
    c.polygon([(682, 782), (716, 790), (700, 850), (660, 848)], COFFEE)
    c.ellipse(678, 850, 42, 14, COFFEE)
    # Splash droplets mid-air
    for cx, cy, r in [(648, 800, 10), (628, 828, 8), (668, 768, 7),
                      (610, 792, 6), (905, 845, 8)]:
        c.circle(cx, cy, r, COFFEE)
    # One coffee drip on the cat's raised paw: the smoking gun
    c.circle(725, 500, 11, COFFEE)
    c.polygon([(718, 492), (732, 492), (725, 468)], COFFEE)

    # Hanging interrogation lamp
    c.line(512, 0, 512, 78, 10, INK)
    c.circle(512, 186, 78, YELLOW, 60)
    c.polygon([(408, 186), (616, 186), (552, 78), (472, 78)], (44, 52, 72))
    c.polygon([(408, 186), (616, 186), (596, 156), (428, 156)], (66, 78, 104))
    c.ellipse(512, 188, 104, 18, (30, 38, 56))
    c.ellipse(512, 190, 88, 14, YELLOW)
    c.circle(512, 204, 27, (255, 238, 170))

    # Vignette corners for drama
    for cx, cy in [(0, 0), (1024, 0), (0, 1024), (1024, 1024)]:
        c.circle(cx, cy, 330, (8, 14, 26), 55)

    return c


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    draw().save_png(path)
    print(path)


if __name__ == "__main__":
    main()
