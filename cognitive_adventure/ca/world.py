"""Procedural parallax backgrounds, one visual theme per continent.

Each layer is rendered ONCE into a tileable strip and then just blitted with an offset,
which keeps the browser/Android build smooth. Ambient particles are slow and sparse.
"""
import math
import random

import pygame

from . import gfx
from .config import W, H, CONT_DATA, WHITE

TILE = 1600
_cache = {}


def _hills(surf, col, base_y, amp, freq, seed, width=TILE):
    rng = random.Random(seed)
    ph = [rng.uniform(0, 6.28) for _ in range(3)]
    pts = [(0, H)]
    for x in range(0, width + 1, 16):
        # sum of sines with integer cycles per tile -> seamless
        y = base_y - amp * (0.55 * math.sin(2 * math.pi * x / width * freq + ph[0])
                            + 0.3 * math.sin(2 * math.pi * x / width * freq * 2 + ph[1])
                            + 0.15 * math.sin(2 * math.pi * x / width * freq * 5 + ph[2]))
        pts.append((x, y))
    pts.append((width, H))
    pygame.draw.polygon(surf, col, pts)
    return pts


def _height_at(pts, x):
    for i in range(1, len(pts) - 2):
        if pts[i][0] <= x <= pts[i + 1][0]:
            a, b = pts[i], pts[i + 1]
            t = (x - a[0]) / max(1, b[0] - a[0])
            return a[1] + (b[1] - a[1]) * t
    return H


# ----------------------------------------------------------------------------- landmark painters
def _tree_round(s, x, y, col, scale=1.0):
    trunk = gfx.darker(col, 0.55)
    pygame.draw.rect(s, trunk, (x - 4 * scale, y - 30 * scale, 8 * scale, 32 * scale))
    for dx, dy, r in ((0, -46, 22), (-14, -34, 16), (14, -34, 16)):
        pygame.draw.circle(s, col, (int(x + dx * scale), int(y + dy * scale)), int(r * scale))


def _pine(s, x, y, col, scale=1.0):
    pygame.draw.rect(s, gfx.darker(col, 0.6), (x - 3 * scale, y - 14 * scale, 6 * scale, 16 * scale))
    for i in range(3):
        w = (26 - i * 6) * scale
        top = y - (30 + i * 16) * scale
        pygame.draw.polygon(s, col, [(x - w, y - (10 + i * 16) * scale), (x + w, y - (10 + i * 16) * scale), (x, top - 10 * scale)])


def _palm(s, x, y, col, scale=1.0):
    trunk = gfx.darker(col, 0.6)
    pts = [(x + math.sin(i / 6) * 8 * scale, y - i * 9 * scale) for i in range(10)]
    pygame.draw.lines(s, trunk, False, pts, max(2, int(6 * scale)))
    tx, ty = pts[-1]
    for a in (-2.6, -2.0, -1.2, -0.5, 0.1):
        ex, ey = tx + math.cos(a) * 40 * scale, ty + math.sin(a) * 22 * scale + 14 * scale
        mx, my = tx + math.cos(a) * 22 * scale, ty + math.sin(a) * 14 * scale - 4 * scale
        pygame.draw.polygon(s, col, [(tx, ty), (mx, my - 4 * scale), (ex, ey), (mx, my + 4 * scale)])


def _pagoda(s, x, y, col, scale=1.0):
    for i in range(4):
        w = (46 - i * 9) * scale
        by = y - i * 28 * scale
        pygame.draw.rect(s, col, (x - w * 0.6, by - 18 * scale, w * 1.2, 18 * scale))
        pygame.draw.polygon(s, gfx.darker(col, 0.85), [(x - w, by - 16 * scale), (x + w, by - 16 * scale),
                                                       (x + w * 0.6, by - 28 * scale), (x - w * 0.6, by - 28 * scale)])
    pygame.draw.line(s, col, (x, y - 112 * scale), (x, y - 135 * scale), max(1, int(3 * scale)))


def _castle(s, x, y, col, scale=1.0):
    pygame.draw.rect(s, col, (x - 50 * scale, y - 60 * scale, 100 * scale, 60 * scale))
    for tx in (-50, 30):
        pygame.draw.rect(s, col, (x + tx * scale, y - 100 * scale, 20 * scale, 100 * scale))
        pygame.draw.polygon(s, gfx.darker(col, 0.85), [(x + (tx - 4) * scale, y - 100 * scale), (x + (tx + 24) * scale, y - 100 * scale), (x + (tx + 10) * scale, y - 126 * scale)])
    for i in range(5):
        pygame.draw.rect(s, col, (x + (-46 + i * 20) * scale, y - 70 * scale, 10 * scale, 10 * scale))
    pygame.draw.rect(s, gfx.darker(col, 0.8), (x - 10 * scale, y - 30 * scale, 20 * scale, 30 * scale), border_top_left_radius=int(10 * scale), border_top_right_radius=int(10 * scale))


def _windmill(s, x, y, col, scale=1.0):
    pygame.draw.polygon(s, col, [(x - 16 * scale, y), (x + 16 * scale, y), (x + 9 * scale, y - 70 * scale), (x - 9 * scale, y - 70 * scale)])
    cx, cy = x, y - 70 * scale
    for a in (0.4, 0.4 + math.pi / 2, 0.4 + math.pi, 0.4 + 3 * math.pi / 2):
        ex, ey = cx + math.cos(a) * 46 * scale, cy + math.sin(a) * 46 * scale
        pygame.draw.line(s, gfx.darker(col, 0.8), (cx, cy), (ex, ey), max(2, int(6 * scale)))


def _pyramid(s, x, y, col, scale=1.0):
    pygame.draw.polygon(s, col, [(x - 90 * scale, y), (x + 90 * scale, y), (x, y - 100 * scale)])
    pygame.draw.polygon(s, gfx.darker(col, 0.85), [(x, y), (x + 90 * scale, y), (x, y - 100 * scale)])


def _acacia(s, x, y, col, scale=1.0):
    trunk = gfx.darker(col, 0.6)
    pygame.draw.line(s, trunk, (x, y), (x - 4 * scale, y - 44 * scale), max(2, int(5 * scale)))
    pygame.draw.line(s, trunk, (x - 4 * scale, y - 34 * scale), (x + 14 * scale, y - 50 * scale), max(2, int(4 * scale)))
    pygame.draw.ellipse(s, col, (x - 50 * scale, y - 66 * scale, 100 * scale, 22 * scale))


def _skyline(s, x, y, col, scale=1.0, seed=0):
    rng = random.Random(seed)
    bx = x
    for i in range(7):
        w = rng.randint(26, 44) * scale
        h = rng.randint(50, 130) * scale
        pygame.draw.rect(s, col, (bx, y - h, w, h))
        if rng.random() < 0.3:
            pygame.draw.polygon(s, col, [(bx, y - h), (bx + w, y - h), (bx + w / 2, y - h - 18 * scale)])
        bx += w + 4 * scale


def _step_pyramid(s, x, y, col, scale=1.0):
    for i in range(5):
        w = (110 - i * 20) * scale
        pygame.draw.rect(s, col if i % 2 == 0 else gfx.darker(col, 0.9), (x - w / 2, y - (i + 1) * 16 * scale, w, 16 * scale))
    pygame.draw.rect(s, gfx.darker(col, 0.8), (x - 12 * scale, y - 96 * scale, 24 * scale, 16 * scale))


def _iceberg(s, x, y, col, scale=1.0):
    pygame.draw.polygon(s, col, [(x - 80 * scale, y), (x - 50 * scale, y - 60 * scale), (x - 20 * scale, y - 50 * scale),
                                 (x + 10 * scale, y - 110 * scale), (x + 50 * scale, y - 40 * scale), (x + 90 * scale, y)])
    pygame.draw.polygon(s, gfx.lighter(col, 0.4), [(x - 50 * scale, y - 60 * scale), (x - 20 * scale, y - 50 * scale),
                                                   (x + 10 * scale, y - 110 * scale), (x - 10 * scale, y - 40 * scale)])


def _sailboat(s, x, y, col, scale=1.0):
    pygame.draw.polygon(s, gfx.darker(col, 0.7), [(x - 30 * scale, y - 10 * scale), (x + 30 * scale, y - 10 * scale), (x + 20 * scale, y), (x - 20 * scale, y)])
    pygame.draw.line(s, gfx.darker(col, 0.6), (x, y - 10 * scale), (x, y - 60 * scale), max(1, int(3 * scale)))
    pygame.draw.polygon(s, WHITE, [(x + 2 * scale, y - 58 * scale), (x + 26 * scale, y - 14 * scale), (x + 2 * scale, y - 14 * scale)])


THEME_FAR = {
    "asia": [(_pagoda, 0.9), (_tree_round, 1.3)],
    "europe": [(_castle, 0.9), (_windmill, 1.0)],
    "africa": [(_pyramid, 1.0), (_acacia, 1.1)],
    "namerica": [(_skyline, 1.0), (_pine, 1.4)],
    "samerica": [(_step_pyramid, 1.0), (_tree_round, 1.5)],
    "oceania": [(_sailboat, 1.0), (_palm, 1.2)],
    "antarctica": [(_iceberg, 1.0), (_iceberg, 0.7)],
}
THEME_NEAR = {
    "asia": (_tree_round, (250, 170, 200)),
    "europe": (_tree_round, (80, 150, 90)),
    "africa": (_acacia, (130, 150, 70)),
    "namerica": (_pine, (50, 110, 90)),
    "samerica": (_tree_round, (40, 140, 70)),
    "oceania": (_palm, (60, 160, 90)),
    "antarctica": (_iceberg, (220, 235, 255)),
}


def _load_prerendered(cont, which):
    """Backgrounds are pre-rendered to PNG by tools/make_backgrounds.py (generating them at
    runtime takes several seconds on phones/WebAssembly)."""
    import os
    from . import host
    path = os.path.join(host.BASE_DIR, "assets", "bg", f"{cont}_{which}.png")
    if not os.path.exists(path):
        return None
    try:
        img = pygame.image.load(path)
        return img.convert_alpha() if which != "sky" else img.convert()
    except pygame.error:
        return None


def _layer(cont, which, generate=False):
    key = (cont, which)
    if key in _cache:
        return _cache[key]
    if not generate:
        img = _load_prerendered(cont, which)
        if img is not None:
            _cache[key] = img
            return img
    cd = CONT_DATA[cont]
    theme = cd["theme"]
    s = pygame.Surface((TILE, H), pygame.SRCALPHA)
    rng = random.Random(cont * 100 + (1 if which == "far" else 2))
    if which == "far":
        col = cd["far"]
        pts = _hills(s, col, H * 0.62, 70, 2, cont * 7)
        lm_col = gfx.darker(col, 0.86)
        painters = THEME_FAR[theme]
        x = 120
        i = 0
        while x < TILE - 160:
            fn, sc = painters[i % len(painters)]
            y = _height_at(pts, x) + 6
            if fn is _skyline:
                fn(s, x - 120, y, lm_col, sc, seed=i)
            else:
                fn(s, x, y, lm_col, sc)
            x += rng.randint(260, 420)
            i += 1
    else:
        col = cd["hill"]
        pts = _hills(s, col, H * 0.78, 50, 3, cont * 13)
        fn, tcol = THEME_NEAR[theme]
        x = 60
        while x < TILE - 60:
            y = _height_at(pts, x) + 8
            if fn is _iceberg:
                fn(s, x, y, tcol, rng.uniform(0.35, 0.5))
            else:
                fn(s, x, y, tcol, rng.uniform(0.8, 1.15))
            x += rng.randint(140, 300)
        # soft highlight along the ridge
        ridge = [(p[0], p[1] + 3) for p in pts[1:-1]]
        pygame.draw.lines(s, gfx.lighter(col, 0.25), False, ridge, 3)
    _cache[key] = s
    return s


def _sky(cont, generate=False):
    key = (cont, "sky")
    if key in _cache:
        return _cache[key]
    if not generate:
        img = _load_prerendered(cont, "sky")
        if img is not None:
            _cache[key] = img
            return img
    top, bot = CONT_DATA[cont]["sky"]
    s = gfx.vgrad(W, H, top, bot).copy()
    theme = CONT_DATA[cont]["theme"]
    # sun / moon glow (static: no pulsing)
    if theme == "antarctica":
        for i in range(3):  # gentle static aurora ribbons
            pts = [(x, 120 + i * 40 + math.sin(x / 160 + i) * 30) for x in range(0, W + 40, 40)]
            band = pygame.Surface((W, H), pygame.SRCALPHA)
            pygame.draw.lines(band, (120, 255, 200, 40), False, pts, 34)
            s.blit(band, (0, 0))
        pygame.draw.circle(s, (235, 240, 255), (1020, 110), 38)
    else:
        sx, sy = (1030, 140) if theme not in ("namerica", "europe") else (240, 130)
        gfx.glow(s, (sx, sy), 160, (255, 230, 170), 0.55)
        pygame.draw.circle(s, (255, 246, 210), (sx, sy), 46)
    _cache[key] = s
    return s


_clouds = {}


def _cloud_sprite(seed):
    if seed in _clouds:
        return _clouds[seed]
    rng = random.Random(seed)
    w = rng.randint(160, 280)
    s = pygame.Surface((w, 90), pygame.SRCALPHA)
    for _ in range(6):
        r = rng.randint(22, 38)
        x = rng.randint(r, w - r)
        pygame.draw.circle(s, (255, 255, 255, 210), (x, 60 - r // 3), r)
    pygame.draw.rect(s, (255, 255, 255, 210), (20, 52, w - 40, 26), border_radius=13)
    _clouds[seed] = s
    return s


_crop_cache = {}


def _cropped(cont, which):
    """Layer cropped to its non-transparent rows and RLE-encoded: much faster to blit."""
    key = (cont, which)
    if key not in _crop_cache:
        full = _layer(cont, which)
        r = full.get_bounding_rect()
        img = full.subsurface((0, r.y, TILE, r.h)).copy()
        try:
            img.set_alpha(255, pygame.RLEACCEL)
        except pygame.error:
            pass
        _crop_cache[key] = (img, r.y)
    return _crop_cache[key]


class Background:
    def __init__(self, cont, settings):
        self.cont = cont
        self.settings = settings
        self.sky = _sky(cont)
        self.far, self.far_y = _cropped(cont, "far")
        self.near, self.near_y = _cropped(cont, "near")
        rng = random.Random(cont)
        self.clouds = [[rng.uniform(0, W * 2), rng.uniform(40, 220), rng.randint(0, 9999), rng.uniform(0.1, 0.3)] for _ in range(6)]
        self.ambient = []
        self.theme = CONT_DATA[cont]["theme"]

    def draw(self, surf, cam_x, cam_y=0, t=0.0):
        surf.blit(self.sky, (0, 0))
        oy = int(-cam_y * 0.05)
        for c in self.clouds:
            spr = _cloud_sprite(c[2])
            x = (c[0] - cam_x * c[3] + t * 8 * c[3]) % (W + 400) - 300
            surf.blit(spr, (x, c[1] + oy * 0.5))
        for layer, f, extra in ((self.far, 0.15, 30 + self.far_y), (self.near, 0.35, 60 + self.near_y)):
            x = -int(cam_x * f) % TILE
            y = int(oy * (2 if layer is self.near else 1)) + extra
            surf.blit(layer, (x - TILE, y))
            surf.blit(layer, (x, y))
            if x + TILE < W:
                surf.blit(layer, (x + TILE, y))
        self._ambient(surf, t)

    def _ambient(self, surf, t):
        if self.settings.get("reduce_motion"):
            return
        theme = self.theme
        n = {"asia": 14, "antarctica": 26, "europe": 8, "samerica": 10, "oceania": 6, "africa": 8, "namerica": 6}[theme]
        for i in range(n):
            ph = i * 97.3
            x = (ph * 13 + t * (18 + i % 5 * 6)) % (W + 40) - 20
            y = (ph * 7 + t * (22 + i % 3 * 10)) % (H + 40) - 20
            if theme == "asia":
                pygame.draw.ellipse(surf, (255, 190, 210), (x, y, 7, 5))
            elif theme == "antarctica":
                pygame.draw.circle(surf, WHITE, (int(x), int(y)), 2 + i % 2)
            elif theme == "europe":
                pygame.draw.ellipse(surf, (230, 160, 70), (x, y, 8, 5))
            elif theme == "samerica":
                gfx.glow(surf, (x, (y * 0.6 + 200) % H), 6, (200, 255, 140), 0.7)
            else:
                pygame.draw.circle(surf, (255, 250, 230), (int(x), int(y)), 1)
