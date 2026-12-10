"""Shared menu visuals: background, header bar, currency pills, modal dialog, avatar showcase."""
import math

import pygame

from .. import gfx, state
from ..character import draw_pet
from ..config import W, H, WHITE, INK, GOLD, STAR, PANEL, PANEL_LIGHT, PANEL_EDGE, BLUE, RED, GREEN, GRAY

_bg_cache = {}


_menu_cache = {}


def _menu_static(top, bottom, w=W):
    """Gradient + soft bokeh + wave rendered once per colour scheme (full-screen alpha blends
    every frame are too slow on phones)."""
    key = (top, bottom, w)
    s = _menu_cache.get(key)
    if s is None:
        s = gfx.vgrad(w, H, top, bottom).copy()
        for i in range(14 * w // W):
            x = (i * 131) % (w + 200) - 100
            y = (i * 83) % H + math.sin(i * 1.7) * 18
            r = 30 + (i * 37) % 70
            gfx.put(s, gfx.glow_sprite(r, (255, 255, 255), 0.16), (x - r, y - r))
        pts = [(0, H)] + [(x, H - 70 - math.sin(x / 140) * 10) for x in range(0, w + 40, 40)] + [(w, H)]
        pygame.draw.polygon(s, gfx.darker(bottom, 0.82), pts)
        if len(_menu_cache) > 12:
            _menu_cache.clear()
        _menu_cache[key] = s
    return s


def menu_bg(surf, t, top=(60, 72, 170), bottom=(130, 90, 200), reduce_motion=False):
    surf = gfx.root(surf)                 # the whole (possibly wider) screen
    w = surf.get_width()
    surf.blit(_menu_static(top, bottom, w), (0, 0))
    gfx.full_bleed[0] = True
    if not reduce_motion:  # a few slow, faint drifting lights (no flashing)
        for i in range(3 * w // W):
            r = 46 + i % 3 * 14
            x = (i * 420 + t * (10 + i % 3 * 4)) % (w + 200) - 100
            y = 160 + i % 3 * 170 + math.sin(t * 0.4 + i) * 20
            gfx.put(surf, gfx.glow_sprite(r, (255, 255, 255), 0.12), (x - r, y - r))


_shade = None
_backdrop = {"surf": None, "bg": None, "n": 0}
SHADE_BAND = 12


def _shade_bands(w):
    """The readability shade (darker towards the bottom) as thin solid strips with uniform surface
    alpha: ~10x cheaper than one full-screen per-pixel-alpha layer in the web build, and the 12 px
    steps (under 2 alpha levels each) are invisible."""
    bands = []
    for y0 in range(0, H, SHADE_BAND):
        h = min(SHADE_BAND, H - y0)
        a = int(70 + 90 * ((y0 + h / 2) / H) ** 1.6)
        s = pygame.Surface((w, h))
        if pygame.display.get_surface() is not None:
            s = s.convert()
        s.fill(SHADE_COL)
        s.set_alpha(a)
        bands.append((s, (0, y0)))
    return bands


SHADE_COL = (18, 20, 56)


def _shade_tint(col, y):
    """A colour as it looks under the readability shade at height y."""
    a = (70 + 90 * (max(0.0, min(H, y)) / H) ** 1.6) / 255
    return (int(col[0] * (1 - a) + SHADE_COL[0] * a), int(col[1] * (1 - a) + SHADE_COL[1] * a),
            int(col[2] * (1 - a) + SHADE_COL[2] * a))


def city_backdrop(app, surf, t, bg=None):
    """Menu backdrop: the child's next-stop city under a soft shade for readable UI. The still picture
    (sky, clouds, city, shade) is composed once into a solid image - a single opaque blit per frame
    keeps phones smooth - and the moving touches (birds, petals, snow, lanterns, kites, sparkling
    water) are drawn live on top, shaded to match. Returns the CityBackground."""
    global _shade
    if bg is None:
        from ..citybg import CityBackground
        c, k, s = state.next_stage(app.save)
        bg = CityBackground(c, k, s, app.settings)
    surf = gfx.root(surf)                 # the whole (possibly wider) screen
    w = surf.get_width()
    if _shade is None or _shade[0][0].get_width() != w:
        _shade = _shade_bands(w)
    cache = _backdrop
    if cache["surf"] is None or cache["surf"].get_width() != w:
        img = pygame.Surface((w, H))
        cache["surf"] = img.convert() if pygame.display.get_surface() is not None else img
        cache["bg"] = None
    if cache["bg"] is not bg:
        cache["bg"] = bg
        img = cache["surf"]
        bg.draw(img, 0, 0, 0.0, live=False)
        img.blits(_shade, doreturn=False)
    surf.blit(cache["surf"], (0, 0))
    bg.draw_live(surf, t, _shade_tint)
    gfx.full_bleed[0] = True
    return bg


def header(app, surf, title, icon=None, back=True, col=PANEL):
    """Top bar with back button + title + currencies. Returns True when back is pressed."""
    ui = app.ui
    full = gfx.root(surf)
    gfx.fill_alpha(full, (0, 0, full.get_width(), 96), (16, 18, 46, 120))
    pressed = False
    if back:
        pressed = ui.button(surf, (14, 12, 156, 72), "Back", RED, icon="back", size=30, sound="back")
    tx = W // 2
    size = gfx.fit_size(title, 46, 560, "title", 30)
    if icon:
        tw = gfx.measure(title, size, "title")
        gfx.icon(surf, icon, (tx - tw // 2 - 34, 48), 46, GOLD)
    gfx.title(surf, title, size, (tx + (14 if icon else 0), 46))
    currency(app, surf, W - 16, 24)
    return pressed


def pill(surf, x, y, icon, value, col, anchor_right=True, w=None):
    s = str(value)
    tw = gfx.measure(s, 30, "title")
    w = w or max(110, tw + 76)
    r = pygame.Rect(0, y, w, 52)
    if anchor_right:
        r.right = x
    else:
        r.x = x
    gfx.panel(surf, r, (24, 28, 62), 26, gfx.darker(col, 0.8), 3, drop=False, top_shine=False)
    gfx.icon(surf, icon, (r.x + 28, r.centery), 34, col)
    gfx.text(surf, s, 30, WHITE, (r.x + 52, r.centery), "midleft", "title")
    return r


def currency(app, surf, right, y):
    r1 = pill(surf, right, y, "star", app.save["stars"], STAR)
    pill(surf, r1.x - 10, y, "coin", app.save["coins"], GOLD)


def card(surf, rect, col=PANEL, border=PANEL_EDGE, radius=20):
    return gfx.panel(surf, rect, col, radius, border, 3)


class Confirm:
    """Simple modal yes/no dialog."""

    def __init__(self, title, body, yes="Yes", no="Cancel", yes_col=RED):
        self.title, self.body, self.yes, self.no, self.yes_col = title, body, yes, no, yes_col

    def draw(self, app, surf):
        """Returns True (yes), False (no) or None (still open)."""
        gfx.dim(surf, 170)
        r = pygame.Rect(0, 0, 620, 320)
        r.center = (W // 2, H // 2)
        gfx.panel(surf, r, PANEL, 26, PANEL_EDGE, 4)
        gfx.title(surf, self.title, 34, (r.centerx, r.y + 50))
        gfx.text_block(surf, self.body, 24, (220, 226, 250), (r.x + 40, r.y + 90, r.w - 80, 120))
        if app.ui.button(surf, (r.x + 40, r.bottom - 92, 250, 64), self.no, BLUE, size=26):
            return False
        if app.ui.button(surf, (r.right - 290, r.bottom - 92, 250, 64), self.yes, self.yes_col, size=26):
            return True
        return None


_showcase_cache = {}
ANIMATED_HATS = {"propeller", "wizard", "halo", "grad_cap"}


def showcase(app, surf, center_bottom, scale, outfit=None, t=0.0, emotion="normal", pedestal=True, look=(0.0, 0.0)):
    """Animated idle avatar (breathing, blinking, pet bobbing) used in menus."""
    outfit = outfit or app.save["outfit"]
    x, y = center_bottom
    if pedestal:
        pw = int(46 * scale)
        pr = pygame.Rect(0, 0, pw * 2, int(14 * scale))
        pr.center = (x, y + int(3 * scale))
        pygame.draw.ellipse(surf, (30, 30, 70), pr.move(0, 8))
        pygame.draw.ellipse(surf, (90, 100, 190), pr)
        pygame.draw.ellipse(surf, (130, 140, 230), pr.inflate(-20, -14))
    bob = math.sin(t * 2.2) * 2.2 * scale / 2  # gentle breathing bob (cheaper than rescaling)
    blink = 1.0 if (t % 3.6) < 0.12 else 0.0
    st = {"t": t, "emotion": emotion, "blink": blink, "look": look}
    key = (int(x), int(y), round(scale, 2))
    sig = (tuple(sorted((k, v or "") for k, v in outfit.items())), emotion, blink, look)
    ent = _showcase_cache.get(key)
    frame = getattr(app, "frame", 0)
    animated = outfit.get("back") or outfit.get("hat") in ANIMATED_HATS or outfit.get("neck") == "scarf"
    # static outfits re-render only when something visible changes (blink/emotion/outfit);
    # animated items (wings, propeller, cape...) refresh ~12x per second
    if ent is None or ent[0] != sig or (animated and frame - ent[1] >= 5):
        img, off = app.avatar.render(scale, outfit, st)
        ent = (sig, frame, img.copy(), off)
        if len(_showcase_cache) > 16:
            _showcase_cache.clear()
        _showcase_cache[key] = ent
    gfx.put(surf, ent[2], (x - ent[3][0], y - ent[3][1] - bob))
    if outfit.get("pet"):
        draw_pet(surf, outfit["pet"], (x + 58 * scale, y - 66 * scale), scale * 1.1, t)
    trail = outfit.get("trail")
    if trail:
        app._showcase_trail = getattr(app, "_showcase_trail", 0) + 1
        if app._showcase_trail % 3 == 0:
            app.overlay_fx.trail(trail, x - 40 * scale, y - 30 * scale + math.sin(t * 3) * 10, -2)
            # overlay_fx particles are world-space with no camera; mark as screen layer
            if app.overlay_fx.items:
                app.overlay_fx.items[-1].screen = True
