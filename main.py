#!/usr/bin/env python3
"""Brewed to Perfection: a sleepy owl barista pours a lopsided latte heart.

Pure-stdlib procedural illustration. Everything is drawn as flat vector
shapes (span-filled ellipses, polygons and stamped curves) on a 2x
supersampled canvas, then box-downscaled for clean anti-aliasing and
encoded as a PNG with zlib + struct. No external packages, no randomness:
the same picture comes out every run.
"""

import math
import os
import struct
import zlib

SIZE = 1024          # final image is SIZE x SIZE
SS = 2               # supersampling factor while drawing
W = SIZE * SS        # drawing canvas edge

# --- palette -------------------------------------------------------------
INK = (74, 44, 26)        # warm dark-brown outline
WALL_TOP = (250, 231, 199)
WALL_BOT = (243, 211, 165)
SKY = (255, 214, 160)
SKY_LOW = (255, 183, 140)
SUN = (255, 224, 130)
WOOD_DARK = (122, 78, 45)
WOOD = (154, 102, 58)
WOOD_LIGHT = (196, 141, 87)
OWL = (146, 96, 58)
OWL_DARK = (116, 72, 40)
OWL_LIGHT = (176, 124, 78)
CREAM = (252, 238, 214)
BELLY = (248, 226, 188)
APRON = (43, 122, 116)
APRON_DARK = (32, 95, 91)
APRON_LIGHT = (74, 154, 146)
MUG = (198, 93, 59)
MUG_DARK = (166, 72, 43)
MUG_LIGHT = (224, 124, 84)
COFFEE = (94, 52, 28)
CREMA = (172, 112, 62)
FOAM = (255, 243, 220)
STEEL = (176, 188, 198)
STEEL_DARK = (128, 143, 156)
STEEL_LIGHT = (216, 226, 234)
MILK = (255, 252, 244)
BLUSH = (244, 160, 140)
BEAK = (240, 148, 52)
WHITE = (255, 255, 255)
PUPIL = (46, 28, 18)


class Canvas:
    """RGB bytearray canvas with fast horizontal-span shape fills."""

    def __init__(self):
        self.buf = bytearray(W * W * 3)

    def span(self, y, x0, x1, color):
        if y < 0 or y >= W:
            return
        x0 = max(0, int(round(x0)))
        x1 = min(W - 1, int(round(x1)))
        if x1 < x0:
            return
        start = (y * W + x0) * 3
        self.buf[start:start + (x1 - x0 + 1) * 3] = bytes(color) * (x1 - x0 + 1)

    def rect(self, x, y, w, h, color):
        for yy in range(int(y * SS), int((y + h) * SS)):
            self.span(yy, x * SS, (x + w) * SS, color)

    def ellipse(self, cx, cy, rx, ry, color, rot=0.0):
        cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
        if rot == 0.0:
            for yy in range(int(cy - ry), int(cy + ry) + 1):
                t = (yy + 0.5 - cy) / ry
                if abs(t) >= 1.0:
                    continue
                dx = rx * math.sqrt(1.0 - t * t)
                self.span(yy, cx - dx, cx + dx, color)
            return
        cos_r, sin_r = math.cos(rot), math.sin(rot)
        reach = math.hypot(rx, ry)
        for yy in range(int(cy - reach), int(cy + reach) + 1):
            dy = yy + 0.5 - cy
            # Solve ((cos*dx + sin*dy)/rx)^2 + ((-sin*dx + cos*dy)/ry)^2 = 1
            a = (cos_r / rx) ** 2 + (sin_r / ry) ** 2
            b = 2.0 * dy * (cos_r * sin_r / rx ** 2 - sin_r * cos_r / ry ** 2)
            c = (sin_r * dy / rx) ** 2 + (cos_r * dy / ry) ** 2 - 1.0
            disc = b * b - 4.0 * a * c
            if disc < 0.0:
                continue
            root = math.sqrt(disc)
            self.span(yy, cx + (-b - root) / (2.0 * a),
                      cx + (-b + root) / (2.0 * a), color)

    def circle(self, cx, cy, r, color):
        self.ellipse(cx, cy, r, r, color)

    def poly(self, points, color):
        pts = [(x * SS, y * SS) for x, y in points]
        ys = [p[1] for p in pts]
        for yy in range(int(min(ys)), int(max(ys)) + 1):
            yc = yy + 0.5
            hits = []
            for i in range(len(pts)):
                x1, y1 = pts[i]
                x2, y2 = pts[(i + 1) % len(pts)]
                if (y1 <= yc < y2) or (y2 <= yc < y1):
                    hits.append(x1 + (yc - y1) * (x2 - x1) / (y2 - y1))
            hits.sort()
            for i in range(0, len(hits) - 1, 2):
                self.span(yy, hits[i], hits[i + 1], color)

    def rrect(self, x, y, w, h, r, color):
        self.rect(x + r, y, w - 2 * r, h, color)
        self.rect(x, y + r, w, h - 2 * r, color)
        for cx, cy in ((x + r, y + r), (x + w - r, y + r),
                       (x + r, y + h - r), (x + w - r, y + h - r)):
            self.circle(cx, cy, r, color)

    def stamp(self, points, width, color):
        """Thick polyline: stamp filled circles along the path."""
        radius = width / 2.0
        step = max(1.5, radius * 0.55)
        for i in range(len(points) - 1):
            x1, y1 = points[i]
            x2, y2 = points[i + 1]
            dist = math.hypot(x2 - x1, y2 - y1)
            steps = max(1, int(dist / step))
            for s in range(steps + 1):
                t = s / steps
                self.circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t,
                            radius, color)

    def outlined_ellipse(self, cx, cy, rx, ry, color, rot=0.0, ow=5.0):
        self.ellipse(cx, cy, rx + ow, ry + ow, INK, rot)
        self.ellipse(cx, cy, rx, ry, color, rot)

    def outlined_poly(self, points, color, ow=5.0):
        self.poly(points, color)
        self.stamp(points + [points[0]], ow * 1.7, INK)
        # Re-fill the interior so the stroke sits on the edge, not inside.
        cx = sum(p[0] for p in points) / len(points)
        cy = sum(p[1] for p in points) / len(points)
        inner = []
        for x, y in points:
            d = math.hypot(x - cx, y - cy) or 1.0
            shrink = max(0.0, d - ow * 0.8) / d
            inner.append((cx + (x - cx) * shrink, cy + (y - cy) * shrink))
        self.poly(inner, color)


def bezier(p0, p1, p2, p3, n=42):
    pts = []
    for i in range(n + 1):
        t = i / n
        u = 1.0 - t
        pts.append((
            u ** 3 * p0[0] + 3 * u * u * t * p1[0]
            + 3 * u * t * t * p2[0] + t ** 3 * p3[0],
            u ** 3 * p0[1] + 3 * u * u * t * p1[1]
            + 3 * u * t * t * p2[1] + t ** 3 * p3[1]))
    return pts


def arc_points(cx, cy, rx, ry, a0, a1, n=40):
    return [(cx + rx * math.cos(a0 + (a1 - a0) * i / n),
             cy + ry * math.sin(a0 + (a1 - a0) * i / n))
            for i in range(n + 1)]


# Tiny stroke font, just enough for floating "Z z" and a "day 1" nametag.
GLYPHS = {
    "Z": [[(0, 0), (1, 0), (0, 1), (1, 1)]],
    "z": [[(0.1, 0.25), (0.9, 0.25), (0.1, 1), (0.9, 1)]],
    "d": [[(0.85, 0), (0.85, 1)],
          [(0.85, 0.45), (0.45, 0.32), (0.12, 0.5), (0.12, 0.82),
           (0.45, 1), (0.85, 0.88)]],
    "a": [[(0.82, 0.4), (0.82, 1)],
          [(0.82, 0.5), (0.45, 0.35), (0.12, 0.55), (0.12, 0.85),
           (0.45, 1), (0.82, 0.9)]],
    "y": [[(0.1, 0.35), (0.5, 0.75), (0.9, 0.35)],
          [(0.5, 0.75), (0.42, 1.12), (0.12, 1.18)]],
    "1": [[(0.3, 0.18), (0.62, 0), (0.62, 1)], [(0.32, 1), (0.9, 1)]],
    " ": [],
}


def draw_text(cv, text, x, y, size, color, width):
    cursor = x
    for ch in text:
        for stroke in GLYPHS.get(ch, []):
            cv.stamp([(cursor + px * size * 0.72, y + py * size)
                      for px, py in stroke], width, color)
        cursor += size * 0.88
    return cursor


def draw_background(cv):
    # Warm wall, gentle vertical gradient.
    for yy in range(W):
        t = yy / W
        color = tuple(int(WALL_TOP[i] + (WALL_BOT[i] - WALL_TOP[i]) * t)
                      for i in range(3))
        cv.span(yy, 0, W - 1, color)

    # Arched morning window, upper left, behind the owl.
    cv.rrect(52, 58, 330, 420, 150, INK)
    cv.rrect(64, 70, 306, 396, 140, SKY)
    cv.rect(64, 300, 306, 166, SKY_LOW)
    cv.circle(150, 190, 78, (255, 236, 170))
    cv.circle(150, 190, 58, SUN)
    cv.ellipse(285, 165, 62, 24, (255, 240, 214))
    cv.ellipse(320, 190, 48, 19, (255, 240, 214))
    cv.ellipse(160, 428, 96, 40, (214, 150, 96))
    cv.ellipse(300, 440, 72, 34, (196, 130, 84))
    cv.rect(209, 70, 14, 396, WOOD_DARK)
    cv.rect(64, 262, 306, 14, WOOD_DARK)
    cv.rrect(40, 468, 354, 26, 10, WOOD)

    # Small shelf with cups, upper right; kept quiet and high.
    cv.rrect(716, 196, 252, 16, 7, WOOD)
    for i, cup in enumerate((APRON, MUG, (232, 178, 92))):
        cx = 762 + i * 82
        cv.poly([(cx - 26, 150), (cx + 26, 150), (cx + 19, 196),
                 (cx - 19, 196)], cup)
        cv.ellipse(cx, 150, 26, 7, CREAM)
    cv.rrect(716, 318, 252, 16, 7, WOOD)
    for i in range(3):
        cx = 762 + i * 82
        cv.rrect(cx - 20, 262, 40, 56, 9, (238, 214, 178))
        cv.rect(cx - 20, 278, 40, 9, MUG if i % 2 else APRON)

    # Hanging lamp, top centre-right, with a soft pool of light.
    cv.stamp([(612, 0), (612, 92)], 7, INK)
    cv.ellipse(612, 188, 104, 58, (255, 232, 182))
    cv.poly([(548, 150), (676, 150), (640, 92), (584, 92)], APRON_DARK)
    cv.stamp([(548, 150), (676, 150)], 8, INK)
    cv.circle(612, 158, 24, (255, 240, 190))

    # Counter: top slab the mug sits on, then the wooden front.
    cv.rect(0, 742, 1024, 282, WOOD_DARK)
    for x in range(40, 1024, 128):
        cv.rect(x, 806, 7, 218, (104, 64, 36))
    cv.rrect(-20, 716, 1064, 58, 20, WOOD_LIGHT)
    cv.rect(0, 716, 1024, 12, (222, 172, 116))
    cv.stamp([(0, 774), (1024, 774)], 6, INK)


def draw_owl(cv):
    """The sleepy barista: big head, one drooping eyelid, ruffled tufts."""
    # Soft shadow where the owl meets the counter.
    cv.ellipse(402, 756, 250, 34, (176, 118, 70))
    cv.ellipse(402, 752, 218, 28, (160, 104, 60))

    # Ear tufts first so the head overlaps their bases. The viewer's-left
    # tuft stands up; the other flops sideways, half asleep already.
    cv.outlined_poly([(238, 218), (196, 92), (300, 148), (322, 196)], OWL_DARK)
    cv.outlined_poly([(252, 196), (226, 122), (292, 158)], OWL_LIGHT)
    cv.outlined_poly([(540, 196), (668, 150), (612, 252), (548, 248)], OWL_DARK)
    cv.outlined_poly([(556, 210), (636, 178), (596, 240)], OWL_LIGHT)
    # A few stray ruffled feathers sticking out of the cheeks.
    for pts in ([(196, 380), (132, 356), (188, 428)],
                [(200, 448), (140, 448), (196, 492)],
                [(600, 392), (664, 372), (606, 438)]):
        cv.outlined_poly(pts, OWL)

    # Body and head as one plump pear.
    cv.outlined_ellipse(402, 560, 212, 218, OWL, ow=6)
    cv.outlined_ellipse(402, 348, 228, 206, OWL, ow=6)
    # Feather scallops low on the body, mostly hidden by the apron later.
    for row, yy in enumerate((640, 692)):
        for i in range(4):
            cx = 292 + i * 74 + (36 if row else 0)
            cv.stamp(arc_points(cx, yy, 34, 24, 0.15 * math.pi,
                                0.85 * math.pi), 6, OWL_DARK)

    # Pale face disc: two overlapping lobes, classic owl heart-mask.
    cv.ellipse(318, 356, 112, 128, BELLY)
    cv.ellipse(488, 356, 112, 128, BELLY)
    cv.ellipse(403, 428, 118, 96, BELLY)
    # Ruffled brow fringe over the disc.
    for cx in (262, 330, 402, 474, 544):
        cv.ellipse(cx, 232, 46, 34, OWL_LIGHT)
    cv.stamp(arc_points(403, 250, 196, 120, 1.12 * math.pi,
                        1.88 * math.pi), 7, OWL_DARK)

    # Left eye (viewer's left): wide open, bright, trying its best.
    cv.outlined_ellipse(316, 348, 62, 68, WHITE, ow=5)
    cv.circle(322, 356, 34, (122, 74, 36))
    cv.circle(322, 356, 20, PUPIL)
    cv.circle(310, 340, 11, WHITE)
    cv.circle(336, 368, 6, WHITE)
    # Sleepy slanted brow over the open eye.
    cv.stamp(bezier((252, 272), (300, 252), (348, 256), (378, 282)), 11, INK)

    # Right eye: the eyelid has given up. It covers most of the eye and
    # only a crescent of pupil peeks out underneath, with droopy lashes.
    cv.outlined_ellipse(492, 348, 62, 68, WHITE, ow=5)
    cv.circle(486, 382, 30, (122, 74, 36))
    cv.circle(486, 388, 17, PUPIL)
    cv.circle(476, 378, 7, WHITE)
    lid = (arc_points(492, 348, 62, 68, math.pi, 2 * math.pi)
           + bezier((554, 348), (520, 398), (462, 398), (430, 348))[1:])
    cv.poly(lid, OWL_LIGHT)
    cv.stamp(bezier((430, 348), (462, 398), (520, 398), (554, 348)), 9, INK)
    for x0, y0, x1, y1 in ((452, 388, 438, 404), (492, 398, 490, 418),
                           (530, 386, 544, 400)):
        cv.stamp([(x0, y0), (x1, y1)], 7, INK)
    cv.stamp(bezier((432, 286), (478, 264), (530, 268), (556, 296)), 11, INK)

    # Tiny beak, slightly open in a yawn, and warm blush.
    cv.ellipse(268, 448, 42, 24, BLUSH)
    cv.ellipse(540, 448, 42, 24, BLUSH)
    cv.outlined_poly([(372, 416), (434, 416), (403, 462)], BEAK, ow=4)
    cv.ellipse(403, 470, 17, 12, (146, 72, 44))
    cv.stamp([(386, 466), (420, 466)], 5, INK)

    # Floating sleep marks drifting up from the flopped tuft.
    draw_text(cv, "z", 618, 96, 44, APRON_DARK, 9)
    draw_text(cv, "Z", 672, 40, 62, APRON_DARK, 11)


def draw_apron_and_wings(cv):
    # Apron straps over the shoulders, tied at the neck.
    cv.stamp([(306, 492), (352, 540)], 26, APRON_DARK)
    cv.stamp([(500, 492), (454, 540)], 26, APRON_DARK)
    cv.circle(403, 516, 17, APRON_DARK)
    # Bib and skirt as one tapered panel down to the counter.
    cv.outlined_poly([(292, 528), (514, 528), (548, 772), (258, 772)],
                     APRON, ow=6)
    cv.poly([(292, 528), (514, 528), (522, 600), (284, 600)], APRON_LIGHT)
    cv.stamp([(284, 600), (522, 600)], 6, APRON_DARK)
    # Waist ties knotted at the side.
    cv.stamp([(258, 640), (206, 622)], 16, APRON_DARK)
    cv.ellipse(196, 640, 30, 18, APRON_DARK, rot=0.7)
    cv.ellipse(200, 676, 26, 16, APRON_DARK, rot=-0.5)
    # Chest pocket with a spoon peeking out.
    cv.stamp([(330, 668), (352, 622)], 10, STEEL_DARK)
    cv.ellipse(356, 614, 15, 20, STEEL, rot=0.4)
    cv.rrect(306, 662, 112, 82, 14, APRON_DARK)
    cv.rrect(316, 672, 92, 62, 10, APRON)
    cv.stamp([(316, 692), (408, 692)], 5, APRON_DARK)
    # "day 1" nametag: the whole joke in two words, pinned crooked.
    tag = [(434, 614), (540, 628), (532, 676), (426, 662)]
    cv.outlined_poly(tag, CREAM, ow=4)
    cv.circle(448, 630, 6, MUG)
    draw_text(cv, "day 1", 442, 638, 19, INK, 3.6)

    # Left wing hangs limp and sleepy along the apron.
    cv.outlined_ellipse(238, 624, 56, 148, OWL_DARK, rot=0.22, ow=6)
    for i in range(3):
        cv.stamp(arc_points(232 + i * 6, 560 + i * 62, 40, 30,
                            0.1 * math.pi, 0.75 * math.pi), 6, OWL)
    # Right wing reaches out, holding the milk pitcher steady-ish.
    cv.outlined_ellipse(614, 556, 128, 54, OWL_DARK, rot=-0.42, ow=6)
    for i in range(3):
        cv.stamp(arc_points(566 + i * 52, 586 - i * 24, 34, 22,
                            0.05 * math.pi, 0.8 * math.pi), 6, OWL)
    # Little orange feet peeking over the counter edge.
    for cx in (330, 470):
        for dx in (-24, 0, 24):
            cv.ellipse(cx + dx, 788, 15, 11, BEAK)


def lopsided_heart():
    """The gag: one proud lobe, one droopy lobe, tip bent sideways."""
    notch = (780, 690)
    pts = []
    # Big proud left lobe rising well above the deep notch.
    pts += bezier(notch, (744, 638), (672, 640), (660, 690))[:-1]
    # Long left flank tapering to a tip bent far to the right.
    pts += bezier((660, 690), (654, 734), (726, 750), (828, 768))[:-1]
    # Short droopy right flank: the sleepy side gave up early.
    pts += bezier((828, 768), (870, 742), (894, 726), (888, 702))[:-1]
    # Small flat right lobe, much lower than the left.
    pts += bezier((888, 702), (884, 670), (826, 662), notch)
    return pts


def draw_mug_and_pitcher(cv):
    # Saucer and its shadow on the counter.
    cv.ellipse(772, 962, 252, 36, (160, 104, 60))
    cv.outlined_ellipse(772, 950, 238, 34, CREAM, ow=5)
    cv.ellipse(772, 946, 190, 24, (238, 216, 182))

    # Mug handle behind the body, then the big ceramic body.
    handle = arc_points(946, 818, 58, 88, -1.25, 1.25)
    cv.stamp(handle, 40, INK)
    cv.stamp(handle, 28, MUG_DARK)
    body = [(590, 704), (606, 884)]
    body += arc_points(772, 884, 166, 62, math.pi, 0.0)[::-1][1:-1]
    body += [(938, 884), (954, 704)]
    cv.outlined_poly(body, MUG, ow=6)
    # Glaze stripe and a soft highlight down the left side.
    cv.poly([(598, 796), (946, 796), (942, 846), (602, 846)], MUG_LIGHT)
    cv.stamp(bezier((648, 740), (636, 812), (642, 868), (664, 896)),
             18, (232, 148, 104))
    cv.stamp([(598, 796), (946, 796)], 6, MUG_DARK)
    cv.stamp([(602, 846), (942, 846)], 6, MUG_DARK)

    # Coffee surface seen from above-side: crema ring, dark centre,
    # and the gloriously lopsided heart floating on top.
    cv.outlined_ellipse(772, 704, 182, 74, CREAM, ow=6)
    cv.ellipse(772, 704, 168, 64, CREMA)
    cv.ellipse(772, 706, 152, 55, COFFEE)
    heart = lopsided_heart()
    cv.poly(heart, FOAM)
    cv.stamp(heart + [heart[0]], 7, (122, 74, 38))
    # The droopy side is melting: a drip and a stray foam dot escape.
    cv.ellipse(892, 742, 15, 22, FOAM)
    cv.circle(908, 770, 9, FOAM)
    cv.circle(700, 736, 7, FOAM)
    cv.stamp(bezier((828, 768), (856, 780), (880, 774), (892, 758)),
             7, FOAM)

    # Steam curls on the far side of the mug, clear of the milk stream
    # so they never read as a second pour.
    for base_x, top_x in ((922, 946), (872, 884)):
        curl = bezier((base_x, 648), (base_x - 34, 596),
                      (top_x + 38, 556), (top_x, 496))
        cv.stamp(curl, 15, (246, 226, 198))
        cv.stamp(curl, 8, WHITE)

    # The thin stream of steamed milk, arcing from spout to surface.
    stream = bezier((842, 548), (848, 600), (830, 646), (812, 684))
    cv.stamp(stream, 13, (214, 196, 172))
    cv.stamp(stream, 8, MILK)
    cv.ellipse(812, 688, 24, 9, FOAM)
    cv.circle(788, 676, 6, FOAM)
    cv.circle(838, 678, 5, FOAM)

    # Stainless pitcher, tipped well over, spout aimed at the mug.
    handle_arc = arc_points(664, 512, 44, 54, 1.75, 4.55)
    cv.stamp(handle_arc, 22, INK)
    cv.stamp(handle_arc, 13, STEEL_DARK)
    jug = [(664, 456), (770, 420), (814, 510), (762, 586), (680, 562)]
    cv.outlined_poly(jug, STEEL, ow=6)
    cv.outlined_poly([(806, 498), (856, 538), (798, 558)], STEEL, ow=5)
    cv.poly([(692, 452), (730, 440), (742, 556), (706, 556)], STEEL_LIGHT)
    for i in range(3):
        y = 486 + i * 26
        cv.stamp([(768 - i * 4, y), (792 - i * 4, y - 6)], 5, STEEL_DARK)
    # Open top with milk visible inside, rim catching the light.
    cv.outlined_ellipse(718, 438, 60, 21, STEEL_DARK, rot=-0.32, ow=5)
    cv.ellipse(722, 440, 46, 14, MILK, rot=-0.32)
    # Wing-tip feathers gripping the handle.
    for cx, cy in ((640, 478), (628, 512), (640, 546)):
        cv.outlined_ellipse(cx, cy, 30, 17, OWL_DARK, rot=0.5, ow=4)


def render():
    cv = Canvas()
    draw_background(cv)
    draw_owl(cv)
    draw_apron_and_wings(cv)
    draw_mug_and_pitcher(cv)
    return cv


def downscale(cv):
    """Box-average the supersampled canvas down to SIZE x SIZE RGB rows."""
    src = cv.buf
    rows = []
    stride = W * 3
    for y in range(SIZE):
        top = (2 * y) * stride
        bottom = top + stride
        row = bytearray(SIZE * 3)
        for x in range(SIZE):
            i = top + x * 6
            j = bottom + x * 6
            o = x * 3
            row[o] = (src[i] + src[i + 3] + src[j] + src[j + 3] + 2) // 4
            row[o + 1] = (src[i + 1] + src[i + 4] + src[j + 1]
                          + src[j + 4] + 2) // 4
            row[o + 2] = (src[i + 2] + src[i + 5] + src[j + 2]
                          + src[j + 5] + 2) // 4
        rows.append(bytes(row))
    return rows


def png_bytes(rows):
    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    raw = b"".join(b"\x00" + row for row in rows)
    ihdr = struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def main():
    data = png_bytes(downscale(render()))
    try:
        os.makedirs("/output", exist_ok=True)
        with open("/output/entry.png", "wb") as fh:
            fh.write(data)
    except OSError:
        # Local runs without a writable /output fall back beside the script.
        os.makedirs("output", exist_ok=True)
        with open(os.path.join("output", "entry.png"), "wb") as fh:
            fh.write(data)


if __name__ == "__main__":
    main()
