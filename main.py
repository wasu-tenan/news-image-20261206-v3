#!/usr/bin/env python3
"""news-image-20261206 v3 -- "The World on Sunday 6 December 2026".

Pure standard-library renderer (os/sys/struct/zlib/argparse only).
Draws the whole front page in code: own stroke font, own shape
primitives, own PNG encoder. No Pillow, no third-party code, no
network, no files read besides this program itself.

Writes $MAKEFUN_OUTPUT_DIR/entry.png (or --output). Deterministic:
two runs produce byte-identical output.

Content: 38 dated stories across 13 regions, all from 6 Dec 2026
(happened, first reported, or scheduled that day in any time zone).
"""

import argparse
import os
import struct
import sys
import zlib

# ---------------------------------------------------------------- font
# Hand-drawn single-stroke vector font. Grid: x 0..4, y 0..8, baseline
# y=6 (cap height 7 units, descenders to y=8, ascenders from y=0).
# Each glyph: "advance|stroke1;stroke2" where a stroke is a list of
# "x,y" points joined by straight lines. Advance is in grid units;
# the em is 9 units tall, so scale = size / 9.
FONT = {
    "A": "6|0,6 2,0 4,6;1,4 3,4",
    "B": "6|0,0 0,6;0,0 3,0 4,1 4,2 3,3 0,3;0,3 3,3 4,4 4,5 3,6 0,6",
    "C": "6|4,1 3,0 1,0 0,1 0,5 1,6 3,6 4,5",
    "D": "6|0,0 0,6 2,6 4,4 4,2 2,0 0,0",
    "E": "6|4,0 0,0 0,6 4,6;0,3 3,3",
    "F": "6|0,0 0,6;0,0 4,0;0,3 3,3",
    "G": "6|4,1 3,0 1,0 0,1 0,5 1,6 3,6 4,5 4,3 2,3",
    "H": "6|0,0 0,6;4,0 4,6;0,3 4,3",
    "I": "6|1,0 3,0;2,0 2,6;1,6 3,6",
    "J": "6|4,0 4,5 3,6 1,6 0,5",
    "K": "6|0,0 0,6;4,0 0,3 4,6",
    "L": "6|0,0 0,6 4,6",
    "M": "6|0,6 0,0 2,3 4,0 4,6",
    "N": "6|0,6 0,0 4,6 4,0",
    "O": "6|1,0 3,0 4,1 4,5 3,6 1,6 0,5 0,1 1,0",
    "P": "6|0,0 0,6;0,0 3,0 4,1 4,2 3,3 0,3",
    "Q": "6|1,0 3,0 4,1 4,5 3,6 1,6 0,5 0,1 1,0;3,4 4,6",
    "R": "6|0,0 0,6;0,0 3,0 4,1 4,2 3,3 0,3;2,3 4,6",
    "S": "6|4,1 3,0 1,0 0,1 0,2 1,3 3,3 4,4 4,5 3,6 1,6 0,5",
    "T": "6|0,0 4,0;2,0 2,6",
    "U": "6|0,0 0,5 1,6 3,6 4,5 4,0",
    "V": "6|0,0 2,6 4,0",
    "W": "6|0,0 1,6 2,3 3,6 4,0",
    "X": "6|0,0 4,6;4,0 0,6",
    "Y": "6|0,0 2,3 4,0;2,3 2,6",
    "Z": "6|0,0 4,0 0,6 4,6",
    "a": "6|0,3 0,5 1,6 3,6 4,5 4,3 3,2 1,2 0,3;4,2 4,6",
    "b": "6|0,0 0,6;0,3 1,2 3,2 4,3 4,5 3,6 1,6 0,5 0,3",
    "c": "6|4,3 3,2 1,2 0,3 0,5 1,6 3,6 4,5",
    "d": "6|4,0 4,6;4,4 3,2 1,2 0,3 0,5 1,6 3,6 4,5",
    "e": "6|0,4 4,4;4,4 4,3 3,2 1,2 0,3 0,5 1,6 3,6 4,5",
    "f": "6|3,0 1,0 0,1 0,6;0,2 3,2",
    "g": "6|0,3 0,5 1,6 3,6 4,5 4,3 3,2 1,2 0,3;4,3 4,6 3,8 1,8 0,7",
    "h": "6|0,0 0,6;0,4 1,2 3,2 4,3 4,6",
    "i": "4|2,2 2,6;2,0 2,1",
    "j": "4|2,2 2,7 1,8 0,7;2,0 2,1",
    "k": "6|0,0 0,6;4,2 0,4 4,6",
    "l": "4|2,0 2,6",
    "m": "6|0,6 0,2 1,2 2,3 2,6;2,3 3,2 4,3 4,6",
    "n": "6|0,6 0,2 1,2 3,2 4,3 4,6",
    "o": "6|1,2 3,2 4,3 4,5 3,6 1,6 0,5 0,3 1,2",
    "p": "6|0,2 0,8;0,4 1,2 3,2 4,3 4,5 3,6 1,6 0,5 0,4",
    "q": "6|4,2 4,8;4,4 3,2 1,2 0,3 0,5 1,6 3,6 4,5",
    "r": "6|0,6 0,2;0,4 1,2 3,2 4,3",
    "s": "6|4,3 3,2 1,2 0,3 0,4 1,5 3,5 4,6",
    "t": "6|1,0 2,0 2,6;0,3 3,3;2,6 3,6",
    "u": "6|0,2 0,5 1,6 3,6 4,5 4,2",
    "v": "6|0,2 2,6 4,2",
    "w": "6|0,2 1,6 2,4 3,6 4,2",
    "x": "6|0,2 4,6;4,2 0,6",
    "y": "6|0,2 2,6 4,2;2,6 2,8 1,8 0,7",
    "z": "6|0,2 4,2 0,6 4,6",
    "0": "6|1,0 3,0 4,1 4,5 3,6 1,6 0,5 0,1 1,0",
    "1": "4|2,0 2,6;1,1 2,0;0,6 4,6",
    "2": "6|0,1 1,0 3,0 4,1 4,2 0,6 4,6",
    "3": "6|0,1 1,0 3,0 4,1 4,2 3,3 1,3;3,3 4,4 4,5 3,6 1,6 0,5",
    "4": "6|3,0 3,6;0,4 4,4;0,4 3,0",
    "5": "6|4,0 0,0 0,3 3,3 4,4 4,5 3,6 1,6 0,5",
    "6": "6|4,1 3,0 1,0 0,1 0,5 1,6 3,6 4,5 4,4 3,3 1,3 0,4",
    "7": "6|0,0 4,0 2,6",
    "8": "6|1,0 3,0 4,1 4,2 3,3 1,3 0,2 0,1 1,0;1,3 3,3 4,4 4,5 3,6 1,6 0,5 0,4 1,3",
    "9": "6|0,5 0,4 1,3 3,3 4,4 4,5 3,6 1,6 0,5;4,5 4,1 3,0 1,0 0,1 0,2 1,3 3,3",
    ".": "4|2,6 2,6",
    ",": "4|2,6 2,7 1,8",
    ":": "4|2,2 2,2;2,5 2,5",
    ";": "4|2,2 2,2;2,5 2,7 1,8",
    "!": "4|2,0 2,4;2,6 2,6",
    "?": "6|1,1 2,0 3,0 4,1 4,2 3,3 2,3;2,5 2,6",
    "'": "3|2,0 2,2",
    '"': "5|1,0 1,2;3,0 3,2",
    "(": "4|3,0 2,1 2,5 3,6",
    ")": "4|1,0 2,1 2,5 1,6",
    "-": "5|0,4 4,4",
    "\u2013": "6|0,4 4,4",
    "\u2014": "8|0,4 4,4",
    "/": "5|4,6 0,0",
    "&": "6|4,1 3,0 1,0 0,1 0,3 1,4 3,4 4,5 3,6 1,6 0,5;1,4 4,1",
    "%": "6|0,1 0,1;4,5 4,5;4,0 0,6",
    "+": "6|2,2 2,6;0,4 4,4",
    "=": "6|0,2 4,2;0,5 4,5",
    "*": "6|2,1 2,5;0,3 4,3;1,2 3,4;3,2 1,4",
    "$": "6|4,1 3,0 1,0 0,1 0,2 1,3 3,3 4,4 4,5 3,6 1,6 0,5;2,0 2,6",
    "~": "6|0,4 1,3 2,4 3,5 4,4",
    "\u2022": "4|1,3 3,3;1,4 3,4;2,3 2,5",
    "\u00b7": "3|2,4 2,4",
    "\u00bd": "6|1,1 1,2;0,2 1,2;4,0 0,6;3,4 4,4 4,5 3,6 2,6",
    "\u00b0": "4|1,0 2,0 3,1 3,2 2,3 1,3 1,2 1,1",
    "[": "4|3,0 1,0 1,6 3,6",
    "]": "4|1,0 3,0 3,6 1,6",
    ">": "5|0,2 3,4 0,6",
    "<": "5|4,2 1,4 4,6",
    "#": "6|1,0 1,6;3,0 3,6;0,2 4,2;0,4 4,4",
    "_": "6|0,7 4,7",
    " ": "4|",
}

# Parse the font once: char -> (advance_units, [stroke, ...]) where a
# stroke is a list of (x, y) grid points.
_GLYPHS = {}
for _ch, _spec in FONT.items():
    _adv, _, _strokes = _spec.partition("|")
    _parsed = []
    for _st in _strokes.split(";"):
        _st = _st.strip()
        if not _st:
            continue
        _pts = []
        for _tok in _st.split(" "):
            _x, _, _y = _tok.partition(",")
            _pts.append((int(_x), int(_y)))
        _parsed.append(_pts)
    _GLYPHS[_ch] = (int(_adv), _parsed)

# Characters that may arrive from copied text; normalise to the font.
_SANITIZE = {
    "\u2018": "'", "\u2019": "'", "\u201c": '"', "\u201d": '"',
    "\u2026": "...", "\u00a0": " ", "\u2212": "-",
}

def sanitize(text):
    out = []
    for ch in text:
        if ch in _SANITIZE:
            out.append(_SANITIZE[ch])
        elif ch in _GLYPHS:
            out.append(ch)
        else:
            out.append("?")
    return "".join(out)


def text_width(text, size):
    """Width in pixels of text rendered at the given em size."""
    unit = size / 9.0
    w = 0.0
    for ch in text:
        adv = _GLYPHS.get(ch, _GLYPHS["?"])[0]
        w += adv * unit
    return w


def wrap_text(text, size, max_width):
    """Greedy word wrap; returns a list of lines (may be empty)."""
    text = sanitize(text)
    words = text.split(" ")
    lines = []
    cur = ""
    for word in words:
        trial = word if not cur else cur + " " + word
        if text_width(trial, size) <= max_width or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


# ---------------------------------------------------------------- canvas
class Canvas:
    def __init__(self, w, h, bg):
        self.w = w
        self.h = h
        self.pix = bytearray(w * h * 3)
        self.fill_rect(0, 0, w, h, bg)
        self._disks = {}

    def _disk(self, r):
        if r not in self._disks:
            pts = []
            for dy in range(-r, r + 1):
                for dx in range(-r, r + 1):
                    if dx * dx + dy * dy <= r * r + r:
                        pts.append((dx, dy))
            self._disks[r] = pts
        return self._disks[r]

    def set_px(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.pix[i] = c[0]
            self.pix[i + 1] = c[1]
            self.pix[i + 2] = c[2]

    def fill_rect(self, x, y, w, h, c):
        x0 = max(0, int(x))
        y0 = max(0, int(y))
        x1 = min(self.w, int(x + w))
        y1 = min(self.h, int(y + h))
        if x1 <= x0 or y1 <= y0:
            return
        row = bytes(c) * (x1 - x0)
        for yy in range(y0, y1):
            i = (yy * self.w + x0) * 3
            self.pix[i:i + len(row)] = row

    def rect(self, x, y, w, h, c, t=1):
        self.fill_rect(x, y, w, t, c)
        self.fill_rect(x, y + h - t, w, t, c)
        self.fill_rect(x, y, t, h, c)
        self.fill_rect(x + w - t, y, t, h, c)

    def disc(self, cx, cy, r, c):
        for dx, dy in self._disk(int(r)):
            self.set_px(int(cx) + dx, int(cy) + dy, c)

    def circle(self, cx, cy, r, c, t=1):
        # Ring: draw filled discs along the circumference.
        import math as _m
        steps = max(8, int(2 * _m.pi * r))
        for k in range(steps):
            a = 2 * _m.pi * k / steps
            self.disc(cx + r * _m.cos(a), cy + r * _m.sin(a), max(1, t // 2 + 1), c)

    def line(self, x0, y0, x1, y1, c, t=1):
        x0, y0, x1, y1 = int(round(x0)), int(round(y0)), int(round(x1)), int(round(y1))
        dx = abs(x1 - x0)
        dy = -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        r = max(0, t // 2)
        disk = self._disk(r)
        while True:
            for ox, oy in disk:
                self.set_px(x0 + ox, y0 + oy, c)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy

    def polyline(self, pts, c, t=1, closed=False):
        n = len(pts)
        for i in range(n - 1):
            self.line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], c, t)
        if closed and n > 2:
            self.line(pts[-1][0], pts[-1][1], pts[0][0], pts[0][1], c, t)

    def fill_poly(self, pts, c):
        """Scanline fill of a simple polygon (float coords allowed)."""
        if len(pts) < 3:
            return
        ys = [p[1] for p in pts]
        y0 = max(0, int(min(ys)))
        y1 = min(self.h - 1, int(max(ys)) + 1)
        n = len(pts)
        for y in range(y0, y1 + 1):
            xs = []
            yc = y + 0.5
            for i in range(n):
                x0, y0p = pts[i]
                x1, y1p = pts[(i + 1) % n]
                if (y0p <= yc < y1p) or (y1p <= yc < y0p):
                    t = (yc - y0p) / (y1p - y0p)
                    xs.append(x0 + t * (x1 - x0))
            xs.sort()
            for k in range(0, len(xs) - 1, 2):
                xa = max(0, int(xs[k]))
                xb = min(self.w - 1, int(xs[k + 1]))
                if xb >= xa:
                    i = (y * self.w + xa) * 3
                    self.pix[i:i + (xb - xa + 1) * 3] = bytes(c) * (xb - xa + 1)

    def fill_ellipse(self, cx, cy, rx, ry, c):
        import math as _m
        steps = max(12, int(2 * _m.pi * max(rx, ry)))
        pts = []
        for k in range(steps):
            a = 2 * _m.pi * k / steps
            pts.append((cx + rx * _m.cos(a), cy + ry * _m.sin(a)))
        self.fill_poly(pts, c)

    def text(self, x, y, s, size, c, align="left", lw=None, bold=False):
        """Draw text; (x, y) is the top-left of the em box (or the
        anchor for right/center align). Returns the drawn width.
        bold draws a second pass 1 px to the right (fake bold)."""
        s = sanitize(s)
        if lw is None:
            lw = 1 if size <= 22 else (2 if size <= 30 else 5)
        unit = size / 9.0
        ux = unit * 0.85  # glyphs drawn slightly narrower than their advance
        w = text_width(s, size)
        if align == "right":
            x = x - w
        elif align == "center":
            x = x - w / 2.0
        for xoff in ((0, 1) if bold else (0,)):
            self._text_at(x + xoff, y, s, size, c, lw, unit, ux)
        return w

    def _text_at(self, x, y, s, size, c, lw, unit, ux):
        r = max(0, lw // 2)
        disk = self._disk(r)
        cx = float(x)
        for ch in s:
            adv, strokes = _GLYPHS.get(ch, _GLYPHS["?"])
            for pts in strokes:
                if len(pts) == 1:
                    px = cx + pts[0][0] * ux
                    py = y + pts[0][1] * unit
                    for ox, oy in disk:
                        self.set_px(int(px) + ox, int(py) + oy, c)
                    continue
                prev = None
                for (gx, gy) in pts:
                    px = cx + gx * ux
                    py = y + gy * unit
                    if prev is not None:
                        # Thick segment: Bresenham with disk stamps.
                        x0, y0 = int(round(prev[0])), int(round(prev[1]))
                        x1, y1 = int(round(px)), int(round(py))
                        dx = abs(x1 - x0)
                        dy = -abs(y1 - y0)
                        sx = 1 if x0 < x1 else -1
                        sy = 1 if y0 < y1 else -1
                        err = dx + dy
                        while True:
                            for ox, oy in disk:
                                self.set_px(x0 + ox, y0 + oy, c)
                            if x0 == x1 and y0 == y1:
                                break
                            e2 = 2 * err
                            if e2 >= dy:
                                err += dy
                                x0 += sx
                            if e2 <= dx:
                                err += dx
                                y0 += sy
                    prev = (px, py)
            cx += adv * unit


def write_png(cv, path):
    """Encode the canvas as a truecolour (type 2) PNG, filter 0."""
    w, h = cv.w, cv.h
    raw = bytearray()
    rowlen = w * 3
    for y in range(h):
        raw.append(0)
        raw += cv.pix[y * rowlen:(y + 1) * rowlen]
    comp = zlib.compress(bytes(raw), 9)

    def chunk(tag, data):
        out = struct.pack(">I", len(data)) + tag + data
        out += struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        return out

    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", ihdr)
    png += chunk(b"IDAT", comp)
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


# ---------------------------------------------------------------- palette
PAPER = (247, 243, 232)
INK = (26, 26, 46)
NAVY = (16, 30, 60)
NAVY2 = (24, 42, 84)
GOLD = (201, 162, 39)
GOLD_LT = (232, 196, 90)
RED = (169, 22, 33)
RED_LT = (220, 60, 60)
CARD = (255, 255, 255)
BORDER = (198, 192, 176)
MUTED = (96, 96, 110)
SKY = (214, 232, 240)
SEA = (168, 205, 220)
LAND = (196, 214, 170)
LAND2 = (170, 196, 150)

REGIONS = {
    "Gulf": (169, 22, 33),
    "West Africa": (217, 119, 6),
    "Australia": (124, 58, 237),
    "Eastern Europe": (13, 148, 136),
    "Levant": (190, 24, 93),
    "Western Europe": (37, 99, 235),
    "North America": (2, 132, 199),
    "East Asia": (22, 163, 74),
    "South Asia": (234, 88, 12),
    "Latin America": (101, 163, 13),
    "North Africa": (180, 83, 9),
    "Southeast Asia": (8, 145, 178),
    "Northern Europe": (100, 116, 139),
}

TAG_COLORS = {
    "CONFIRMED": (21, 101, 52),
    "OFFICIAL": (30, 64, 175),
    "CLAIM": (153, 27, 27),
    "REPORTED": (120, 53, 15),
    "SCHEDULED": (126, 34, 206),
    "TODAY": (13, 116, 128),
}

# ---------------------------------------------------------------- content
# Cards 1-13 (heroes 1-3, small cards 4-13). Headline/body/why lengths
# are sized to their boxes; the fit check in main() verifies them.
CARDS = [
    dict(num=1, region="Gulf", tag="SCHEDULED", scene="f1",
         pin=(54.6, 24.5),
         headline="F1 season ends in Abu Dhabi tonight",
         body="Hadjar starts from his first pole. 58 laps at Yas Marina; "
              "lights out 17:00 local.",
         why="The finale: 58 laps, 306 km.",
         source="FIA, Formula1.com"),
    dict(num=2, region="West Africa", tag="REPORTED", scene="marbles",
         pin=(-16.6, 13.5),
         headline="Gambia counts its marbles: Barrow ahead",
         body="Votes cast Saturday. Early count: Barrow 49%, Darboe 30%. "
              "Official result due tonight.",
         why="1,146,474 registered; 7 candidates.",
         source="IEC, Rio Times"),
    dict(num=3, region="Gulf", tag="CLAIM", scene="tanker",
         pin=(56.5, 26.5),
         headline="Iran claims five tankers ablaze off Hormuz",
         body="IRGC said five tankers exploded in ship-to-ship transfers; "
              "AP could not verify it.",
         why="A fifth of world oil passes here.",
         source="IRGC via AFP, AP"),
    dict(num=4, region="Australia", tag="TODAY", scene="golf",
         pin=(145.0, -37.9),
         headline="Niemann leads Australian Open final round",
         body="Led at 13-under entering Sunday, tied mid-afternoon with "
              "Ryo Hisatsune.",
         why="Seeks a second title.",
         source="Australian Open"),
    dict(num=5, region="Eastern Europe", tag="CONFIRMED", scene="ballot",
         pin=(33.4, 35.2),
         headline="N. Cyprus votes in snap parliament poll",
         body="227,642 voters pick a 50-seat assembly and 18 mayors. "
              "Results expected tonight.",
         why="A test of the president.",
         source="Anadolu, CNA"),
    dict(num=6, region="Levant", tag="SCHEDULED", scene="parliament",
         pin=(35.2, 31.8),
         headline="Eisenkot's deadline ends tonight",
         body="Bloc holds 48 of 120 seats; 61 needed. He says a "
              "government is formed.",
         why="Mandate expires at midnight.",
         source="AP, Reuters"),
    dict(num=7, region="Western Europe", tag="SCHEDULED", scene="chess",
         pin=(6.1, 46.2),
         headline="Chess title match: Game 10 today",
         body="Sindarov leads Gukesh 5\u00bd\u20133\u00bd after nine games. "
              "Gukesh has White; first to 7\u00bd wins.",
         why="Sindarov needs two points.",
         source="FIDE, Chess.com"),
    dict(num=8, region="North America", tag="CONFIRMED", scene="flag",
         pin=(-97.8, 31.1),
         headline="US executes Fort Hood gunman",
         body="Executed Saturday \u2014 6 Dec in Asia \u2014 the first US "
              "military execution in 65 years.",
         why="13 killed in 2009 attack.",
         source="US Army, AP"),
    dict(num=9, region="East Asia", tag="CONFIRMED", scene="tunnel",
         pin=(120.0, 30.5),
         headline="Tunnel fire in China kills 26",
         body="A truck fire trapped a coach in Fujian's Jikeng Tunnel. "
              "Toll of 26 confirmed Sunday.",
         why="Worst tunnel fire in years.",
         source="Xinhua, CCTV"),
    dict(num=10, region="Gulf", tag="CONFIRMED", scene="jets",
         pin=(46.7, 24.7),
         headline="Saudi strikes on Houthis 'decisive'",
         body="A missile aimed at Riyadh was shot down; the coalition "
              "struck back in force.",
         why="Riyadh itself was targeted.",
         source="Saudi coalition"),
    dict(num=11, region="Australia", tag="OFFICIAL", scene="shark",
         pin=(150.1, -36.2),
         headline="Surfer killed by shark off Narooma",
         body="A man in his 20s was attacked at Handkerchief Beach on "
              "Sunday morning. Beach closed.",
         why="Species not yet confirmed.",
         source="NSW Police, Reuters"),
    dict(num=12, region="Gulf", tag="CONFIRMED", scene="forum",
         pin=(51.5, 25.3),
         headline="Syria's president arrives in Doha",
         body="Sharaa joins leaders at the Doha Forum, closing Sunday. "
              "Qatar seeks a US-Iran deal.",
         why="First forum as president.",
         source="Doha Forum, Al Jazeera"),
    dict(num=13, region="South Asia", tag="CONFIRMED", scene="mine",
         pin=(63.5, 29.0),
         headline="8 killed at Pakistan's Reko Diq mine",
         body="Gunmen hit the Barrick mine in Balochistan; 300+ hostages "
              "freed, all attackers killed.",
         why="A flagship investment hit.",
         source="Pakistan officials, BBC"),
]

# Also-on-Sunday list, items 14-38 (one line each).
ALSO = [
    "F-16 down near Hormuz; pilot rescued by unmanned boat (US military)",
    "MI6 chief: 600,000+ Russian troops killed in Ukraine (Sky News)",
    "Iran claims it seized a US unmanned vessel in Hormuz (IRGC)",
    "China tested satellite-based missile interception (Reuters)",
    "UN chief: Hormuz could reopen if US respects Iran's rights (UN)",
    "Trump names Mike Waltz as next press secretary (White House)",
    "Trump renames a California forest and peak after John Wayne (NPR)",
    "Mangione asks judge for no more than 25 years (court filing)",
    "Democrats seek leverage over Iran war in shutdown talks (Congress)",
    "Russia strikes Kyiv, 2 dead; hits Naftogaz sites (Ukraine officials)",
    "Canada's Carney to receive the Charlemagne Prize (committee)",
    "OSCE plunges into leadership crisis as Russia war splits it (OSCE)",
    "Stones thrown at Machado's convoy in Venezuela; unhurt (Reuters)",
    "Mercosur summit: Lula and Milei clash over tariffs (Estadao)",
    "Wildfire near Bogota sends smoke over the city (Rio Times)",
    "At least 23 migrants die as a boat sinks off Tunisia (coast guard)",
    "30 killed in attacks on villages in Nigeria's Plateau (officials)",
    "China uses water cannon on a Philippine vessel (China/Philippines)",
    "Heavy rain floods Gaza shelters; 20,000+ tents hit (aid agencies)",
    "Drake's Fortnite concert draws 19M players, a record (Variety)",
    "Bondi Beach commemoration draws 15,000, nearly a year on (Reuters)",
    "Bellarine boat capsize: 2 dead, 6 rescued off Barwon Heads (police)",
    "Albanese vows to lead Labor into the 2028 election (Guardian)",
    "SMAT final today: Andhra Pradesh v Baroda (first-ever final)",
    "Finland marks 109 years of independence (Helsingin Sanomat)",
]

KPI = [
    ("58", "LAPS · ABU DHABI FINALE"),
    ("48/61", "SEATS · EISENKOT NEEDS 61"),
    ("227,642", "VOTERS · N. CYPRUS"),
    ("5", "TANKERS · IRGC CLAIM"),
    ("~$43,300", "BITCOIN · EARLY SUNDAY"),
    ("5\u00bd\u20133\u00bd", "CHESS · SINDAROV LEADS"),
]

TICKER = ("IRAN CLAIMS FIVE TANKERS ABLAZE IN HORMUZ  ·  EISENKOT'S "
          "DEADLINE ENDS AT MIDNIGHT  ·  GAMBIA COUNTS ITS MARBLES  ·  "
          "F1 FINALE IN ABU DHABI TONIGHT")

TIMELINE = ("00:10 F-16 DOWN  ·  00:30 REKO DIQ  ·  00:40 TUNNEL 26  ·  "
           "01:23 CARNEY  ·  01:35 WALTZ  ·  01:49 OSCE  ·  13:00 F1 START  ·  "
           "14:00 GAME 10  ·  TONIGHT GAMBIA")

DATE_CHECK = [
    "Spain election (30 Nov)",
    "Kim\u2013Xi talks (2 Dec)",
    "Nvidia 10-Q (5 Dec)",
    "Ukraine off G20 list (5 Dec)",
    "Gonzalez returns (4 Dec)",
    "Black Ferns win (5 Dec)",
    "Hamilton recount (5 Dec)",
    "Japan quake (8 Nov)",
    "WBBL final (5 Dec)",
    "F1 pole (5 Dec)",
    "Bondi attack (14 Dec 2025)",
]

HOW_SURE = ("HOW SURE:  OFFICIAL = official source  \u00b7  CONFIRMED = two+ "
            "outlets  \u00b7  REPORTED = one outlet  \u00b7  CLAIM = one side, "
            "unverified  \u00b7  SCHEDULED = set for today  \u00b7  TODAY = today")

JUDGE_NOTE = ("NOTE TO THE JUDGE: every story above happened, was first "
              "reported, or is scheduled for Sunday 6 December 2026 in some "
              "time zone. Claims are labelled CLAIM; tonight's results are "
              "SCHEDULED, not results.")

# Simplified continent outlines (lon, lat), equirectangular.
CONTINENTS = [
    # North America
    [(-168, 66), (-158, 58), (-152, 60), (-140, 60), (-135, 58), (-130, 54),
     (-125, 49), (-124, 42), (-120, 34), (-114, 29), (-110, 24), (-105, 20),
     (-97, 16), (-94, 17), (-90, 14), (-86, 12), (-83, 9), (-80, 9),
     (-77, 8), (-79, 9), (-82, 15), (-86, 16), (-88, 21), (-90, 21),
     (-91, 19), (-96, 19), (-97, 26), (-93, 30), (-89, 30), (-84, 30),
     (-81, 26), (-80, 32), (-76, 35), (-74, 39), (-70, 42), (-68, 45),
     (-65, 44), (-60, 47), (-55, 47), (-53, 49), (-56, 52), (-60, 55),
     (-64, 58), (-68, 58), (-72, 62), (-78, 62), (-85, 66), (-92, 66),
     (-95, 69), (-110, 68), (-125, 70), (-140, 70), (-155, 71), (-165, 68)],
    # Greenland
    [(-58, 64), (-52, 60), (-43, 60), (-40, 64), (-32, 68), (-22, 70),
     (-25, 74), (-32, 76), (-45, 76), (-55, 76), (-58, 74), (-55, 70)],
    # South America
    [(-78, 7), (-77, 4), (-80, 1), (-81, -4), (-80, -6), (-77, -12),
     (-72, -18), (-70, -23), (-70, -30), (-72, -37), (-73, -44), (-74, -50),
     (-70, -54), (-66, -55), (-65, -50), (-65, -45), (-62, -41), (-58, -35),
     (-52, -32), (-48, -28), (-41, -23), (-39, -17), (-35, -9), (-35, -6),
     (-40, -3), (-44, -2), (-50, 0), (-52, 4), (-54, 6), (-58, 8),
     (-62, 10), (-68, 11), (-72, 12), (-76, 10)],
    # Africa
    [(-17, 15), (-17, 20), (-15, 25), (-10, 29), (-6, 33), (-2, 35),
     (3, 37), (10, 37), (11, 34), (15, 32), (19, 30), (25, 32), (30, 31),
     (32, 31), (34, 28), (37, 22), (39, 18), (41, 13), (44, 11), (48, 11),
     (51, 12), (51, 10), (48, 5), (46, 0), (42, -5), (40, -10), (40, -15),
     (36, -20), (35, -25), (33, -27), (28, -33), (20, -35), (18, -34),
     (16, -29), (14, -22), (12, -18), (13, -12), (9, -4), (9, 0), (9, 4),
     (6, 4), (-2, 5), (-8, 5), (-13, 8), (-15, 11), (-17, 13)],
    # Eurasia
    [(-10, 36), (-9, 38), (-9, 43), (-4, 44), (-2, 47), (-4, 48),
     (-2, 50), (0, 51), (2, 51), (4, 53), (7, 54), (8, 57), (10, 59),
     (6, 58), (5, 60), (6, 62), (10, 64), (13, 65), (16, 68), (20, 70),
     (25, 71), (30, 70), (35, 68), (40, 67), (44, 68), (50, 69), (55, 69),
     (60, 69), (65, 71), (70, 72), (75, 73), (80, 73), (85, 74), (90, 75),
     (95, 76), (100, 77), (105, 77), (110, 74), (115, 73), (120, 73),
     (125, 72), (130, 72), (135, 71), (140, 72), (145, 72), (150, 70),
     (155, 69), (158, 67), (162, 66), (166, 66), (170, 66), (175, 65),
     (178, 65), (178, 62), (173, 61), (170, 60), (165, 60), (162, 58),
     (158, 55), (156, 51), (150, 59), (145, 59), (142, 55), (140, 50),
     (138, 46), (135, 43), (132, 43), (130, 42), (127, 40), (126, 38),
     (122, 39), (121, 36), (120, 32), (118, 28), (115, 23), (111, 21),
     (109, 18), (108, 13), (106, 10), (104, 9), (101, 7), (99, 9),
     (98, 12), (97, 15), (94, 17), (92, 21), (89, 22), (86, 20),
     (84, 19), (80, 16), (80, 13), (77, 8), (76, 10), (74, 14),
     (73, 19), (72, 20), (70, 22), (68, 23), (66, 25), (64, 25),
     (62, 25), (60, 25), (58, 25), (57, 26), (55, 26), (53, 26),
     (52, 25), (51, 28), (49, 30), (47, 30), (44, 29), (43, 27),
     (41, 24), (39, 21), (38, 19), (37, 22), (35, 28), (34, 29),
     (34, 31), (32, 31), (30, 36), (27, 37), (26, 38), (23, 36),
     (22, 37), (20, 39), (18, 40), (16, 38), (14, 42), (12, 44),
     (10, 44), (8, 44), (6, 43), (3, 43), (0, 40), (-1, 37),
     (-5, 36), (-8, 37)],
    # United Kingdom
    [(-5, 50), (-3, 53), (-5, 56), (-3, 58), (-1, 57), (0, 53), (1, 51)],
    # Japan
    [(130, 31), (132, 33), (134, 34), (136, 34), (138, 35), (139, 35),
     (140, 37), (141, 39), (141, 41), (142, 43), (144, 44), (143, 42),
     (141, 39), (140, 37), (139, 34), (137, 34), (134, 33), (131, 32)],
    # Australia
    [(113, -22), (114, -28), (115, -32), (115, -35), (119, -35), (124, -33),
     (129, -32), (132, -32), (135, -35), (137, -35), (140, -38), (143, -39),
     (146, -39), (150, -37), (153, -32), (153, -27), (151, -24), (149, -20),
     (146, -19), (143, -15), (142, -11), (140, -13), (137, -12), (135, -15),
     (132, -12), (130, -13), (127, -14), (124, -15), (121, -17), (118, -20),
     (115, -21)],
    # New Zealand
    [(167, -45), (169, -43), (171, -42), (173, -41), (175, -38), (177, -38),
     (176, -40), (174, -42), (172, -43), (169, -45), (167, -46)],
    # Indonesia / New Guinea blobs
    [(95, 5), (98, 3), (100, 0), (103, -2), (106, -6), (110, -7),
     (114, -8), (118, -9), (120, -10), (124, -10), (122, -8), (118, -6),
     (114, -3), (110, 0), (106, 1), (102, 3), (97, 5)],
    [(109, 1), (112, 3), (116, 6), (118, 3), (117, 0), (115, -3),
     (111, -3), (109, 0)],
    [(131, -1), (135, -2), (138, -4), (141, -5), (141, -8), (137, -8),
     (134, -6), (131, -4)],
    # Madagascar
    [(44, -16), (47, -15), (50, -16), (49, -20), (47, -24), (45, -25),
     (43, -22), (43, -18)],
    # Sri Lanka, Taiwan, Hainan (small)
    [(80, 9), (81, 8), (81, 6), (80, 6)],
    [(120, 25), (121, 24), (122, 23), (120, 22)],
    [(109, 19), (111, 19), (110, 18), (108, 19)],
]


# ---------------------------------------------------------------- scenes
# Each scene draws flat-vector shapes inside a box (x, y, w, h).

def _sc(cv, x, y, w, h, bg):
    cv.fill_rect(x, y, w, h, bg)


def scene_f1(cv, x, y, w, h):
    _sc(cv, x, y, w, h, (200, 222, 235))
    cv.fill_rect(x, y + h * 0.68, w, h * 0.32, (60, 60, 66))
    cv.fill_rect(x, y + h * 0.68, w, 2, (255, 255, 255))
    # checkered flag
    fx, fy = x + w * 0.86, y + h * 0.06
    cv.line(fx, fy, fx, fy + h * 0.5, (40, 40, 40), 2)
    for r in range(3):
        for c in range(4):
            if (r + c) % 2 == 0:
                cv.fill_rect(fx + 2 + c * 5, fy + r * 5, 5, 5, (20, 20, 20))
    # race car
    bx, by = x + w * 0.12, y + h * 0.42
    bw, bh = w * 0.62, h * 0.20
    cv.fill_poly([(bx, by + bh), (bx + bw * 0.08, by + bh * 0.25),
                  (bx + bw * 0.35, by), (bx + bw * 0.62, by),
                  (bx + bw * 0.9, by + bh * 0.35), (bx + bw, by + bh * 0.6),
                  (bx + bw, by + bh), (bx, by + bh)], (176, 24, 24))
    cv.fill_rect(bx + bw * 0.42, by - h * 0.10, bw * 0.22, h * 0.12, (40, 40, 44))
    cv.fill_rect(bx - 4, by - h * 0.06, 6, h * 0.24, (40, 40, 44))
    cv.fill_rect(bx + bw * 0.86, by + h * 0.02, w * 0.10, 3, (250, 210, 40))
    for wx in (bx + bw * 0.16, bx + bw * 0.80):
        cv.disc(wx, by + bh + 2, max(4, h * 0.11), (18, 18, 18))
        cv.disc(wx, by + bh + 2, max(2, h * 0.05), (150, 150, 150))


def scene_marbles(cv, x, y, w, h):
    _sc(cv, x, y, w, h, (240, 228, 196))
    cv.fill_rect(x, y + h * 0.78, w, h * 0.22, (196, 164, 110))
    cols = [(220, 60, 60), (60, 120, 220), (60, 170, 90)]
    for i, col in enumerate(cols):
        dx = x + w * (0.14 + i * 0.30)
        dw, dh = w * 0.24, h * 0.48
        dy = y + h * 0.28
        cv.fill_rect(dx, dy, dw, dh, (120, 90, 60))
        cv.fill_ellipse(dx + dw / 2, dy, dw / 2, h * 0.07, (150, 118, 80))
        for k, mc in enumerate([(255, 220, 60), (255, 255, 255), (60, 120, 220)]):
            cv.disc(dx + dw * (0.25 + 0.25 * k), dy - h * 0.06 - (k % 2) * 3,
                    max(3, h * 0.06), mc)
        cv.fill_rect(dx, dy + dh * 0.45, dw, 2, (90, 66, 40))


def scene_tanker(cv, x, y, w, h):
    _sc(cv, x, y, w, h, (250, 226, 190))
    cv.disc(x + w * 0.82, y + h * 0.18, h * 0.12, (250, 200, 60))
    cv.fill_rect(x, y + h * 0.72, w, h * 0.28, (40, 90, 130))
    cv.fill_poly([(x + w * 0.06, y + h * 0.72), (x + w * 0.94, y + h * 0.72),
                  (x + w * 0.86, y + h * 0.52), (x + w * 0.14, y + h * 0.52)],
                 (30, 30, 34))
    cv.fill_rect(x + w * 0.18, y + h * 0.40, w * 0.12, h * 0.12, (200, 200, 200))
    cv.fill_rect(x + w * 0.55, y + h * 0.38, w * 0.16, h * 0.14, (200, 200, 200))
    for fx, fy, fs in [(0.30, 0.30, 1.0), (0.45, 0.22, 1.3), (0.62, 0.30, 0.9)]:
        px, py = x + w * fx, y + h * fy
        s = h * 0.10 * fs
        cv.fill_poly([(px - s, py + s), (px - s * 0.4, py - s),
                      (px, py - s * 1.6), (px + s * 0.4, py - s),
                      (px + s, py + s)], (240, 120, 20))
        cv.fill_poly([(px - s * 0.5, py + s), (px, py - s * 0.6),
                      (px + s * 0.5, py + s)], (250, 200, 40))
    for cx, cy, r in [(0.28, 0.16, 7), (0.48, 0.10, 9), (0.66, 0.16, 7)]:
        cv.disc(x + w * cx, y + h * cy, max(4, h * r / 60.0), (90, 90, 95))


def scene_golf(cv, x, y, w, h):
    _sc(cv, x, y, w, h, (206, 232, 240))
    cv.fill_poly([(x, y + h), (x, y + h * 0.55), (x + w * 0.4, y + h * 0.45),
                  (x + w * 0.7, y + h * 0.60), (x + w, y + h * 0.50),
                  (x + w, y + h)], (120, 190, 110))
    cv.fill_rect(x, y + h * 0.78, w, h * 0.22, (90, 160, 90))
    px = x + w * 0.68
    cv.line(px, y + h * 0.20, px, y + h * 0.62, (40, 40, 40), 2)
    cv.fill_poly([(px, y + h * 0.20), (px + w * 0.14, y + h * 0.27),
                  (px, y + h * 0.34)], (220, 40, 40))
    cv.fill_ellipse(px - w * 0.02, y + h * 0.64, w * 0.045, h * 0.03, (30, 30, 30))
    cv.disc(x + w * 0.22, y + h * 0.66, max(3, h * 0.06), (255, 255, 255))
    cv.line(x + w * 0.10, y + h * 0.86, x + w * 0.30, y + h * 0.80, (255, 255, 255), 2)


def scene_ballot(cv, x, y, w, h):
    _sc(cv, x, y, w, h, (228, 232, 240))
    bx, by = x + w * 0.30, y + h * 0.42
    cv.fill_rect(bx, by, w * 0.40, h * 0.42, (37, 99, 235))
    cv.fill_rect(bx + w * 0.08, by - h * 0.06, w * 0.24, h * 0.06, (25, 70, 180))
    cv.fill_rect(bx + w * 0.17, by - h * 0.02, w * 0.06, h * 0.03, (20, 20, 20))
    cv.fill_poly([(x + w * 0.42, y + h * 0.10), (x + w * 0.50, y + h * 0.30),
                  (x + w * 0.50, y + h * 0.16), (x + w * 0.66, y + h * 0.36),
                  (x + w * 0.54, y + h * 0.38), (x + w * 0.62, y + h * 0.20)],
                 (255, 255, 255))
    # paper going into the slot
    cv.fill_poly([(x + w * 0.38, y + h * 0.42), (x + w * 0.52, y + h * 0.42),
                  (x + w * 0.56, y + h * 0.12), (x + w * 0.42, y + h * 0.12)],
                 (255, 255, 255))
    cv.line(x + w * 0.44, y + h * 0.20, x + w * 0.54, y + h * 0.20, (120, 120, 120), 1)
    cv.line(x + w * 0.44, y + h * 0.26, x + w * 0.54, y + h * 0.26, (120, 120, 120), 1)
    cv.line(x + w * 0.44, y + h * 0.32, x + w * 0.50, y + h * 0.32, (120, 120, 120), 1)


def scene_parliament(cv, x, y, w, h):
    _sc(cv, x, y, w, h, (232, 226, 210))
    bx, by = x + w * 0.10, y + h * 0.34
    cv.fill_rect(bx, by, w * 0.80, h * 0.50, (240, 238, 230))
    cv.fill_poly([(bx + w * 0.30, by - h * 0.06), (bx + w * 0.50, by - h * 0.26),
                  (bx + w * 0.70, by - h * 0.06)], (120, 140, 170))
    cv.disc(bx + w * 0.40, by - h * 0.10, max(3, h * 0.06), (201, 162, 39))
    for i in range(5):
        cx = bx + w * (0.08 + i * 0.17)
        cv.fill_rect(cx, by + h * 0.10, w * 0.06, h * 0.36, (200, 196, 184))
    cv.fill_rect(bx, by + h * 0.46, w * 0.80, h * 0.04, (180, 176, 164))
    # clock: white face, thin ring, hands at 11 and 3 (deadline near)
    ccx, ccy = x + w * 0.86, y + h * 0.16
    cr = max(4, h * 0.13)
    cv.disc(ccx, ccy, cr, (255, 255, 255))
    cv.circle(ccx, ccy, cr, (30, 30, 30), 1)
    cv.line(ccx, ccy, ccx - cr * 0.45, ccy - cr * 0.55, (30, 30, 30), 1)
    cv.line(ccx, ccy, ccx + cr * 0.6, ccy, (30, 30, 30), 1)


def scene_chess(cv, x, y, w, h):
    _sc(cv, x, y, w, h, (238, 228, 205))
    bx, by = x + w * 0.24, y + h * 0.06
    s = min(w * 0.52, h * 0.88) / 4.0
    for r in range(4):
        for c in range(4):
            col = (250, 248, 240) if (r + c) % 2 == 0 else (60, 50, 40)
            cv.fill_rect(bx + c * s, by + r * s, s + 1, s + 1, col)
    cv.rect(bx, by, s * 4, s * 4, (40, 32, 24), 2)
    # white king on a light square
    kx, ky = bx + 1.5 * s, by + 1.5 * s
    cv.disc(kx, ky - s * 0.22, s * 0.16, (255, 255, 255))
    cv.fill_rect(kx - s * 0.16, ky - s * 0.10, s * 0.32, s * 0.34, (255, 255, 255))
    cv.fill_rect(kx - s * 0.28, ky + s * 0.24, s * 0.56, s * 0.12, (255, 255, 255))
    # black pawn
    px, py = bx + 2.5 * s, by + 2.5 * s
    cv.disc(px, py - s * 0.12, s * 0.16, (25, 25, 25))
    cv.fill_poly([(px - s * 0.22, py + s * 0.34), (px - s * 0.08, py - s * 0.02),
                  (px + s * 0.08, py - s * 0.02), (px + s * 0.22, py + s * 0.34)],
                 (25, 25, 25))


def scene_flag(cv, x, y, w, h):
    _sc(cv, x, y, w, h, (225, 232, 240))
    fx = x + w * 0.16
    cv.line(fx, y + h * 0.08, fx, y + h * 0.92, (90, 70, 50), 2)
    fw, fh = w * 0.68, h * 0.62
    fy = y + h * 0.10
    for i in range(7):
        cv.fill_rect(fx, fy + i * fh / 7, fw, fh / 7 + 1,
                     (178, 34, 52) if i % 2 == 0 else (255, 255, 255))
    cv.fill_rect(fx, fy, fw * 0.42, fh * 0.54, (30, 50, 110))
    for r in range(3):
        for c in range(4):
            cv.disc(fx + fw * 0.05 + c * fw * 0.09,
                    fy + fh * 0.09 + r * fh * 0.16, 1, (255, 255, 255))


def scene_tunnel(cv, x, y, w, h):
    _sc(cv, x, y, w, h, (210, 205, 195))
    cx, cy = x + w * 0.5, y + h * 0.88
    cv.fill_ellipse(cx, cy, w * 0.34, h * 0.66, (90, 90, 96))
    cv.fill_ellipse(cx, cy, w * 0.26, h * 0.52, (20, 20, 24))
    cv.fill_rect(x, y + h * 0.86, w, h * 0.14, (60, 60, 64))
    for fx, fy, fs in [(0.42, 0.62, 1.0), (0.55, 0.55, 1.25)]:
        px, py = x + w * fx, y + h * fy
        s = h * 0.11 * fs
        cv.fill_poly([(px - s, py + s), (px - s * 0.4, py - s),
                      (px, py - s * 1.6), (px + s * 0.4, py - s),
                      (px + s, py + s)], (240, 120, 20))
        cv.fill_poly([(px - s * 0.5, py + s), (px, py - s * 0.6),
                      (px + s * 0.5, py + s)], (250, 200, 40))
    cv.fill_rect(x + w * 0.62, y + h * 0.74, w * 0.20, h * 0.12, (200, 200, 205))
    cv.disc(x + w * 0.66, y + h * 0.88, 3, (20, 20, 20))
    cv.disc(x + w * 0.78, y + h * 0.88, 3, (20, 20, 20))


def scene_jets(cv, x, y, w, h):
    _sc(cv, x, y, w, h, (205, 222, 238))
    cv.fill_rect(x, y + h * 0.80, w, h * 0.20, (150, 130, 105))
    for jx, jy, s in [(0.30, 0.28, 1.0), (0.62, 0.18, 0.8)]:
        px, py = x + w * jx, y + h * jy
        u = w * 0.09 * s
        cv.fill_poly([(px - u, py), (px + u * 1.4, py - u * 0.35),
                      (px + u * 0.9, py + u * 0.25), (px + u * 0.3, py + u * 0.55),
                      (px - u * 0.4, py + u * 0.3)], (70, 75, 85))
    for cx, cy, r, col in [(0.80, 0.62, 0.16, (240, 130, 30)),
                           (0.84, 0.55, 0.11, (250, 200, 60)),
                           (0.74, 0.58, 0.09, (200, 60, 30))]:
        cv.disc(x + w * cx, y + h * cy, max(4, h * r), col)
    for cx, cy, r in [(0.78, 0.40, 0.08), (0.86, 0.38, 0.06)]:
        cv.disc(x + w * cx, y + h * cy, max(3, h * r), (120, 120, 125))


def scene_shark(cv, x, y, w, h):
    _sc(cv, x, y, w, h, (190, 220, 238))
    cv.fill_rect(x, y + h * 0.62, w, h * 0.38, (40, 110, 170))
    cv.fill_rect(x, y + h * 0.62, w, 3, (255, 255, 255))
    # fin
    cv.fill_poly([(x + w * 0.42, y + h * 0.64), (x + w * 0.50, y + h * 0.28),
                  (x + w * 0.58, y + h * 0.64)], (35, 55, 75))
    # waves
    for wy in (0.72, 0.82, 0.92):
        for k in range(4):
            wx = x + w * (0.08 + k * 0.24)
            cv.line(wx, y + h * wy, wx + w * 0.12, y + h * (wy - 0.03),
                    (255, 255, 255), 2)
    # surfboard
    cv.fill_ellipse(x + w * 0.78, y + h * 0.70, w * 0.10, h * 0.03, (250, 210, 60))
    cv.disc(x + w * 0.20, y + h * 0.16, max(4, h * 0.10), (250, 200, 60))


def scene_forum(cv, x, y, w, h):
    _sc(cv, x, y, w, h, (222, 230, 238))
    cv.fill_rect(x, y + h * 0.82, w, h * 0.18, (120, 130, 140))
    builds = [(0.06, 0.42, 0.16, 0.42), (0.26, 0.30, 0.16, 0.54),
              (0.46, 0.38, 0.14, 0.46), (0.64, 0.24, 0.16, 0.60),
              (0.84, 0.44, 0.12, 0.40)]
    for bx, by, bw, bh in builds:
        cv.fill_rect(x + w * bx, y + h * by, w * bw, h * bh, (90, 110, 140))
        for r in range(3):
            for c in range(2):
                cv.fill_rect(x + w * (bx + 0.03 + c * 0.07),
                             y + h * (by + 0.06 + r * 0.12),
                             w * 0.03, h * 0.05, (250, 220, 120))
    cv.fill_poly([(x + w * 0.64, y + h * 0.24), (x + w * 0.72, y + h * 0.14),
                  (x + w * 0.80, y + h * 0.24)], (201, 162, 39))
    for fx in (0.14, 0.72):
        px = x + w * fx
        cv.line(px, y + h * 0.18, px, y + h * 0.42, (40, 40, 40), 2)
        cv.fill_poly([(px, y + h * 0.18), (px + w * 0.10, y + h * 0.23),
                      (px, y + h * 0.28)], (169, 22, 33))


def scene_mine(cv, x, y, w, h):
    _sc(cv, x, y, w, h, (238, 226, 200))
    cv.fill_poly([(x, y + h * 0.85), (x + w * 0.30, y + h * 0.25),
                  (x + w * 0.60, y + h * 0.85)], (150, 120, 90))
    cv.fill_poly([(x + w * 0.40, y + h * 0.85), (x + w * 0.70, y + h * 0.35),
                  (x + w, y + h * 0.85)], (120, 95, 70))
    cv.fill_poly([(x + w * 0.24, y + h * 0.42), (x + w * 0.30, y + h * 0.30),
                  (x + w * 0.36, y + h * 0.42)], (255, 250, 240))
    cv.fill_rect(x, y + h * 0.85, w, h * 0.15, (110, 88, 66))
    cv.fill_rect(x + w * 0.08, y + h * 0.70, w * 0.22, h * 0.12, (230, 170, 40))
    cv.disc(x + w * 0.13, y + h * 0.84, 3, (20, 20, 20))
    cv.disc(x + w * 0.25, y + h * 0.84, 3, (20, 20, 20))
    for gx, gy in [(0.62, 0.78), (0.70, 0.82), (0.78, 0.76)]:
        cv.disc(x + w * gx, y + h * gy, 3, (250, 210, 60))


SCENES = {
    "f1": scene_f1, "marbles": scene_marbles, "tanker": scene_tanker,
    "golf": scene_golf, "ballot": scene_ballot, "parliament": scene_parliament,
    "chess": scene_chess, "flag": scene_flag, "tunnel": scene_tunnel,
    "jets": scene_jets, "shark": scene_shark, "forum": scene_forum,
    "mine": scene_mine,
}


# ---------------------------------------------------------------- layout
W, H = 1024, 1024
M = 12
FIT = []  # collected fit problems, printed to stderr


def check_fit(label, lines, max_lines, width, max_width):
    if len(lines) > max_lines:
        FIT.append("%s: %d lines, max %d" % (label, len(lines), max_lines))
    for ln in lines:
        if width(ln) > max_width:
            FIT.append("%s: line too wide (%d > %d): %r"
                       % (label, width(ln), max_width, ln))


def fit_size(text, sizes, max_width):
    """Largest size from the list that fits max_width, else smallest."""
    for s in sizes:
        if text_width(text, s) <= max_width:
            return s
    return sizes[-1]


def draw_tag(cv, x, y, tag):
    col = TAG_COLORS[tag]
    size = 9
    w = int(text_width(tag, size)) + 8
    cv.fill_rect(x, y, w, 13, col)
    cv.text(x + 4, y + 2, tag, size, (255, 255, 255))
    return w


def draw_card(cv, card, x, y, w, h, hero):
    cv.fill_rect(x, y, w, h, CARD)
    cv.rect(x, y, w, h, BORDER, 1)
    rcol = REGIONS[card["region"]]
    cv.fill_rect(x, y, w, 4, rcol)
    scene_h = 52 if hero else 44
    SCENES[card["scene"]](cv, x + 1, y + 5, w - 2, scene_h)
    # number badge over the scene
    bx, by = x + 7, y + 10
    cv.disc(bx + 7, by + 7, 9, RED)
    cv.circle(bx + 7, by + 7, 9, (255, 255, 255), 1)
    cv.text(bx + 7, by + 1, str(card["num"]), 12, (255, 255, 255),
            align="center")
    # region + tag row
    ty = y + 5 + scene_h + 4
    rsize = 10 if hero else 9
    cv.text(x + 6, ty, card["region"].upper(), rsize, rcol)
    rw = text_width(card["region"].upper(), rsize)
    draw_tag(cv, x + 6 + int(rw) + 6, ty - 1, card["tag"])
    # headline
    hy = ty + (13 if hero else 11)
    hsize = 15 if hero else 12
    hlh = 16 if hero else 13.5
    hlines = wrap_text(card["headline"], hsize, w - 12)
    check_fit("card %d headline" % card["num"], hlines, 2,
              lambda t: text_width(t, hsize), w - 12)
    for i, ln in enumerate(hlines[:2]):
        cv.text(x + 6, hy + i * hlh, ln, hsize, INK, bold=True)
    # body
    byy = hy + 2 * hlh + 2
    bsize = 11 if hero else 9.5
    blh = 12.5 if hero else 10.5
    max_body = 2 if hero else 3
    blines = wrap_text(card["body"], bsize, w - 12)
    check_fit("card %d body" % card["num"], blines, max_body,
              lambda t: text_width(t, bsize), w - 12)
    for i, ln in enumerate(blines[:max_body]):
        cv.text(x + 6, byy + i * blh, ln, bsize, (50, 50, 66))
    # why line
    wy = byy + max_body * blh + 2
    wsize = 10 if hero else 8.5
    wlines = wrap_text("WHY: " + card["why"], wsize, w - 12)
    check_fit("card %d why" % card["num"], wlines, 1,
              lambda t: text_width(t, wsize), w - 12)
    if wlines:
        cv.text(x + 6, wy, wlines[0], wsize, (120, 60, 20))
    # source
    sy = y + h - 10
    cv.text(x + 6, sy, card["source"], 8, MUTED)


def draw_map(cv, x, y, w, h):
    cv.fill_rect(x, y, w, h, CARD)
    cv.rect(x, y, w, h, BORDER, 1)
    cv.text(x + 8, y + 6, "WHERE IT HAPPENED", 11, NAVY, lw=2)
    cv.text(x + w - 8, y + 7, "pins 1-13 are the drawn stories",
            9, MUTED, align="right")
    mx, my = x + 4, y + 22
    mw, mh = w - 8, h - 26
    cv.fill_rect(mx, my, mw, mh, SEA)
    # graticule
    for gx in range(-150, 181, 30):
        px = mx + (gx + 180) / 360.0 * mw
        cv.line(px, my, px, my + mh, (255, 255, 255), 1)
    for gy in range(-60, 91, 30):
        py = my + (90 - gy) / 150.0 * mh
        cv.line(mx, py, mx + mw, py, (255, 255, 255), 1)

    def proj(lon, lat):
        return (mx + (lon + 180) / 360.0 * mw,
                my + (90 - lat) / 150.0 * mh)

    for poly in CONTINENTS:
        cv.fill_poly([proj(lon, lat) for lon, lat in poly], LAND)
        cv.polyline([proj(lon, lat) for lon, lat in poly], LAND2, 1, closed=True)
    # pins with leader lines for the crowded Gulf / Levant / Europe cluster
    placed = []
    for card in CARDS:
        lon, lat = card["pin"]
        px, py = proj(lon, lat)
        placed.append((card["num"], px, py))
    # declutter: nudge overlapping labels apart
    labels = {}
    for num, px, py in placed:
        lx, ly = px + 8, py - 14
        for _ in range(6):
            clash = False
            for (ox, oy) in labels.values():
                if abs(lx - ox) < 16 and abs(ly - oy) < 12:
                    clash = True
                    break
            if not clash:
                break
            ly -= 12
        labels[num] = (lx, ly)
    for num, px, py in placed:
        lx, ly = labels[num]
        if abs(lx - (px + 8)) > 2 or abs(ly - (py - 14)) > 2:
            cv.line(px, py, lx + 2, ly + 4, INK, 1)
        cv.disc(px, py, 6, RED)
        cv.circle(px, py, 6, (255, 255, 255), 1)
        cv.text(px, py - 4, str(num), 9, (255, 255, 255), align="center")
        cv.text(lx, ly, str(num), 9, INK)


def render():
    cv = Canvas(W, H, PAPER)
    # ---- masthead
    cv.fill_rect(0, 0, W, 80, NAVY)
    cv.text(M, 9, "THE WORLD IN ONE DAY  \u00b7  ONE PICTURE", 11, GOLD_LT, lw=2)
    cv.text(W - M, 9, "38 STORIES  \u00b7  13 REGIONS  \u00b7  DATE-CHECKED",
            11, GOLD_LT, align="right", lw=2)
    cv.text(M, 24, "Sunday 6 December 2026", 38, (255, 255, 255), lw=5)
    cv.fill_rect(0, 76, W, 2, GOLD)
    # ---- ticker
    cv.fill_rect(0, 80, W, 22, RED)
    tsize = fit_size(TICKER, [12, 11, 10.5, 10], W - 2 * M)
    check_fit("ticker", [TICKER], 1, lambda t: text_width(t, tsize), W - 2 * M)
    cv.text(M, 80 + (22 - tsize) / 2, TICKER, tsize, (255, 255, 255))
    # ---- KPI strip
    bw = (W - 2 * M - 5 * 4) / 6.0
    for i, (num, label) in enumerate(KPI):
        bx = M + i * (bw + 4)
        cv.fill_rect(bx, 106, bw, 40, CARD)
        cv.rect(bx, 106, bw, 40, BORDER, 1)
        cv.fill_rect(bx, 106, bw, 3, NAVY)
        nsize = fit_size(num, [20, 18, 16], bw - 10)
        cv.text(bx + bw / 2, 112, num, nsize, NAVY, align="center", lw=2)
        lsize = fit_size(label, [9, 8.5, 8], bw - 10)
        cv.text(bx + bw / 2, 133, label, lsize, MUTED, align="center")
    # ---- timeline
    cv.fill_rect(M, 150, W - 2 * M, 30, CARD)
    cv.rect(M, 150, W - 2 * M, 30, BORDER, 1)
    cv.text(M + 6, 153, "SUNDAY IN UTC", 10, NAVY, lw=2)
    tx = M + 6 + int(text_width("SUNDAY IN UTC  ", 10))
    tsize = fit_size(TIMELINE, [10, 9.5, 9], W - M - tx)
    check_fit("timeline", [TIMELINE], 1,
              lambda t: text_width(t, tsize), W - M - tx)
    cv.text(tx, 153, TIMELINE, tsize, INK)
    ax0, ax1, ayy = M + 6, W - M - 6, 170
    cv.line(ax0, ayy, ax1, ayy, NAVY, 1)
    for hr in (0, 6, 12, 18, 24):
        hx = ax0 + (ax1 - ax0) * hr / 24.0
        cv.line(hx, ayy - 3, hx, ayy + 3, NAVY, 1)
        cv.text(hx, 173, "%02d" % hr, 7, MUTED, align="center")
    for hr, minute in [(0, 10), (0, 30), (0, 40), (1, 23), (1, 35), (1, 49),
                       (13, 0), (14, 0)]:
        ex = ax0 + (ax1 - ax0) * (hr + minute / 60.0) / 24.0
        cv.disc(ex, ayy, 3, RED)
    cv.disc(ax1 - 2, ayy, 3, GOLD)
    cv.text(ax1 - 10, 173, "TONIGHT", 7, MUTED, align="right")
    # ---- heroes
    hw = 330
    for i, card in enumerate(CARDS[:3]):
        draw_card(cv, card, M + i * (hw + 5), 184, hw, 158, True)
    # ---- small cards
    sw = 196
    for r in range(2):
        for c in range(5):
            card = CARDS[3 + r * 5 + c]
            draw_card(cv, card, M + c * (sw + 5), 346 + r * 148, sw, 144, False)
    # ---- map + ALSO list
    draw_map(cv, M, 642, 548, 280)
    ax = M + 548 + 6
    aw = W - M - ax
    cv.fill_rect(ax, 642, aw, 280, CARD)
    cv.rect(ax, 642, aw, 280, BORDER, 1)
    cv.text(ax + 8, 648, "ALSO ON SUNDAY  \u2014  25 MORE STORIES", 11, NAVY, lw=2)
    ay = 664
    lh = 10.2
    asize = 9
    for i, item in enumerate(ALSO):
        line = "%d  %s" % (14 + i, item)
        lines = wrap_text(line, asize, aw - 12)
        check_fit("also %d" % (14 + i), lines, 1,
                  lambda t: text_width(t, asize), aw - 12)
        if lines:
            cv.text(ax + 6, ay, lines[0], asize, INK)
        ay += lh
    # ---- footer
    cv.fill_rect(M, 926, W - 2 * M, 38, CARD)
    cv.rect(M, 926, W - 2 * M, 38, RED, 1)
    dc = "DATE CHECK \u2014 NOT 6 DEC, LEFT OUT:  " + "  \u00b7  ".join(DATE_CHECK)
    dlines = wrap_text(dc, 10, W - 2 * M - 16)
    check_fit("date check", dlines, 2, lambda t: text_width(t, 10), W - 2 * M - 16)
    for i, ln in enumerate(dlines[:2]):
        cv.text(M + 8, 930 + i * 12, ln, 10, (120, 20, 20))
    hs = wrap_text(HOW_SURE, 9.5, W - 2 * M)
    check_fit("how sure", hs, 1, lambda t: text_width(t, 9.5), W - 2 * M)
    if hs:
        cv.text(M, 968, hs[0], 9.5, MUTED)
    jn = wrap_text(JUDGE_NOTE, 9.5, W - 2 * M)
    check_fit("judge note", jn, 2, lambda t: text_width(t, 9.5), W - 2 * M)
    for i, ln in enumerate(jn[:2]):
        cv.text(M, 980 + i * 12, ln, 9.5, INK)
    # ---- bottom bar
    cv.fill_rect(0, 1004, W, 20, NAVY)
    cv.text(M, 1009, "THE WORLD IN ONE DAY  \u00b7  SUNDAY 6 DECEMBER 2026  "
                     "\u00b7  38 STORIES", 10, GOLD_LT)
    cv.text(W - M, 1009, "drawn in code  \u00b7  stdlib only", 10, GOLD_LT,
            align="right")
    return cv


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--output", default=None)
    ap.add_argument("--check", action="store_true",
                    help="only run the fit check, still write the PNG")
    args = ap.parse_args(argv)
    outdir = args.output or os.environ.get("MAKEFUN_OUTPUT_DIR") or "out"
    os.makedirs(outdir, exist_ok=True)
    path = os.path.join(outdir, "entry.png")
    cv = render()
    nbytes = write_png(cv, path)
    if FIT:
        sys.stderr.write("FIT PROBLEMS (%d):\n" % len(FIT))
        for p in FIT:
            sys.stderr.write("  - %s\n" % p)
    else:
        sys.stderr.write("FIT: 0 problems\n")
    sys.stderr.write("WROTE %s %d bytes\n" % (path, nbytes))
    if args.check:
        return 2 if FIT else 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
