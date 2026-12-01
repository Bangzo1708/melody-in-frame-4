"""Melody in Frame: Show Your SYMPHONY Prelude Notes.

Entrypoint for make.fun competition
u-akun-cuan-melody-in-frame-show-your-symphony-de85daa2.

Renders one 1024x1024 image of the entrant's "Your Melody" section to
/output/entry.png: Melody No. 485 (SYMPHONY Prelude, owner safari82),
eight notes A4 C5 E5 A5 E4 D5 A5 C4 (6.5 beats, C major pentatonic),
drawn as proper treble-staff notation with a colour-coded name and beat
value under every note, so the melody is legible at a glance.

Pure Python standard library only (math, os, struct, zlib): the program
draws into an RGB buffer with its own rasteriser, renders text with a
hand-built single-stroke vector font embedded below, and encodes the PNG
itself. No network, no files read, no randomness, no third-party
packages -- it runs the same way in the grader sandbox as locally.

Design: a bold flat poster. A warm sunset gradient frames a clean white
card; inside, the staff is dark ink, every note head is filled with its
own flat pitch colour, and the note name under it is printed in the same
colour, so each name can be matched to its note instantly. "MELODY
No. 485" is the largest type on the card; a caption line repeats the
whole eight-note sequence in plain text as a second, redundant reading.
"""

import math
import os
import struct
import zlib

WIDTH, HEIGHT = 1024, 1024

# ------------------------------------------------------------------ melody
# Melody No. 485, SYMPHONY Prelude, owner safari82.
# Eight notes, 6.5 beats total, C major pentatonic.
NOTES = [("A4", 1.0), ("C5", 1.0), ("E5", 0.5), ("A5", 0.5),
         ("E4", 1.0), ("D5", 1.0), ("A5", 1.0), ("C4", 0.5)]
TOTAL_BEATS = 6.5

# One flat colour per pitch, used for the note head and its name label.
PITCH_COLORS = {"C4": (229, 72, 77), "E4": (247, 107, 21),
                "A4": (255, 194, 61), "C5": (70, 167, 88),
                "D5": (0, 144, 255), "E5": (142, 78, 198),
                "A5": (214, 64, 159)}

INK = (31, 36, 48)        # dark ink for staff, stems and titles
SOFT = (110, 116, 132)    # muted grey for secondary labels
VIOLET = (123, 77, 255)   # accent for the number 485
CARD_LINE = (225, 228, 235)

# ------------------------------------------------------------------ canvas
class Canvas:
    """A plain RGB buffer with a small software rasteriser."""

    def __init__(self, w, h, bg=(255, 255, 255)):
        self.w, self.h = w, h
        self.buf = bytearray(w * h * 3)
        self.fill(bg)

    def fill(self, color):
        row = bytes(color) * self.w
        for y in range(self.h):
            s = y * self.w * 3
            self.buf[s:s + self.w * 3] = row

    def _span(self, y, x0, x1, color):
        if y < 0 or y >= self.h:
            return
        x0 = max(0, int(x0))
        x1 = min(self.w, int(x1))
        if x1 <= x0:
            return
        s = (y * self.w + x0) * 3
        self.buf[s:s + (x1 - x0) * 3] = bytes(color) * (x1 - x0)

    def rect(self, x0, y0, x1, y1, color):
        for y in range(max(0, int(y0)), min(self.h, int(y1))):
            self._span(y, x0, x1, color)

    def vgrad(self, y0, y1, c0, c1):
        """Vertical linear gradient over rows y0..y1."""
        for y in range(max(0, int(y0)), min(self.h, int(y1))):
            t = (y - y0) / max(1.0, (y1 - y0 - 1))
            c = tuple(int(round(c0[i] + (c1[i] - c0[i]) * t))
                      for i in range(3))
            self._span(y, 0, self.w, c)

    def ellipse(self, cx, cy, rx, ry, color):
        rx = float(rx)
        ry = float(ry)
        for y in range(int(cy - ry), int(cy + ry) + 1):
            dy = (y - cy) / ry
            if abs(dy) > 1:
                continue
            dx = rx * math.sqrt(max(0.0, 1 - dy * dy))
            self._span(y, cx - dx, cx + dx + 1, color)

    def circle(self, cx, cy, r, color):
        self.ellipse(cx, cy, r, r, color)

    def blend_rect(self, x0, y0, x1, y1, color, alpha):
        """Alpha-blend a solid rectangle (used for the card's soft shadow)."""
        ia = 1.0 - alpha
        x0i = max(0, int(x0))
        x1i = min(self.w, int(x1))
        for y in range(max(0, int(y0)), min(self.h, int(y1))):
            base = y * self.w * 3
            for x in range(x0i, x1i):
                o = base + x * 3
                for i in range(3):
                    self.buf[o + i] = int(color[i] * alpha
                                          + self.buf[o + i] * ia)

    def line(self, x0, y0, x1, y1, width, color):
        """Thick line with round caps, drawn by stamping discs."""
        dx = x1 - x0
        dy = y1 - y0
        dist = math.hypot(dx, dy)
        steps = max(1, int(dist / max(1.0, width * 0.35)))
        r = width / 2.0
        for i in range(steps + 1):
            t = i / steps
            self.ellipse(x0 + dx * t, y0 + dy * t, r, r, color)

    def polyline(self, pts, width, color):
        for a, b in zip(pts, pts[1:]):
            self.line(a[0], a[1], b[0], b[1], width, color)

    def rounded_rect(self, x0, y0, x1, y1, r, color):
        x0, y0, x1, y1 = float(x0), float(y0), float(x1), float(y1)
        for y in range(int(y0), int(y1)):
            if y < y0 + r:
                dy = (y0 + r) - y
                dx = r - math.sqrt(max(0.0, r * r - dy * dy)) if r > 0 else 0
                xa, xb = x0 + dx, x1 - dx
            elif y > y1 - r:
                dy = y - (y1 - r)
                dx = r - math.sqrt(max(0.0, r * r - dy * dy)) if r > 0 else 0
                xa, xb = x0 + dx, x1 - dx
            else:
                xa, xb = x0, x1
            self._span(y, xa, xb, color)

    def save_png(self, path):
        """Encode the buffer as a PNG (filter 0, zlib level 9)."""
        raw = bytearray()
        for y in range(self.h):
            raw.append(0)
            raw += self.buf[y * self.w * 3:(y + 1) * self.w * 3]
        comp = zlib.compress(bytes(raw), 9)

        def chunk(typ, data):
            out = struct.pack(">I", len(data)) + typ + data
            return out + struct.pack(">I", zlib.crc32(typ + data) & 0xFFFFFFFF)

        png = b"\x89PNG\r\n\x1a\n"
        png += chunk(b"IHDR",
                      struct.pack(">IIBBBBB", self.w, self.h, 8, 2, 0, 0, 0))
        png += chunk(b"IDAT", comp)
        png += chunk(b"IEND", b"")
        with open(path, "wb") as f:
            f.write(png)
        return len(png)

# ------------------------------------------------------------- stroke font
# Hand-built single-stroke geometric font. Glyph space: x 0..6 units,
# y 0..12 units cap height, baseline y = 0, y grows upwards.
# Stroke kinds: L polyline [(x, y), ...]; A arc (cx, cy, rx, ry, a0, a1)
# in degrees, sampled from a0 towards a1; C filled disc (cx, cy, r).
def _L(pts):
    return ("L", pts)

def _A(cx, cy, rx, ry, a0, a1):
    return ("A", (cx, cy, rx, ry, a0, a1))

def _C(cx, cy, r):
    return ("C", (cx, cy, r))

GLYPHS = {
    "A": (6.8, [_L([(0, 0), (3, 12), (6, 0)]), _L([(1.6, 5), (4.4, 5)])]),
    "B": (6.8, [_L([(0, 0), (0, 12)]), _A(0, 9, 3, 3, -90, 90),
                _A(0, 3, 3.2, 3, -90, 90)]),
    "C": (6.8, [_A(3, 6, 3, 6, 50, 310)]),
    "D": (6.8, [_L([(0, 0), (0, 12)]), _A(0, 6, 3.4, 6, -90, 90)]),
    "E": (6.4, [_L([(5.5, 12), (0, 12), (0, 0), (5.5, 0)]),
                _L([(0, 6), (4, 6)])]),
    "F": (6.4, [_L([(0, 0), (0, 12), (5.5, 12)]), _L([(0, 6), (4, 6)])]),
    "G": (6.8, [_A(3, 6, 3, 6, 40, 320), _L([(3, 6), (5.8, 6), (5.8, 3.5)])]),
    "H": (6.8, [_L([(0, 0), (0, 12)]), _L([(6, 0), (6, 12)]),
                _L([(0, 6), (6, 6)])]),
    "I": (4.2, [_L([(0, 12), (4, 12)]), _L([(2, 12), (2, 0)]),
                _L([(0, 0), (4, 0)])]),
    "J": (5.2, [_L([(0.5, 12), (4.5, 12)]),
                _L([(3.6, 12), (3.6, 4), (3.2, 1.8), (1.8, 0.8), (0.6, 1.8)])]),
    "K": (6.8, [_L([(0, 0), (0, 12)]), _L([(5.5, 12), (0, 6)]),
                _L([(1.8, 4.5), (5.5, 0)])]),
    "L": (6.2, [_L([(0, 12), (0, 0), (5.5, 0)])]),
    "M": (7.6, [_L([(0, 0), (0, 12), (3.5, 4.5), (7, 12), (7, 0)])]),
    "N": (6.8, [_L([(0, 0), (0, 12), (6, 0), (6, 12)])]),
    "O": (6.8, [_A(3, 6, 3, 6, 0, 360)]),
    "P": (6.8, [_L([(0, 0), (0, 12)]), _A(0, 9, 3.1, 3, -90, 90)]),
    "Q": (6.8, [_A(3, 6, 3, 6, 0, 360), _L([(3.8, 2.5), (6, 0)])]),
    "R": (6.8, [_L([(0, 0), (0, 12)]), _A(0, 9, 3.1, 3, -90, 90),
                _L([(2.8, 6), (5.8, 0)])]),
    "S": (6.8, [_A(3, 9, 3, 3, 90, 270), _A(3, 3, 3, 3, 270, 450)]),
    "T": (6.4, [_L([(0, 12), (6, 12)]), _L([(3, 12), (3, 0)])]),
    "U": (6.8, [_L([(0, 12), (0, 3)]), _A(3, 3, 3, 3, 180, 360),
                _L([(6, 3), (6, 12)])]),
    "V": (6.8, [_L([(0, 12), (3, 0), (6, 12)])]),
    "W": (7.8, [_L([(0, 12), (1.6, 0), (3.5, 7), (5.4, 0), (7, 12)])]),
    "X": (6.8, [_L([(0, 12), (6, 0)]), _L([(6, 12), (0, 0)])]),
    "Y": (6.8, [_L([(0, 12), (3, 6), (6, 12)]), _L([(3, 6), (3, 0)])]),
    "Z": (6.8, [_L([(0, 12), (6, 12), (0, 0), (6, 0)])]),
    "0": (6.8, [_A(3, 6, 2.7, 6, 0, 360)]),
    "1": (6.8, [_L([(1.2, 10), (3, 12), (3, 0)]), _L([(0.8, 0), (5.2, 0)])]),
    "2": (6.8, [_A(3, 9, 2.7, 3, 160, -20), _L([(5.5, 8), (0.4, 0)]),
                _L([(0.4, 0), (5.6, 0)])]),
    "3": (6.8, [_A(3, 9, 2.7, 3, -90, 90), _A(3, 3, 2.9, 3, -90, 90)]),
    "4": (6.8, [_L([(4.5, 12), (0, 2), (5.5, 2)]), _L([(4, 12), (4, 0)])]),
    "5": (6.8, [_L([(5.5, 12), (0.5, 12), (0.5, 7), (3, 7)]),
                _A(3, 3.5, 2.8, 3.5, 90, -90)]),
    "6": (6.8, [_A(3, 6, 2.7, 6, 90, 270), _A(3, 3, 2.7, 3, 0, 360)]),
    "7": (6.8, [_L([(0.5, 12), (5.5, 12), (2.5, 0)])]),
    "8": (6.8, [_A(3, 9, 2.6, 3, 0, 360), _A(3, 3, 2.8, 3, 0, 360)]),
    "9": (6.8, [_A(3, 9, 2.7, 3, 0, 360), _A(3, 6, 2.7, 6, 270, 450)]),
    "a": (5.6, [_A(2.6, 4, 2.4, 4, 0, 360), _L([(5, 8), (5, 0)])]),
    "f": (4.6, [_L([(2.2, 0), (2.2, 10.5), (3.2, 12), (4.4, 11.5)]),
                _L([(0.4, 7), (4.2, 7)])]),
    "i": (3.2, [_L([(1.6, 0), (1.6, 8)]), _C(1.6, 10.6, 0.9)]),
    "o": (5.6, [_A(2.8, 4, 2.6, 4, 0, 360)]),
    "r": (4.6, [_L([(1, 0), (1, 8)]), _A(2.6, 6.4, 1.6, 1.6, 90, 0)]),
    "s": (5.4, [_A(2.7, 6, 2.5, 2, 90, 270), _A(2.7, 2, 2.5, 2, 270, 450)]),
    ".": (3.4, [_C(1.7, 0.9, 0.95)]),
    ",": (3.4, [_C(1.7, 0.9, 0.95), _L([(1.7, 0), (0.9, -2.4)])]),
    ":": (3.4, [_C(1.7, 3.6, 0.95), _C(1.7, 8.6, 0.95)]),
    "•": (5.0, [_C(2.5, 5.5, 1.15)]),
    "/": (5.6, [_L([(1.2, 0), (4.4, 12)])]),
    "-": (6.8, [_L([(0.5, 6), (5.5, 6)])]),
    "+": (6.8, [_L([(3, 2.5), (3, 9.5)]), _L([(0.5, 6), (5.5, 6)])]),
    " ": (3.6, []),
}

def text_width(text, size, tracking=0.0):
    sc = size / 12.0
    w = 0.0
    for ch in text:
        adv = GLYPHS.get(ch, GLYPHS[" "])[0]
        w += adv * sc + tracking
    return w - tracking if text else 0.0

def draw_text(cv, text, cx, baseline, size, color, align="center",
              tracking=0.0):
    """Draw text; cx is the anchor x, baseline the text baseline (y down)."""
    sc = size / 12.0
    sw = max(2.0, size * 0.085)
    total = text_width(text, size, tracking)
    if align == "center":
        x = cx - total / 2.0
    elif align == "right":
        x = cx - total
    else:
        x = cx
    for ch in text:
        adv, strokes = GLYPHS.get(ch, GLYPHS[" "])
        for kind, data in strokes:
            if kind == "L":
                pts = [(x + px * sc, baseline - py * sc) for px, py in data]
                cv.polyline(pts, sw, color)
            elif kind == "A":
                cx0, cy0, rx, ry, a0, a1 = data
                step = 6 if a1 >= a0 else -6
                pts = []
                a = a0
                while a <= a1 if step > 0 else a >= a1:
                    rad = math.radians(a)
                    pts.append((x + (cx0 + rx * math.cos(rad)) * sc,
                                baseline - (cy0 + ry * math.sin(rad)) * sc))
                    a += step
                rad = math.radians(a1)
                pts.append((x + (cx0 + rx * math.cos(rad)) * sc,
                            baseline - (cy0 + ry * math.sin(rad)) * sc))
                cv.polyline(pts, sw, color)
            elif kind == "C":
                cx0, cy0, r = data
                cv.circle(x + cx0 * sc, baseline - cy0 * sc,
                          max(1.2, r * sc), color)
        x += adv * sc + tracking
    return total

def draw_text_parts(cv, parts, cx, baseline, size, tracking=0.0):
    """Draw several (text, colour) runs as one centred string."""
    total = sum(text_width(t, size, tracking) for t, _ in parts)
    x = cx - total / 2.0
    for t, color in parts:
        draw_text(cv, t, x, baseline, size, color, align="left",
                  tracking=tracking)
        x += text_width(t, size, tracking)

# ------------------------------------------------------------- staff layout
# Treble staff: five lines, 30 px apart, bottom line (E4) at y = 540.
# One diatonic step is half the line spacing (15 px).
_STAFF_TOP = 420
_STAFF_STEP = 15
_STAFF_BOTTOM = 540
_PITCH_STEPS = {"C4": -2, "D4": -1, "E4": 0, "F4": 1, "G4": 2, "A4": 3,
                "B4": 4, "C5": 5, "D5": 6, "E5": 7, "F5": 8, "G5": 9,
                "A5": 10}

def pitch_y(pitch):
    return _STAFF_BOTTOM - _PITCH_STEPS[pitch] * _STAFF_STEP

def note_xs(x0=110, x1=914):
    """Note centres, spaced by beats across the staff."""
    bw = (x1 - x0) / TOTAL_BEATS
    xs = []
    cum = 0.0
    for _name, dur in NOTES:
        xs.append(x0 + (cum + dur / 2.0) * bw)
        cum += dur
    return xs

def draw_staff(cv):
    """Draw the staff, the eight notes and the beam/flag, in dark ink
    with a flat pitch colour on every note head. Returns note centres."""
    xs = note_xs()
    for i in range(5):
        y = _STAFF_TOP + i * 30
        cv.rect(110, y - 1, 914, y + 2, INK)
    # start barline and final double bar
    cv.rect(110, 419, 113, 542, INK)
    cv.rect(908, 419, 911, 542, INK)
    cv.rect(914, 419, 920, 542, INK)
    beam_y = 500
    for (name, dur), x in zip(NOTES, xs):
        y = pitch_y(name)
        cv.ellipse(x, y, 20, 14, PITCH_COLORS[name])
        if name == "A5":
            cv.rect(x - 28, y - 1, x + 28, y + 2, INK)  # ledger line above
        if name == "C4":
            cv.rect(x - 28, y - 1, x + 28, y + 2, INK)  # middle-C ledger
        if name in ("E5", "A5"):
            # beamed eighth-note pair: stems down to a shared beam
            cv.rect(x - 20, y, x - 16, beam_y + 11, INK)
        elif name == "C4":
            # single eighth note: stem up with a curved flag that sweeps
            # right, then hooks down (stays clear of the final barline)
            cv.rect(x + 16, y - 95, x + 20, y, INK)
            cv.polyline([(x + 18, y - 95), (x + 34, y - 80),
                         (x + 32, y - 60), (x + 22, y - 44)],
                        6.0, INK)
        elif name in ("A4", "C5", "E4"):
            cv.rect(x + 16, y - 92, x + 20, y, INK)  # stem up
        else:
            cv.rect(x - 20, y, x - 16, y + 92, INK)  # stem down
    # the beam joining E5 and A5
    cv.rect(xs[2] - 20, beam_y, xs[3] - 16, beam_y + 11, INK)
    return xs

# ------------------------------------------------------------------ render
def render():
    cv = Canvas(WIDTH, HEIGHT, (255, 122, 89))
    # sunset gradient behind the card: coral -> magenta -> violet
    cv.vgrad(0, 560, (255, 122, 89), (232, 74, 138))
    cv.vgrad(560, HEIGHT, (232, 74, 138), (123, 77, 255))

    # white card with a soft drop shadow
    cv.blend_rect(56, 68, 968, 980, (40, 20, 60), 0.20)
    cv.rounded_rect(56, 56, 968, 968, 30, (255, 255, 255))

    # header: programme name, then the Melody number as the hero line
    draw_text(cv, "SYMPHONY PRELUDE", 512, 152, 28, SOFT, tracking=7.0)
    draw_text_parts(cv, [("MELODY No. ", INK), ("485", VIOLET)],
                    512, 262, 92)
    # thin divider with a diamond centre
    cv.rect(362, 308, 498, 310, CARD_LINE)
    cv.rect(526, 308, 662, 310, CARD_LINE)
    cv.ellipse(512, 309, 7, 7, CARD_LINE)

    # the melody itself
    xs = draw_staff(cv)

    # note names in their pitch colour, beat value under each one.
    # E5 + A5 are one beamed pair, so they share a single beat label.
    for idx, ((name, dur), x) in enumerate(zip(NOTES, xs)):
        draw_text(cv, name, x, 652, 44, PITCH_COLORS[name])
        if name == "E5":
            continue
        if name == "A5" and idx == 3:
            draw_text(cv, "1/2 + 1/2", (xs[2] + xs[3]) / 2, 702, 22, SOFT)
            continue
        beat = "1 BEAT" if dur == 1.0 else "1/2 BEAT"
        draw_text(cv, beat, x, 702, 22, SOFT)

    # the whole sequence again as plain text (second, redundant reading)
    draw_text(cv, "A4 - C5 - E5 - A5 - E4 - D5 - A5 - C4", 512, 768, 28,
              INK, tracking=1.0)

    # footer: facts about the melody
    cv.rect(180, 800, 844, 802, CARD_LINE)
    draw_text(cv, "C MAJOR PENTATONIC  •  6.5 BEATS  •  8 NOTES", 512, 852,
              22, SOFT, tracking=1.0)
    draw_text(cv, "OWNER SAFARI82", 512, 892, 22, SOFT, tracking=1.0)
    return cv

def main():
    out_dir = os.environ.get("MELODY_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    size = render().save_png(path)
    print("wrote %s (%d bytes, %dx%d)" % (path, size, WIDTH, HEIGHT))

if __name__ == "__main__":
    main()
