"""Stage styles and the level pieces that use the UP / DOWN buttons.

Every stage has a style, so consecutive stages play differently:

    classic   run and jump (gaps, steps, movers, bounce pads, crumbling and icy ground)
    climb     ladders up tall walls, jump-through planks, trapdoor shafts down
    cave      low crawl tunnels (hold DOWN), shafts down, ladders back up
    lagoon    pools to swim through; dive under rock walls (DOWN), spring out onto the bank
    sky       cloud planks to jump up through and drop down through, bounce pads, movers

Pieces (all measured from the current path end x and ground height y, like the classic chunks):

    ladder_up     floor -> ladder up a wall too tall to jump (170-260 px; a jump rises ~120) -> plank -> ledge
    drop_shaft    ledge -> trapdoor plank over a shaft (DOWN) -> corridor under a tall wall -> on
    tunnel        a rock overhang leaving a 32 px gap: only a crouching explorer (24 px) fits
    jump_through  one or two thin planks to jump up through (90 px each) -> higher ledge
    pool          bank -> water (surface 28 px below the banks) with a rock wall to dive under -> bank

The physics numbers live in level.py (one place); tools/reach_check.py proves every piece can be
crossed (ladder heights, tunnel clearance, the dive passage, the jump out of the water).
"""
import math
import random

import pygame

from . import gfx
from .config import WHITE, INK
from .zdraw import zd

STYLES = {
    "classic": {"name": "Run & jump", "icon": "next", "types": []},
    "climb": {"name": "Ladder climb", "icon": "up", "types": ["ladder_up", "jump_through", "drop_shaft"]},
    "cave": {"name": "Cave crawl", "icon": "down", "types": ["tunnel", "drop_shaft", "ladder_up"]},
    "lagoon": {"name": "Lagoon swim", "icon": "water", "types": ["pool", "jump_through", "tunnel"]},
    "sky": {"name": "Sky steps", "icon": "cloud", "types": ["jump_through", "drop_shaft", "ladder_up"]},
}
CYCLE = ["classic", "climb", "lagoon", "cave", "sky"]
NEW_TYPES = ("ladder_up", "drop_shaft", "tunnel", "jump_through", "pool")
MOVE_TEXT = {
    "climb_up": ("up", "Hold UP to climb the ladder!"),
    "climb_down": ("down", "Hold DOWN to climb down!"),
    "drop": ("down", "Press DOWN to drop through the trapdoor!"),
    "crawl": ("down", "Hold DOWN to crawl through the tunnel!"),
    "dive": ("down", "Hold DOWN to dive under the rock!"),
    "swim_out": ("up", "Press UP at the top to jump out!"),
    "jump_through": ("up", "Press UP to jump up through the planks!"),
}


def stage_style(cont, country, stage):
    """Consecutive stages of a country (and the step to the next country) never share a style.
    The very first stage of the journey is the classic one, with a single gentle crawl tunnel."""
    return CYCLE[(country * 3 + stage + (cont - 1) * 2) % len(CYCLE)]


def plank_skin(style):
    return {"sky": "cloud", "lagoon": "dock"}.get(style, "plank")


def ladder_skin(style):
    return {"sky": "rope", "lagoon": "bamboo", "cave": "ladder"}.get(style, "ladder")


# ============================================================================= feasibility
def allowed(t, y):
    """Can piece t start at ground height y and keep the path inside the 240..560 height band?"""
    if t == "ladder_up":
        return y - 170 >= 240
    if t == "drop_shaft":
        return y + 150 <= 560
    if t == "jump_through":
        return y - 90 >= 240
    return t in ("tunnel", "pool")


# ============================================================================= pieces
def _hint(lvl, rect, move):
    lvl.hints.append({"rect": pygame.Rect(rect), "move": move})


def ladder_up(lvl, x, y):
    from .level import Platform, Zone, Coin
    rng, P = lvl.rng, lvl.platforms
    gap = lvl._gap(60)
    floor_w = 240
    P.append(Platform(x + gap, y, floor_w, 900))
    wall_x = x + gap + floor_w
    rise = min(rng.choice((180, 210, 240, 260)), y - 240)          # always taller than a jump (~120)
    y2 = y - rise
    lw = 56
    lx = wall_x - lw - 4
    ladder = Zone(lx, y2, lw, rise, "ladder", skin=ladder_skin(lvl.style))
    lvl.zones.append(ladder)
    P.append(Platform(lx - 8, y2, wall_x - lx + 20, 16, "thin", skin=plank_skin(lvl.style)))
    ledge_w = rng.randint(280, 380)
    P.append(Platform(wall_x, y2, ledge_w, 900))
    for i in range(3):
        lvl.coins.append(Coin(lx + lw // 2, y - 60 - i * (rise - 60) / 2.4))
    _hint(lvl, (lx - 40, y2, lw + 44, rise), "climb_up")
    lvl.signs.append({"x": lx - 70, "y": y, "move": "climb_up"})
    return wall_x + ledge_w, y2


def drop_shaft(lvl, x, y):
    from .level import Platform, Zone, Coin
    rng, P = lvl.rng, lvl.platforms
    gap = lvl._gap(60)
    ledge_w = 220
    P.append(Platform(x + gap, y, ledge_w, 900))
    sx = x + gap + ledge_w
    sw = 120
    drop = min(rng.choice((160, 190, 220)), 560 - y)
    y2 = y + drop
    with_ladder = rng.random() < 0.5
    P.append(Platform(sx, y, sw, 16, "thin", skin="trapdoor"))
    wall_w = rng.randint(180, 240)
    corridor = 70                                                   # standing room under the wall
    top = y - 230                                                   # far too tall to jump over
    P.append(Platform(sx + sw, top, wall_w, (y2 - corridor) - top, "rock"))
    floor_w = sw + wall_w + rng.randint(200, 280)
    P.append(Platform(sx, y2, floor_w, 900))
    if with_ladder:
        lvl.zones.append(Zone(sx + sw // 2 - 28, y, 56, drop, "ladder", skin=ladder_skin(lvl.style)))
        _hint(lvl, (sx, y - 40, sw, drop + 40), "climb_down")
        lvl.signs.append({"x": sx - 46, "y": y, "move": "climb_down"})
    else:
        _hint(lvl, (sx, y - 40, sw, 40), "drop")
        lvl.signs.append({"x": sx - 46, "y": y, "move": "drop"})
    for i in range(3):
        lvl.coins.append(Coin(sx + sw + 50 + i * 60, y2 - 30))
    return sx + floor_w, y2


def tunnel(lvl, x, y):
    from .level import Platform, Coin, TUNNEL_H
    rng, P = lvl.rng, lvl.platforms
    gap = lvl._gap(60)
    entry, tl, tail = 150, rng.randint(200, 320), 130
    P.append(Platform(x + gap, y, entry + tl + tail, 900))
    tx = x + gap + entry
    thick = 140                                                     # top 172 px above the floor: no jumping over
    P.append(Platform(tx, y - TUNNEL_H - thick, tl, thick, "rock", skin="overhang"))
    n = max(2, tl // 70)
    for i in range(n):
        lvl.coins.append(Coin(tx + 30 + i * (tl - 60) / max(1, n - 1), y - 13))
    _hint(lvl, (tx - 70, y - 60, tl + 80, 60), "crawl")
    lvl.signs.append({"x": tx - 60, "y": y, "move": "crawl"})
    return x + gap + entry + tl + tail, y


def jump_through(lvl, x, y):
    from .level import Platform, Coin
    rng, P = lvl.rng, lvl.platforms
    gap = lvl._gap(60)
    step = 90                                                       # the jump apex is ~120 px: 30 px to spare
    tiers = 2 if y - 2 * step >= 240 else 1
    floor_w = 200 + tiers * 150
    P.append(Platform(x + gap, y, floor_w, 900))
    skin = plank_skin(lvl.style)
    px = x + gap + 80
    for i in range(tiers):
        P.append(Platform(px, y - step * (i + 1), 170, 16, "thin", skin=skin))
        lvl.coins.append(Coin(px + 85, y - step * (i + 1) - 44))
        px += 140
    y2 = y - step * tiers
    ledge_x = px + 30
    P.append(Platform(ledge_x, y2, rng.randint(260, 340), 900))
    _hint(lvl, (x + gap + 40, y - step * tiers - 40, px - x - gap + 40, step * tiers + 40), "jump_through")
    lvl.signs.append({"x": x + gap + 30, "y": y, "move": "jump_through"})
    return ledge_x + P[-1].rect.w, y2


def pool(lvl, x, y):
    from .level import Platform, Zone, Coin
    rng, P = lvl.rng, lvl.platforms
    gap = lvl._gap(60)
    bank_w = 180
    P.append(Platform(x + gap, y, bank_w, 900))
    px = x + gap + bank_w
    pw = rng.randint(460, 580)
    surface = y + 28
    depth = rng.choice((170, 190, 210))
    floor_y = surface + depth
    P.append(Platform(px, floor_y, pw, 900))
    lvl.zones.append(Zone(px, surface, pw, depth, "pool", skin=lvl.style))
    passage = 76                                                    # room to swim under the rock
    wx = px + pw // 2 - 34
    top = y - 170                                                   # too tall to jump over from the water
    P.append(Platform(wx, top, 68, (floor_y - passage) - top, "rock", skin="pillar"))
    P.append(Platform(px + pw, y, rng.randint(260, 340), 900))
    for i, fx in enumerate((0.22, 0.5, 0.78)):
        lvl.coins.append(Coin(px + pw * fx, floor_y - 34 if i == 1 else surface + depth * 0.45))
    _hint(lvl, (wx - 140, surface, 140 + 68 + 40, depth), "dive")
    _hint(lvl, (px + pw - 140, surface - 40, 140, 90), "swim_out")
    lvl.signs.append({"x": px - 40, "y": y, "move": "dive"})
    return px + pw + P[-1].rect.w, y


CHUNKS = {"ladder_up": ladder_up, "drop_shaft": drop_shaft, "tunnel": tunnel, "jump_through": jump_through,
          "pool": pool}


# ============================================================================= drawing
def _rock_col(scheme):
    body = scheme[0]
    g = (body[0] + body[1] + body[2]) // 3
    return tuple(int(c * 0.45 + g * 0.35 + 30) for c in body)


def draw_platform(surf, p, x, y, scheme):
    """Thin planks and rock blocks (returns False for other kinds)."""
    k = p.kind
    w, h = p.rect.w, p.rect.h
    if k == "thin":
        skin = p.skin or "plank"
        if skin == "cloud":
            zd.ss_blit(surf, ("cloudplank", w), w, h + 14, _cloud_painter(w, h), (x, y - 7))
        else:
            wood = {"dock": (176, 132, 86), "trapdoor": (160, 112, 70)}.get(skin, (186, 136, 84))
            zd.rect(surf, gfx.darker(wood, 0.6), (x, y + 3, w, h), border_radius=6)
            zd.rect(surf, wood, (x, y, w, h - 2), border_radius=6)
            zd.line(surf, gfx.lighter(wood, 0.35), (x + 6, y + 3), (x + w - 6, y + 3), 2)
            for bx in range(int(x) + 28, int(x + w) - 10, 34):
                zd.line(surf, gfx.darker(wood, 0.75), (bx, y + 2), (bx, y + h - 4), 2)
            if skin == "trapdoor":
                zd.rect(surf, (90, 90, 100), (x + 10, y + 4, 12, 6), border_radius=2)
                zd.rect(surf, (90, 90, 100), (x + w - 22, y + 4, 12, 6), border_radius=2)
        return True
    if k == "rock":
        col = _rock_col(scheme)
        dark = gfx.darker(col, 0.7)
        hh = min(h, int(zd.view_h - y + 40)) if y < zd.view_h else 0
        if hh <= 0:
            return True
        zd.rect(surf, dark, (x, y, w, hh), border_radius=10)
        zd.rect(surf, col, (x + 4, y + 4, w - 8, hh - 8), border_radius=8)
        rng = random.Random(p.rect.x * 7 + p.rect.y)
        for _ in range(max(2, w * hh // 9000)):
            sx_, sy_ = rng.randint(10, max(11, w - 20)), rng.randint(10, max(11, hh - 20))
            zd.ellipse(surf, gfx.lighter(col, 0.18), (x + sx_, y + sy_, rng.randint(10, 22), rng.randint(6, 12)))
        if p.skin == "overhang":                                    # grassy top and a dark mouth line
            zd.rect(surf, scheme[1], (x, y, w, 12), border_radius=6)
            zd.line(surf, gfx.darker(col, 0.45), (x + 6, y + h - 3), (x + w - 6, y + h - 3), 3)
        return True
    return False


def _cloud_painter(w, h):
    def paint(s, k):
        ww, hh = s.get_size()
        rng = random.Random(w)
        pygame.draw.rect(s, (214, 226, 246, 255), (0, hh * 0.35, ww, hh * 0.6), border_radius=int(hh * 0.3))
        for i in range(max(3, int(w / 40))):
            cx = (i + 0.5) * ww / max(3, int(w / 40))
            r = hh * rng.uniform(0.34, 0.5)
            pygame.draw.circle(s, (255, 255, 255, 255), (cx, hh * 0.45), r)
        pygame.draw.rect(s, (255, 255, 255, 255), (0, hh * 0.32, ww, hh * 0.38), border_radius=int(hh * 0.2))
    return paint


def _ladder_painter(skin, w, h):
    def paint(s, k):
        ww, hh = s.get_size()
        rail = {"bamboo": (150, 170, 80), "rope": (226, 214, 180)}.get(skin, (150, 100, 56))
        rung = {"bamboo": (176, 196, 96), "rope": (200, 170, 120)}.get(skin, (184, 130, 74))
        rw = 7 * k
        if skin == "rope":
            for rx in (rw, ww - rw):
                pygame.draw.line(s, rail, (rx, 0), (rx, hh), int(4 * k))
        else:
            for rx in (0, ww - rw):
                pygame.draw.rect(s, gfx.darker(rail, 0.75), (rx, 0, rw, hh))
                pygame.draw.rect(s, rail, (rx + k, 0, rw - 2 * k, hh))
        step = 26 * k
        yy = step * 0.6
        while yy < hh:
            pygame.draw.rect(s, gfx.darker(rung, 0.7), (rw * 0.5, yy + 2 * k, ww - rw, 6 * k))
            pygame.draw.rect(s, rung, (rw * 0.5, yy, ww - rw, 5 * k))
            yy += step
    return paint


def draw_zones_back(surf, lvl, cx, cy, t):
    """Ladders and signposts (behind the explorer)."""
    for z in lvl.zones:
        if z.kind != "ladder":
            continue
        x, y = z.rect.x - cx, z.rect.y - cy
        if zd.off(x, y, z.rect.w, z.rect.h, 40):
            continue
        zd.ss_blit(surf, ("ladder", z.skin, z.rect.w, z.rect.h), z.rect.w, z.rect.h,
                   _ladder_painter(z.skin, z.rect.w, z.rect.h), (x, y), ss=2)
    for sg in getattr(lvl, "signs", ()):
        x, y = sg["x"] - cx, sg["y"] - cy
        if zd.off(x - 30, y - 110, 60, 110, 40):
            continue
        _sign(surf, x, y, sg["move"], t)


def _sign(surf, x, y, move, t):
    """A small wooden signpost with an arrow that shows which button to use (gentle 0.5 Hz bob)."""
    arrow = MOVE_TEXT.get(move, ("up", ""))[0]
    zd.rect(surf, (120, 84, 52), (x - 3, y - 70, 6, 70), border_radius=3)
    zd.rect(surf, (96, 66, 40), (x - 30, y - 104, 60, 46), border_radius=10)
    zd.rect(surf, (236, 214, 170), (x - 27, y - 101, 54, 40), border_radius=8)
    bob = math.sin(t * math.pi) * 2.5
    cxx, cyy = x, y - 81 + bob
    if arrow == "up":
        pts = [(cxx - 12, cyy + 7), (cxx, cyy - 9), (cxx + 12, cyy + 7)]
    else:
        pts = [(cxx - 12, cyy - 7), (cxx, cyy + 9), (cxx + 12, cyy - 7)]
    zd.lines(surf, (60, 120, 200), False, pts, 6)


def draw_zones_front(surf, lvl, cx, cy, t):
    """Pool water in front of the explorer (see-through, with a slow gentle surface wave)."""
    for z in lvl.zones:
        if z.kind != "pool":
            continue
        x, y = z.rect.x - cx, z.rect.y - cy
        if zd.off(x, y, z.rect.w, z.rect.h, 40):
            continue
        zz = zd.z
        r = zd.rr((x, y, z.rect.w, z.rect.h))
        gfx.fill_alpha(surf, r, (60, 150, 220, 105))
        pts = []
        for i in range(0, z.rect.w + 1, 24):
            pts.append(((x + i) * zz, (y + 2 + math.sin(t * 1.6 + i * 0.05) * 2.0) * zz))
        if len(pts) > 1:
            pygame.draw.lines(surf, (220, 240, 255), False, pts, max(2, int(3 * zz)))


def hint_for(lvl, rect):
    for h in getattr(lvl, "hints", ()):
        if h["rect"].colliderect(rect):
            return h
    return None


def draw_hint_card(surf, move, touch, alpha=255):
    """Big friendly banner the first time a move is needed: an arrow button and one sentence."""
    arrow, text = MOVE_TEXT.get(move, ("up", ""))
    if not touch:
        text = text.replace("UP", "the UP arrow").replace("DOWN", "the DOWN arrow")
    r = pygame.Rect(408, 112, 752, 92)          # right of the mission tracker, left of the pause button
    gfx.panel(surf, r, (255, 255, 255), 26, (90, 150, 230), 4)
    c = (r.x + 56, r.centery)
    gfx.aacircle(surf, (40, 60, 120), c, 34)
    gfx.aacircle(surf, (90, 150, 230), c, 30)
    k = 1.0
    if arrow == "up":
        pts = [(c[0] - 14 * k, c[1] + 7), (c[0], c[1] - 9), (c[0] + 14 * k, c[1] + 7)]
    else:
        pts = [(c[0] - 14 * k, c[1] - 7), (c[0], c[1] + 9), (c[0] + 14 * k, c[1] - 7)]
    pygame.draw.lines(surf, WHITE, False, pts, 6)
    gfx.text(surf, text, gfx.fit_size(text, 30, r.w - 130, "title"), INK, (r.x + 104, r.centery), "midleft", "title")
