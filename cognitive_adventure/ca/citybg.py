"""City backgrounds: each of the 93 cities gets its own parallax scene, built from
content/places.py (its real landmarks, time of day, water front and weather).

    sky   three-stop gradient + sun / moon / stars / aurora   static: nothing flashes or pulses
    far   hazy mountains and skylines                         parallax 0.12
    mid   the city's signature landmarks in colour + water    parallax 0.28
    near  local trees, boats and the front hills              parallax 0.45
    weather particles (petals, leaves, snow, sand, drizzle, kites, lanterns, birds), slow and sparse

Each layer is painted ONCE when the city is entered (about 7 ms on a desktop, well under a
second in the browser), cropped to its visible rows and RLE-encoded so a frame is just a few
cheap blits. Only the two most recent cities stay cached.
"""
import math
import random

import pygame

from . import gfx
from .art import registry
from .art.landmarks_a import skyline
from .art.pen import Pen
from .config import W, H, SW, OX, CONT_DATA
from .content import places
from .world import TILE, THEME_NEAR, _hills, _height_at, _cloud_sprite, _iceberg

# top, middle, horizon
SKIES = {
    "day": ((84, 158, 236), (148, 198, 248), (212, 234, 255)),
    "golden": ((92, 138, 212), (236, 184, 150), (255, 220, 158)),
    "sunset": ((72, 64, 146), (226, 112, 128), (255, 192, 124)),
    "dusk": ((32, 42, 100), (116, 86, 156), (232, 148, 150)),
    "night": ((10, 16, 46), (24, 34, 82), (58, 68, 126)),
    "overcast": ((134, 148, 170), (168, 180, 196), (206, 212, 222)),
    "polar": ((108, 162, 224), (168, 204, 242), (230, 240, 255)),
    "aurora": ((8, 16, 44), (18, 38, 84), (38, 74, 118)),
}
CLOUD_TINT = {"day": (255, 255, 255), "golden": (255, 228, 205), "sunset": (255, 206, 196), "dusk": (190, 160, 196),
              "overcast": (226, 230, 238), "polar": (245, 250, 255)}
CLOUD_COUNT = {"day": 6, "golden": 5, "sunset": 4, "dusk": 3, "overcast": 10, "polar": 4}
URBAN_STYLE = {"skyline_jp": "modern", "skyline_in": "warm", "skyline_modern": "modern", "skyline_cn": "modern",
               "skyline_th": "warm", "skyline_uk": "brick", "skyline_de": "warm", "skyline_eg": "warm",
               "skyline_sa": "modern", "skyline_ng": "modern", "skyline_ke": "modern", "skyline_ma": "white",
               "skyline_fr": "white"}
WEATHER_N = {"petals": 14, "jacaranda": 16, "leaves": 11, "snow": 34, "sand": 18, "drizzle": 38, "kites": 4,
             "lanterns": 9}
PETAL_COLS = {"petals": [(255, 190, 210), (255, 214, 228)], "jacaranda": [(176, 140, 230), (200, 170, 245)],
              "leaves": [(236, 140, 60), (214, 90, 50), (240, 196, 80), (150, 170, 70)]}


def mix(a, b, t):
    return (int(a[0] + (b[0] - a[0]) * t), int(a[1] + (b[1] - a[1]) * t), int(a[2] + (b[2] - a[2]) * t))


def _grad(w, h, top, bot):
    """Vertical gradient without touching gfx's global cache (one-off sizes would pile up)."""
    col = pygame.Surface((1, max(1, h)))
    for y in range(h):
        col.set_at((0, y), mix(top, bot, y / max(1, h - 1)))
    return pygame.transform.scale(col, (w, max(1, h)))


def info_for(c, k, s):
    info = places.city(c, k, s)
    if info:
        return info
    return {"name": "Explorer Camp", "landmark": "hills_green", "scene": ["hills_green"], "sky": "day",
            "weather": "none", "water": False}


# ----------------------------------------------------------------------------- sky
def _paint_sky(kind, seed):
    top, mid, bot = SKIES.get(kind, SKIES["day"])
    s = pygame.Surface((SW, H))              # full screen width (wide phones), sun/moon kept centred
    split = int(H * 0.55)
    s.blit(_grad(SW, split, top, mid), (0, 0))
    s.blit(_grad(SW, H - split, mid, bot), (0, split))
    ox = OX
    rng = random.Random(seed)
    if kind in ("night", "aurora", "dusk"):
        n, ymax = {"night": 110, "aurora": 130, "dusk": 36}[kind], {"night": 0.62, "aurora": 0.6, "dusk": 0.32}[kind]
        for _ in range(n):
            x, y = rng.randrange(SW), rng.randrange(int(H * ymax))
            b = rng.randint(140, 255)
            if rng.random() < 0.12:
                pygame.draw.circle(s, (b, b, 255), (x, y), 2)
            else:
                s.set_at((x, y), (b, b, min(255, b + 12)))
    if kind == "aurora":
        band = pygame.Surface((SW, H), pygame.SRCALPHA)
        for i, col in enumerate(((110, 255, 190, 46), (90, 220, 255, 38), (190, 140, 255, 30))):
            pts = [(x, 110 + i * 46 + math.sin(x / 170 + i * 1.7) * 34 + math.sin(x / 61 + i) * 8)
                   for x in range(-40, SW + 41, 40)]
            pygame.draw.lines(band, col, False, pts, 40 - i * 6)
            pygame.draw.lines(band, col, False, [(x, y - 18) for x, y in pts], 14)
        s.blit(band, (0, 0))
    if kind in ("night", "aurora", "dusk"):
        mx, my = (1060 + ox, 104) if kind != "dusk" else (1010 + ox, 120)
        gfx.glow(s, (mx, my), 90, (120, 130, 180), 0.45)
        pygame.draw.circle(s, (240, 240, 226), (mx, my), 32)
        if kind == "dusk":                       # crescent
            pygame.draw.circle(s, mix(top, mid, 0.25), (mx + 14, my - 8), 30)
        else:
            for dx, dy, r in ((-10, -6, 6), (8, 8, 5), (12, -10, 3)):
                pygame.draw.circle(s, (218, 218, 206), (mx + dx, my + dy), r)
    elif kind == "day":
        gfx.glow(s, (1040 + ox, 118), 170, (255, 236, 190), 0.5)
        pygame.draw.circle(s, (255, 248, 214), (1040 + ox, 118), 44)
    elif kind == "golden":
        gfx.glow(s, (980 + ox, 250), 220, (255, 200, 120), 0.55)
        pygame.draw.circle(s, (255, 236, 180), (980 + ox, 250), 52)
    elif kind == "sunset":
        gfx.glow(s, (900 + ox, 420), 280, (255, 160, 100), 0.6)
        pygame.draw.circle(s, (255, 214, 150), (900 + ox, 420), 72)
        for i in range(4):                       # thin warm cloud streaks
            y = 300 + i * 34
            pygame.draw.ellipse(s, mix(mid, (255, 200, 170), 0.35), (140 + ox + i * 210, y, 380 - i * 40, 10))
    elif kind == "polar":
        gfx.glow(s, (300 + ox, 330), 190, (255, 244, 220), 0.45)
        pygame.draw.circle(s, (255, 250, 236), (300 + ox, 330), 40)
    elif kind == "overcast":
        gfx.glow(s, (820 + ox, 150), 260, (240, 240, 245), 0.25)
    return s


# ----------------------------------------------------------------------------- layers
def _fit(key, max_w, max_h):
    e = registry.get(key)
    if not e:
        return None, 0, 0
    _, w, h = e
    sc = min(max_w / w, max_h / h)
    return sc, w * sc, h * sc


def _paint_far(c, info, horizon, seed):
    s = pygame.Surface((TILE, H), pygame.SRCALPHA)
    cd = CONT_DATA[c]
    fars = [k for k in info["scene"] if registry.layer_of(k) == "far"]
    mountains = [k for k in fars if not k.startswith("skyline")]
    skylines = [k for k in fars if k.startswith("skyline")]
    base = int(H * 0.69)
    # mountains stand behind the hills (the hills hide their feet)
    for i, key in enumerate(mountains[:2]):
        sc, w, h = _fit(key, 1000, 270 if i == 0 else 200)
        if sc:
            x = 820 if i == 0 else 250
            registry.draw(s, key, x, base + 8, sc, haze=horizon, haze_amt=0.5)
    pts = _hills(s, mix(cd["far"], horizon, 0.45), H * 0.64, 46, 2, seed)
    for key in skylines[:1]:
        for j, x in enumerate((400, 1200)):
            sc, w, h = _fit(key, 780, 230 - 40 * j)
            if sc:
                registry.draw(s, key, x, base, sc, haze=horizon, haze_amt=0.42 + 0.08 * j, flip=j == 1)
    ridge = [(p[0], p[1] + 2) for p in pts[1:-1]]
    pygame.draw.lines(s, mix(cd["far"], horizon, 0.25), False, ridge, 2)
    return s


def _paint_mid(c, info, horizon, seed):
    s = pygame.Surface((TILE, H), pygame.SRCALPHA)
    base = int(H * 0.80)
    rng = random.Random(seed)
    mids = [k for k in info["scene"] if registry.layer_of(k) == "mid"]
    main = info.get("landmark")
    if main and registry.layer_of(main) == "mid":
        if main in mids:
            mids.remove(main)
        mids.insert(0, main)
    urban = next((URBAN_STYLE[k] for k in info["scene"] if k in URBAN_STYLE), None)
    if urban:                                    # low town in front of the far skyline
        for j, x in enumerate((400, 1200)):
            skyline(Pen(s, x, base + 4, 1.0, haze=horizon, haze_amt=0.38), urban, 780, seed + j, 36, 110)
    if info.get("water"):
        water_top = base - 4
        top_col = mix(horizon, (40, 118, 186), 0.55)
        s.blit(_grad(TILE, H - water_top, top_col, mix(top_col, (16, 54, 110), 0.7)), (0, water_top))
        for _ in range(70):
            y = rng.randint(water_top + 6, H - 10)
            x = rng.randint(0, TILE)
            ln = rng.randint(14, 60)
            pygame.draw.line(s, mix(top_col, (255, 255, 255), 0.35), (x, y), (x + ln, y), 2)
    n = len(mids)
    if n:
        slot = TILE / n
        for i, key in enumerate(mids):
            max_h = 330 if i == 0 else 250
            sc, w, h = _fit(key, slot - 60, max_h)
            if not sc:
                continue
            x = slot * (i + 0.5) + (rng.uniform(-30, 30) if n > 1 else 0)
            registry.draw(s, key, x, base, sc, haze=horizon, haze_amt=0.12)
    return s


def _paint_near(c, info, horizon, seed):
    s = pygame.Surface((TILE, H), pygame.SRCALPHA)
    cd = CONT_DATA[c]
    rng = random.Random(seed)
    water = info.get("water")
    col = cd["hill"]
    pts = _hills(s, col, H * (0.9 if water else 0.83), 22 if water else 42, 3, seed)
    nears = [k for k in info["scene"] if registry.layer_of(k) == "near"]
    x = 70
    i = 0
    while x < TILE - 70:
        y = _height_at(pts, x) + 6
        if nears:
            key = nears[i % len(nears)]
            sc, w, h = _fit(key, 300, rng.uniform(120, 170))
            if sc:
                registry.draw(s, key, x, y, sc, flip=rng.random() < 0.5)
            x += max(200, int(w) + rng.randint(80, 220))
        else:
            fn, tcol = THEME_NEAR[cd["theme"]]
            fn(s, x, y, tcol, rng.uniform(0.35, 0.5) if fn is _iceberg else rng.uniform(0.8, 1.15))
            x += rng.randint(150, 300)
        i += 1
    ridge = [(p[0], p[1] + 3) for p in pts[1:-1]]
    pygame.draw.lines(s, gfx.lighter(col, 0.25), False, ridge, 3)
    return s


def _crop(full, top):
    """Keep rows top..H (the painters never draw above `top`; a fixed crop avoids the slow
    get_bounding_rect scan). Transparent runs cost almost nothing once RLE-encoded."""
    img = full.subsurface((0, top, TILE, H - top)).copy()
    try:
        img.set_alpha(255, pygame.RLEACCEL)
    except pygame.error:
        pass
    return img, top


_cache = {}
FAR_TOP = int(H * 0.69) - 290      # tallest mountain (270) above its base
MID_TOP = int(H * 0.80) - 345      # main landmark is at most 330 tall
NEAR_TOP = int(H * 0.83) - 42 - 190


def city_layers(c, k, s):
    key = (c, k, s)
    if key in _cache:
        return _cache[key]
    if len(_cache) >= 2:
        _cache.clear()
    info = info_for(c, k, s)
    seed = c * 1000 + k * 100 + s * 7
    kind = info.get("sky", "day")
    horizon = SKIES.get(kind, SKIES["day"])[2]
    sky = _paint_sky(kind, seed)
    if pygame.display.get_surface() is not None:
        sky = sky.convert()
    layers = {"sky": sky, "far": _crop(_paint_far(c, info, horizon, seed), FAR_TOP),
              "mid": _crop(_paint_mid(c, info, horizon, seed + 1), MID_TOP),
              "near": _crop(_paint_near(c, info, horizon, seed + 2), NEAR_TOP)}
    _cache[key] = layers
    return layers


_tint_cache = {}


def _cloud(seed, tint):
    key = (seed, tint)
    spr = _tint_cache.get(key)
    if spr is None:
        spr = _cloud_sprite(seed).copy()
        if tint != (255, 255, 255):
            spr.fill(tint + (255,), special_flags=pygame.BLEND_RGBA_MULT)
        _tint_cache[key] = spr
    return spr


# ----------------------------------------------------------------------------- background object
class CityBackground:
    """Drop-in replacement for world.Background with a per-city scene."""

    def __init__(self, cont, country, stage, settings):
        self.cont, self.country, self.stage = cont, country, stage
        self.settings = settings
        self.info = info_for(cont, country, stage)
        self.kind = self.info.get("sky", "day")
        self.weather = self.info.get("weather", "none")
        self.water = bool(self.info.get("water"))
        L = city_layers(cont, country, stage)
        self.sky = L["sky"]
        self.far, self.far_y = L["far"]
        self.mid, self.mid_y = L["mid"]
        self.near, self.near_y = L["near"]
        rng = random.Random(cont * 31 + country * 7 + stage)
        self.tint = CLOUD_TINT.get(self.kind)
        n = CLOUD_COUNT.get(self.kind, 0)
        self.clouds = [[rng.uniform(0, W * 2), rng.uniform(30, 230 if self.kind != "overcast" else 260),
                        rng.randint(0, 9999), rng.uniform(0.08, 0.3)] for _ in range(n)]
        self.kite_cols = [places.country(cont, country)["colors"][i % 2] if places.country(cont, country) else (240, 80, 80)
                          for i in range(4)]

    def draw(self, surf, cam_x, cam_y=0, t=0.0, live=True):
        """live=False: only what stands still (menus compose that once, then add draw_live())."""
        surf.blit(self.sky, (0, 0))
        sw = surf.get_width()
        oy = int(-cam_y * 0.05)
        if self.tint:
            for c in self.clouds:
                spr = _cloud(c[2], self.tint)
                x = (c[0] - cam_x * c[3] + t * 8 * c[3]) % (sw + 400) - 300
                surf.blit(spr, (x, c[1] + oy * 0.5))
        if self.weather == "kites" and live:
            self._kites(surf, cam_x, t, sw)
        for layer, f, y in ((self.far, 0.12, self.far_y + oy), (self.mid, 0.28, self.mid_y + int(oy * 1.5)),
                            (self.near, 0.45, self.near_y + oy * 2)):
            if layer is None:
                continue
            x = -int(cam_x * f) % TILE
            surf.blit(layer, (x - TILE, y))
            surf.blit(layer, (x, y))
            while x + TILE < sw:
                x += TILE
                surf.blit(layer, (x, y))
        if self.settings.get("reduce_motion") or not live:
            return
        if self.water:
            self._shimmer(surf, cam_x, oy, t, sw)
        self._weather(surf, t, sw)

    def draw_live(self, surf, t, tint=None):
        """Just the moving touches (kites, water shimmer, petals/snow/lanterns, birds) over a still
        backdrop; tint(colour, y) shades them like the picture underneath."""
        if self.settings.get("reduce_motion"):
            return
        sw = surf.get_width()
        if self.weather == "kites":
            self._kites(surf, 0, t, sw, tint)
        if self.water:
            self._shimmer(surf, 0, 0, t, sw, tint)
        self._weather(surf, t, sw, tint)

    # ------------------------------------------------------------------ ambient motion (slow, no flashing)
    def _shimmer(self, surf, cam_x, oy, t, sw=W, tint=None):
        top = int(H * 0.80) - 4 + int(oy * 1.5)
        for i in range(9 * sw // W):
            ph = i * 211.7
            x = (ph * 3 - cam_x * 0.28 - t * 14) % (sw + 120) - 60
            y = top + 12 + (i * 23) % 70
            w = 24 + (i * 13) % 40
            pygame.draw.line(surf, tint((236, 246, 255), y) if tint else (236, 246, 255), (x, y), (x + w, y), 2)

    def _kites(self, surf, cam_x, t, sw=W, tint=None):
        for i in range(4):
            x = (180 + i * 300 - cam_x * 0.06) % (sw + 200) - 100
            y = 120 + (i % 2) * 70 + math.sin(t * 0.9 + i * 1.3) * 12
            sz = 18 + (i % 3) * 4
            a, b = self.kite_cols[i], (255, 255, 255) if i % 2 else (255, 214, 80)
            tc = (250, 250, 250)
            if tint:
                a, b, tc = tint(a, y), tint(b, y), tint(tc, y)
            pts = [(x, y - sz), (x + sz * 0.7, y), (x, y + sz * 1.1), (x - sz * 0.7, y)]
            pygame.draw.polygon(surf, a, pts)
            pygame.draw.polygon(surf, b, [pts[0], pts[1], (x, y)])
            tail = [(x + math.sin(t * 1.4 + i + j * 0.8) * 6, y + sz * 1.1 + j * 12) for j in range(5)]
            pygame.draw.lines(surf, tc, False, tail, 1)
            for tx, ty in tail[1::2]:
                pygame.draw.polygon(surf, b, [(tx - 4, ty - 3), (tx + 4, ty + 3), (tx + 4, ty - 3), (tx - 4, ty + 3)])

    def _weather(self, surf, t, sw=W, tint=None):
        w = self.weather
        if w == "none" or w == "kites":
            if self.kind in ("day", "golden", "polar"):
                self._birds(surf, t, sw, tint)
            return
        tc = tint or (lambda col, y: col)
        n = WEATHER_N.get(w, 0) * sw // W
        for i in range(n):
            ph = i * 97.3
            if w in ("petals", "jacaranda", "leaves"):
                x = (ph * 13 + t * (20 + i % 5 * 6)) % (sw + 40) - 20
                y = (ph * 7 + t * (26 + i % 3 * 9)) % (H + 40) - 20
                x += math.sin(t * 1.3 + i) * 14
                a = t * (1.2 + i % 3 * 0.4) + i
                col = tc(PETAL_COLS[w][i % len(PETAL_COLS[w])], y)
                L = 6 if w != "leaves" else 8
                ca, sa = math.cos(a), math.sin(a)
                pts = [(x + ca * L, y + sa * L), (x - sa * 3, y + ca * 3), (x - ca * L, y - sa * L), (x + sa * 3, y - ca * 3)]
                pygame.draw.polygon(surf, col, pts)
            elif w == "snow":
                x = (ph * 13 + t * (8 + i % 4 * 4)) % (sw + 20) - 10 + math.sin(t * 0.8 + i) * 10
                y = (ph * 7 + t * (34 + i % 3 * 14)) % (H + 20) - 10
                pygame.draw.circle(surf, tc((255, 255, 255), y), (int(x), int(y)), 2 + i % 2)
            elif w == "sand":
                x = (ph * 13 + t * (150 + i % 4 * 30)) % (sw + 80) - 40
                y = 360 + (ph * 7) % 320 + math.sin(t * 2 + i) * 6
                pygame.draw.line(surf, tc((236, 206, 150), y), (x, y), (x + 10 + i % 3 * 4, y - 1), 2)
            elif w == "drizzle":
                x = (ph * 13 - t * 60) % (sw + 40) - 20
                y = (ph * 7 + t * 380) % (H + 40) - 20
                pygame.draw.line(surf, tc((206, 216, 236), y), (x, y), (x - 3, y + 13), 1)
            elif w == "lanterns":
                x = (ph * 13 - t * 6 + math.sin(t * 0.7 + i) * 10) % (sw + 80) - 40
                y = H + 40 - (ph * 7 + t * (14 + i % 3 * 5)) % (H + 120)
                gfx.glow(surf, (x, y), 24, tc((255, 170, 80), y), 0.55)
                body = pygame.Rect(0, 0, 12, 16)
                body.center = (int(x), int(y))
                pygame.draw.rect(surf, tc((255, 150, 70), y), body, border_radius=4)
                pygame.draw.rect(surf, tc((255, 224, 150), y), body.inflate(-6, -8), border_radius=2)

    def _birds(self, surf, t, sw=W, tint=None):
        for i in range(3):
            x = (i * 410 + t * (22 + i * 5)) % (sw + 200) - 100
            y = 140 + i * 38 + math.sin(t * 0.6 + i) * 10
            flap = math.sin(t * 5 + i * 2) * 5
            col = tint((60, 66, 90), y) if tint else (60, 66, 90)
            pygame.draw.lines(surf, col, False, [(x - 10, y - flap), (x, y + 2), (x + 10, y - flap)], 2)
