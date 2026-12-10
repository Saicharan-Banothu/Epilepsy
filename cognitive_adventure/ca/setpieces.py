"""City signature set pieces: every city plays a little differently, and fits its culture.

content/places.py gives each city a `signature`; the level generator inserts that set piece
once or twice per stage:

  ride      Tokyo's train, London's double-decker bus, Melbourne's tram (ride on the roof across
            a road cutting) or a boat across the canal: Venice gondola, Cairo felucca, Bangkok
            longtail boat, Pacific outrigger canoe, Sydney ferry, Antarctic ice floe
  lift      sky lifts, cable cars, a harbour crane, a canal lock, Munich's clockwork gear, a
            safari tree-lift: a lift carries you to a high ledge
  updraft   Delhi's kites and Chiang Mai's lanterns: a warm wind column floats you up
  bouncers  market awnings, Korean neolttwigi see-saw boards, kangaroo springs, plaza fountains
  temple    stone steps up to a shrine gate (torii, paifang, Mesoamerican or Inca style) and down
  rooftops  Paris zinc roofs, Moroccan white terraces, terracotta roofs
  bridge    a long windy bridge: gusts push you BACK (towards solid ground), never off
  dunes     rolling sand dunes
  conveyor  Bengaluru / Shenzhen tech factory belts

Child-safety rules: every piece starts and ends on solid ground, a respawn point is placed at
its start, land rides have a safe road below (no fall), and nothing moves faster than a child
can react to.
"""
import math

import pygame

from . import gfx
from .config import W, H, SW, WHITE, INK
from .zdraw import zd

SIGNATURES = {
    "train_ride": ("ride", "train"), "bus_ride": ("ride", "bus"), "tram_ride": ("ride", "tram"),
    "canal_crossing": ("ride", "boat"), "ice_floes": ("ride", "floe"),
    "sky_lift": ("lift", "cabin"), "cable_car": ("lift", "cablecar"), "safari_lifts": ("lift", "wood"),
    "harbour_cranes": ("lift", "crane"), "canal_locks": ("lift", "lock"), "clock_gears": ("lift", "gear"),
    "lantern_rise": ("updraft", "lantern"), "kite_flight": ("updraft", "kite"),
    "market_awnings": ("bouncers", "awning"), "neolttwigi": ("bouncers", "board"),
    "kangaroo_hop": ("bouncers", "spring"), "fountain_plaza": ("bouncers", "fountain"),
    "temple_steps": ("temple", "stone"), "rooftops": ("rooftops", "roof"), "windy_bridge": ("bridge", "bridge"),
    "dune_run": ("dunes", "sand"), "conveyor_tech": ("conveyor", "belt"),
}
BOATS = {(2, 3): "gondola", (3, 0): "felucca", (1, 4): "longtail", (6, 2): "outrigger", (6, 3): "outrigger",
         (6, 4): "outrigger", (7, 0): "floe"}
SIGN_TEXT = {"train": "Station", "tram": "Tram stop", "bus": "Bus stop"}
# one-line teasers for the world map ("what is special in this city?")
TEASERS = {
    "train_ride": "Ride the train!", "bus_ride": "Hop on the bus!", "tram_ride": "Catch the tram!",
    "canal_crossing": "Cross the water by boat!", "ice_floes": "Float across on the ice!",
    "sky_lift": "Ride the glass lift!", "cable_car": "Ride the cable car!", "safari_lifts": "Climb the safari lookouts!",
    "harbour_cranes": "Ride the harbour cranes!", "canal_locks": "Rise through the canal locks!",
    "clock_gears": "Ride the giant clock gears!", "lantern_rise": "Float up with the lanterns!",
    "kite_flight": "Fly with the kites!", "market_awnings": "Bounce over the market stalls!",
    "neolttwigi": "Jump on the see-saw board!", "kangaroo_hop": "Hop like a kangaroo!",
    "fountain_plaza": "Bounce on the fountains!", "temple_steps": "Climb the temple steps!",
    "rooftops": "Run across the rooftops!", "windy_bridge": "Cross the windy bridge!",
    "dune_run": "Run over the sand dunes!", "conveyor_tech": "Ride the tech conveyor belts!",
}
SPECIAL_TEASERS = {
    ((1, 0), "train_ride"): "Ride the bullet train!", ((1, 1), "train_ride"): "Ride the Mumbai local train!",
    ((2, 0), "bus_ride"): "Ride a red double-decker!", ((3, 2), "bus_ride"): "Hop on a yellow danfo!",
    ((4, 0), "bus_ride"): "Ride the yellow school bus!", ((4, 3), "bus_ride"): "Cruise in a vintage car!",
    ((6, 2), "train_ride"): "Ride the sugar-cane train!", ((6, 0), "tram_ride"): "Catch a Melbourne tram!",
}
BOAT_TEASERS = {"gondola": "Ride a gondola!", "felucca": "Sail a felucca!", "longtail": "Zoom on a longtail boat!",
                "outrigger": "Paddle an outrigger canoe!", "floe": "Float across the ice!", "ferry": "Take the ferry!"}


def teaser(cont, country, sig):
    if sig == "canal_crossing":
        return BOAT_TEASERS.get(BOATS.get((cont, country), "ferry"), TEASERS[sig])
    return SPECIAL_TEASERS.get(((cont, country), sig), TEASERS.get(sig, ""))

LAND = ("train", "tram", "bus")
BAND_TOP, BAND_BOTTOM = 240, 540


def mix(a, b, t):
    return (int(a[0] + (b[0] - a[0]) * t), int(a[1] + (b[1] - a[1]) * t), int(a[2] + (b[2] - a[2]) * t))


# ============================================================================= building
def build(L, sig, x, y):
    kind, skin = SIGNATURES[sig]
    fn = {"ride": _ride, "lift": _lift, "updraft": _updraft, "bouncers": _bouncers, "temple": _temple,
          "rooftops": _rooftops, "bridge": _bridge, "dunes": _dunes, "conveyor": _conveyor}[kind]
    return fn(L, skin, x, y)


def _colors(L):
    cols = L.country_info.get("colors", ((200, 70, 70), (250, 250, 250)))
    return tuple(cols[0]), tuple(cols[1])


def _descend(L, x, y, target):
    """A few steps down, so a rising set piece still ends inside the screen band."""
    from .level import Platform
    while y < target and y + 60 <= BAND_BOTTOM:
        gap = min(L._gap(60) - 10, 100)
        x += gap
        y += 60
        L.platforms.append(Platform(x, y, 160, 900))
        x += 160
    return x, y


def _ride(L, skin, x, y):
    from .level import Platform, Zone
    P = L.platforms
    land = skin in LAND
    vehicle = BOATS.get((L.cont, L.country), "ferry") if skin == "boat" else skin
    gap = L._gap(60)
    P.append(Platform(x + gap, y, 220, 900, skin="station" if land else "pier"))
    x0 = x + gap + 220
    L.safe_points.append((x0 - 130, y - 60))
    span = 560 + min(160, L.diff * 14)
    pw = 230 if land else 190
    speed = 1.5 + L.diff * 0.06
    name = L.city.get("name", "")
    if land:
        depth = 150     # a road / rail cutting: falling off is safe, a step leads back up
        P.append(Platform(x0, y + depth, span, 900, skin="road" if skin == "bus" else "rails"))
        P.append(Platform(x0, y + depth - 74, 90, 24, skin="steps"))
        L.decor.append({"kind": "sign", "x": x0 - 70, "y": y, "text": f"{name} {SIGN_TEXT[skin]}"})
    else:
        L.zones.append(Zone(x0, y + 50, span, H + 400, "water"))
        L.decor.append({"kind": "water", "x": x0 - 8, "y": y + 44, "w": span + 16, "ice": vehicle == "floe"})
        L.decor.append({"kind": "sign", "x": x0 - 70, "y": y, "text": f"{name} Pier" if vehicle != "floe" else "Ice camp"})
    # the vehicle is added after the cutting so it is drawn in front of the road
    ride = Platform(x0, y, pw, 30, "moving", rng_x=span - pw, speed=speed, skin=vehicle, dwell=80)
    ride.place = (L.cont, L.country)
    P.append(ride)
    L._coins_arc(x0 + 60, x0 + span - 60, y - 20, 5, 70)
    P.append(Platform(x0 + span, y, 240, 900, skin="station" if land else "pier"))
    return x0 + span + 240, y


def _lift(L, skin, x, y):
    from .level import Platform, Coin
    P = L.platforms
    rise = 200 + min(60, L.diff * 6)       # higher than a jump (128 px): the lift is the way up
    x, y = _descend(L, x, y, BAND_TOP + rise)
    rise = min(rise, y - BAND_TOP)
    gap = L._gap(60)
    P.append(Platform(x + gap, y, 240, 900))
    xs = x + gap + 240
    L.safe_points.append((xs - 120, y - 60))
    shaft = 140
    P.append(Platform(xs, y + 80, shaft, 900, skin="pit"))         # shallow dip: easy to climb out
    P.append(Platform(xs, y, shaft, 26, "lift", rng_y=rise, speed=1.35, skin=skin, dwell=80))
    P.append(Platform(xs + shaft, y - rise, 300, 900))
    L.decor.append({"kind": "rig", "skin": skin, "x": xs, "y": y, "w": shaft, "rise": rise})
    for j in range(3):
        L.coins.append(Coin(xs + shaft / 2, y - 70 - j * 60))
    return xs + shaft + 300, y - rise


def _updraft(L, skin, x, y):
    from .level import Platform, Zone, Coin
    P = L.platforms
    rise = 230
    x, y = _descend(L, x, y, BAND_TOP + rise)
    rise = min(rise, y - BAND_TOP)
    gap = L._gap(60)
    P.append(Platform(x + gap, y, 220, 900))
    xs = x + gap + 220
    L.safe_points.append((xs - 110, y - 60))
    zw = 170
    P.append(Platform(xs, y, zw, 900, skin="plaza"))                # solid ground under the wind
    L.zones.append(Zone(xs, y - rise - 50, zw, rise + 50, "updraft", skin=skin))
    P.append(Platform(xs + zw, y - rise, 300, 900))
    for j in range(4):
        L.coins.append(Coin(xs + zw / 2, y - 60 - j * 55))
    return xs + zw + 300, y - rise


def _bouncers(L, skin, x, y):
    from .level import Platform
    P, rng = L.platforms, L.rng
    if y - 170 < BAND_TOP:
        x, y = _descend(L, x, y, BAND_TOP + 340)
    n = 2 if y - 340 >= BAND_TOP else 1
    gap = L._gap(40)
    base = Platform(x + gap, y, 220, 900)
    P.append(base)
    L.safe_points.append((base.rect.x + 30, y - 60))
    pad_x = base.rect.x + 80
    P.append(Platform(pad_x, y - 18, 84, 18, "bounce", skin=skin))
    if skin == "awning":
        L.decor.append({"kind": "stall", "x": pad_x, "y": y, "w": 84})
    right = base.rect.right
    for i in range(n):
        hx = right + 60
        ny = y - rng.randint(130, 165)
        w = 320 if i < n - 1 else 240
        P.append(Platform(hx, ny, w, 900))
        L._coins_arc(pad_x + 40, hx + 60, ny + 20, 4, 120)
        if i < n - 1:
            pad_x = hx + w - 130
            P.append(Platform(pad_x, ny - 18, 84, 18, "bounce", skin=skin))
            if skin == "awning":
                L.decor.append({"kind": "stall", "x": pad_x, "y": ny, "w": 84})
        right, y = hx + w, ny
    return right, y


def _temple(L, skin, x, y):
    from .level import Platform, Coin
    P = L.platforms
    up = y - 195 >= BAND_TOP
    L.safe_points.append((x + 60, y - 60))
    steps = 3 if up else 0
    for i in range(steps):
        gap = min(L._gap(60) - 20, 110)
        x += gap
        y -= 65
        P.append(Platform(x, y, 150, 900, skin="stone"))
        L.coins.append(Coin(x + 75, y - 50))
        x += 150
    gap = L._gap(60)
    top = Platform(x + gap, y, 360, 900, skin="stone")
    P.append(top)
    L.decor.append({"kind": "shrine", "x": top.rect.centerx, "y": y, "cont": L.cont, "country": L.country})
    L._coins_arc(top.rect.x + 40, top.rect.right - 40, y, 4, 30)
    x = top.rect.right
    for i in range(steps):
        gap = L._gap(60) - 10
        x += gap
        y += 65
        P.append(Platform(x, y, 150, 900, skin="stone"))
        x += 150
    return x, y


def _rooftops(L, skin, x, y):
    from .level import Platform, Coin
    P, rng = L.platforms, L.rng
    L.safe_points.append((x + 40, y - 60))
    for i in range(4):
        gap = L._gap(70)
        ny = int(gfx.clamp(y + rng.choice([-50, -30, 0, 30, 45]), BAND_TOP + 20, BAND_BOTTOM - 20))
        w = rng.randint(170, 230)
        roof = Platform(x + gap, ny, w, 900, skin="roof")
        roof.place = (L.cont, L.country)
        P.append(roof)
        L.coins.append(Coin(x + gap + w / 2, ny - 60))
        x, y = x + gap + w, ny
    return x, y


def _bridge(L, skin, x, y):
    from .level import Platform, Zone
    P = L.platforms
    gap = L._gap(60)
    P.append(Platform(x + gap, y, 200, 900))
    xb = x + gap + 200
    L.safe_points.append((xb - 100, y - 60))
    bw = 640
    P.append(Platform(xb, y, bw, 22, skin="bridge"))
    L.zones.append(Zone(xb + 30, y - 220, bw - 30, 220, "gust", skin="wind"))
    if L.city.get("water"):
        L.zones.append(Zone(xb, y + 150, bw, H + 400, "water"))
        L.decor.append({"kind": "water", "x": xb - 8, "y": y + 140, "w": bw + 16, "ice": L.cont == 7})
    L.decor.append({"kind": "windsock", "x": xb + 20, "y": y})
    L.decor.append({"kind": "windsock", "x": xb + bw - 20, "y": y})
    L._coins_arc(xb + 60, xb + bw - 60, y, 6, 20)
    P.append(Platform(xb + bw, y, 220, 900))
    return xb + bw + 220, y


def _dunes(L, skin, x, y):
    from .level import Platform, Coin
    P, rng = L.platforms, L.rng
    L.safe_points.append((x + 40, y - 60))
    for i in range(5):
        gap = L._gap(50) - 10
        ny = int(gfx.clamp(y + rng.choice([-40, -25, 25, 40]), BAND_TOP + 20, BAND_BOTTOM - 20))
        w = rng.randint(190, 260)
        P.append(Platform(x + gap, ny, w, 900, skin="sand"))
        if i % 2 == 0:
            L.coins.append(Coin(x + gap + w / 2, ny - 70))
        x, y = x + gap + w, ny
    return x, y


def _conveyor(L, skin, x, y):
    from .level import Platform
    P = L.platforms
    gap = L._gap(50)
    P.append(Platform(x + gap, y, 160, 900))
    x = x + gap + 160
    L.safe_points.append((x - 80, y - 60))
    for belt in (2.0, -1.2, 2.4):                # touching belts: a backwards belt only slows you
        P.append(Platform(x, y, 260, 900, "conveyor", skin="belt", belt=belt))
        x += 260
    P.append(Platform(x + 120, y - 150, 52, 52, "box"))
    P.append(Platform(x, y, 200, 900))
    return x + 200, y


# ============================================================================= drawing: platforms
_surf_cache = {}


def _cached(key, w, h, painter):
    s = _surf_cache.get(key)
    if s is None:
        s = pygame.Surface((w, h), pygame.SRCALPHA)
        painter(s, w, h)
        if pygame.display.get_surface() is not None:
            s = s.convert_alpha()
        if len(_surf_cache) > 160:
            _surf_cache.clear()
        _surf_cache[key] = s
    return s


def _ground_skin(skin, w, h, scheme, cols):
    """Static skins for solid ground pieces (top band + body), cached per size."""
    hh = min(h, 420)

    def paint(s, w, hh):
        body, top = scheme
        if skin == "station":
            pygame.draw.rect(s, (176, 178, 190), (0, 0, w, hh), border_top_left_radius=8, border_top_right_radius=8)
            pygame.draw.rect(s, (214, 216, 226), (0, 0, w, 16), border_top_left_radius=8, border_top_right_radius=8)
            pygame.draw.rect(s, (250, 208, 40), (0, 16, w, 6))
            for yy in range(40, hh, 34):
                pygame.draw.line(s, (156, 158, 170), (0, yy), (w, yy), 2)
        elif skin == "pier":
            pygame.draw.rect(s, (130, 92, 60), (0, 0, w, 22))
            for xx in range(0, w, 26):
                pygame.draw.line(s, (100, 70, 46), (xx, 0), (xx, 22), 2)
            pygame.draw.rect(s, (170, 124, 84), (0, 0, w, 6))
            for xx in range(12, w, 70):
                pygame.draw.rect(s, (96, 66, 44), (xx, 22, 16, hh - 22))
        elif skin in ("stone", "plaza", "steps", "pit"):
            base = {"stone": (178, 170, 156), "plaza": (210, 196, 172), "steps": (178, 170, 156),
                    "pit": (112, 100, 92)}[skin]
            pygame.draw.rect(s, base, (0, 0, w, hh), border_top_left_radius=6, border_top_right_radius=6)
            for row, yy in enumerate(range(0, hh, 26)):
                pygame.draw.line(s, gfx.darker(base, 0.82), (0, yy), (w, yy), 2)
                off = 0 if row % 2 == 0 else 22
                for xx in range(off, w, 44):
                    pygame.draw.line(s, gfx.darker(base, 0.82), (xx, yy), (xx, yy + 26), 2)
            pygame.draw.rect(s, gfx.lighter(base, 0.3), (0, 0, w, 5), border_top_left_radius=6, border_top_right_radius=6)
        elif skin == "roof":
            style, tile, wall = cols
            pygame.draw.rect(s, wall, (0, 24, w, hh - 24))
            for yy in range(50, hh, 70):
                for xx in range(18, w - 30, 56):
                    pygame.draw.rect(s, (90, 110, 150), (xx, yy, 24, 34), border_radius=4)
                    pygame.draw.rect(s, (210, 230, 250), (xx + 3, yy + 3, 18, 12), border_radius=2)
            pygame.draw.rect(s, tile, (0, 0, w, 26), border_top_left_radius=6, border_top_right_radius=6)
            if style == "zinc":
                for xx in range(0, w, 16):
                    pygame.draw.line(s, gfx.darker(tile, 0.8), (xx, 0), (xx, 26), 2)
            elif style == "terracotta":
                for yy in (8, 17):
                    for xx in range(0, w, 14):
                        pygame.draw.arc(s, gfx.darker(tile, 0.75), (xx, yy - 6, 14, 12), math.pi, 2 * math.pi, 2)
            else:
                pygame.draw.rect(s, (40, 110, 200), (0, 22, w, 5))
            pygame.draw.rect(s, gfx.lighter(tile, 0.3), (0, 0, w, 4))
        elif skin == "sand":
            pygame.draw.rect(s, (232, 198, 138), (0, 10, w, hh - 10))
            pygame.draw.ellipse(s, (240, 210, 150), (-20, 0, w + 40, 40))
            for i in range(6):
                yy = 30 + i * 22
                pygame.draw.arc(s, (214, 176, 116), (10 + (i * 37) % 60, yy, w - 40, 26), 0.3, 2.8, 2)
        elif skin == "road":
            pygame.draw.rect(s, (74, 76, 88), (0, 0, w, hh))
            for xx in range(10, w, 60):
                pygame.draw.rect(s, (240, 240, 240), (xx, 10, 30, 5))
        elif skin == "rails":
            pygame.draw.rect(s, (120, 110, 104), (0, 0, w, hh))
            for xx in range(4, w, 22):
                pygame.draw.rect(s, (96, 70, 50), (xx, 2, 12, 12))
            pygame.draw.line(s, (200, 204, 214), (0, 4), (w, 4), 3)
            pygame.draw.line(s, (200, 204, 214), (0, 12), (w, 12), 3)
        else:
            return False
        return True

    return _cached((skin, w, hh, scheme, cols), w, hh, paint)


def _roof_cols(L_cont, L_country):
    if (L_cont, L_country) == (2, 1):
        return ("zinc", (104, 120, 146), (236, 226, 206))
    if (L_cont, L_country) == (3, 4):
        return ("flat", (246, 244, 238), (240, 236, 226))
    return ("terracotta", (196, 98, 64), (236, 214, 180))


def draw_platform(surf, p, x, y, scheme):
    skin = p.skin
    t = pygame.time.get_ticks() / 1000.0
    if p.kind == "moving":
        _draw_vehicle(surf, p, x, y, t)
        return True
    if p.kind == "lift":
        _draw_lift(surf, p, x, y, t)
        return True
    if p.kind == "bounce":
        _draw_pad(surf, p, x, y, t)
        return True
    if skin == "bridge":
        _draw_bridge(surf, p, x, y)
        return True
    if skin == "belt":
        _draw_belt(surf, p, x, y, t)
        return True
    if skin not in GROUND_SKINS:
        return False
    cols = _roof_cols(*getattr(p, "place", (0, 0))) if skin == "roof" else None
    s = _ground_skin(skin, p.rect.w, p.rect.h, scheme, cols)
    zd.blit(surf, s, (x, y), ("skin", skin, p.rect.w, min(p.rect.h, 420), scheme, cols))
    if skin == "roof":
        cx = x + p.rect.w * 0.7
        zd.rect(surf, (150, 90, 70), (cx, y - 30, 22, 34))
        zd.rect(surf, (120, 70, 56), (cx - 3, y - 34, 28, 8))
    return True


# ---------------------------------------------------------------------------- vehicles
GROUND_SKINS = {"station", "pier", "stone", "plaza", "steps", "pit", "roof", "sand", "road", "rails"}
VEHICLE_COLS = {"train": (226, 70, 60), "tram": (40, 150, 110), "bus": (206, 30, 40)}
# iconic local vehicles: (body, stripe, window rows, shape)
VEHICLE_STYLE = {
    ((1, 0), "train"): ((246, 246, 250), (30, 90, 200), 1, "bullet"),      # Shinkansen
    ((1, 1), "train"): ((150, 44, 44), (244, 204, 90), 1, "train"),        # Mumbai local
    ((2, 0), "train"): ((52, 64, 140), (250, 210, 0), 1, "train"),         # British rail
    ((6, 2), "train"): ((40, 120, 70), (250, 210, 60), 1, "train"),        # Fiji sugar-cane train
    ((2, 0), "bus"): ((206, 24, 36), (250, 250, 250), 2, "bus"),           # London double-decker
    ((3, 2), "bus"): ((250, 200, 30), (30, 30, 30), 1, "danfo"),           # Lagos danfo minibus
    ((4, 0), "bus"): ((250, 196, 20), (30, 30, 30), 1, "bus"),             # yellow school bus
    ((4, 3), "bus"): ((90, 200, 196), (250, 250, 250), 1, "classic"),      # Havana vintage car
    ((6, 0), "tram"): ((40, 120, 80), (236, 196, 80), 1, "tram"),          # Melbourne W-class tram
}


def _wheel(surf, c, r, a, col=(50, 52, 62)):
    zd.circle(surf, col, c, r)
    zd.circle(surf, (170, 172, 184), c, r // 2)
    zd.line(surf, col, (c[0] + math.cos(a) * r * 0.5, c[1] + math.sin(a) * r * 0.5),
                     (c[0] - math.cos(a) * r * 0.5, c[1] - math.sin(a) * r * 0.5), 2)


def _draw_vehicle(surf, p, x, y, t):
    v = p.skin
    w = p.rect.w
    if v in LAND:
        place = getattr(p, "place", None)
        body_col, stripe, rows, shape = VEHICLE_STYLE.get((place, v), (VEHICLE_COLS[v], WHITE, 2 if v == "bus" else 1, v))
        depth = 150 - 14
        body = pygame.Rect(x, y, w, depth)
        if shape == "classic":                     # 1950s car: the roof is the platform
            body = pygame.Rect(x, y + 40, w, depth - 40)
            zd.rect(surf, body_col, (x + 30, y, w - 60, 50), border_top_left_radius=26, border_top_right_radius=26)
            zd.rect(surf, (200, 230, 250), (x + 44, y + 12, w - 88, 26), border_radius=8)
        zd.rect(surf, gfx.darker(body_col, 0.7), body.move(0, 4), border_radius=18)
        zd.rect(surf, body_col, body, border_radius=18)
        if shape == "bullet":                      # streamlined nose pointing the way you travel
            zd.polygon(surf, body_col, [(x + w - 4, y + 6), (x + w + 34, y + depth - 30), (x + w - 4, y + depth - 8)])
            zd.polygon(surf, (40, 60, 90), [(x + w + 2, y + 24), (x + w + 18, y + 54), (x + w + 2, y + 54)])
        if shape != "classic":
            for r in range(rows):
                wy = y + 26 + r * 50
                for xx in range(x + 16, x + w - 30, 42):
                    zd.rect(surf, (200, 230, 250), (xx, wy, 32, 28), border_radius=6)
                    zd.line(surf, WHITE, (xx + 5, wy + 5), (xx + 12, wy + 5), 2)
        if shape == "danfo":
            for yy in (y + 66, y + 82):
                zd.rect(surf, stripe, (x, yy, w, 6))
        elif shape in ("train", "bullet", "tram"):
            zd.rect(surf, stripe, (x, y + 62 + (10 if rows == 1 else 0), w + (20 if shape == "bullet" else 0), 8))
        elif shape == "classic":
            zd.line(surf, stripe, (x + 6, y + 70), (x + w - 6, y + 70), 4)
            zd.circle(surf, (255, 240, 180), (x + w - 10, y + 82), 8)
        if shape != "classic":
            zd.rect(surf, gfx.lighter(body_col, 0.35), (x + 6, y, w - 12, 10), border_radius=6)   # roof
            zd.rect(surf, (60, 64, 80), (x + 6, y, w - 12, 4), border_radius=2)
        for wx in (x + 40, x + w - 40):
            _wheel(surf, (wx, y + depth), 16, p.px / 16.0)        # wheels turn as the vehicle moves
        return
    # boats & floes: hull below the deck, sitting in the water (gentle bob of the drawing only)
    bob = math.sin(t * 2.2 + p.x0 * 0.01) * 2
    yy = y + bob
    if v == "floe":
        pts = [(x - 6, yy + 6), (x + 20, yy - 2), (x + w - 24, yy - 1), (x + w + 6, yy + 6), (x + w - 10, yy + 34),
               (x + 14, yy + 34)]
        zd.polygon(surf, (150, 196, 236), [(a, b + 8) for a, b in pts])
        zd.polygon(surf, (236, 246, 255), pts)
        zd.line(surf, WHITE, (x + 14, yy + 3), (x + w - 30, yy + 3), 3)
        return
    hull = {"gondola": (34, 34, 44), "felucca": (150, 100, 60), "longtail": (176, 120, 70),
            "outrigger": (140, 90, 56), "ferry": (240, 240, 244)}.get(v, (240, 240, 244))
    stripe = {"ferry": (40, 120, 200), "gondola": (210, 170, 60), "longtail": (220, 60, 90)}.get(v, (230, 200, 120))
    deck = pygame.Rect(x, yy, w, 10)
    pts = [(x - 14, yy), (x + w + 14, yy), (x + w - 18, yy + 40), (x + 18, yy + 40)]
    if v == "gondola":
        pts = [(x - 26, yy - 14), (x + 6, yy), (x + w - 6, yy), (x + w + 26, yy - 14), (x + w - 16, yy + 32), (x + 16, yy + 32)]
    zd.polygon(surf, hull, pts)
    zd.line(surf, stripe, (x - 4, yy + 12), (x + w + 4, yy + 12), 5)
    zd.rect(surf, (196, 150, 100), deck, border_radius=4)
    if v == "felucca":                      # the triangular Nile sail (behind the player)
        mx = x + w * 0.62
        zd.line(surf, (110, 80, 50), (mx, yy), (mx, yy - 150), 4)
        zd.polygon(surf, (250, 246, 236), [(mx - 4, yy - 146), (mx - 4, yy - 12), (x + 10, yy - 18)])
    elif v == "longtail":
        zd.line(surf, (60, 60, 70), (x + w, yy + 10), (x + w + 40, yy + 30), 4)
        for i, c in enumerate(((255, 120, 160), (255, 210, 80), (120, 200, 255))):
            zd.circle(surf, c, (int(x + 16 + i * 8), int(yy - 6)), 5)
    elif v == "outrigger":
        zd.line(surf, (110, 76, 50), (x + 30, yy + 4), (x + 30, yy + 52), 3)
        zd.ellipse(surf, (120, 84, 56), (x + 10, yy + 46, w - 20, 10))
    elif v == "ferry":
        zd.rect(surf, (250, 250, 252), (x + w - 70, yy - 40, 54, 40), border_radius=6)
        zd.rect(surf, (120, 180, 230), (x + w - 64, yy - 32, 42, 14), border_radius=3)


# ---------------------------------------------------------------------------- lifts
def _draw_lift(surf, p, x, y, t):
    v = p.skin
    w = p.rect.w
    if v == "gear":
        cx, cy = x + w / 2, y + w / 2 + 6
        r = w / 2 + 4
        a0 = t * 0.6
        pts = []
        for i in range(32):
            a = a0 + i * math.pi / 16
            rr = r + (10 if i % 4 < 2 else 0)
            pts.append((cx + math.cos(a) * rr, cy + math.sin(a) * rr))
        zd.polygon(surf, (176, 140, 60), pts)
        zd.circle(surf, (210, 176, 90), (int(cx), int(cy)), int(r - 14))
        zd.circle(surf, (120, 92, 40), (int(cx), int(cy)), 14)
        zd.rect(surf, (226, 196, 120), (x, y, w, 12), border_radius=4)
        return
    if v == "lock":
        hh = p.y0 + 80 - p.rect.y - 14
        if hh > 0:
            zd.fill_alpha(surf, (x, y + 14, w, hh), (60, 140, 210, 190))
        pts = [(x - 6, y), (x + w + 6, y), (x + w - 10, y + 22), (x + 10, y + 22)]
        zd.polygon(surf, (230, 90, 60), pts)
        zd.rect(surf, (196, 150, 100), (x, y, w, 8), border_radius=3)
        return
    cable_top = -40
    if v in ("cablecar", "crane", "wood"):
        zd.line(surf, (70, 70, 80), (x + w // 2, cable_top), (x + w // 2, y - 86 if v == "cablecar" else y), 3)
    if v == "cablecar":
        col = (230, 70, 60)
        cab = pygame.Rect(x + 4, y - 86, w - 8, 86)
        zd.rect(surf, col, (cab.x, cab.y, cab.w, 18), border_radius=8)
        zd.rect(surf, col, (cab.x, cab.y, 8, cab.h))
        zd.rect(surf, col, (cab.right - 8, cab.y, 8, cab.h))
        zd.rect(surf, (60, 60, 70), (x + w // 2 - 10, y - 72, 20, 10))
    elif v == "crane":
        for xx in range(x + 4, x + w - 4, 18):
            zd.line(surf, (140, 100, 60), (xx, y + 2), (xx, y + 24), 2)
        zd.line(surf, (70, 70, 80), (x + 10, y), (x + w // 2, y - 30), 2)
        zd.line(surf, (70, 70, 80), (x + w - 10, y), (x + w // 2, y - 30), 2)
        zd.circle(surf, (230, 180, 40), (x + w // 2, y - 30), 6)
    elif v == "wood":
        zd.line(surf, (120, 90, 60), (x + 8, y), (x + w // 2, y - 40), 2)
        zd.line(surf, (120, 90, 60), (x + w - 8, y), (x + w // 2, y - 40), 2)
    elif v == "cabin":
        zd.fill_alpha(surf, pygame.Rect(x + 4, y - 90, w - 8, 90), (170, 220, 255, 70), 10)
        zd.rect(surf, (200, 210, 230), (x + 4, y - 90, w - 8, 90), 3, border_radius=10)
    body = {"cablecar": (200, 60, 50), "crane": (176, 124, 70), "wood": (150, 110, 70), "cabin": (180, 190, 210)}.get(v, (200, 160, 90))
    zd.rect(surf, gfx.darker(body, 0.7), (x, y + 4, w, p.rect.h), border_radius=6)
    zd.rect(surf, body, (x, y, w, p.rect.h - 4), border_radius=6)
    zd.rect(surf, gfx.lighter(body, 0.35), (x + 4, y + 2, w - 8, 4), border_radius=2)


# ---------------------------------------------------------------------------- bounce pads
def _draw_pad(surf, p, x, y, t):
    v = p.skin
    w = p.rect.w
    squash = p.bump / 10.0
    if v == "awning":
        c1 = (226, 70, 70)
        top = y + 4 * squash
        for i in range(0, w, 14):
            col = c1 if (i // 14) % 2 == 0 else (250, 246, 236)
            zd.polygon(surf, col, [(x + i, top), (x + i + 14, top), (x + i + 16, top + 18), (x + i + 2, top + 18)])
        for i in range(0, w + 2, 14):
            zd.circle(surf, c1, (x + i + 2, int(top + 19)), 6)
    elif v == "board":
        tilt = 10 - 20 * squash
        zd.polygon(surf, (110, 90, 70), [(x + w // 2 - 14, y + 18), (x + w // 2 + 14, y + 18), (x + w // 2, y + 4)])
        zd.line(surf, (196, 120, 60), (x - 30, y + 6 + tilt), (x + w + 30, y + 6 - tilt), 10)
        zd.line(surf, (226, 160, 90), (x - 30, y + 3 + tilt), (x + w + 30, y + 3 - tilt), 3)
    elif v == "fountain":
        zd.ellipse(surf, (190, 186, 176), (x - 8, y + 2, w + 16, 22))
        zd.ellipse(surf, (110, 180, 230), (x, y + 4, w, 12))
        jet = 20 + 120 * squash + math.sin(t * 6) * 3
        for i, dx in enumerate((-10, 0, 10)):
            zd.line(surf, (190, 230, 255), (x + w // 2 + dx, y + 6), (x + w // 2 + dx * 2, y + 6 - jet * (1 - abs(dx) / 30)), 4)
    else:   # spring
        for i in range(4):
            yy = y + 4 + i * 4 + 2 * squash
            zd.line(surf, (130, 136, 150), (x + 10, yy), (x + w - 10, yy + 2), 3)
        zd.rect(surf, (240, 140, 60), (x, y - 2 + 3 * squash, w, 8), border_radius=4)
        zd.ellipse(surf, (200, 100, 40), (x + w // 2 - 14, y - 2 + 3 * squash, 12, 6))
        zd.ellipse(surf, (200, 100, 40), (x + w // 2 + 2, y - 2 + 3 * squash, 12, 6))


def _draw_bridge(surf, p, x, y):
    w = p.rect.w
    zd.rect(surf, (120, 90, 64), (x, y, w, p.rect.h))
    for xx in range(x, x + w, 20):
        zd.line(surf, (90, 66, 46), (xx, y), (xx, y + p.rect.h), 2)
    zd.rect(surf, (160, 124, 88), (x, y, w, 5))
    for xx in range(x + 10, x + w, 60):
        zd.line(surf, (110, 80, 56), (xx, y), (xx, y - 34), 4)
    zd.line(surf, (150, 116, 80), (x, y - 30), (x + w, y - 30), 3)
    zd.line(surf, (150, 116, 80), (x, y - 16), (x + w, y - 16), 2)


def _draw_belt(surf, p, x, y, t):
    w = p.rect.w
    zd.rect(surf, (92, 98, 116), (x, y, w, min(p.rect.h, 420)))
    zd.rect(surf, (52, 56, 70), (x, y, w, 22), border_radius=6)
    off = (t * p.belt * 60) % 30
    col = (250, 200, 60) if p.belt > 0 else (120, 200, 250)
    for i in range(-1, w // 30 + 2):
        cx = x + i * 30 + off
        if x + 4 < cx < x + w - 14:
            d = 1 if p.belt > 0 else -1
            zd.lines(surf, col, False, [(cx - 5 * d, y + 5), (cx + 4 * d, y + 11), (cx - 5 * d, y + 17)], 3)
    for xx in range(x + 12, x + w, 40):
        zd.circle(surf, (150, 156, 170), (xx, y + 34), 9)
        zd.circle(surf, (70, 74, 90), (xx, y + 34), 3)


# ============================================================================= drawing: decor & zones
def draw_back(surf, L, cx, cy, t):
    """Set-piece props and wind/water effects, drawn behind the platforms."""
    for d in L.decor:
        x, y = d["x"] - cx, d["y"] - cy
        if x < -700 or x > zd.view_w + 400:
            continue
        k = d["kind"]
        if k == "water":
            _water(surf, x, y, d["w"], t, d.get("ice"))
        elif k == "sign":
            _sign(surf, x, y, d["text"])
        elif k == "shrine":
            _shrine(surf, x, y, d["cont"], d["country"])
        elif k == "stall":
            _stall(surf, x, y, d["w"])
        elif k == "rig":
            _rig(surf, x, y, d)
        elif k == "windsock":
            _windsock(surf, x, y, t, L, d["x"])
    for z in L.zones:
        r = z.rect.move(-cx, -cy)
        if r.right < -50 or r.x > zd.view_w + 50:
            continue
        if z.kind == "updraft":
            _updraft_fx(surf, r, t, z.skin)
        elif z.kind == "gust" and z.active:
            _gust_fx(surf, r, t)


def _water_body(w, ice):
    def paint(s, w_, h_):
        top = (90, 170, 230) if not ice else (120, 180, 230)
        deep = (40, 100, 180) if not ice else (70, 120, 190)
        for yy in range(0, h_, 6):
            c = mix(top, deep, min(1.0, yy / 300))
            pygame.draw.rect(s, c + (225,), (0, yy, w_, 6))
    return _cached(("water", int(w), ice), int(w), H + 40, paint)


def _water(surf, x, y, w, t, ice=False):
    if y > zd.view_h:
        return
    zd.blit(surf, _water_body(w, ice), (int(x), int(y)), ("water", int(w), ice))
    for i in range(5):
        yy = int(y + 10 + i * 22)
        off = (t * 18 + i * 37) % 60
        for xx in range(int(x) - 60 + int(off), int(x + w), 60):
            if x < xx < x + w - 24:
                zd.line(surf, (200, 230, 255), (xx, yy), (xx + 22, yy), 2)
    zd.line(surf, (220, 240, 255), (x, y), (x + w, y), 3)


def _sign(surf, x, y, text):
    zd.line(surf, (90, 90, 100), (x, y), (x, y - 120), 5)
    tw = max(90, gfx.measure(text, 18, "title") + 24)
    r = pygame.Rect(0, 0, tw, 34)
    r.midbottom = (x, y - 116)
    zd.rect(surf, (30, 90, 170), r, border_radius=8)
    zd.rect(surf, WHITE, r, 2, border_radius=8)
    zd.text(surf, text, 18, WHITE, r.center, "center", "title")


def _shrine(surf, x, y, cont, country):
    if (cont, country) == (1, 0):                  # Japanese torii
        red = (226, 64, 40)
        zd.rect(surf, red, (x - 80, y - 170, 16, 170))
        zd.rect(surf, red, (x + 64, y - 170, 16, 170))
        zd.rect(surf, red, (x - 100, y - 150, 200, 14))
        zd.polygon(surf, (40, 34, 36), [(x - 122, y - 190), (x + 122, y - 190), (x + 110, y - 172), (x - 110, y - 172)])
        for lx in (x - 140, x + 140):              # stone lanterns
            zd.rect(surf, (170, 166, 156), (lx - 8, y - 40, 16, 40))
            zd.rect(surf, (190, 186, 176), (lx - 18, y - 62, 36, 24), border_radius=4)
            zd.rect(surf, (255, 220, 140), (lx - 8, y - 56, 16, 12))
            zd.polygon(surf, (150, 146, 138), [(lx - 24, y - 62), (lx + 24, y - 62), (lx, y - 80)])
    elif cont == 1:                                 # Chinese paifang gate
        red, roof = (200, 40, 40), (40, 120, 100)
        for px in (x - 90, x + 74):
            zd.rect(surf, red, (px, y - 160, 16, 160))
        zd.rect(surf, (250, 200, 60), (x - 100, y - 150, 200, 26))
        zd.polygon(surf, roof, [(x - 130, y - 160), (x + 130, y - 160), (x + 100, y - 186), (x - 100, y - 186)])
        zd.line(surf, roof, (x - 136, y - 156), (x - 120, y - 170), 4)
        zd.line(surf, roof, (x + 136, y - 156), (x + 120, y - 170), 4)
    elif (cont, country) == (5, 4):                 # Inca stone wall with a trapezoid doorway
        stone = (150, 140, 124)
        zd.rect(surf, stone, (x - 140, y - 130, 280, 130))
        for i in range(5):
            zd.line(surf, gfx.darker(stone, 0.8), (x - 140, y - 26 * i), (x + 140, y - 26 * i), 2)
        zd.polygon(surf, (70, 60, 56), [(x - 30, y), (x + 30, y), (x + 20, y - 100), (x - 20, y - 100)])
    elif cont in (4, 5):                            # Mesoamerican stepped shrine
        stone = (196, 180, 150)
        for i in range(4):
            ww = 280 - i * 50
            zd.rect(surf, gfx.darker(stone, 1 - i * 0.05), (x - ww // 2, y - 36 * (i + 1), ww, 36))
        zd.rect(surf, (90, 70, 60), (x - 18, y - 170, 36, 26))
        for xx in range(x - 130, x + 130, 26):
            zd.rect(surf, (170, 60, 50), (xx, y - 20, 14, 6))
    else:                                           # stone arch with the country's flags
        stone = (206, 196, 176)
        zd.rect(surf, stone, (x - 110, y - 160, 220, 160), border_top_left_radius=90, border_top_right_radius=90)
        zd.rect(surf, (70, 64, 60), (x - 46, y - 110, 92, 110), border_top_left_radius=46, border_top_right_radius=46)
        zd.circle(surf, (230, 200, 120), (x, y - 160), 10)


def _stall(surf, x, y, w):
    zd.rect(surf, (150, 104, 66), (x + 2, y - 18, 8, 18))
    zd.rect(surf, (150, 104, 66), (x + w - 10, y - 18, 8, 18))
    zd.rect(surf, (186, 136, 90), (x - 6, y - 6, w + 12, 8), border_radius=3)
    for i, c in enumerate(((255, 160, 40), (230, 60, 60), (120, 200, 80), (255, 220, 60))):
        zd.circle(surf, c, (int(x + 12 + i * (w - 24) / 3), int(y - 10)), 6)


def _rig(surf, x, y, d):
    skin, w, rise = d["skin"], d["w"], d["rise"]
    top = y - rise
    if skin == "crane":                             # yellow harbour crane over the ledge
        mx = x + w + 120
        zd.rect(surf, (230, 180, 40), (mx - 10, top - 260, 20, 260))
        zd.rect(surf, (230, 180, 40), (x - 40, top - 270, mx - x + 120, 14))
        for xx in range(int(x - 40), int(mx + 80), 24):
            zd.line(surf, (200, 150, 30), (xx, top - 270), (xx + 12, top - 256), 2)
        zd.rect(surf, (60, 64, 80), (mx - 30, top - 300, 60, 32), border_radius=4)
    elif skin == "cabin":                           # glass elevator rails up the tower
        for xx in (x - 6, x + w + 2):
            zd.line(surf, (170, 180, 200), (xx, y + 80), (xx, top - 130), 4)
    elif skin == "lock":                            # canal lock walls
        for xx in (x - 14, x + w):
            zd.rect(surf, (150, 146, 140), (xx, top + 10, 14, rise + 70))
    elif skin == "gear":                            # clock face behind the gear
        c = (int(x + w / 2), int(top - 120))
        zd.circle(surf, (236, 226, 196), c, 70)
        zd.circle(surf, (120, 90, 50), c, 70, 6)
        for i in range(12):
            a = i * math.pi / 6
            zd.line(surf, (90, 70, 40), (c[0] + math.cos(a) * 56, c[1] + math.sin(a) * 56),
                             (c[0] + math.cos(a) * 64, c[1] + math.sin(a) * 64), 3)
        zd.line(surf, INK, c, (c[0], c[1] - 46), 5)
        zd.line(surf, INK, c, (c[0] + 34, c[1]), 5)
    elif skin == "cablecar":                        # pylon at the top
        px = x + w + 60
        zd.polygon(surf, (120, 124, 140), [(px - 20, top), (px + 20, top), (px + 6, top - 200), (px - 6, top - 200)])
        zd.rect(surf, (90, 94, 110), (px - 40, top - 206, 80, 10))


def _windsock(surf, x, y, t, L, wx):
    gust = any(z.kind == "gust" and z.active and z.rect.x - 80 <= wx <= z.rect.right + 80 for z in L.zones)
    zd.line(surf, (110, 110, 120), (x, y), (x, y - 110), 4)
    sway = math.sin(t * 3) * 3
    if gust:          # straight out, pointing back (that is where the wind pushes you)
        pts = [(x, y - 110), (x - 60, y - 104 + sway), (x - 60, y - 92 + sway), (x, y - 96)]
    else:
        pts = [(x, y - 110), (x - 14, y - 80 + sway), (x - 4, y - 78 + sway), (x, y - 96)]
    zd.polygon(surf, (250, 120, 50), pts)
    zd.line(surf, WHITE, pts[0], pts[3], 3)


def _updraft_fx(surf, r, t, skin):
    for i in range(7):
        yy = r.bottom - ((t * 160 + i * 61) % r.h)
        xx = r.x + 16 + (i * 23) % max(1, r.w - 32) + math.sin(t * 2 + i) * 6
        zd.line(surf, (255, 255, 255), (xx, yy), (xx, yy + 18), 2)
    if skin == "lantern":
        for i in range(3):
            yy = r.bottom - ((t * 40 + i * 90) % r.h)
            xx = r.centerx + math.sin(t + i * 2) * 30
            zd.glow(surf, (xx, yy), 26, (255, 170, 80), 0.6)
            body = pygame.Rect(0, 0, 18, 24)
            body.center = (int(xx), int(yy))
            zd.rect(surf, (255, 140, 60), body, border_radius=6)
            zd.rect(surf, (255, 226, 150), body.inflate(-8, -10), border_radius=3)
    else:   # kite flying above the column on a string
        kx, ky = r.centerx + 40 + math.sin(t * 0.9) * 16, r.y - 40 + math.sin(t * 1.3) * 8
        zd.line(surf, (240, 240, 240), (r.centerx, r.bottom - 4), (kx, ky + 20), 1)
        pts = [(kx, ky - 22), (kx + 16, ky), (kx, ky + 24), (kx - 16, ky)]
        zd.polygon(surf, (255, 120, 40), pts)
        zd.polygon(surf, (40, 150, 70), [pts[0], pts[1], (kx, ky)])


def _gust_fx(surf, r, t):
    for i in range(8):
        xx = r.right - ((t * 260 + i * 97) % r.w)
        yy = r.y + 30 + (i * 31) % max(1, r.h - 40)
        zd.line(surf, (255, 255, 255), (xx, yy), (xx + 34, yy), 2)
