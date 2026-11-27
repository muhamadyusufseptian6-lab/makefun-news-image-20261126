#!/usr/bin/env python3
"""news-image-20261126 — Sum up 26 November 2026's world news in one image.

Pure Python 3.13 standard library only (no PIL, no network, no files read):
a tiny rasterizer draws a newspaper front page with a hand-made 5x7
bitmap font, and a small zlib-based encoder writes the PNG.

Layout (1024x1024, "THE WORLD IN ONE DAY" front page):
  masthead + date, one lead story (US tariffs on 14 partners),
  six story cards (Gaza, Kyiv, the Gulf, North Korea, Egypt, America),
  and a footer ticker of smaller stories — all real events reported
  on Thursday 26 November 2026.

Run:  MAKEFUN_OUTPUT_DIR=out python3 main.py
Writes: $MAKEFUN_OUTPUT_DIR/entry.png (deterministic bytes).
"""

import hashlib
import os
import struct
import sys
import zlib
from pathlib import Path

# Repo dir resolved from this script's location, never from the cwd.
REPO_DIR = Path(__file__).resolve().parent

W, H = 1024, 1024

PAPER = (246, 239, 224)
PANEL = (255, 253, 247)
INK = (27, 27, 27)
RED = (179, 39, 30)
BLUE = (30, 78, 121)
TEAL = (15, 118, 110)
GOLD = (217, 119, 6)
DARKGOLD = (180, 83, 9)
ORANGE = (194, 65, 12)
GREEN = (46, 111, 64)
GREY = (90, 84, 72)
LIGHT = (232, 222, 200)

# ---------------------------------------------------------------- 5x7 font
# Each glyph: 7 rows of 5 cells, '#' = ink. Uppercase only, drawn by hand.
FONT = {
    "A": (".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    "B": ("####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."),
    "C": (".####", "#....", "#....", "#....", "#....", "#....", ".####"),
    "D": ("####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."),
    "E": ("#####", "#....", "#....", "####.", "#....", "#....", "#####"),
    "F": ("#####", "#....", "#....", "####.", "#....", "#....", "#...."),
    "G": (".####", "#....", "#....", "#.###", "#...#", "#...#", ".###."),
    "H": ("#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    "I": (".###.", "..#..", "..#..", "..#..", "..#..", "..#..", ".###."),
    "J": ("..###", "...#.", "...#.", "...#.", "...#.", "#..#.", ".##.."),
    "K": ("#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"),
    "L": ("#....", "#....", "#....", "#....", "#....", "#....", "#####"),
    "M": ("#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"),
    "N": ("#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"),
    "O": (".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    "P": ("####.", "#...#", "#...#", "####.", "#....", "#....", "#...."),
    "Q": (".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"),
    "R": ("####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"),
    "S": (".####", "#....", "#....", ".###.", "....#", "....#", "####."),
    "T": ("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."),
    "U": ("#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    "V": ("#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."),
    "W": ("#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"),
    "X": ("#...#", "#...#", ".#.#.", "..#..", ".#.#.", "#...#", "#...#"),
    "Y": ("#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."),
    "Z": ("#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"),
    "0": (".###.", "#...#", "#..##", "#.#.#", "##..#", "#...#", ".###."),
    "1": ("..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."),
    "2": (".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"),
    "3": ("####.", "....#", "....#", ".###.", "....#", "....#", "####."),
    "4": ("...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."),
    "5": ("#####", "#....", "####.", "....#", "....#", "#...#", ".###."),
    "6": (".###.", "#....", "#....", "####.", "#...#", "#...#", ".###."),
    "7": ("#####", "....#", "...#.", "..#..", ".#...", ".#...", ".#..."),
    "8": (".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."),
    "9": (".###.", "#...#", "#...#", ".####", "....#", "....#", ".###."),
    " ": (".....", ".....", ".....", ".....", ".....", ".....", "....."),
    ".": (".....", ".....", ".....", ".....", ".....", ".##..", ".##.."),
    ",": (".....", ".....", ".....", ".....", ".##..", ".##..", ".#..."),
    "!": ("..#..", "..#..", "..#..", "..#..", "..#..", ".....", "..#.."),
    "?": (".###.", "#...#", "....#", "...#.", "..#..", ".....", "..#.."),
    "'": ("..#..", "..#..", ".#...", ".....", ".....", ".....", "....."),
    "%": ("#...#", "#..#.", "...#.", "..#..", ".#...", "#..#.", "#...#"),
    "-": (".....", ".....", ".....", "#####", ".....", ".....", "....."),
    "/": ("....#", "...#.", "...#.", "..#..", ".#...", ".#...", "#...."),
    "(": ("...#.", "..#..", ".#...", ".#...", ".#...", "..#..", "...#."),
    ")": (".#...", "..#..", "...#.", "...#.", "...#.", "..#..", ".#..."),
    "&": (".##..", "#..#.", "#..#.", ".#...", "#.#.#", "#..#.", ".##.#"),
    ":": (".....", ".##..", ".##..", ".....", ".##..", ".##..", "....."),
    ";": (".....", ".##..", ".##..", ".....", ".##..", ".##..", ".#..."),
    "+": (".....", "..#..", "..#..", "#####", "..#..", "..#..", "....."),
    "=": (".....", ".....", "#####", ".....", "#####", ".....", "....."),
    '"': (".#.#.", ".#.#.", ".....", ".....", ".....", ".....", "....."),
}


def text_width(s, scale):
    return len(s) * 6 * scale - scale


# ------------------------------------------------------------------- canvas
class Canvas:
    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        self.px = bytearray(bg * (w * h))

    def _off(self, x, y):
        return (y * self.w + x) * 3

    def set(self, x, y, color):
        if 0 <= x < self.w and 0 <= y < self.h:
            o = self._off(x, y)
            self.px[o:o + 3] = bytes(color)

    def fill_rect(self, x, y, w, h, color):
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(self.w, x + w), min(self.h, y + h)
        row = bytes(color) * (x1 - x0)
        for yy in range(y0, y1):
            o = self._off(x0, yy)
            self.px[o:o + len(row)] = row

    def rect(self, x, y, w, h, color, t=1):
        self.fill_rect(x, y, w, t, color)
        self.fill_rect(x, y + h - t, w, t, color)
        self.fill_rect(x, y, t, h, color)
        self.fill_rect(x + w - t, y, t, h, color)

    def hline(self, x, y, length, color, t=1):
        self.fill_rect(x, y, length, t, color)

    def line(self, x0, y0, x1, y1, color, t=1):
        dx, dy = abs(x1 - x0), abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err, x, y = dx - dy, x0, y0
        half = t // 2
        while True:
            self.fill_rect(x - half, y - half, t, t, color)
            if x == x1 and y == y1:
                break
            e2 = 2 * err
            if e2 > -dy:
                err -= dy
                x += sx
            if e2 < dx:
                err += dx
                y += sy

    def fill_circle(self, cx, cy, r, color):
        for dy in range(-r, r + 1):
            dx = int((r * r - dy * dy) ** 0.5)
            self.hline(cx - dx, cy + dy, 2 * dx + 1, color)

    def circle(self, cx, cy, r, color, t=2):
        import math
        steps = max(24, int(2 * math.pi * r))
        pts = []
        for i in range(steps + 1):
            a = 2 * math.pi * i / steps
            pts.append((cx + int(r * math.cos(a)), cy + int(r * math.sin(a))))
        self.polyline(pts, color, t)

    def polyline(self, pts, color, t=1):
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            self.line(x0, y0, x1, y1, color, t)

    def fill_poly(self, pts, color):
        if len(pts) < 3:
            return
        ys = [p[1] for p in pts]
        for y in range(max(0, min(ys)), min(self.h, max(ys) + 1)):
            xs = []
            n = len(pts)
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self.hline(int(xs[i]), y, max(1, int(xs[i + 1]) - int(xs[i])), color)

    def ellipse(self, cx, cy, rx, ry, color, fill=None, rot=0.0):
        import math
        steps = 48
        pts = []
        for i in range(steps + 1):
            a = 2 * math.pi * i / steps
            dx, dy = rx * math.cos(a), ry * math.sin(a)
            x = cx + int(dx * math.cos(rot) - dy * math.sin(rot))
            y = cy + int(dx * math.sin(rot) + dy * math.cos(rot))
            pts.append((x, y))
        if fill is not None:
            self.fill_poly(pts, fill)
        else:
            self.polyline(pts, color, 2)

    def text(self, x, y, s, scale, color):
        for ci, ch in enumerate(s):
            glyph = FONT.get(ch, FONT[" "])
            ox = x + ci * 6 * scale
            for row, bits in enumerate(glyph):
                for col, bit in enumerate(bits):
                    if bit == "#":
                        self.fill_rect(ox + col * scale, y + row * scale,
                                       scale, scale, color)

    def text_center(self, cx, y, s, scale, color):
        self.text(cx - text_width(s, scale) // 2, y, s, scale, color)


# -------------------------------------------------------------------- icons
def icon_burst(c, cx, cy, r):
    import math
    pts = []
    for i in range(24):
        a = math.pi * i / 12
        rr = r if i % 2 == 0 else int(r * 0.45)
        pts.append((cx + int(rr * math.cos(a)), cy + int(rr * math.sin(a))))
    c.fill_poly(pts, GOLD)
    c.polyline(pts + [pts[0]], DARKGOLD, 2)
    c.fill_circle(cx, cy, r // 4, RED)


def icon_missile(c, cx, cy, s):
    import math
    ang = math.radians(-38)
    cos_a, sin_a = math.cos(ang), math.sin(ang)

    def rot(dx, dy):
        return (cx + int(dx * cos_a - dy * sin_a),
                cy + int(dx * sin_a + dy * cos_a))

    body = [rot(-34, -7), rot(6, -7), rot(34, 0), rot(6, 7), rot(-34, 7)]
    c.fill_poly(body, BLUE)
    c.polyline(body + [body[0]], INK, 2)
    c.fill_poly([rot(-34, -7), rot(-46, -16), rot(-34, 2)], RED)
    c.fill_poly([rot(-34, 7), rot(-46, 16), rot(-34, -2)], RED)
    c.fill_poly([rot(-34, -5), rot(-52, 0), rot(-34, 5)], ORANGE)
    for k in range(3):
        c.line(cx - 52 - k * 9, cy + 26 + k * 6, cx - 38 - k * 9, cy + 26 + k * 6,
               GREY, 2)


def icon_derrick(c, cx, cy, s):
    # Oil derrick: lattice tower on a wide two-tier platform,
    # with a pipe and hook at the apex, flame at the side.
    c.line(cx - 26, cy + 30, cx, cy - 26, INK, 3)
    c.line(cx + 26, cy + 30, cx, cy - 26, INK, 3)
    c.line(cx - 21, cy + 18, cx + 21, cy + 18, INK, 2)
    c.line(cx - 18, cy + 8, cx + 18, cy + 8, INK, 2)
    c.line(cx - 11, cy - 10, cx + 11, cy - 10, INK, 2)
    c.line(cx - 17, cy + 18, cx + 11, cy - 10, INK, 1)
    c.line(cx + 17, cy + 18, cx - 11, cy - 10, INK, 1)
    c.line(cx, cy - 26, cx, cy - 34, INK, 3)
    c.line(cx, cy - 34, cx + 7, cy - 34, INK, 2)
    c.hline(cx - 34, cy + 30, 68, INK, 4)
    c.hline(cx - 30, cy + 34, 60, INK, 2)
    flame(c, cx + 34, cy - 8, 0.55)


def flame(c, cx, cy, scale):
    pts = [(0, -38), (13, -20), (19, -4), (15, 16), (5, 26),
           (-8, 26), (-17, 12), (-16, -8), (-9, -22)]
    outer = [(cx + int(x * scale), cy + int(y * scale)) for x, y in pts]
    c.fill_poly(outer, ORANGE)
    inner = [(cx + int(x * scale * 0.55), cy + 6 + int(y * scale * 0.55))
             for x, y in pts]
    c.fill_poly(inner, GOLD)


def icon_atom(c, cx, cy, r):
    c.ellipse(cx, cy, r, r // 3, BLUE, rot=0.0)
    c.ellipse(cx, cy, r, r // 3, TEAL, rot=1.047)
    c.ellipse(cx, cy, r, r // 3, RED, rot=2.094)
    c.fill_circle(cx, cy, 6, INK)


def icon_tanker_fire(c, cx, cy, s):
    # Fuel tanker truck, side view, with flame above the tank.
    c.fill_rect(cx - 34, cy - 2, 52, 18, GREY)
    c.fill_rect(cx + 18, cy - 8, 16, 24, INK)
    c.fill_rect(cx + 22, cy - 4, 8, 8, (180, 220, 240))
    c.fill_circle(cx - 24, cy + 18, 6, INK)
    c.fill_circle(cx - 2, cy + 18, 6, INK)
    c.fill_circle(cx + 26, cy + 18, 6, INK)
    flame(c, cx - 8, cy - 26, 0.5)


def icon_balloon(c, cx, cy, r):
    c.ellipse(cx, cy - 6, r, int(r * 1.15), RED, fill=(214, 72, 60))
    c.ellipse(cx, cy - 6, r, int(r * 1.15), INK)
    c.line(cx, cy + int(r * 1.15) - 6, cx, cy + r + 26, INK, 2)
    c.fill_rect(cx - 7, cy + r + 26, 14, 10, DARKGOLD)
    c.line(cx - 7, cy + r + 26, cx, cy + int(r * 1.15) - 6, INK, 1)
    c.line(cx + 7, cy + r + 26, cx, cy + int(r * 1.15) - 6, INK, 1)


ICONS = {
    "burst": icon_burst,
    "missile": icon_missile,
    "derrick": icon_derrick,
    "atom": icon_atom,
    "tanker": icon_tanker_fire,
    "balloon": icon_balloon,
}


# ------------------------------------------------------------------- layout
def draw_card(c, x, y, w, h, accent, kicker, icon, headline, sub):
    c.fill_rect(x, y, w, h, PANEL)
    c.fill_rect(x, y, w, 6, accent)
    c.rect(x, y, w, h, INK, 2)
    c.text(x + 14, y + 14, kicker, 2, accent)
    # Balloon rides 8px higher so its basket clears the headline.
    ICONS[icon](c, x + w // 2, y + 78 - (8 if icon == "balloon" else 0), 30)
    yy = y + 122
    for line in headline:
        c.text_center(x + w // 2, yy, line, 3, INK)
        yy += 24
    yy += 8
    for line in sub:
        c.text_center(x + w // 2, yy, line, 2, GREY)
        yy += 16


def draw():
    c = Canvas(W, H, PAPER)

    # ---- masthead
    c.text_center(W // 2, 26, "THE WORLD IN ONE DAY", 6, INK)
    c.hline(24, 84, W - 48, INK, 3)
    c.hline(24, 90, W - 48, INK, 1)
    c.text_center(W // 2, 102, "THURSDAY 26 NOVEMBER 2026", 3, RED)
    c.text_center(W // 2, 132, "ONE DAY. SIX STORIES. THE WHOLE PLANET.", 2, GREY)

    # ---- lead story: US tariffs
    x, y, w, h = 24, 160, W - 48, 240
    c.fill_rect(x, y, w, h, PANEL)
    c.fill_rect(x, y, 10, h, RED)
    c.rect(x, y, w, h, INK, 3)
    c.text(x + 28, y + 16, "TRADE WAR - WASHINGTON", 2, RED)
    c.text(x + 28, y + 46, "TRUMP SLAPS NEW TARIFFS", 5, INK)
    c.text(x + 28, y + 90, "ON 14 TRADING PARTNERS", 5, INK)
    c.text(x + 28, y + 150, "UP TO 20% ON THE EU, CHINA AND INDIA.", 3, INK)
    c.text(x + 28, y + 178, "MARKETS SLIDE; GOLD AT 15-MONTH LOW.", 3, INK)
    c.text(x + w - 210, y + 138, "20%", 6, RED)
    c.text(x + w - 206, y + 186, "MAX RATE", 2, GREY)
    c.hline(x + 28, y + 208, w - 56, LIGHT, 2)
    c.text(x + 28, y + 214, "EU LEADERS MEET IN BRUSSELS ON BUDGET, UKRAINE AID.", 3, INK)

    # ---- six story cards, 3 x 2
    cards = [
        (RED, "GAZA", "burst",
         ["ISRAELI STRIKES", "KILL NINE"],
         ["HAMAS DEPUTY EDUCATION", "MINISTER AMONG THE", "DEAD, MEDICS SAY"]),
        (BLUE, "UKRAINE", "missile",
         ["MISSILES RAIN", "ON KYIV"],
         ["SEVEN WOUNDED; UKRAINE", "HITS TWO REFINERIES", "IN SAMARA, RUSSIA"]),
        (DARKGOLD, "THE GULF", "derrick",
         ["HOUTHIS HIT", "SAUDI REFINERY"],
         ["RAS TANURA TARGETED;", "TWO SHIPS STRIKE MINES", "IN STRAIT OF HORMUZ"]),
        (TEAL, "ASIA", "atom",
         ["KIM SIGNALS", "MORE NUKES"],
         ["PYONGYANG VOWS TO", "EXPAND ITS ARSENAL"]),
        (ORANGE, "EGYPT", "tanker",
         ["CAIRO TANKER", "FIRE KILLS 31"],
         ["FUEL TANKER CRASHES", "ON CAIRO HIGHWAY"]),
        (GREEN, "AMERICA", "balloon",
         ["100TH MACY'S", "PARADE MARCHES"],
         ["A CENTURY OF BALLOONS", "IN NYC. FCC CLEARS", "SPACEX STARMIND"]),
    ]
    cw, ch, gap = 314, 256, 16
    for i, (accent, kicker, icon, headline, sub) in enumerate(cards):
        cx = 24 + (i % 3) * (cw + gap)
        cy = 416 + (i // 3) * (ch + gap)
        draw_card(c, cx, cy, cw, ch, accent, kicker, icon, headline, sub)

    # ---- footer ticker
    c.hline(24, 952, W - 48, INK, 2)
    c.text_center(W // 2, 964,
                  "ALSO TODAY: RAM PRICES TRIPLE AS CHIP SHORTAGE BITES", 2, INK)
    c.text_center(
        W // 2, 984,
        "NEW YORK BANS AI CHATBOTS POSING AS HUMAN TO KIDS - MYANMAR SNUBS ICJ RULING",
        2, GREY)
    return c


# ---------------------------------------------------------------- PNG writer
def png_bytes(c):
    def chunk(tag, data):
        out = struct.pack(">I", len(data)) + tag + data
        return out + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", c.w, c.h, 8, 2, 0, 0, 0)
    raw = bytearray()
    stride = c.w * 3
    for y in range(c.h):
        raw.append(0)
        raw += c.px[y * stride:(y + 1) * stride]
    idat = zlib.compress(bytes(raw), 9)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", idat) + chunk(b"IEND", b""))


def main():
    out_dir = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))
    out_dir.mkdir(parents=True, exist_ok=True)
    data = png_bytes(draw())
    path = out_dir / "entry.png"
    path.write_bytes(data)
    print(f"wrote {path}  {len(data)} bytes  "
          f"sha256={hashlib.sha256(data).hexdigest()[:16]}  1024x1024 PNG")
    return 0


if __name__ == "__main__":
    sys.exit(main())
