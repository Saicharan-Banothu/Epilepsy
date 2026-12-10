"""Landmark painters - Asia & Europe. Each painter draws at the pen origin (bottom-centre),
units with y up. Registry entries give (painter, width, height) for layout and icons."""
import math

from .pen import shade

STONE = (214, 204, 186)
CREAM = (238, 228, 206)
WHITE = (242, 242, 238)
RED = (204, 62, 48)
VERM = (226, 92, 52)       # torii vermilion
GOLD = (232, 182, 64)
GLASS = (126, 172, 212)
STEEL = (156, 166, 182)
DARK = (64, 68, 86)
TILE = (70, 76, 96)
GREEN_ROOF = (92, 162, 132)
BRICK = (176, 92, 66)
SAND = (224, 192, 136)
WIN = (255, 232, 168)
PINK = (232, 120, 160)


# ============================================================================ helpers
def lattice(p, h, base, top, col, col2=None, bands=(), legs=True):
    """Lattice tower silhouette (Eiffel / Tokyo Tower)."""
    pts_l, pts_r = [], []
    for i in range(21):
        t = i / 20
        w = top + (base - top) * (1 - t) ** 1.9
        pts_l.append((-w / 2, h * t))
        pts_r.append((w / 2, h * t))
    p.poly(pts_l + list(reversed(pts_r)), col)
    if legs:  # open arch between the legs
        aw, ah = base * 0.52, h * 0.16
        p.poly([(-aw / 2, 0)] + p.arc_pts(0, 0, aw / 2, ah, math.pi, 0, 16) + [(aw / 2, 0)], shade(col, 0.55))
    for (ty, tw) in bands:
        w = top + (base - top) * (1 - ty) ** 1.9
        p.crect(0, h * ty - 3, w * 1.15 + tw, 7, col2 or shade(col, 1.2))
    # cross-bracing
    for i in range(1, 9):
        t0, t1 = (i - 1) / 9, i / 9
        w0 = top + (base - top) * (1 - t0) ** 1.9
        w1 = top + (base - top) * (1 - t1) ** 1.9
        p.line(-w0 / 2, h * t0, w1 / 2, h * t1, 1.2, shade(col, 1.25))
        p.line(w0 / 2, h * t0, -w1 / 2, h * t1, 1.2, shade(col, 1.25))


def needle_tower(p, h, shaft_w, pods, col, pod_col, antenna=0.15):
    p.lit_tower(0, 0, shaft_w * 1.6, shaft_w * 0.7, h * (1 - antenna), col)
    for (fy, r, ph) in pods:
        p.ellipse(0, h * fy, r * 2, ph, pod_col)
        p.ellipse(0, h * fy + ph * 0.25, r * 1.6, ph * 0.35, shade(pod_col, 1.15))
    p.line(0, h * (1 - antenna), 0, h, 2.5, shade(col, 0.9))


def classic_facade(p, w, h, col, cols=6, pediment=True, win=None):
    p.rect(-w / 2, 0, w, h, col)
    p.rect(-w / 2 - 6, h, w + 12, 10, shade(col, 0.92))
    step = w / cols
    for i in range(cols + 1):
        p.rect(-w / 2 + i * step - 3, 6, 6, h - 12, shade(col, 1.08))
    if pediment:
        p.poly([(-w / 2 - 6, h + 10), (w / 2 + 6, h + 10), (0, h + 10 + w * 0.12)], shade(col, 0.96))
    if win:
        p.windows(-w / 2 + 8, 14, w - 16, h - 30, cols * 2, 3, win, 0.35, 0.45)


# ============================================================================ JAPAN
def tokyo_tower(p):
    lattice(p, 330, 150, 10, (226, 76, 52), WHITE, bands=((0.42, 18), (0.72, 10)))
    p.crect(0, 0.42 * 330 - 10, 64, 22, WHITE)
    p.crect(0, 0.72 * 330 - 4, 30, 12, WHITE)
    p.line(0, 330, 0, 362, 3, WHITE)


def skytree(p):
    p.lit_tower(0, 0, 48, 14, 420, (214, 226, 236))
    for i in range(12):
        y = i * 33
        p.line(-24 + i * 1.4, y, 24 - i * 1.4, y + 33, 1, (170, 186, 204))
        p.line(24 - i * 1.4, y, -24 + i * 1.4, y + 33, 1, (170, 186, 204))
    p.crect(0, 240, 56, 22, (190, 206, 226), 6)
    p.crect(0, 320, 40, 14, (190, 206, 226), 5)
    p.line(0, 420, 0, 470, 3, (210, 220, 232))


def fuji(p):
    p.poly([(-340, 0), (-120, 200), (-50, 250), (50, 250), (120, 200), (340, 0)], (110, 130, 176))
    p.poly([(-120, 200), (-50, 250), (50, 250), (120, 200), (80, 178), (40, 196), (0, 172), (-40, 196), (-86, 176)], (246, 248, 252))


def pagoda(p):
    w = 120
    y = 0
    p.crect(0, 0, 150, 14, STONE)
    y = 14
    for i in range(5):
        bw = w * (1 - i * 0.12)
        bh = 34
        p.crect(0, y, bw * 0.62, bh, (190, 60, 48))
        p.crect(0, y + 8, bw * 0.62, 6, CREAM)
        p.asian_roof(0, y + bh, bw * 1.05, 20, (70, 70, 84))
        y += bh + 14
    p.rect(-3, y, 6, 64, GOLD)
    for k in range(9):
        p.ellipse(0, y + 6 + k * 6, 14, 4, GOLD)


def torii(p, s=1.0, col=VERM):
    p.rect(-48 * s, 0, 9 * s, 120 * s, col)
    p.rect(39 * s, 0, 9 * s, 120 * s, col)
    p.rect(-58 * s, 96 * s, 116 * s, 10 * s, col)
    p.poly([(-72 * s, 118 * s), (72 * s, 118 * s), (64 * s, 132 * s), (-64 * s, 132 * s)], (40, 40, 48))
    p.poly([(-72 * s, 118 * s), (72 * s, 118 * s), (60 * s, 110 * s), (-60 * s, 110 * s)], col)


def torii_row(p):
    for i, sc in enumerate((0.55, 0.65, 0.78, 0.92, 1.08)):
        p.ox += 0
        x0 = -160 + i * 72
        save = p.ox
        p.ox = save + x0 * p.s
        torii(p, sc)
        p.ox = save


def osaka_castle(p):
    p.poly([(-120, 0), (120, 0), (96, 70), (-96, 70)], (150, 150, 156))
    for i in range(7):
        p.line(-118 + i * 3, i * 10, 118 - i * 3, i * 10, 1, (128, 128, 136))
    y = 70
    for i, (w, h) in enumerate(((150, 44), (120, 40), (96, 36), (72, 32), (54, 30))):
        p.crect(0, y, w, h, WHITE)
        p.windows(-w / 2 + 6, y + 8, w - 12, h - 16, max(2, int(w / 22)), 1, DARK, 0.35, 0.6)
        p.asian_roof(0, y + h, w * 1.18, 18, GREEN_ROOF)
        p.crect(0, y + h + 2, 10, 6, GOLD)
        y += h + 12
    p.poly([(-12, y), (12, y), (0, y + 14)], GOLD)


def houses_jp(p):
    for i in range(6):
        x = -300 + i * 110
        h = 60 + (i * 23) % 40
        p.rect(x, 0, 90, h, (232, 222, 200))
        p.windows(x + 6, 10, 78, h - 24, 3, 1, (120, 90, 60), 0.5, 0.5)
        p.asian_roof(x + 45, h, 110, 26, (78, 82, 96))


def cherry(p):
    p.poly([(-6, 0), (6, 0), (3, 70), (-3, 70)], (110, 70, 60))
    p.line(0, 50, -30, 80, 4, (110, 70, 60))
    p.line(0, 55, 28, 84, 4, (110, 70, 60))
    for (x, y, r) in ((-36, 86, 30), (30, 90, 30), (0, 108, 36), (-12, 82, 26), (18, 76, 24)):
        p.circle(x, y, r, (255, 190, 210))
    for (x, y, r) in ((-20, 100, 12), (26, 102, 10), (6, 122, 12)):
        p.circle(x, y, r, (255, 216, 228))


# ============================================================================ INDIA
def gateway_india(p):
    col = (214, 178, 120)
    p.rect(-120, 0, 240, 150, col)
    p.rect(-128, 150, 256, 14, shade(col, 0.9))
    p.arch_hole(0, 0, 70, 120, shade(col, 0.55))
    for x in (-86, 86):
        p.arch_hole(x, 20, 26, 60, shade(col, 0.6))
    for x in (-110, -60, 60, 110):
        p.crect(x, 164, 22, 34, col)
        p.dome(x, 198, 13, shade(col, 1.05), 14)
        p.rect(x - 1.5, 212, 3, 10, GOLD)
    p.crect(0, 164, 80, 22, col)
    p.battlements(-40, 186, 80, 6, 6, col)


def qutub_minar(p):
    col = (186, 96, 70)
    h = 300
    for i in range(5):
        y0, y1 = h * i / 5, h * (i + 1) / 5
        w0, w1 = 46 - i * 6, 46 - (i + 1) * 6
        p.lit_tower(0, y0, w0, w1, y1 - y0, col if i < 3 else (226, 214, 196))
        for k in range(-2, 3):
            p.line(k * w0 / 6, y0, k * w1 / 6, y1, 1, shade(col, 1.15))
        p.crect(0, y1 - 3, w1 + 12, 7, shade(col, 0.8))
    p.dome(0, h + 4, 9, (226, 214, 196), 10)


def india_gate(p):
    col = (214, 190, 150)
    p.rect(-60, 0, 120, 150, col)
    p.arch_hole(0, 0, 54, 118, shade(col, 0.55))
    p.rect(-66, 150, 132, 12, shade(col, 0.92))
    p.crect(0, 162, 92, 18, col)
    p.dome(0, 180, 26, shade(col, 1.05), 14)
    p.rect(-60, 0, 120, 8, shade(col, 0.85))


def vidhana_soudha(p):
    col = (196, 190, 180)
    p.rect(-190, 0, 380, 92, col)
    p.windows(-180, 12, 360, 70, 18, 2, (110, 104, 100), 0.45, 0.6)
    classic_facade(p, 140, 110, shade(col, 1.05), cols=6, pediment=False)
    p.dome(0, 120, 44, shade(col, 1.08), 40)
    for x in (-150, -90, 90, 150):
        p.dome(x, 92, 16, shade(col, 1.06), 18)
    p.rect(-2, 160, 4, 18, GOLD)


def rain_tree(p):
    p.poly([(-7, 0), (7, 0), (4, 60), (-4, 60)], (100, 76, 58))
    p.ellipse(0, 86, 170, 66, (70, 140, 80))
    p.ellipse(-30, 96, 90, 40, (92, 162, 96))


def neem(p):
    p.poly([(-5, 0), (5, 0), (3, 50), (-3, 50)], (100, 76, 58))
    for (x, y, r) in ((-24, 66, 26), (22, 70, 24), (0, 86, 30)):
        p.circle(x, y, r, (80, 150, 76))


# ============================================================================ CHINA
def temple_heaven(p):
    marble = (236, 232, 222)
    for i, w in enumerate((220, 180, 140)):
        p.crect(0, i * 14, w, 14, marble)
    y = 42
    for i, (w, h) in enumerate(((120, 30), (96, 26), (72, 26))):
        p.crect(0, y, w * 0.72, h, (178, 48, 44))
        p.windows(-w * 0.34, y + 4, w * 0.68, h - 8, 6, 1, GOLD, 0.3, 0.7)
        p.poly([(-w / 2 - 10, y + h), (w / 2 + 10, y + h), (w * 0.3, y + h + 16), (-w * 0.3, y + h + 16)], (40, 80, 150))
        y += h + 16
    p.dome(0, y, 20, (40, 80, 150), 16)
    p.poly([(-5, y + 16), (5, y + 16), (0, y + 40)], GOLD)


def great_wall(p):
    pts = []
    for i in range(41):
        x = -400 + i * 20
        y = 60 + 50 * math.sin(i * 0.33) + 30 * math.sin(i * 0.11)
        pts.append((x, y))
    p.poly([(-400, 0)] + pts + [(400, 0)], (124, 150, 112))
    top = [(x, y + 14) for x, y in pts]
    p.lines(top, 8, (196, 180, 150))
    for i in range(0, 41, 8):
        x, y = pts[i]
        p.rect(x - 10, y + 10, 20, 26, (206, 190, 160))
        p.battlements(x - 10, y + 36, 20, 3, 5, (206, 190, 160))


def willow(p):
    p.poly([(-6, 0), (6, 0), (4, 70), (-4, 70)], (96, 80, 60))
    for i in range(9):
        x = -50 + i * 12
        p.line(x * 0.4, 90, x, 30 + (i % 3) * 8, 3, (110, 170, 90))
    p.ellipse(0, 92, 110, 40, (120, 180, 96))


def pearl_tower(p):
    pink = (226, 110, 150)
    for x in (-34, 0, 34):
        p.line(x, 0, x * 0.35, 120, 7, (220, 220, 226))
    p.circle(0, 120, 40, pink)
    p.circle(-12, 130, 12, shade(pink, 1.2))
    p.rect(-5, 160, 10, 90, (220, 220, 226))
    p.circle(0, 250, 22, pink)
    p.rect(-4, 272, 8, 50, (220, 220, 226))
    p.circle(0, 322, 10, pink)
    p.line(0, 332, 0, 380, 3, (230, 230, 236))


def shanghai_tower(p):
    col = (130, 176, 196)
    pts_l = [(-46 + 14 * (y / 440) ** 1.3, y) for y in range(0, 441, 20)]
    pts_r = [(46 - 26 * (y / 440) ** 0.9 + 6 * math.sin(y / 70), y) for y in range(0, 441, 20)]
    p.poly(pts_l + list(reversed(pts_r)), col)
    for y in range(20, 440, 34):
        p.line(-40 + 12 * (y / 440), y, 40 - 24 * (y / 440), y, 1, shade(col, 1.15))
    p.line(-30, 0, 10, 440, 2, shade(col, 0.82))


def pingan_tower(p):
    col = (176, 186, 198)
    p.lit_tower(0, 0, 70, 50, 380, col)
    p.poly([(-25, 380), (25, 380), (10, 420), (-10, 420)], shade(col, 1.08))
    p.line(0, 420, 0, 470, 3, col)
    for y in range(20, 380, 24):
        p.line(-34, y, 34, y, 1, shade(col, 0.9))


def skyline(p, style="modern", w=760, seed=1, hmin=60, hmax=240):
    import random as _r
    rng = _r.Random(seed)
    x = -w / 2
    palettes = {
        "modern": [(140, 170, 200), (110, 140, 176), (170, 190, 210), (120, 150, 170)],
        "warm": [(206, 186, 150), (190, 160, 130), (220, 200, 170), (180, 170, 160)],
        "brick": [(176, 110, 86), (160, 100, 80), (196, 140, 110), (150, 130, 120)],
        "white": [(236, 232, 224), (220, 214, 204), (240, 236, 226), (210, 200, 190)],
    }
    pal = palettes.get(style, palettes["modern"])
    while x < w / 2:
        bw = rng.randint(30, 70)
        bh = rng.randint(hmin, hmax)
        col = rng.choice(pal)
        p.rect(x, 0, bw, bh, col)
        p.windows(x + 4, 6, bw - 8, bh - 14, max(1, bw // 12), max(1, bh // 22), shade(col, 1.18), 0.5, 0.45)
        kind = rng.random()
        if style == "modern" and kind < 0.2:
            p.line(x + bw / 2, bh, x + bw / 2, bh + 30, 2, col)
        elif style in ("warm", "white") and kind < 0.18:
            p.dome(x + bw / 2, bh, bw * 0.3, shade(col, 1.05))
        elif kind < 0.3:
            p.poly([(x, bh), (x + bw, bh), (x + bw / 2, bh + 18)], shade(col, 0.9))
        x += bw + rng.randint(2, 10)


# ============================================================================ KOREA
def n_seoul_tower(p):
    needle_tower(p, 260, 20, ((0.64, 30, 22), (0.72, 22, 10)), (236, 236, 240), (200, 206, 220), 0.2)


def mountain_seoul(p):
    p.poly([(-320, 0), (-160, 90), (-60, 150), (0, 160), (60, 140), (180, 80), (320, 0)], (90, 140, 96))


def gwanghwamun(p):
    stone = (196, 190, 176)
    p.rect(-120, 0, 240, 70, stone)
    for x in (-60, 0, 60):
        p.arch_hole(x, 0, 30 if x else 38, 54, shade(stone, 0.5))
    p.crect(0, 70, 160, 34, (176, 60, 50))
    p.windows(-76, 76, 152, 22, 8, 1, (60, 120, 100), 0.6, 0.7)
    p.asian_roof(0, 104, 210, 34, (70, 74, 86), 0.4)
    p.asian_roof(0, 128, 130, 26, (70, 74, 86), 0.4)


def suspension_bridge(p, span=600, tower_h=150, deck=40, col=(210, 214, 224)):
    p.rect(-span / 2, deck - 6, span, 10, shade(col, 0.85))
    for x in (-span * 0.28, span * 0.28):
        p.rect(x - 7, 0, 14, tower_h, col)
        p.rect(x - 10, tower_h * 0.6, 20, 6, col)
    cable = []
    for i in range(31):
        t = i / 30
        x = -span / 2 + span * t
        if -span * 0.28 <= x <= span * 0.28:
            u = (x + span * 0.28) / (span * 0.56)
            y = tower_h - (tower_h - deck - 10) * 4 * u * (1 - u)
        elif x < -span * 0.28:
            u = (x + span / 2) / (span * 0.22)
            y = deck + (tower_h - deck) * u
        else:
            u = (span / 2 - x) / (span * 0.22)
            y = deck + (tower_h - deck) * u
        cable.append((x, y))
    p.lines(cable, 2, col)
    for x, y in cable[1:-1:2]:
        p.line(x, y, x, deck, 1, col)


def gwangan_bridge(p):
    suspension_bridge(p, 640, 160, 44, (220, 224, 236))


def cable_stayed(p, span=600, tower_h=200, deck=40, col=(220, 226, 236), ylike=True):
    p.rect(-span / 2, deck - 6, span, 10, shade(col, 0.85))
    for x in (-span * 0.22, span * 0.22):
        if ylike:
            p.poly([(x - 20, 0), (x - 12, 0), (x, tower_h), (x - 4, tower_h)], col)
            p.poly([(x + 20, 0), (x + 12, 0), (x, tower_h), (x + 4, tower_h)], col)
        else:
            p.rect(x - 6, 0, 12, tower_h, col)
        for k in range(1, 8):
            p.line(x, tower_h * (0.55 + k * 0.05), x - k * 30, deck, 1, col)
            p.line(x, tower_h * (0.55 + k * 0.05), x + k * 30, deck, 1, col)


def incheon_bridge(p):
    cable_stayed(p, 680, 210, 50)


def gamcheon(p):
    cols = [(255, 170, 170), (170, 210, 255), (255, 224, 140), (170, 230, 180), (220, 180, 255), (255, 200, 150)]
    import random as _r
    rng = _r.Random(4)
    p.poly([(-360, 0), (-360, 40), (0, 190), (360, 60), (360, 0)], (130, 150, 110))
    for row in range(6):
        for i in range(10):
            x = -330 + i * 66 + (row % 2) * 30
            base = 40 + (190 - 40) * (1 - abs(x) / 360) * (row / 6) + row * 6
            h = rng.randint(22, 34)
            col = rng.choice(cols)
            p.rect(x, base, 50, h, col)
            p.rect(x + 8, base + 8, 8, 8, (90, 110, 150))
            p.rect(x + 28, base + 8, 8, 8, (90, 110, 150))


# ============================================================================ THAILAND
def prang(p, x, h, w, col):
    save = p.ox
    p.ox = save + x * p.s
    y = 0
    for i in range(8):
        tw = w * (1 - i / 9)
        th = h / 10
        p.crect(0, y, tw, th, shade(col, 1 - (i % 2) * 0.08))
        p.windows(-tw / 2 + 3, y + 2, tw - 6, th - 4, 4, 1, (90, 140, 200), 0.3, 0.5)
        y += th
    p.poly([(-w * 0.12, y), (w * 0.12, y), (0, y + h * 0.25)], col)
    p.line(0, y + h * 0.25, 0, y + h * 0.33, 2, GOLD)
    p.ox = save


def wat_arun(p):
    col = (236, 226, 212)
    for x, h, w in ((-120, 150, 46), (120, 150, 46), (-70, 190, 56), (70, 190, 56)):
        prang(p, x, h, w, shade(col, 0.95))
    prang(p, 0, 300, 96, col)
    p.crect(0, 0, 320, 12, STONE)


def thai_roof_temple(p, w=200, h=120):
    wall = (244, 238, 226)
    p.crect(0, 0, w * 0.8, h * 0.45, wall)
    p.windows(-w * 0.36, 8, w * 0.72, h * 0.3, 5, 1, (150, 90, 50), 0.4, 0.7)
    for i, (rw, rh, col) in enumerate(((w, h * 0.3, (200, 70, 50)), (w * 0.78, h * 0.28, (230, 120, 50)), (w * 0.55, h * 0.26, (200, 70, 50)))):
        y = h * 0.45 + i * h * 0.18
        p.poly([(-rw / 2, y), (rw / 2, y), (rw * 0.18, y + rh), (-rw * 0.18, y + rh)], col)
        p.line(-rw / 2, y, -rw / 2 - 8, y + 14, 3, GOLD)
        p.line(rw / 2, y, rw / 2 + 8, y + 14, 3, GOLD)
    p.line(0, h * 0.45 + 2 * h * 0.18 + h * 0.26, 0, h * 1.05, 3, GOLD)


def temple_th(p):
    thai_roof_temple(p, 200, 130)


def doi_suthep(p):
    p.poly([(-340, 0), (-180, 120), (-60, 190), (40, 200), (180, 120), (340, 0)], (70, 120, 80))
    save_oy = p.oy
    p.oy = save_oy - 196 * p.s
    gold = (236, 186, 70)
    p.crect(0, 0, 60, 14, gold)
    p.dome(0, 14, 24, gold, 36)
    p.poly([(-8, 46), (8, 46), (0, 100)], gold)
    for k in range(5):
        p.ellipse(0, 52 + k * 7, 14 - k * 2, 3, shade(gold, 1.15))
    p.oy = save_oy


def mountains_th(p):
    p.poly([(-380, 0), (-250, 130), (-150, 90), (-40, 170), (90, 110), (200, 160), (380, 0)], (96, 140, 110))


def karst_islands(p):
    for x, w, h in ((-250, 80, 170), (-130, 60, 230), (20, 90, 200), (170, 70, 150), (280, 50, 120)):
        pts = [(x - w / 2, 0), (x - w * 0.55, h * 0.4), (x - w * 0.4, h * 0.85), (x - w * 0.1, h), (x + w * 0.3, h * 0.92),
               (x + w * 0.5, h * 0.5), (x + w * 0.45, 0)]
        p.poly(pts, (150, 140, 130))
        p.poly([(x - w * 0.42, h * 0.8), (x - w * 0.1, h), (x + w * 0.3, h * 0.92), (x + w * 0.36, h * 0.74), (x, h * 0.84)], (90, 150, 90))


def longtail(p, x=0, col=(150, 100, 60)):
    p.poly([(x - 50, 14), (x + 40, 14), (x + 54, 28), (x + 30, 6), (x - 40, 6)], col)
    p.line(x + 46, 26, x + 56, 40, 2, col)
    for i, c in enumerate(((255, 120, 160), (255, 220, 90), (120, 200, 255))):
        p.circle(x + 52, 38 - i * 4, 3, c)


def longtail_boats(p):
    for x in (-180, 0, 170):
        longtail(p, x)


# ============================================================================ UK
def big_ben(p):
    col = (214, 186, 120)
    p.lit_tower(0, 0, 54, 50, 230, col)
    for y in range(20, 220, 22):
        p.line(-22, y, 22, y, 1, shade(col, 0.85))
    p.crect(0, 230, 62, 52, shade(col, 1.05))
    p.circle(0, 256, 20, (246, 242, 226))
    p.circle(0, 256, 20, (60, 60, 60), 2)
    p.line(0, 256, 0, 270, 2, (40, 40, 40))
    p.line(0, 256, 10, 256, 2, (40, 40, 40))
    p.crect(0, 282, 44, 26, col)
    p.poly([(-26, 308), (26, 308), (0, 372)], (70, 96, 90))
    p.line(0, 372, 0, 392, 2, GOLD)


def london_eye(p):
    r = 140
    cy = r + 16
    p.circle(0, cy, r, (236, 240, 246), 4)
    for i in range(16):
        a = i * math.pi / 8
        p.line(0, cy, math.cos(a) * r, cy + math.sin(a) * r, 1, (210, 216, 228))
        p.ellipse(math.cos(a) * (r + 6), cy + math.sin(a) * (r + 6), 12, 9, (200, 220, 240))
    p.circle(0, cy, 10, (200, 206, 220))
    p.line(0, cy, -50, 0, 6, (220, 224, 232))
    p.line(0, cy, -30, 0, 6, (220, 224, 232))


def tower_bridge(p):
    stone = (206, 200, 186)
    for x in (-90, 90):
        p.rect(x - 26, 0, 52, 170, stone)
        p.arch_hole(x, 30, 24, 60, shade(stone, 0.6))
        for dx in (-26, 26):
            p.rect(x + dx - 6, 170, 12, 30, stone)
            p.poly([(x + dx - 7, 200), (x + dx + 7, 200), (x + dx, 222)], (90, 110, 120))
        p.poly([(x - 18, 170), (x + 18, 170), (x, 206)], (90, 110, 120))
    p.rect(-64, 140, 128, 14, (110, 150, 200))
    p.rect(-260, 46, 520, 12, (110, 150, 200))
    for side in (-1, 1):
        pts = [(side * 116, 150), (side * 170, 110), (side * 230, 70), (side * 260, 58)]
        p.lines(pts, 4, (110, 150, 200))


def mills(p):
    brick = (166, 82, 60)
    p.rect(-260, 0, 400, 110, brick)
    p.windows(-250, 10, 380, 90, 20, 4, (230, 200, 150), 0.45, 0.5)
    p.rect(-260, 110, 400, 8, shade(brick, 0.8))
    p.rect(170, 0, 26, 240, shade(brick, 0.95))
    p.rect(166, 236, 34, 10, shade(brick, 0.8))
    p.rect(-120, 110, 70, 50, brick)
    p.windows(-114, 116, 58, 38, 3, 2, (230, 200, 150), 0.5, 0.5)


def tram(p, x=0, col=(250, 204, 40)):
    p.rect(x - 70, 8, 140, 46, col, 8)
    p.windows(x - 62, 26, 124, 20, 6, 1, (170, 200, 230), 0.8, 0.9)
    p.rect(x - 70, 8, 140, 10, shade(col, 0.8))
    for wx in (x - 44, x + 44):
        p.circle(wx, 8, 7, (60, 60, 70))
    p.line(x, 54, x + 20, 80, 2, (80, 80, 90))


def tram_stop(p):
    tram(p, 0)


def scott_monument(p):
    col = (120, 104, 90)
    p.rect(-40, 0, 80, 60, col)
    p.arch_hole(0, 0, 36, 50, shade(col, 0.5))
    y = 60
    for i in range(4):
        w = 60 - i * 12
        p.rect(-w / 2, y, w, 34, col)
        for dx in (-w / 2, w / 2):
            p.spire(dx, y + 34, 8, 22, col)
        y += 34
    p.spire(0, y, 20, 60, col)


def edinburgh_castle(p):
    rock = (100, 96, 92)
    p.poly([(-260, 0), (-220, 70), (-140, 120), (-40, 140), (90, 136), (200, 100), (260, 0)], rock)
    stone = (170, 160, 140)
    p.rect(-160, 130, 300, 50, stone)
    p.battlements(-160, 180, 300, 14, 8, stone)
    for x, h in ((-130, 90), (-20, 110), (90, 80)):
        p.rect(x - 22, 130, 44, h, shade(stone, 1.05))
        p.battlements(x - 22, 130 + h, 44, 4, 8, shade(stone, 1.05))
        p.windows(x - 18, 150, 36, h - 30, 3, 2, (80, 76, 70), 0.4, 0.4)


def hills_uk(p):
    p.poly([(-380, 0), (-260, 80), (-120, 60), (0, 110), (140, 70), (280, 100), (380, 0)], (110, 150, 110))


# ============================================================================ FRANCE
def eiffel(p):
    lattice(p, 380, 170, 8, (150, 110, 80), (170, 130, 96), bands=((0.17, 26), (0.42, 14), (0.83, 6)))
    p.line(0, 380, 0, 410, 3, (150, 110, 80))


def arc_triomphe(p):
    col = (226, 216, 190)
    p.rect(-70, 0, 140, 150, col)
    p.arch_hole(0, 0, 50, 104, shade(col, 0.55))
    p.rect(-76, 150, 152, 14, shade(col, 0.9))
    p.rect(-70, 164, 140, 24, col)
    p.rect(-60, 60, 30, 40, shade(col, 0.88))
    p.rect(30, 60, 30, 40, shade(col, 0.88))


def skyline_fr(p):
    import random as _r
    rng = _r.Random(7)
    x = -380
    while x < 380:
        w = rng.randint(50, 80)
        h = rng.randint(60, 90)
        col = (226, 216, 196)
        p.rect(x, 0, w, h, col)
        p.windows(x + 4, 6, w - 8, h - 12, w // 12, 4, (110, 120, 140), 0.45, 0.5)
        p.poly([(x - 2, h), (x + w + 2, h), (x + w - 8, h + 18), (x + 8, h + 18)], (110, 120, 140))
        for cx in range(int(x) + 10, int(x + w) - 6, 18):
            p.rect(cx, h + 18, 5, 10, (170, 110, 90))
        x += w + 2


def fourviere(p):
    col = (236, 232, 222)
    p.rect(-80, 0, 160, 70, col)
    p.windows(-70, 10, 140, 40, 6, 1, (120, 120, 140), 0.4, 0.7)
    for x in (-74, 74):
        p.rect(x - 12, 0, 24, 100, col)
        p.battlements(x - 12, 100, 24, 3, 6, col)
    for x in (-40, 40):
        p.rect(x - 10, 70, 20, 30, col)
    p.poly([(-50, 70), (50, 70), (0, 96)], shade(col, 0.92))
    p.rect(110, 0, 20, 120, col)
    p.poly([(105, 120), (135, 120), (120, 140)], col)
    p.rect(117, 140, 6, 18, GOLD)


def hills_fr(p):
    p.poly([(-380, 0), (-200, 110), (-60, 150), (80, 130), (220, 90), (380, 0)], (110, 150, 100))


def notre_dame_garde(p):
    p.poly([(-300, 0), (-140, 100), (-40, 140), (60, 138), (200, 80), (300, 0)], (150, 140, 120))
    save = p.oy
    p.oy = save - 136 * p.s
    stone = (220, 210, 196)
    p.rect(-60, 0, 120, 50, stone)
    for x in range(-56, 56, 12):
        p.rect(x, 0, 6, 50, (180, 140, 120))
    p.dome(-30, 50, 18, stone, 16)
    p.rect(20, 0, 34, 110, stone)
    for y in range(10, 110, 14):
        p.rect(20, y, 34, 5, (180, 140, 120))
    p.rect(30, 110, 14, 20, GOLD)
    p.circle(37, 134, 6, GOLD)
    p.oy = save


def hills_med(p):
    p.poly([(-380, 0), (-240, 90), (-100, 70), (40, 120), (180, 80), (380, 0)], (150, 160, 110))


def houses_eu(p, palette=None):
    import random as _r
    rng = _r.Random(11)
    pal = palette or [(236, 200, 150), (220, 170, 130), (240, 220, 180), (200, 150, 120), (226, 190, 160)]
    x = -380
    while x < 380:
        w = rng.randint(48, 70)
        h = rng.randint(70, 110)
        col = rng.choice(pal)
        p.rect(x, 0, w, h, col)
        p.windows(x + 5, 8, w - 10, h - 18, w // 14, 3, (90, 110, 130), 0.45, 0.5)
        p.poly([(x - 2, h), (x + w + 2, h), (x + w / 2, h + 26)], (196, 100, 70))
        x += w + 4


# ============================================================================ GERMANY
def tv_tower(p):
    needle_tower(p, 390, 22, ((0.62, 34, 60),), (226, 226, 232), (200, 206, 222), 0.25)
    p.line(0, 0.62 * 390 - 30, 0, 0.62 * 390 + 30, 0.6, (160, 170, 190))


def brandenburg_gate(p):
    col = (220, 206, 176)
    p.rect(-110, 0, 220, 12, shade(col, 0.9))
    for i in range(6):
        x = -100 + i * 40
        p.rect(x - 7, 12, 14, 100, col)
    p.rect(-116, 112, 232, 22, col)
    p.rect(-120, 134, 240, 8, shade(col, 0.9))
    p.rect(-40, 142, 80, 16, col)
    p.poly([(-30, 158), (30, 158), (22, 178), (-6, 186), (-22, 176)], (100, 130, 110))


def frauenkirche(p):
    brick = (166, 96, 70)
    p.rect(-120, 0, 240, 110, brick)
    p.windows(-110, 20, 220, 70, 8, 1, (220, 200, 160), 0.3, 0.8)
    p.poly([(-120, 110), (120, 110), (0, 160)], (150, 70, 60))
    for x in (-40, 40):
        p.rect(x - 22, 0, 44, 230, shade(brick, 1.05 if x < 0 else 0.95))
        p.windows(x - 16, 30, 32, 180, 2, 6, (220, 200, 160), 0.3, 0.4)
        p.dome(x, 230, 22, (90, 150, 110), 30, onion=True)
        p.line(x, 266, x, 282, 2, GOLD)


def houses_de(p):
    houses_eu(p, [(236, 224, 200), (226, 206, 170), (240, 230, 210), (210, 190, 160)])


def alps(p):
    p.poly([(-380, 0), (-280, 150), (-220, 110), (-120, 200), (-30, 140), (60, 210), (160, 130), (260, 180), (380, 0)], (130, 150, 180))
    for (x, y) in ((-120, 200), (60, 210), (260, 180), (-280, 150)):
        p.poly([(x - 36, y - 40), (x, y), (x + 36, y - 40), (x + 14, y - 30), (x, y - 44), (x - 14, y - 30)], (246, 248, 252))


def elbphilharmonie(p):
    brick = (156, 90, 70)
    p.rect(-140, 0, 280, 100, brick)
    p.windows(-130, 10, 260, 80, 16, 4, (120, 80, 60), 0.6, 0.5)
    glass = (180, 210, 230)
    top = [(-140, 100), (-140, 180), (-100, 200), (-60, 176), (-10, 214), (40, 186), (90, 206), (140, 170), (140, 100)]
    p.poly(top, glass)
    p.windows(-130, 110, 260, 60, 18, 3, (230, 244, 250), 0.6, 0.4)


def harbour_cranes(p):
    for x, col in ((-200, (220, 70, 60)), (-40, (60, 120, 200)), (140, (220, 70, 60))):
        p.line(x - 30, 0, x - 20, 140, 6, col)
        p.line(x + 30, 0, x + 20, 140, 6, col)
        p.line(x - 20, 100, x + 20, 100, 5, col)
        p.line(x - 90, 140, x + 70, 140, 7, col)
        p.line(x - 20, 140, x, 180, 4, col)
        p.line(x, 180, x - 90, 140, 2, col)
        p.line(x, 180, x + 70, 140, 2, col)
        p.line(x - 70, 140, x - 70, 90, 1, (60, 60, 70))


# ============================================================================ ITALY
def colosseum(p):
    col = (214, 190, 150)
    w = 340
    p.poly([(-w / 2, 0), (w / 2, 0), (w / 2, 100), (w * 0.1, 150), (-w / 2, 150)], col)
    for tier in range(3):
        y = 10 + tier * 44
        for i in range(12):
            x = -w / 2 + 12 + i * 27
            top_limit = 150 if x < w * 0.1 else 150 - (x - w * 0.1) / (w * 0.4) * 50
            if y + 34 <= top_limit:
                p.arch_hole(x + 8, y, 16, 30, shade(col, 0.6))
    p.line(-w / 2, 54, w / 2, 54, 2, shade(col, 0.85))
    p.line(-w / 2, 98, w / 2 - 10, 98, 2, shade(col, 0.85))


def cypress(p):
    p.poly([(-12, 0), (12, 0), (16, 40), (8, 110), (0, 130), (-8, 110), (-16, 40)], (60, 110, 70))


def milan_duomo(p):
    col = (238, 228, 222)
    p.rect(-150, 0, 300, 130, col)
    p.poly([(-150, 130), (150, 130), (0, 190)], col)
    for i in range(7):
        x = -150 + i * 50
        p.spire(x, 120 if i % 2 else 130, 10, 70 if i % 2 else 90, col)
    for x in (-110, -50, 50, 110):
        p.windows(x - 16, 20, 32, 80, 1, 2, (150, 140, 160), 0.5, 0.6)
    p.arch_hole(0, 0, 34, 64, (150, 140, 160))
    p.spire(0, 180, 14, 110, col)
    p.circle(0, 296, 5, GOLD)


def houses_it(p):
    houses_eu(p, [(236, 180, 120), (226, 150, 110), (240, 210, 160), (220, 200, 170)])


def venice_campanile(p):
    brick = (176, 92, 70)
    p.lit_tower(0, 0, 50, 50, 200, brick)
    for y in range(20, 200, 30):
        p.line(-20, y, -20, y + 24, 2, shade(brick, 1.15))
    p.crect(0, 200, 54, 40, (236, 228, 210))
    p.windows(-24, 206, 48, 28, 4, 1, (90, 80, 70), 0.6, 0.8)
    p.crect(0, 240, 46, 30, (236, 228, 210))
    p.poly([(-24, 270), (24, 270), (0, 330)], (90, 150, 120))
    p.circle(0, 334, 4, GOLD)


def houses_venice(p):
    cols = [(232, 150, 110), (240, 200, 140), (214, 120, 100), (236, 220, 190), (200, 140, 120)]
    x = -380
    i = 0
    while x < 380:
        w = 56
        h = 90 + (i * 17) % 40
        col = cols[i % len(cols)]
        p.rect(x, 0, w, h, col)
        for wy in (20, 50):
            for wx in (x + 10, x + 32):
                p.arch_hole(wx + 6, wy, 12, 22, (90, 70, 60))
        p.rect(x, h, w, 6, shade(col, 0.85))
        x += w + 2
        i += 1


def rialto(p):
    stone = (230, 222, 206)
    p.poly([(-150, 0)] + p.arc_pts(0, 0, 150, 70, math.pi, 0, 24) + [(150, 0), (150, 30), (-150, 30)], stone)
    p.poly([(-120, 0)] + p.arc_pts(0, 0, 120, 52, math.pi, 0, 20) + [(120, 0)], (60, 100, 130))
    p.rect(-50, 70, 100, 40, stone)
    p.arch_hole(0, 70, 28, 34, shade(stone, 0.6))
    p.poly([(-56, 110), (56, 110), (0, 130)], (190, 110, 90))


# ============================================================================ SPAIN
def royal_palace(p):
    col = (236, 230, 216)
    p.rect(-190, 0, 380, 110, col)
    p.windows(-180, 14, 360, 80, 18, 2, (120, 120, 130), 0.45, 0.55)
    for i in range(10):
        p.rect(-186 + i * 41, 10, 6, 100, shade(col, 1.06))
    p.rect(-194, 110, 388, 10, shade(col, 0.9))
    p.dome(0, 120, 24, (110, 120, 136), 20)


def puerta_alcala(p):
    col = (226, 212, 184)
    p.rect(-110, 0, 220, 120, col)
    for x, w, h in ((-80, 24, 70), (-36, 30, 90), (36, 30, 90), (80, 24, 70)):
        p.arch_hole(x, 0, w, h, shade(col, 0.55)) if abs(x) == 36 else p.rect(x - w / 2, 0, w, h, shade(col, 0.55))
    p.arch_hole(0, 0, 34, 96, shade(col, 0.55))
    p.rect(-116, 120, 232, 12, shade(col, 0.9))
    p.rect(-36, 132, 72, 26, col)
    p.poly([(-36, 158), (36, 158), (0, 176)], col)


def skyline_es(p):
    skyline(p, "warm", 760, 21, 50, 150)


def torre_glories(p):
    col = (90, 140, 200)
    pts = [(-40, 0), (40, 0), (42, 200)] + p.arc_pts(0, 200, 42, 90, 0, math.pi, 16) + [(-42, 200)]
    p.poly(pts, col)
    for y in range(10, 260, 18):
        p.line(-38, y, 38, y, 1, (200, 90, 110) if (y // 18) % 3 == 0 else (130, 180, 230))


def sagrada(p):
    col = (196, 170, 130)
    p.rect(-150, 0, 300, 120, col)
    for i, h in enumerate((210, 260, 280, 260, 210)):
        x = -120 + i * 60
        p.poly([(x - 16, 110), (x + 16, 110), (x + 6, 110 + h), (x - 6, 110 + h)], shade(col, 1.0 + (i % 2) * 0.06))
        for y in range(130, 110 + h, 16):
            p.circle(x, y, 2, shade(col, 0.75))
        p.circle(x, 112 + h, 8, (230, 120, 80) if i % 2 else (240, 200, 90))
    p.arch_hole(0, 0, 40, 80, shade(col, 0.55))


def arts_sciences(p):
    white = (240, 242, 246)
    p.ellipse(-130, 30, 220, 70, white)
    p.ellipse(-130, 30, 120, 40, (140, 190, 220))
    p.circle(-130, 30, 14, (60, 90, 110))
    pts = [(40, 0), (200, 0), (220, 60)] + p.arc_pts(130, 60, 90, 120, 0, math.pi, 16) + [(40, 60)]
    p.poly(pts, white)
    p.poly([(20, 140), (60, 210), (240, 200), (230, 170)], shade(white, 0.92))


def orange_tree(p):
    p.poly([(-5, 0), (5, 0), (3, 40), (-3, 40)], (100, 76, 58))
    p.circle(0, 64, 34, (80, 150, 76))
    for (x, y) in ((-14, 70), (12, 58), (6, 82), (-20, 52), (20, 76)):
        p.circle(x, y, 5, (255, 160, 40))


REGISTRY_A = {
    "tokyo_tower": (tokyo_tower, 160, 365), "skytree": (skytree, 60, 470), "fuji": (fuji, 680, 260),
    "pagoda": (pagoda, 150, 330), "torii_row": (torii_row, 380, 140), "torii": (torii, 150, 135),
    "osaka_castle": (osaka_castle, 240, 330), "houses_jp": (houses_jp, 640, 120), "cherry": (cherry, 120, 150),
    "gateway_india": (gateway_india, 260, 225), "qutub_minar": (qutub_minar, 60, 320), "india_gate": (india_gate, 140, 215),
    "vidhana_soudha": (vidhana_soudha, 390, 180), "rain_tree": (rain_tree, 180, 130), "neem": (neem, 110, 120),
    "temple_heaven": (temple_heaven, 230, 230), "great_wall": (great_wall, 800, 150), "willow": (willow, 120, 120),
    "pearl_tower": (pearl_tower, 90, 380), "shanghai_tower": (shanghai_tower, 100, 440), "pingan_tower": (pingan_tower, 80, 470),
    "n_seoul_tower": (n_seoul_tower, 70, 260), "mountain_seoul": (mountain_seoul, 640, 160), "gwanghwamun": (gwanghwamun, 250, 160),
    "gwangan_bridge": (gwangan_bridge, 640, 170), "incheon_bridge": (incheon_bridge, 680, 220), "gamcheon": (gamcheon, 720, 240),
    "wat_arun": (wat_arun, 320, 400), "temple_th": (temple_th, 220, 140), "doi_suthep": (doi_suthep, 680, 300),
    "mountains_th": (mountains_th, 760, 170), "karst_islands": (karst_islands, 620, 230), "longtail_boats": (longtail_boats, 460, 50),
    "big_ben": (big_ben, 70, 392), "london_eye": (london_eye, 300, 310), "tower_bridge": (tower_bridge, 520, 222),
    "mills": (mills, 460, 250), "tram_stop": (tram_stop, 150, 80), "scott_monument": (scott_monument, 80, 260),
    "edinburgh_castle": (edinburgh_castle, 520, 260), "hills_uk": (hills_uk, 760, 110),
    "eiffel": (eiffel, 180, 410), "arc_triomphe": (arc_triomphe, 160, 190), "skyline_fr": (skyline_fr, 760, 130),
    "fourviere": (fourviere, 260, 160), "hills_fr": (hills_fr, 760, 150), "notre_dame_garde": (notre_dame_garde, 600, 280),
    "hills_med": (hills_med, 760, 120), "houses_eu": (houses_eu, 760, 140),
    "tv_tower": (tv_tower, 80, 390), "brandenburg_gate": (brandenburg_gate, 240, 190), "frauenkirche": (frauenkirche, 240, 290),
    "houses_de": (houses_de, 760, 140), "alps": (alps, 760, 210), "elbphilharmonie": (elbphilharmonie, 280, 215),
    "harbour_cranes": (harbour_cranes, 480, 180), "colosseum": (colosseum, 340, 150), "cypress": (cypress, 40, 130),
    "milan_duomo": (milan_duomo, 300, 300), "houses_it": (houses_it, 760, 140), "venice_campanile": (venice_campanile, 60, 340),
    "houses_venice": (houses_venice, 760, 130), "rialto": (rialto, 300, 130),
    "royal_palace": (royal_palace, 390, 145), "puerta_alcala": (puerta_alcala, 230, 176), "skyline_es": (skyline_es, 760, 160),
    "torre_glories": (torre_glories, 90, 290), "sagrada": (sagrada, 300, 400), "arts_sciences": (arts_sciences, 480, 220),
    "orange_tree": (orange_tree, 80, 100),
}
