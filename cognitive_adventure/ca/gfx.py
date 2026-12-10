"""Rendering helpers: fonts/text cache, panels, gradients, glow sprites, vector icons, easing.

All icons are vector-drawn so they look identical on desktop, web and Android (emoji/symbol
fonts are not available in the browser build).
"""
import math
import os
import weakref
from collections import OrderedDict

import pygame

from . import host
from .config import WHITE, BLACK, INK, GOLD, GOLD_DARK

# ----------------------------------------------------------------------------- fast sprite blits
# Per-pixel alpha blending is the dominant cost of a frame in the WebAssembly build (no SIMD):
# a full-screen translucent blit takes ~50 ms on a fast PC and several times that on a phone.
# RLE-encoded sprites skip transparent runs, memcpy opaque runs and blend only their soft edges
# (10-70x faster). RLE blits are exact on opaque targets (the screen, solid caches) but would
# make soft edges solid on transparent layers, so put() picks the right copy for the target.
_RLE_FLAGS = pygame.RLEACCEL | getattr(pygame, "RLEACCELOK", 0)
_rle_copies = weakref.WeakKeyDictionary()
_plain_copies = weakref.WeakKeyDictionary()


def rle(src):
    """RLE copy of a cached, never-modified sprite (for opaque targets)."""
    r = _rle_copies.get(src)
    if r is None:
        r = src.copy()
        try:
            r.set_alpha(255, pygame.RLEACCEL)
        except pygame.error:
            pass
        _rle_copies[src] = r
    return r


def plain(src):
    """Non-RLE copy of an RLE sprite (for drawing into transparent layers)."""
    p = _plain_copies.get(src)
    if p is None:
        p = src.copy()
        p.set_alpha(255)
        _plain_copies[src] = p
    return p


def put(dst, src, pos, area=None):
    """Blit an immutable cached sprite the fastest correct way for this target."""
    sf = src.get_flags()
    if sf & pygame.SRCALPHA:
        if dst.get_flags() & pygame.SRCALPHA:
            if sf & _RLE_FLAGS:
                src = plain(src)
        elif not sf & _RLE_FLAGS:
            src = rle(src)
    return dst.blit(src, pos, area)


def opaque_target(surf):
    return not surf.get_flags() & pygame.SRCALPHA


# ----------------------------------------------------------------------------- wide screens
# Scenes draw on the 1280x720 stage, a subsurface in the middle of a wider phone screen. Painters of
# full-screen things (backgrounds, dimming) draw on the whole screen and set full_bleed[0], so the
# app knows the sides are already painted.
full_bleed = [False]


def root(surf):
    """The whole screen behind a stage subsurface (or the surface itself)."""
    p = surf.get_parent()
    while p is not None:
        surf = p
        p = surf.get_parent()
    return surf


def paint_full(surf, img):
    """Paint a screen-wide background image (made SW wide, its middle W columns lining up with the
    stage) behind the stage `surf` - on the whole screen when `surf` is the stage."""
    r = root(surf)
    if r is not surf:
        r.blit(img, (0, 0))
        full_bleed[0] = True
    else:
        surf.blit(img, (-((img.get_width() - surf.get_width()) // 2), 0))

# ----------------------------------------------------------------------------- easing
def clamp(v, lo, hi):
    return lo if v < lo else hi if v > hi else v


def lerp(a, b, t):
    return a + (b - a) * t


def lerp_col(c1, c2, t):
    t = clamp(t, 0, 1)
    return tuple(int(c1[i] + (c2[i] - c1[i]) * t) for i in range(3))


def ease_out_cubic(t):
    t = clamp(t, 0, 1)
    return 1 - (1 - t) ** 3


def ease_in_out(t):
    t = clamp(t, 0, 1)
    return t * t * (3 - 2 * t)


def ease_out_back(t, s=1.70158):
    t = clamp(t, 0, 1) - 1
    return t * t * ((s + 1) * t + s) + 1


def darker(c, f=0.75):
    return tuple(int(x * f) for x in c[:3])


def lighter(c, f=0.35):
    return tuple(int(x + (255 - x) * f) for x in c[:3])


# ----------------------------------------------------------------------------- fonts
_FONT_FILES = {
    "title": "Fredoka-SemiBold.ttf",
    "body": "Andika-Regular.ttf",
    "bold": "Andika-Bold.ttf",
}
_fonts = {}
FONT_FLOOR = 19       # nothing smaller than this anywhere: readable at arm's length on a phone


def font(size, kind="body"):
    size = max(int(size), FONT_FLOOR)
    key = (size, kind)
    f = _fonts.get(key)
    if f is None:
        path = os.path.join(host.BASE_DIR, "assets", "fonts", _FONT_FILES.get(kind, _FONT_FILES["body"]))
        try:
            f = pygame.font.Font(path, size)
        except (OSError, FileNotFoundError, pygame.error):
            f = pygame.font.Font(None, int(size * 1.3))
        _fonts[key] = f
    return f


_text_cache = OrderedDict()
_TEXT_CACHE_MAX = 900


_glyph_ok = {}


def _supported(s, kind):
    """True if the font has every glyph in s (Fredoka lacks e.g. macrons -> fall back to Andika)."""
    key = (s, kind)
    ok = _glyph_ok.get(key)
    if ok is None:
        if all(ord(ch) < 0x100 for ch in s):
            ok = True
        else:
            try:
                m = font(20, kind).metrics(s)
                ok = m is not None and all(x is not None for x in m)
            except (pygame.error, TypeError):
                ok = False
        if len(_glyph_ok) > 2000:
            _glyph_ok.clear()
        _glyph_ok[key] = ok
    return ok


def render_text(s, size, color, kind="body", shadow=None, outline=0, outline_col=INK):
    """Returns a cached Surface for the given styled text."""
    s = str(s)
    if kind == "title" and not _supported(s, "title"):
        kind = "bold"
    key = (s, size, color, kind, shadow, outline, outline_col)
    surf = _text_cache.get(key)
    if surf is not None:
        _text_cache.move_to_end(key)
        return surf
    f = font(size, kind)
    base = f.render(str(s), True, color)
    if outline or shadow:
        pad = outline + (max(2, size // 14) if shadow else 0)
        w, h = base.get_width() + outline * 2 + pad, base.get_height() + outline * 2 + pad
        surf = pygame.Surface((w, h), pygame.SRCALPHA)
        if shadow:
            sh = f.render(str(s), True, shadow)
            sh.set_alpha(150)
            off = max(2, size // 14)
            surf.blit(sh, (outline + off, outline + off))
            if outline:
                for dx in range(-outline, outline + 1, max(1, outline)):
                    for dy in range(-outline, outline + 1, max(1, outline)):
                        surf.blit(sh, (outline + dx + off, outline + dy + off))
        if outline:
            o = f.render(str(s), True, outline_col)
            steps = max(8, outline * 6)
            for i in range(steps):
                a = 2 * math.pi * i / steps
                surf.blit(o, (outline + round(math.cos(a) * outline), outline + round(math.sin(a) * outline)))
        surf.blit(base, (outline, outline))
    else:
        surf = base
    try:
        surf.set_alpha(255, pygame.RLEACCEL)  # mostly transparent: RLE blits much faster
    except pygame.error:
        pass
    _text_cache[key] = surf
    if len(_text_cache) > _TEXT_CACHE_MAX:
        _text_cache.popitem(last=False)
    return surf


def text(surf, s, size, color, pos, anchor="center", kind="body", shadow=None, outline=0,
         outline_col=INK, alpha=255):
    t = render_text(s, size, color, kind, shadow, outline, outline_col)
    r = t.get_rect()
    setattr(r, anchor, (int(pos[0]), int(pos[1])))
    if alpha < 255:
        t = t.copy()
        t.set_alpha(alpha)
        surf.blit(t, r)
    else:
        put(surf, t, r)
    return r


def text_scaled(surf, s, size, color, pos, scale, kind="title", shadow=(0, 0, 0), outline=2, alpha=255):
    """Animated-size text: render once at `size`, then scale the image (avoids loading a new
    font object for every intermediate size - slow on the web build)."""
    t = render_text(s, size, color, kind, shadow, outline)
    if abs(scale - 1.0) > 0.02:
        t = pygame.transform.smoothscale(t, (max(1, int(t.get_width() * scale)), max(1, int(t.get_height() * scale))))
    elif alpha < 255:
        t = t.copy()
    if alpha < 255:
        t.set_alpha(alpha)
    r = t.get_rect(center=(int(pos[0]), int(pos[1])))
    surf.blit(t, r)
    return r


def title(surf, s, size, pos, color=WHITE, anchor="center", alpha=255):
    """Chunky game-style heading: white fill, dark outline, soft drop shadow."""
    return text(surf, s, size, color, pos, anchor, "title", shadow=(0, 0, 0), outline=max(2, size // 12),
                outline_col=INK, alpha=alpha)


_measure_cache = {}


def measure(s, size, kind="body"):
    """Cached text width (font measuring is slow in the WebAssembly build)."""
    s = str(s)
    if kind == "title" and not _supported(s, "title"):
        kind = "bold"
    key = (s, size, kind)
    w = _measure_cache.get(key)
    if w is None:
        if len(_measure_cache) > 4000:
            _measure_cache.clear()
        w = _measure_cache[key] = font(size, kind).size(str(s))[0]
    return w


_wrap_cache = {}


def wrap(s, size, width, kind="body"):
    key = (s, size, width, kind)
    hit = _wrap_cache.get(key)
    if hit is not None:
        return hit
    if len(_wrap_cache) > 1000:
        _wrap_cache.clear()
    _wrap_cache[key] = res = _wrap(s, size, width, kind)
    return res


def _wrap(s, size, width, kind="body"):
    f = font(size, kind)
    out = []
    for para in str(s).split("\n"):
        words = para.split(" ")
        line = ""
        for w in words:
            test = (line + " " + w).strip()
            if f.size(test)[0] <= width or not line:
                line = test
            else:
                out.append(line)
                line = w
        out.append(line)
    return out


def text_block(surf, s, size, color, rect, kind="body", align="center", line_gap=1.15, shadow=None,
               valign="top"):
    rect = pygame.Rect(rect)
    lines = wrap(s, size, rect.w, kind)
    lh = int(font(size, kind).get_linesize() * line_gap * 0.92)
    total = lh * len(lines)
    y = rect.y if valign == "top" else rect.centery - total // 2
    for ln in lines:
        if align == "center":
            text(surf, ln, size, color, (rect.centerx, y), "midtop", kind, shadow)
        else:
            text(surf, ln, size, color, (rect.x, y), "topleft", kind, shadow)
        y += lh
    return total


_fit_cache = {}


def fit_size(s, size, width, kind="body", min_size=12):
    key = (s, size, width, kind, min_size)
    hit = _fit_cache.get(key)
    if hit is not None:
        return hit
    orig = size
    while size > min_size and measure(s, size, kind) > width:
        size -= 1
    if len(_fit_cache) > 3000:
        _fit_cache.clear()
    _fit_cache[(s, orig, width, kind, min_size)] = size
    return size


# ----------------------------------------------------------------------------- surfaces
_grad_cache = {}


def vgrad(w, h, top, bottom):
    key = (w, h, top, bottom)
    s = _grad_cache.get(key)
    if s is None:
        s = pygame.Surface((w, h)).convert() if pygame.display.get_surface() else pygame.Surface((w, h))
        for y in range(h):
            pygame.draw.line(s, lerp_col(top, bottom, y / max(1, h - 1)), (0, y), (w, y))
        _grad_cache[key] = s
    return s


_shadow_cache = {}


def shadow(surf, rect, radius=18, offset=6, alpha=70):
    rect = pygame.Rect(rect)
    key = (rect.w, rect.h, radius, alpha, offset)
    s = _shadow_cache.get(key)
    if s is None:
        s = pygame.Surface((rect.w + 8, rect.h + 8), pygame.SRCALPHA)
        pygame.draw.rect(s, (0, 0, 0, alpha // 2), (0, 0, rect.w + 8, rect.h + 8), border_radius=radius + 4)
        pygame.draw.rect(s, (0, 0, 0, alpha), (4, 4, rect.w, rect.h), border_radius=radius)
        # the panel covers the middle of its shadow: clear it and RLE-encode, so only the visible
        # rim costs blending (big speed-up for large panels on phones/web)
        inner = pygame.Rect(4 + radius, 4 + radius, rect.w - 2 * radius, rect.h - 2 * radius - offset)
        if inner.w > 0 and inner.h > 0:
            s.fill((0, 0, 0, 0), inner)
        try:
            s.set_alpha(255, pygame.RLEACCEL)
        except pygame.error:
            pass
        if len(_shadow_cache) > 300:
            _shadow_cache.clear()
        _shadow_cache[key] = s
    put(surf, s, (rect.x - 4, rect.y - 4 + offset))


def panel(surf, rect, fill, radius=18, border=None, border_w=3, drop=True, top_shine=False):
    rect = pygame.Rect(rect)
    if drop:
        shadow(surf, rect, radius)
    if len(fill) == 4:
        fill_alpha(surf, rect, fill, radius)
    else:
        rrect(surf, fill, rect, radius)
        if top_shine and rect.h > 24:
            hl = lighter(fill, 0.12)
            pygame.draw.rect(surf, hl, (rect.x + 3, rect.y + 3, rect.w - 6, max(6, rect.h // 3)),
                             border_top_left_radius=max(0, radius - 3), border_top_right_radius=max(0, radius - 3))
            pygame.draw.rect(surf, fill, (rect.x + 3, rect.y + 3 + rect.h // 6, rect.w - 6, max(6, rect.h // 3 - rect.h // 6)))
    if border:
        rrect(surf, border, rect, radius, border_w)
    return rect


class _LRU(OrderedDict):
    """Small least-recently-used cache (dropping one old entry beats clearing everything at once,
    which made every animated sprite re-render in the same frame)."""

    def __init__(self, cap):
        super().__init__()
        self.cap = cap

    def hit(self, key):
        v = OrderedDict.get(self, key)
        if v is not None:
            self.move_to_end(key)
        return v

    def keep(self, key, value):
        self[key] = value
        if len(self) > self.cap:
            self.popitem(last=False)
        return value


def _solid(w, h):
    s = pygame.Surface((w, h))
    return s.convert() if pygame.display.get_surface() is not None else s


_alpha_cache = {}
_fast_alpha = _LRU(160)
_KEY_A, _KEY_B = (255, 0, 254), (0, 254, 1)


def fill_alpha(surf, rect, rgba, radius=0):
    rect = pygame.Rect(rect)
    if rect.w <= 0 or rect.h <= 0:
        return
    if len(rgba) < 4 or rgba[3] >= 255:
        pygame.draw.rect(surf, rgba[:3], rect, border_radius=radius)
        return
    if rgba[3] <= 0:
        return
    if opaque_target(surf):
        # uniform translucency on a solid target: a solid sprite with surface alpha (+ colour-keyed
        # rounded corners) blends ~10x faster than a per-pixel-alpha surface in the web build
        key = (rect.w, rect.h, rgba, radius)
        s = _fast_alpha.hit(key)
        if s is None:
            col = tuple(rgba[:3])
            s = _solid(rect.w, rect.h)
            if radius > 0:
                ck = _KEY_A if col != _KEY_A else _KEY_B
                s.fill(ck)
                pygame.draw.rect(s, col, (0, 0, rect.w, rect.h), border_radius=radius)
                s.set_colorkey(ck, pygame.RLEACCEL)
            else:
                s.fill(col)
            s.set_alpha(rgba[3], pygame.RLEACCEL)
            _fast_alpha.keep(key, s)
        surf.blit(s, rect.topleft)
        return
    key = (rect.w, rect.h, rgba, radius)
    s = _alpha_cache.get(key)
    if s is None:
        s = pygame.Surface((rect.w, rect.h), pygame.SRCALPHA)
        pygame.draw.rect(s, rgba, (0, 0, rect.w, rect.h), border_radius=radius)
        if len(_alpha_cache) > 400:
            _alpha_cache.clear()
        _alpha_cache[key] = s
    surf.blit(s, rect.topleft)


# ----------------------------------------------------------------------------- smooth (anti-aliased) drawing
_HAS_AAC = hasattr(pygame.draw, "aacircle")


def aacircle(surf, col, center, r, width=0):
    """Filled (or ring) circle with smooth edges where the pygame build supports it."""
    if r < 1:
        return
    if _HAS_AAC:
        pygame.draw.aacircle(surf, col, (float(center[0]), float(center[1])), float(r), int(width))
    else:
        pygame.draw.circle(surf, col, (int(center[0]), int(center[1])), int(r), int(width))


def aapoly(surf, col, pts):
    """Filled polygon with anti-aliased edges."""
    if len(pts) < 3:
        return
    pygame.draw.polygon(surf, col, pts)
    pygame.draw.aalines(surf, col, True, pts)


_QUAD_OK = []


def _quad_ok():
    """pygame-ce 2.5+: aacircle can draw single quadrants (used for smooth rounded corners)."""
    if not _QUAD_OK:
        try:
            pygame.draw.aacircle(pygame.Surface((4, 4)), (0, 0, 0), (2, 2), 1, 0, draw_top_left=True)
            _QUAD_OK.append(True)
        except Exception:
            _QUAD_OK.append(False)
    return _QUAD_OK[0]


def rrect(surf, col, rect, radius, width=0):
    """Rounded rectangle with smooth (anti-aliased) corners. Same meaning as
    pygame.draw.rect(surf, col, rect, width, border_radius=radius)."""
    r = pygame.Rect(rect)
    rad = int(min(radius, r.w // 2, r.h // 2))
    width = int(width)
    if (rad < 3 or r.w <= 0 or r.h <= 0 or (len(col) == 4 and col[3] < 255) or not _HAS_AAC or not _quad_ok()
            or (width and 2 * width >= min(r.w, r.h))):
        return pygame.draw.rect(surf, col, r, width, border_radius=max(0, int(radius)))
    if width:
        w = min(width, rad)
        pygame.draw.rect(surf, col, (r.x + rad, r.y, r.w - 2 * rad, w))
        pygame.draw.rect(surf, col, (r.x + rad, r.bottom - w, r.w - 2 * rad, w))
        pygame.draw.rect(surf, col, (r.x, r.y + rad, w, r.h - 2 * rad))
        pygame.draw.rect(surf, col, (r.right - w, r.y + rad, w, r.h - 2 * rad))
    else:
        pygame.draw.rect(surf, col, (r.x + rad, r.y, r.w - 2 * rad, r.h))
        pygame.draw.rect(surf, col, (r.x, r.y + rad, rad, r.h - 2 * rad))
        pygame.draw.rect(surf, col, (r.right - rad, r.y + rad, rad, r.h - 2 * rad))
    x0, y0, x1, y1 = r.x + rad, r.y + rad, r.right - rad - 1, r.bottom - rad - 1
    wd = min(width, rad)
    pygame.draw.aacircle(surf, col, (x0, y0), rad, wd, draw_top_left=True)
    pygame.draw.aacircle(surf, col, (x1, y0), rad, wd, draw_top_right=True)
    pygame.draw.aacircle(surf, col, (x0, y1), rad, wd, draw_bottom_left=True)
    pygame.draw.aacircle(surf, col, (x1, y1), rad, wd, draw_bottom_right=True)
    return r


_ss_cache = _LRU(400)


def ss_sprite(key, w, h, painter, ss=3):
    """Supersampled sprite: painter(surface, k) draws at k x the size (coordinates in final pixels
    times k); the result is scaled down once for smooth edges and cached under `key`."""
    s = _ss_cache.hit(key)
    if s is None:
        big = pygame.Surface((max(1, int(w * ss)), max(1, int(h * ss))), pygame.SRCALPHA)
        painter(big, ss)
        s = pygame.transform.smoothscale(big, (max(1, int(w)), max(1, int(h))))
        _ss_cache.keep(key, s)
    return s


def dim(surf, alpha=150, color=(10, 12, 30)):
    """Darken everything behind a window - on wide screens the sides too."""
    r = root(surf)
    fill_alpha(r, r.get_rect(), (*color, alpha))


_glow_cache = _LRU(300)


def _rings(radius):
    """Radii of the concentric discs that paint a soft glow: one per pixel for small glows,
    at most ~40 for big ones (painting cost grows with the cube of the radius otherwise)."""
    step = max(1, radius // 40)
    return range(radius, 0, -step)


def glow_sprite(radius, color, strength=1.0):
    """Soft radial glow. Radius/strength are quantised so animated glows reuse cached sprites."""
    radius = max(2, int(radius) // 4 * 4 if radius > 12 else int(radius))
    strength = round(strength * 16) / 16
    color = tuple(int(c) for c in color[:3])
    key = (radius, color, strength)
    s = _glow_cache.hit(key)
    if s is None:
        s = pygame.Surface((radius * 2, radius * 2), pygame.SRCALPHA)
        for r in _rings(radius):
            a = (1 - r / radius) ** 1.8 * 255 * strength
            pygame.draw.circle(s, (*color, int(clamp(a, 0, 255))), (radius, radius), r)
        _glow_cache.keep(key, s)
    return s


_add_cache = _LRU(300)


def glow_add_sprite(radius, color, strength=1.0):
    """Premultiplied (black background) glow for BLEND_RGB_ADD - additive blits ignore alpha.
    Black adds nothing, so it is colour-keyed out: only the lit disc costs time."""
    radius = max(2, int(radius) // 4 * 4 if radius > 12 else int(radius))
    strength = round(strength * 16) / 16
    color = tuple(int(c) for c in color[:3])
    key = (radius, color, strength)
    s = _add_cache.hit(key)
    if s is None:
        s = _solid(radius * 2, radius * 2)
        s.fill((0, 0, 0))
        for r in _rings(radius):
            a = clamp((1 - r / radius) ** 1.8 * strength, 0, 1)
            pygame.draw.circle(s, (int(color[0] * a), int(color[1] * a), int(color[2] * a)), (radius, radius), r)
        s.set_colorkey((0, 0, 0))
        _add_cache.keep(key, s)
    return s


def glow(surf, pos, radius, color, strength=1.0, add=True):
    if add:
        g = glow_add_sprite(radius, color, strength)
        h = g.get_width() // 2
        surf.blit(g, (pos[0] - h, pos[1] - h), special_flags=pygame.BLEND_RGB_ADD)
    else:
        g = glow_sprite(radius, color, strength)
        h = g.get_width() // 2
        put(surf, g, (pos[0] - h, pos[1] - h))


_disc_cache = {}


def disc(surf, center, r, fill, ring, width=4):
    """Translucent circle + rim (cached by quantised radius; used by the breathing guides)."""
    r = max(4, int(r) // 2 * 2)
    key = (r, fill, ring, width)
    s = _disc_cache.get(key)
    if s is None:
        s = pygame.Surface((r * 2 + 4, r * 2 + 4), pygame.SRCALPHA)
        pygame.draw.circle(s, fill, (r + 2, r + 2), r)
        pygame.draw.circle(s, ring, (r + 2, r + 2), r, width)
        if len(_disc_cache) > 200:
            _disc_cache.clear()
        _disc_cache[key] = s
    put(surf, s, (center[0] - r - 2, center[1] - r - 2))


def star_points(cx, cy, r_out, r_in, n=5, rot=-math.pi / 2):
    pts = []
    for i in range(n * 2):
        r = r_out if i % 2 == 0 else r_in
        a = rot + i * math.pi / n
        pts.append((cx + math.cos(a) * r, cy + math.sin(a) * r))
    return pts


def heart_points(cx, cy, size, steps=24):
    pts = []
    for i in range(steps):
        t = 2 * math.pi * i / steps
        x = 16 * math.sin(t) ** 3
        y = -(13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t))
        pts.append((cx + x * size / 34, cy + y * size / 34))
    return pts


def progress_bar(surf, rect, frac, fill, back=(30, 34, 62), radius=None, border=None, shine=True):
    rect = pygame.Rect(rect)
    radius = rect.h // 2 if radius is None else radius
    rrect(surf, back, rect, radius)
    frac = clamp(frac, 0, 1)
    if frac > 0:
        w = max(rect.h, int(rect.w * frac))
        fr = pygame.Rect(rect.x, rect.y, w, rect.h)
        rrect(surf, fill, fr, radius)
        if shine and rect.h >= 10:
            pygame.draw.rect(surf, lighter(fill, 0.35), (fr.x + 4, fr.y + 2, max(0, fr.w - 8), max(2, rect.h // 4)),
                             border_radius=radius)
    if border:
        rrect(surf, border, rect, radius, 2)


# ----------------------------------------------------------------------------- vector icons
_icon_cache = _LRU(700)


def icon(surf, name, center, size, color=WHITE, color2=None):
    """Draws a named vector icon centred at `center` inside a size x size box.
    On solid targets each icon is drawn once into a colour-keyed sprite and then just copied
    (dozens of polygons per icon every frame were a big share of a phone frame)."""
    fn = _ICONS.get(name)
    if fn is not None and 4 <= size <= 200:
        col = tuple(int(v) for v in color[:3])
        col2 = tuple(int(v) for v in color2[:3]) if color2 else None
        key = (name, int(size), col, col2)
        ent = _icon_cache.hit(key)
        if ent is None:
            # drawn once at 3x (2x for big icons) and scaled down: smooth edges, then just copied
            m = int(size * 0.6) + 6              # icons may reach a little outside their box
            ss = 3 if size <= 90 else 2
            big = pygame.Surface((2 * m * ss, 2 * m * ss), pygame.SRCALPHA)
            _icon_draw(big, name, (m * ss, m * ss), int(size) * ss, col, col2)
            spr = pygame.transform.smoothscale(big, (2 * m, 2 * m))
            ent = _icon_cache.keep(key, (spr, m))
        spr, m = ent
        surf.blit(spr, (int(round(center[0])) - m, int(round(center[1])) - m))
        return
    _icon_draw(surf, name, center, size, color, color2)


def _icon_draw(surf, name, center, size, color=WHITE, color2=None):
    cx, cy = center
    s = size / 24.0
    c2 = color2 or darker(color, 0.7)

    def P(x, y):
        return (cx + (x - 12) * s, cy + (y - 12) * s)

    def W(w):
        return max(1, int(w * s))

    fn = _ICONS.get(name)
    if fn:
        fn(surf, P, W, s, cx, cy, color, c2)
    else:
        pygame.draw.circle(surf, color, (int(cx), int(cy)), int(8 * s))


def _coin(surf, P, W, s, cx, cy, c, c2):
    pygame.draw.circle(surf, GOLD_DARK, (int(cx), int(cy + 1 * s)), int(10.5 * s))
    pygame.draw.circle(surf, GOLD, (int(cx), int(cy)), int(10.5 * s))
    pygame.draw.circle(surf, GOLD_DARK, (int(cx), int(cy)), int(7 * s), W(1.6))
    pygame.draw.rect(surf, (255, 236, 150), (cx - 1.3 * s, cy - 4.5 * s, 2.6 * s, 9 * s), border_radius=W(1))
    pygame.draw.circle(surf, (255, 246, 200), (int(cx - 5 * s), int(cy - 5 * s)), max(1, int(1.6 * s)))


def _star(surf, P, W, s, cx, cy, c, c2):
    pts = star_points(cx, cy + 0.8 * s, 11.5 * s, 5.2 * s)
    pygame.draw.polygon(surf, darker(c, 0.75), pts)
    pts = star_points(cx, cy, 11.5 * s, 5.2 * s)
    pygame.draw.polygon(surf, c, pts)
    pygame.draw.polygon(surf, lighter(c, 0.5), star_points(cx - 1.5 * s, cy - 1.5 * s, 4 * s, 2 * s))


def _gear(surf, P, W, s, cx, cy, c, c2):
    for i in range(8):
        a = i * math.pi / 4
        pts = []
        for da, r in ((-0.22, 7), (-0.14, 11), (0.14, 11), (0.22, 7)):
            pts.append((cx + math.cos(a + da) * r * s, cy + math.sin(a + da) * r * s))
        pygame.draw.polygon(surf, c, pts)
    pygame.draw.circle(surf, c, (int(cx), int(cy)), int(8 * s))
    pygame.draw.circle(surf, c2, (int(cx), int(cy)), int(3.5 * s))


def _lock(surf, P, W, s, cx, cy, c, c2):
    r = pygame.Rect(0, 0, 15 * s, 11 * s)
    r.center = P(12, 15.5)
    pygame.draw.arc(surf, c, pygame.Rect(P(7.5, 3.5), (9 * s, 12 * s)), 0, math.pi, W(2.6))
    pygame.draw.line(surf, c, P(7.6, 9.5), P(7.6, 11), W(2.6))
    pygame.draw.line(surf, c, P(16.4, 9.5), P(16.4, 11), W(2.6))
    pygame.draw.rect(surf, c, r, border_radius=W(2.5))
    pygame.draw.circle(surf, c2, P(12, 15), max(1, int(1.8 * s)))
    pygame.draw.line(surf, c2, P(12, 15), P(12, 18), W(1.6))


def _back(surf, P, W, s, cx, cy, c, c2):
    pygame.draw.polygon(surf, c, [P(3, 12), P(12, 4), P(12, 9), P(21, 9), P(21, 15), P(12, 15), P(12, 20)])


def _next(surf, P, W, s, cx, cy, c, c2):
    pygame.draw.polygon(surf, c, [P(21, 12), P(12, 4), P(12, 9), P(3, 9), P(3, 15), P(12, 15), P(12, 20)])


def _pause(surf, P, W, s, cx, cy, c, c2):
    pygame.draw.rect(surf, c, (*P(6, 5), 4.5 * s, 14 * s), border_radius=W(1.5))
    pygame.draw.rect(surf, c, (*P(13.5, 5), 4.5 * s, 14 * s), border_radius=W(1.5))


def _play(surf, P, W, s, cx, cy, c, c2):
    pygame.draw.polygon(surf, c, [P(7, 4), P(20, 12), P(7, 20)])


def _home(surf, P, W, s, cx, cy, c, c2):
    pygame.draw.polygon(surf, c, [P(2.5, 12), P(12, 3.5), P(21.5, 12)])
    pygame.draw.rect(surf, c, (*P(5.5, 11), 13 * s, 9.5 * s))
    pygame.draw.rect(surf, c2, (*P(10, 14), 4 * s, 6.5 * s))


def _check(surf, P, W, s, cx, cy, c, c2):
    pygame.draw.lines(surf, c, False, [P(4, 12.5), P(10, 18.5), P(20.5, 6)], W(3.6))
    for p in (P(4, 12.5), P(10, 18.5), P(20.5, 6)):
        pygame.draw.circle(surf, c, p, W(1.8))


def _cross(surf, P, W, s, cx, cy, c, c2):
    pygame.draw.line(surf, c, P(5, 5), P(19, 19), W(3.6))
    pygame.draw.line(surf, c, P(19, 5), P(5, 19), W(3.6))


def _trophy(surf, P, W, s, cx, cy, c, c2):
    pygame.draw.arc(surf, c, pygame.Rect(P(2, 5), (8 * s, 8 * s)), math.pi / 2, 3 * math.pi / 2, W(2))
    pygame.draw.arc(surf, c, pygame.Rect(P(14, 5), (8 * s, 8 * s)), -math.pi / 2, math.pi / 2, W(2))
    pygame.draw.polygon(surf, c, [P(6, 3.5), P(18, 3.5), P(17, 11), P(12, 15), P(7, 11)])
    pygame.draw.rect(surf, c, (*P(10.5, 14), 3 * s, 4 * s))
    pygame.draw.rect(surf, c, (*P(7, 18), 10 * s, 3 * s), border_radius=W(1))
    pygame.draw.circle(surf, lighter(c, 0.5), P(9.5, 6.5), max(1, int(1.5 * s)))


def _heart(surf, P, W, s, cx, cy, c, c2):
    pygame.draw.polygon(surf, c, heart_points(cx, cy + 0.5 * s, 22 * s))


def _bolt(surf, P, W, s, cx, cy, c, c2):
    pygame.draw.polygon(surf, c, [P(13.5, 2), P(5, 13.5), P(11, 13.5), P(9.5, 22), P(19, 9.5), P(13, 9.5)])


def _snow(surf, P, W, s, cx, cy, c, c2):
    for i in range(3):
        a = i * math.pi / 3
        dx, dy = math.cos(a) * 10 * s, math.sin(a) * 10 * s
        pygame.draw.line(surf, c, (cx - dx, cy - dy), (cx + dx, cy + dy), W(2.2))
        for sgn in (-1, 1):
            bx, by = cx + sgn * dx * 0.6, cy + sgn * dy * 0.6
            for da in (0.6, -0.6):
                ex = bx + math.cos(a + (math.pi if sgn < 0 else 0) + da) * 3.5 * s
                ey = by + math.sin(a + (math.pi if sgn < 0 else 0) + da) * 3.5 * s
                pygame.draw.line(surf, c, (bx, by), (ex, ey), W(1.6))


def _brain(surf, P, W, s, cx, cy, c, c2):
    for (x, y, r) in ((8, 9, 5.5), (15, 8, 5.5), (6.5, 14, 5), (17.5, 14, 5), (12, 15.5, 5.5), (12, 8, 4.5)):
        pygame.draw.circle(surf, c, P(x, y), int(r * s))
    pygame.draw.line(surf, c2, P(12, 5), P(12, 20), W(1.4))
    pygame.draw.arc(surf, c2, pygame.Rect(P(5, 9), (6 * s, 6 * s)), 0, math.pi, W(1.3))
    pygame.draw.arc(surf, c2, pygame.Rect(P(13, 10), (6 * s, 6 * s)), math.pi, 2 * math.pi, W(1.3))


def _clock(surf, P, W, s, cx, cy, c, c2):
    pygame.draw.circle(surf, c, (int(cx), int(cy)), int(10.5 * s), W(2.4))
    pygame.draw.line(surf, c, (cx, cy), P(12, 6), W(2.2))
    pygame.draw.line(surf, c, (cx, cy), P(16.5, 13), W(2.2))


def _target(surf, P, W, s, cx, cy, c, c2):
    pygame.draw.circle(surf, c, (int(cx), int(cy)), int(10.5 * s), W(2.2))
    pygame.draw.circle(surf, c, (int(cx), int(cy)), int(6 * s), W(2.2))
    pygame.draw.circle(surf, c, (int(cx), int(cy)), int(2.2 * s))


def _speaker(surf, P, W, s, cx, cy, c, c2):
    pygame.draw.polygon(surf, c, [P(3, 9), P(8, 9), P(13, 4), P(13, 20), P(8, 15), P(3, 15)])
    pygame.draw.arc(surf, c, pygame.Rect(P(10, 7), (8 * s, 10 * s)), -0.9, 0.9, W(2))
    pygame.draw.arc(surf, c, pygame.Rect(P(10, 3.5), (12 * s, 17 * s)), -0.9, 0.9, W(2))


def _mute(surf, P, W, s, cx, cy, c, c2):
    pygame.draw.polygon(surf, c, [P(3, 9), P(8, 9), P(13, 4), P(13, 20), P(8, 15), P(3, 15)])
    pygame.draw.line(surf, c, P(15.5, 9), P(21, 15), W(2.2))
    pygame.draw.line(surf, c, P(21, 9), P(15.5, 15), W(2.2))


def _music(surf, P, W, s, cx, cy, c, c2):
    pygame.draw.line(surf, c, P(10, 17), P(10, 4), W(2.2))
    pygame.draw.line(surf, c, P(19, 15), P(19, 2.5), W(2.2))
    pygame.draw.polygon(surf, c, [P(10, 4), P(19, 2.5), P(19, 6.5), P(10, 8)])
    pygame.draw.ellipse(surf, c, (*P(4.5, 15), 7 * s, 5.5 * s))
    pygame.draw.ellipse(surf, c, (*P(13.5, 13), 7 * s, 5.5 * s))


def _globe(surf, P, W, s, cx, cy, c, c2):
    r = int(10.5 * s)
    pygame.draw.circle(surf, c, (int(cx), int(cy)), r, W(2))
    pygame.draw.ellipse(surf, c, (cx - 4.5 * s, cy - r, 9 * s, 2 * r), W(1.8))
    pygame.draw.line(surf, c, (cx - r, cy), (cx + r, cy), W(1.8))
    pygame.draw.line(surf, c, P(3.5, 7.5), P(20.5, 7.5), W(1.4))
    pygame.draw.line(surf, c, P(3.5, 16.5), P(20.5, 16.5), W(1.4))


def _shirt(surf, P, W, s, cx, cy, c, c2):
    pygame.draw.polygon(surf, c, [P(8, 3), P(2, 7), P(4.5, 11.5), P(7, 10), P(7, 21), P(17, 21), P(17, 10),
                                   P(19.5, 11.5), P(22, 7), P(16, 3), P(14, 5), P(10, 5)])


def _user(surf, P, W, s, cx, cy, c, c2):
    pygame.draw.circle(surf, c, P(12, 7.5), int(4.8 * s))
    pygame.draw.polygon(surf, c, [P(3.5, 21), P(4.5, 16.5), P(8, 13.5), P(16, 13.5), P(19.5, 16.5), P(20.5, 21)])


def _flag(surf, P, W, s, cx, cy, c, c2):
    pygame.draw.line(surf, c, P(5, 21.5), P(5, 2.5), W(2.4))
    pygame.draw.polygon(surf, c, [P(5, 3), P(20, 3), P(16.5, 7.5), P(20, 12), P(5, 12)])


def _scroll(surf, P, W, s, cx, cy, c, c2):
    pygame.draw.rect(surf, c, (*P(5, 4), 14 * s, 16 * s), border_radius=W(2))
    for y in (8, 11.5, 15):
        pygame.draw.line(surf, c2, P(8, y), P(16, y), W(1.6))


def _shield(surf, P, W, s, cx, cy, c, c2):
    pygame.draw.polygon(surf, c, [P(12, 2), P(20.5, 5), P(20, 12), P(12, 22), P(4, 12), P(3.5, 5)])
    pygame.draw.lines(surf, c2, False, [P(8, 12), P(11, 15), P(16.5, 8.5)], W(2))


def _chart(surf, P, W, s, cx, cy, c, c2):
    for i, h in enumerate((7, 12, 9, 16)):
        pygame.draw.rect(surf, c, (*P(3.5 + i * 4.5, 20 - h), 3.4 * s, h * s), border_radius=W(1))
    pygame.draw.line(surf, c, P(2, 21), P(22, 21), W(1.6))


def _download(surf, P, W, s, cx, cy, c, c2):
    pygame.draw.line(surf, c, P(12, 3), P(12, 14), W(2.6))
    pygame.draw.polygon(surf, c, [P(6.5, 10), P(17.5, 10), P(12, 16.5)])
    pygame.draw.lines(surf, c, False, [P(3.5, 15), P(3.5, 20.5), P(20.5, 20.5), P(20.5, 15)], W(2.4))


def _refresh(surf, P, W, s, cx, cy, c, c2):
    pygame.draw.arc(surf, c, pygame.Rect(P(3.5, 3.5), (17 * s, 17 * s)), 0.4, 5.4, W(2.6))
    pygame.draw.polygon(surf, c, [P(19.5, 2.5), P(21, 10), P(14, 8.5)])


def _pin(surf, P, W, s, cx, cy, c, c2):
    pygame.draw.circle(surf, c, P(12, 9), int(7 * s))
    pygame.draw.polygon(surf, c, [P(5.6, 11), P(18.4, 11), P(12, 22)])
    pygame.draw.circle(surf, c2, P(12, 9), int(2.8 * s))


def _gift(surf, P, W, s, cx, cy, c, c2):
    pygame.draw.rect(surf, c, (*P(4, 10), 16 * s, 11 * s), border_radius=W(1.5))
    pygame.draw.rect(surf, c, (*P(3, 7), 18 * s, 4.5 * s), border_radius=W(1.5))
    pygame.draw.rect(surf, c2, (*P(10.5, 7), 3 * s, 14 * s))
    pygame.draw.ellipse(surf, c, (*P(6, 2.5), 6.5 * s, 5 * s), W(2))
    pygame.draw.ellipse(surf, c, (*P(11.5, 2.5), 6.5 * s, 5 * s), W(2))


def _flame(surf, P, W, s, cx, cy, c, c2):
    pygame.draw.polygon(surf, c, [P(12, 1.5), P(17, 8), P(19.5, 14), P(17, 20), P(12, 22.5), P(7, 20), P(4.5, 14),
                                   P(7, 9.5), P(9.5, 12), P(10, 6)])
    pygame.draw.polygon(surf, lighter(c, 0.55), [P(12, 11), P(15, 15.5), P(14, 19.5), P(12, 20.5), P(10, 19.5), P(9, 16)])


def _sparkle(surf, P, W, s, cx, cy, c, c2):
    pygame.draw.polygon(surf, c, star_points(cx, cy, 11 * s, 3 * s, 4, 0))


def _plus(surf, P, W, s, cx, cy, c, c2):
    pygame.draw.line(surf, c, P(12, 4), P(12, 20), W(3.4))
    pygame.draw.line(surf, c, P(4, 12), P(20, 12), W(3.4))


def _minus(surf, P, W, s, cx, cy, c, c2):
    pygame.draw.line(surf, c, P(4, 12), P(20, 12), W(3.4))


def _info(surf, P, W, s, cx, cy, c, c2):
    pygame.draw.circle(surf, c, (int(cx), int(cy)), int(10.5 * s), W(2.2))
    pygame.draw.circle(surf, c, P(12, 7), max(1, int(1.6 * s)))
    pygame.draw.line(surf, c, P(12, 10.5), P(12, 17.5), W(2.6))


def _question(surf, P, W, s, cx, cy, c, c2):
    pygame.draw.arc(surf, c, pygame.Rect(P(6.5, 2.5), (11 * s, 10 * s)), -1.2, 3.3, W(3))
    pygame.draw.line(surf, c, P(12, 12), P(12, 15.5), W(3))
    pygame.draw.circle(surf, c, P(12, 20), max(1, int(1.9 * s)))


def _wind(surf, P, W, s, cx, cy, c, c2):
    pygame.draw.arc(surf, c, pygame.Rect(P(12, 2.5), (7 * s, 7 * s)), -math.pi / 2, math.pi, W(2.2))
    pygame.draw.line(surf, c, P(2.5, 9.5), P(15.5, 9.5), W(2.2))
    pygame.draw.arc(surf, c, pygame.Rect(P(14, 11), (7 * s, 7 * s)), -math.pi, math.pi / 2, W(2.2))
    pygame.draw.line(surf, c, P(2.5, 14.5), P(17.5, 14.5), W(2.2))
    pygame.draw.line(surf, c, P(5, 19.5), P(12, 19.5), W(2.2))


def _map(surf, P, W, s, cx, cy, c, c2):
    pygame.draw.polygon(surf, c, [P(2.5, 5), P(8.5, 3), P(15.5, 5.5), P(21.5, 3.5), P(21.5, 19), P(15.5, 21),
                                   P(8.5, 18.5), P(2.5, 20.5)])
    pygame.draw.line(surf, c2, P(8.5, 3), P(8.5, 18.5), W(1.4))
    pygame.draw.line(surf, c2, P(15.5, 5.5), P(15.5, 21), W(1.4))


def _backspace(surf, P, W, s, cx, cy, c, c2):
    pygame.draw.polygon(surf, c, [P(2, 12), P(8, 5), P(22, 5), P(22, 19), P(8, 19)])
    pygame.draw.line(surf, c2, P(11, 9), P(17, 15), W(2.2))
    pygame.draw.line(surf, c2, P(17, 9), P(11, 15), W(2.2))


def _eye(surf, P, W, s, cx, cy, c, c2):
    pygame.draw.ellipse(surf, c, (*P(2, 6), 20 * s, 12 * s), W(2.2))
    pygame.draw.circle(surf, c, (int(cx), int(cy)), int(3.6 * s))


def _hand(surf, P, W, s, cx, cy, c, c2):
    for i, (x, h) in enumerate(((6.5, 7), (10, 9.5), (13.5, 9), (17, 7))):
        pygame.draw.rect(surf, c, (*P(x - 1.5, 12 - h), 3.2 * s, (h + 2) * s), border_radius=W(1.6))
    pygame.draw.rect(surf, c, (*P(5, 10), 13.5 * s, 10.5 * s), border_radius=W(4))
    pygame.draw.polygon(surf, c, [P(5, 14), P(2, 10.5), P(3, 9), P(7, 12)])


def _palette(surf, P, W, s, cx, cy, c, c2):
    pygame.draw.circle(surf, c, (int(cx), int(cy)), int(10.5 * s))
    for (x, y, col) in ((8, 8, (240, 90, 90)), (13, 6.5, (90, 170, 250)), (17, 10, (120, 210, 120)), (7, 13.5, (250, 210, 80))):
        pygame.draw.circle(surf, col, P(x, y), int(2.2 * s))
    pygame.draw.circle(surf, c2, P(14.5, 16), int(2.6 * s))


def _crown(surf, P, W, s, cx, cy, c, c2):
    pygame.draw.polygon(surf, c, [P(3, 19), P(3, 7), P(8, 12), P(12, 4), P(16, 12), P(21, 7), P(21, 19)])
    pygame.draw.circle(surf, lighter(c, 0.5), P(12, 14), int(1.8 * s))


def _lightbulb(surf, P, W, s, cx, cy, c, c2):
    pygame.draw.circle(surf, c, P(12, 10), int(7.5 * s))
    pygame.draw.rect(surf, c, (*P(8.8, 14), 6.4 * s, 4 * s))
    pygame.draw.rect(surf, c2, (*P(9, 18.5), 6 * s, 3.2 * s), border_radius=W(1))


def _leaf(surf, P, W, s, cx, cy, c, c2):
    pygame.draw.ellipse(surf, c, (*P(4, 4), 16 * s, 16 * s))
    pygame.draw.line(surf, c2, P(6, 18), P(17, 7), W(1.6))


def _cards(surf, P, W, s, cx, cy, c, c2):
    pygame.draw.rect(surf, c2, (*P(3, 6), 11 * s, 14 * s), border_radius=W(2))
    pygame.draw.rect(surf, c, (*P(10, 3.5), 11 * s, 14 * s), border_radius=W(2))



def _cloud(surf, P, W, s, cx, cy, c, c2):
    for (x, y, r) in ((7.5, 14, 4.6), (12.5, 10.5, 6.2), (17.2, 13.6, 4.8)):
        pygame.draw.circle(surf, c, P(x, y), int(r * s))
    pygame.draw.rect(surf, c, (*P(5, 13.5), 15 * s, 5.6 * s), border_radius=W(2.8))


def _cloud_up(surf, P, W, s, cx, cy, c, c2):
    _cloud(surf, P, W, s, cx, cy, c, c2)
    pygame.draw.line(surf, c2, P(12, 17.5), P(12, 10.5), W(2.2))
    pygame.draw.polygon(surf, c2, [P(8.6, 12.4), P(15.4, 12.4), P(12, 8.4)])


def _trash(surf, P, W, s, cx, cy, c, c2):
    pygame.draw.rect(surf, c, (*P(4, 5), 16 * s, 2.6 * s), border_radius=W(1))
    pygame.draw.rect(surf, c, (*P(9.5, 2.6), 5 * s, 3 * s), border_radius=W(1))
    pygame.draw.polygon(surf, c, [P(5.5, 8.6), P(18.5, 8.6), P(17.2, 21.5), P(6.8, 21.5)])
    for x in (9.5, 12, 14.5):
        pygame.draw.line(surf, c2, P(x, 11), P(x, 19), W(1.4))


def _swap(surf, P, W, s, cx, cy, c, c2):
    pygame.draw.line(surf, c, P(4, 8), P(17, 8), W(2.4))
    pygame.draw.polygon(surf, c, [P(15.5, 4), P(21, 8), P(15.5, 12)])
    pygame.draw.line(surf, c, P(20, 16), P(7, 16), W(2.4))
    pygame.draw.polygon(surf, c, [P(8.5, 12), P(3, 16), P(8.5, 20)])


_ICONS = {
    "coin": _coin, "star": _star, "gear": _gear, "lock": _lock, "back": _back, "next": _next, "pause": _pause,
    "play": _play, "home": _home, "check": _check, "cross": _cross, "trophy": _trophy, "heart": _heart,
    "bolt": _bolt, "snow": _snow, "brain": _brain, "clock": _clock, "target": _target, "speaker": _speaker,
    "mute": _mute, "music": _music, "globe": _globe, "shirt": _shirt, "user": _user, "flag": _flag,
    "scroll": _scroll, "shield": _shield, "chart": _chart, "download": _download, "refresh": _refresh,
    "pin": _pin, "gift": _gift, "flame": _flame, "sparkle": _sparkle, "plus": _plus, "minus": _minus,
    "info": _info, "question": _question, "wind": _wind, "map": _map, "backspace": _backspace, "eye": _eye,
    "hand": _hand, "palette": _palette, "crown": _crown, "bulb": _lightbulb, "leaf": _leaf, "cards": _cards,
    "cloud": _cloud, "cloud_up": _cloud_up, "trash": _trash, "swap": _swap,
}


# ----------------------------------------------------------------------------- shapes for memory task
MEM_SHAPES = ["star", "circle", "square", "triangle", "diamond", "heart"]
MEM_COLORS = [(255, 196, 40), (66, 150, 245), (76, 201, 120), (240, 110, 110), (170, 110, 245), (255, 140, 190)]


def mem_shape(surf, shape, center, r, color, outline=INK):
    cx, cy = center
    if shape == "star":
        pts = star_points(cx, cy + r * 0.06, r, r * 0.45)
    elif shape == "circle":
        pts = None
        pygame.draw.circle(surf, outline, (int(cx), int(cy)), int(r * 0.86) + 3)
        pygame.draw.circle(surf, color, (int(cx), int(cy)), int(r * 0.86))
        pygame.draw.circle(surf, lighter(color, 0.45), (int(cx - r * 0.3), int(cy - r * 0.3)), max(2, int(r * 0.18)))
        return
    elif shape == "square":
        rr = pygame.Rect(0, 0, r * 1.5, r * 1.5)
        rr.center = (cx, cy)
        pygame.draw.rect(surf, outline, rr.inflate(6, 6), border_radius=int(r * 0.3))
        pygame.draw.rect(surf, color, rr, border_radius=int(r * 0.25))
        pygame.draw.circle(surf, lighter(color, 0.45), (int(rr.x + r * 0.35), int(rr.y + r * 0.35)), max(2, int(r * 0.15)))
        return
    elif shape == "triangle":
        pts = [(cx, cy - r), (cx + r * 0.95, cy + r * 0.72), (cx - r * 0.95, cy + r * 0.72)]
    elif shape == "diamond":
        pts = [(cx, cy - r), (cx + r * 0.8, cy), (cx, cy + r), (cx - r * 0.8, cy)]
    else:
        pts = heart_points(cx, cy, r * 2)
    pygame.draw.polygon(surf, outline, pts, 6)
    pygame.draw.polygon(surf, color, pts)
