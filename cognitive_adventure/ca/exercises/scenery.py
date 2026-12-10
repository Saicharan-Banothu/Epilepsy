"""Scenes and smooth sprites shared by the quest activities.

Backdrops are painted once at screen width (wide phones see more of the scene) and cached;
sprites are supersampled (drawn big, scaled down) so their edges are smooth.
"""
import math
import random

import pygame

from .. import gfx
from ..art import critters, registry
from ..art.pen import mix
from ..config import W, H, SW, OX

_bd = gfx._LRU(4)
_spr = gfx._LRU(260)


def _opaque(s):
    return s.convert() if pygame.display.get_surface() is not None else s


def critter(species, height, state="awake"):
    """Anti-aliased critter sprite cropped to the animal: `height` is the animal's real height in px."""
    height = int(height)
    key = ("crit", species, height, state)
    s = _spr.hit(key)
    if s is None:
        tile = int(height * 3 / 0.74) + 6
        big = pygame.Surface((tile, tile), pygame.SRCALPHA)
        critters.draw_critter(big, species, (tile // 2, int(tile * 0.5)), tile * 0.86, state, 0.0)
        bb = big.get_bounding_rect()
        if bb.w and bb.h:
            big = big.subsurface(bb).copy()
        k = height / max(1, big.get_height())
        s = pygame.transform.smoothscale(big, (max(1, int(big.get_width() * k)), height))
        _spr.keep(key, s)
    return s


def soft_layer(w, h):
    return pygame.Surface((w, h), pygame.SRCALPHA)


def _stars(s, rng, n, top, bottom, col=(255, 250, 220)):
    for _ in range(n):
        x, y = rng.randrange(0, s.get_width()), rng.randrange(top, bottom)
        r = rng.choice((1, 1, 1.5, 2, 2.5))
        a = rng.randint(90, 230)
        gfx.aacircle(s, (*col, a) if s.get_flags() & pygame.SRCALPHA else mix(col, (20, 24, 60), 1 - a / 255), (x, y), r)


def _hills(s, rng, base, amp, col, step=60, seed_shift=0.0):
    pts = [(0, H)]
    x = -20
    while x <= SW + 80:
        y = base - amp * (0.55 + 0.45 * math.sin(x / 210.0 + seed_shift)) - rng.uniform(0, amp * 0.25)
        pts.append((x, y))
        x += step
    pts.append((SW + 80, H))
    gfx.aapoly(s, col, pts)


# ============================================================================= backdrops
def night_river(ctx):
    key = ("night", ctx.place)
    s = _bd.hit(key)
    if s is not None:
        return s
    rng = random.Random(7)
    s = gfx.vgrad(SW, H, (10, 14, 44), (52, 46, 110)).copy()
    _stars(s, rng, 110, 0, 420)
    # moon
    gfx.glow(s, (OX + 170, 150), 120, (120, 120, 170), 0.6)
    gfx.aacircle(s, (250, 240, 200), (OX + 170, 150), 46)
    gfx.aacircle(s, (232, 220, 176), (OX + 156, 140), 9)
    gfx.aacircle(s, (232, 220, 176), (OX + 186, 166), 6)
    # far hills and the city's landmark as a dark silhouette
    _hills(s, rng, 470, 80, (30, 34, 78), 70)
    layer = soft_layer(SW, H)
    entry = registry.get(ctx.landmark) if not ctx.camp else None
    if entry:
        _, w, h = entry
        sc = min(420 / w, 300 / h)
        registry.draw(layer, ctx.landmark, OX + W * 0.78, 484, sc, mono=(36, 40, 92))
    s.blit(layer, (0, 0))
    _hills(s, rng, 500, 40, (24, 28, 66), 50, 2.0)
    # river with soft shimmer
    river = gfx.vgrad(SW, H - 500, (30, 48, 110), (14, 22, 60))
    s.blit(river, (0, 500))
    for _ in range(90):
        x, y = rng.randrange(0, SW), rng.randrange(512, H)
        w = rng.randint(18, 70)
        pygame.draw.line(s, (60, 84, 160), (x, y), (x + w, y), 2)
    s = _opaque(s)
    _bd.keep(key, s)
    return s


def underwater(ctx=None):
    key = ("sea",)
    s = _bd.hit(key)
    if s is not None:
        return s
    rng = random.Random(11)
    s = gfx.vgrad(SW, H, (56, 190, 214), (14, 70, 120)).copy()
    rays = soft_layer(SW, H)
    for i in range(7):
        x = rng.randint(0, SW)
        wdt = rng.randint(60, 140)
        gfx.aapoly(rays, (255, 255, 255, 26), [(x, 0), (x + wdt, 0), (x + wdt * 2.6 - 300, H), (x - 300, H)])
    s.blit(rays, (0, 0))
    # sand and seaweed
    pts = [(0, H)] + [(x, 650 + 10 * math.sin(x / 90)) for x in range(0, SW + 41, 40)] + [(SW, H)]
    gfx.aapoly(s, (226, 200, 140), pts)
    for x in range(20, SW, 54):
        gfx.aacircle(s, (206, 180, 120), (x + rng.randint(-10, 10), 680 + rng.randint(-8, 14)), rng.randint(3, 6))
    for i in range(9):
        x = rng.randint(0, SW)
        h = rng.randint(90, 200)
        col = rng.choice(((50, 150, 90), (70, 170, 100), (40, 130, 110)))
        pts = []
        for k in range(9):
            yy = 660 - h * k / 8
            pts.append((x + 10 * math.sin(k * 0.9 + i), yy))
        for k in range(8, -1, -1):
            yy = 660 - h * k / 8
            pts.append((x + 16 + 10 * math.sin(k * 0.9 + i) - 12 * k / 8, yy))
        gfx.aapoly(s, col, pts)
    for _ in range(26):
        gfx.aacircle(s, (200, 240, 250), (rng.randint(0, SW), rng.randint(80, 600)), rng.choice((3, 4, 6)), 2)
    s = _opaque(s)
    _bd.keep(key, s)
    return s


def beach(ctx):
    key = ("beach", ctx.place)
    s = _bd.hit(key)
    if s is not None:
        return s
    rng = random.Random(5)
    s = gfx.vgrad(SW, H, (255, 196, 150), (255, 232, 200)).copy()
    gfx.glow(s, (OX + 1040, 170), 150, (255, 220, 150), 0.7)
    gfx.aacircle(s, (255, 236, 170), (OX + 1040, 170), 52)
    sea = gfx.vgrad(SW, 120, (70, 160, 210), (110, 200, 220))
    s.blit(sea, (0, 250))
    for _ in range(40):
        x, y = rng.randrange(0, SW), rng.randrange(260, 360)
        pygame.draw.line(s, (170, 225, 240), (x, y), (x + rng.randint(12, 40), y), 2)
    pts = [(0, H)] + [(x, 366 + 8 * math.sin(x / 70)) for x in range(0, SW + 41, 40)] + [(SW, H)]
    gfx.aapoly(s, (246, 220, 170), pts)
    pts = [(0, H)] + [(x, 372 + 8 * math.sin(x / 70)) for x in range(0, SW + 41, 40)] + [(SW, H)]
    gfx.aapoly(s, (240, 212, 160), pts)
    for _ in range(220):
        gfx.aacircle(s, (226, 196, 146), (rng.randrange(0, SW), rng.randrange(390, H)), rng.choice((1.5, 2, 2.5)))
    s = _opaque(s)
    _bd.keep(key, s)
    return s


def meadow(ctx):
    key = ("meadow", ctx.place)
    s = _bd.hit(key)
    if s is not None:
        return s
    rng = random.Random(3)
    s = gfx.vgrad(SW, H, (140, 200, 250), (226, 244, 255)).copy()
    for cx, cy, r in ((OX + 200, 150, 40), (OX + 900, 120, 34), (OX + 1180, 200, 30)):
        for dx, dy, k in ((-1, 0, 0.8), (0, -0.4, 1.0), (1, 0, 0.8)):
            gfx.aacircle(s, (255, 255, 255), (cx + dx * r, cy + dy * r), r * k)
    _hills(s, rng, 400, 70, (150, 200, 130), 70)
    _hills(s, rng, 440, 40, (120, 186, 110), 60, 1.7)
    grass = gfx.vgrad(SW, H - 450, (110, 190, 100), (80, 160, 80))
    s.blit(grass, (0, 450))
    for _ in range(160):
        x, y = rng.randrange(0, SW), rng.randrange(470, H)
        pygame.draw.line(s, (70, 150, 70), (x, y), (x + rng.randint(-3, 3), y - rng.randint(6, 12)), 2)
    for _ in range(30):
        x, y = rng.randrange(0, SW), rng.randrange(480, H)
        gfx.aacircle(s, rng.choice(((255, 240, 120), (255, 190, 210), (255, 255, 255))), (x, y), 4)
    s = _opaque(s)
    _bd.keep(key, s)
    return s


def plaza(ctx):
    key = ("plaza", ctx.place)
    s = _bd.hit(key)
    if s is not None:
        return s
    rng = random.Random(9)
    s = gfx.vgrad(SW, H, (150, 206, 250), (230, 244, 255)).copy()
    c1, c2 = ctx.col1, ctx.col2
    x = -30
    while x < SW + 40:
        w = rng.randint(120, 200)
        h = rng.randint(130, 230)
        col = mix(rng.choice((c1, c2, (240, 220, 190), (200, 214, 236))), (250, 246, 236), 0.55)
        r = pygame.Rect(x, 330 - h, w, h + 10)
        pygame.draw.rect(s, col, r, border_top_left_radius=8, border_top_right_radius=8)
        pygame.draw.rect(s, gfx.darker(col, 0.8), (r.x, r.y, r.w, 12), border_top_left_radius=8, border_top_right_radius=8)
        for wy in range(r.y + 26, 300, 40):
            for wx in range(r.x + 16, r.right - 26, 34):
                pygame.draw.rect(s, (120, 150, 200), (wx, wy, 18, 22), border_radius=4)
        x += w + rng.randint(4, 16)
    floor = gfx.vgrad(SW, H - 330, (226, 214, 196), (206, 192, 172))
    s.blit(floor, (0, 330))
    for y in range(350, H, 46):
        pygame.draw.line(s, (196, 182, 160), (0, y), (SW, y), 2)
    for x in range(0, SW, 70):
        pygame.draw.line(s, (204, 190, 168), (x, 330), (x - 120, H), 2)
    s = _opaque(s)
    _bd.keep(key, s)
    return s


def gradient_scene(key, top, bottom, deco=None):
    """Simple themed gradient with optional decoration painter(surface)."""
    s = _bd.hit(key)
    if s is not None:
        return s
    s = gfx.vgrad(SW, H, top, bottom).copy()
    if deco:
        deco(s)
    s = _opaque(s)
    _bd.keep(key, s)
    return s


# ============================================================================= little UI helpers
def big_button(app, surf, rect, label, col, icon=None, size=34, enabled=True):
    return app.ui.button(surf, rect, label, col, icon=icon, size=gfx.fit_size(label, size, rect[2] - 40, "title", 20),
                         sound=None, enabled=enabled)


def chip(surf, text, center, col, size=26, fg=(255, 255, 255)):
    w = gfx.measure(text, size, "title") + 34
    r = pygame.Rect(0, 0, w, size + 20)
    r.center = (int(center[0]), int(center[1]))
    gfx.panel(surf, r, col, r.h // 2, gfx.darker(col, 0.75), 3, drop=False)
    gfx.text(surf, text, size, fg, r.center, "center", "title")
    return r


def counter_badge(surf, icon_draw, n, pos, col=(255, 255, 255)):
    """A '[icon] x n' pill (top-right of a scene)."""
    r = pygame.Rect(0, 0, 150, 64)
    r.topright = pos
    gfx.fill_alpha(surf, r, (20, 24, 56, 190), 32)
    icon_draw(surf, (r.x + 36, r.centery))
    gfx.text(surf, str(n), 34, col, (r.x + 74, r.centery), "midleft", "title")
    return r
