"""World map: an illustrated map of the world -> country postcards -> city scenes.

* Continents are drawn from simplified real coastlines (longitude/latitude, rounded for a friendly
  cartoon look) and every one of the 93 cities sits at its real coordinates.
* A travel route links the continents in the order the adventure visits them; the next stop has a
  gently bobbing pin (slow motion only, no flashing).
* Countries are postcards in their flag colours with a landmark stamp; cities show a preview of
  their own scene and what is special to do there ("Ride the bullet train!").
"""
import math

import pygame

from .. import gfx, setpieces, state
from ..app import Scene
from ..art import registry
from ..citybg import CityBackground
from ..config import (W, H, WHITE, INK, GOLD, STAR, GREEN, BLUE, PANEL, GRAY_DARK, CONT_DATA,
                      WORLDS_DATA, STAGE_TIERS, TIER_COLORS)
from ..content import places
from .common import menu_bg, header

MAP_TOP, MAP_H = 90, 624


def proj(lon, lat):
    return ((lon + 170.0) / 360.0 * W, MAP_TOP + (82.0 - lat) / 170.0 * MAP_H)


# simplified coastlines (lon, lat) - several pieces per continent
OUTLINES = {
    4: [[(-166, 66), (-157, 71), (-140, 70), (-125, 70), (-110, 73), (-95, 72), (-82, 70), (-75, 64), (-62, 58),
         (-56, 52), (-65, 45), (-70, 42), (-76, 36), (-81, 31), (-80, 25), (-84, 30), (-90, 29), (-97, 26), (-97, 21),
         (-92, 18), (-88, 16), (-83, 10), (-79, 8), (-84, 8), (-92, 14), (-104, 19), (-111, 25), (-117, 32), (-124, 40),
         (-125, 48), (-133, 55), (-146, 60), (-158, 58), (-165, 61)],
        [(-55, 60), (-44, 60), (-22, 70), (-20, 78), (-40, 83), (-62, 81), (-70, 77), (-58, 70)],
        [(-85, 22), (-80, 23), (-75, 20), (-80, 21)]],
    5: [[(-79, 9), (-72, 12), (-62, 11), (-52, 5), (-49, 0), (-38, -4), (-35, -8), (-39, -15), (-41, -22), (-48, -26),
         (-54, -34), (-58, -38), (-65, -42), (-66, -47), (-69, -52), (-72, -54), (-75, -48), (-73, -40), (-71, -30),
         (-70, -18), (-76, -14), (-81, -5), (-80, 1), (-77, 7)]],
    2: [[(-9, 38), (-9, 43), (-1, 44), (-4, 48), (2, 51), (8, 54), (9, 57), (12, 56), (16, 56), (20, 60), (24, 65),
         (22, 69), (28, 71), (40, 68), (44, 63), (48, 56), (46, 48), (40, 46), (36, 42), (28, 41), (26, 38), (23, 36),
         (21, 40), (16, 38), (18, 41), (12, 44), (8, 44), (3, 43), (-2, 37), (-6, 36)],
        [(-6, 50), (1, 51), (-2, 55), (-3, 58), (-6, 57), (-5, 54), (-10, 53), (-9, 51)],
        [(-24, 64), (-14, 64), (-14, 66), (-22, 66.5)]],
    3: [[(-17, 21), (-16, 28), (-10, 30), (-6, 35), (2, 37), (10, 37), (11, 33), (20, 32), (25, 32), (32, 31), (34, 28),
         (38, 20), (43, 12), (51, 12), (47, 4), (41, -2), (40, -10), (40, -16), (35, -24), (32, -29), (27, -34),
         (20, -35), (17, -29), (13, -20), (12, -12), (13, -5), (9, 1), (9, 4), (4, 6), (-4, 5), (-8, 4), (-13, 8),
         (-17, 14)],
        [(44, -13), (50, -15), (48, -25), (44, -24)]],
    1: [[(27, 40), (36, 37), (36, 32), (35, 29), (44, 13), (52, 16), (59, 22), (57, 26), (51, 26), (48, 30), (56, 27),
         (62, 25), (67, 24), (72, 21), (74, 15), (77, 8), (80, 14), (80, 16), (87, 21), (92, 22), (94, 16), (98, 16),
         (98, 9), (103, 2), (104, 10), (109, 12), (108, 19), (111, 21), (118, 24), (122, 30), (121, 32), (122, 37),
         (119, 39), (125, 40), (129, 35), (130, 42), (140, 48), (142, 52), (140, 58), (152, 59), (163, 60), (163, 66),
         (178, 66), (180, 69), (150, 72), (130, 72), (113, 73), (100, 78), (85, 75), (70, 73), (60, 70), (55, 68),
         (44, 68), (40, 66), (48, 56), (46, 48), (40, 46), (36, 42), (28, 41)],
        [(130, 32), (132, 34), (136, 34), (140, 36), (142, 40), (141, 43), (145, 44), (142, 46), (139, 41), (136, 36),
         (131, 34)],
        [(95, 5), (105, -6), (115, -8), (120, -8), (115, -4), (109, 1), (104, 2), (98, 4)],
        [(109, 1), (113, 4), (118, 6), (119, 1), (116, -3), (111, -2)],
        [(120, 18), (123, 14), (126, 8), (125, 6), (121, 10), (120, 14)]],
    6: [[(114, -22), (116, -20), (122, -17), (126, -14), (130, -12), (136, -12), (137, -16), (140, -17), (142, -11),
         (145, -15), (146, -19), (150, -23), (153, -26), (153, -32), (150, -37), (146, -39), (141, -38), (138, -35),
         (135, -34), (131, -31), (124, -33), (118, -35), (115, -34), (114, -28)],
        [(166, -46), (170, -46), (174, -41), (178, -38), (175, -36), (173, -41), (168, -44)],
        [(141, -3), (147, -6), (151, -10), (146, -9), (141, -9)],
        [(176.5, -17), (179, -16.5), (179.5, -19), (177, -19.5)]],
    7: [[(-190, -72), (-150, -75), (-120, -73), (-90, -72), (-65, -66), (-58, -63), (-60, -70), (-30, -75), (0, -70),
         (30, -69), (60, -67), (90, -66), (120, -66), (150, -69), (170, -72), (200, -72), (200, -95), (-190, -95)]],
}
ANCHOR = {4: (-102, 50), 5: (-60, -14), 2: (14, 51), 3: (20, 6), 1: (96, 48), 6: (134, -26), 7: (5, -79)}   # route
LABEL_AT = {**ANCHOR, 2: (6, 75)}                       # Europe's label sits in the Arctic, not on Europe
LAND = {1: (236, 168, 186), 2: (132, 196, 128), 3: (232, 184, 96), 4: (112, 182, 152), 5: (96, 184, 108),
        6: (240, 176, 98), 7: (236, 244, 255)}
OCEAN = ((46, 122, 200), (30, 86, 168))


def chaikin(pts, it=2):
    for _ in range(it):
        out = []
        n = len(pts)
        for i in range(n):
            p, q = pts[i], pts[(i + 1) % n]
            out.append((0.75 * p[0] + 0.25 * q[0], 0.75 * p[1] + 0.25 * q[1]))
            out.append((0.25 * p[0] + 0.75 * q[0], 0.25 * p[1] + 0.75 * q[1]))
        pts = out
    return pts


_shapes = None


def shapes():
    """{cont: [screen polygon, ...]} (projected + smoothed once)."""
    global _shapes
    if _shapes is None:
        _shapes = {c: [chaikin([proj(lo, la) for lo, la in piece]) for piece in pieces] for c, pieces in OUTLINES.items()}
    return _shapes


def point_in_poly(x, y, poly):
    inside = False
    j = len(poly) - 1
    for i in range(len(poly)):
        xi, yi = poly[i]
        xj, yj = poly[j]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / ((yj - yi) or 1e-9) + xi:
            inside = not inside
        j = i
    return inside


def bezier(p0, p1, bend=0.22, n=28):
    mx, my = (p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    cx, cy = mx - dy * bend, my + dx * bend * 0.4 - abs(dx) * 0.08
    return [((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * cx + t * t * p1[0],
             (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * cy + t * t * p1[1]) for t in (i / n for i in range(n + 1))]


_map_cache = {}


def map_surface(save):
    """The static map (ocean, coastlines, city dots, route) - rebuilt only when progress changes."""
    unlocked = tuple(sorted(int(c) for c in save["unlocked"]))
    done = tuple(sorted(k for k, v in save["stage_stars"].items() if v))
    key = (unlocked, hash(done))
    s = _map_cache.get(key)
    if s is not None:
        return s
    _map_cache.clear()
    s = pygame.Surface((W, H))
    s.blit(gfx.vgrad(W, H, *OCEAN), (0, 0))
    # graticule + gentle wave marks
    for lat in range(-60, 90, 30):
        y = int(proj(0, lat)[1])
        pygame.draw.line(s, (58, 136, 210), (0, y), (W, y), 1)
    for lon in range(-150, 190, 30):
        x = int(proj(lon, 0)[0])
        pygame.draw.line(s, (58, 136, 210), (x, MAP_TOP), (x, H), 1)
    for i in range(40):
        x = (i * 397) % W
        y = MAP_TOP + 20 + (i * 151) % (MAP_H - 60)
        pygame.draw.arc(s, (84, 156, 222), (x, y, 22, 10), 0.3, math.pi - 0.3, 2)
        pygame.draw.arc(s, (84, 156, 222), (x + 18, y, 22, 10), 0.3, math.pi - 0.3, 2)
    shp = shapes()
    order = [7, 4, 5, 3, 1, 2, 6]                     # Europe drawn after Asia (shared border)
    for c in order:
        open_ = c in unlocked
        col = LAND[c] if open_ else (138, 150, 178)
        edge = gfx.darker(col, 0.62)
        for poly in shp[c]:
            pygame.draw.polygon(s, (24, 66, 132), [(x, y + 6) for x, y in poly])
        for poly in shp[c]:
            pygame.draw.polygon(s, col, poly)
            pygame.draw.polygon(s, edge, poly, 3)
            pygame.draw.lines(s, gfx.lighter(col, 0.25), True, [(x, y - 2) for x, y in poly[::3]], 1)
    # route between continents (in the order the adventure visits them)
    anchors = {c: proj(*ANCHOR[c]) for c in ANCHOR}
    for c in range(1, 7):
        pts = bezier(anchors[c], anchors[c + 1])
        done_leg = (c + 1) in unlocked
        for i in range(0, len(pts) - 1, 2):
            pygame.draw.line(s, GOLD if done_leg else (210, 226, 250), pts[i], pts[i + 1], 4 if done_leg else 2)
    # every city at its real place
    for (c, k, st), city in places.CITIES.items():
        if city.get("lat") is None:
            continue
        x, y = proj(city["lon"], city["lat"])
        sk = state.stage_key(c, k, st)
        if save["stage_stars"].get(sk):
            pygame.draw.circle(s, gfx.darker(GOLD, 0.6), (int(x), int(y) + 1), 6)
            pygame.draw.circle(s, GOLD, (int(x), int(y)), 5)
        elif c in unlocked:
            pygame.draw.circle(s, WHITE, (int(x), int(y)), 4)
            pygame.draw.circle(s, gfx.darker(LAND[c], 0.5), (int(x), int(y)), 4, 1)
        else:
            pygame.draw.circle(s, (110, 120, 150), (int(x), int(y)), 3)
    _map_cache[key] = s
    return s


_stamps = {}


def stamp_img(key, size, angle):
    k = (key, size, angle)
    if k not in _stamps:
        img = registry.postcard(key, size, (150, 196, 245), (226, 238, 255))
        _stamps[k] = pygame.transform.rotozoom(img, angle, 1.0)
        if len(_stamps) > 40:
            _stamps.clear()
            _stamps[k] = pygame.transform.rotozoom(img, angle, 1.0)
    return _stamps[k]


_city_thumbs = {}


def city_thumb(c, k, s, w, h):
    key = (c, k, s, w, h)
    if key not in _city_thumbs:
        full = pygame.Surface((W, H))
        CityBackground(c, k, s, {"reduce_motion": True}).draw(full, 260, 0, 0.0)
        img = pygame.transform.smoothscale(full, (w, h))
        mask = pygame.Surface((w, h), pygame.SRCALPHA)
        pygame.draw.rect(mask, (255, 255, 255, 255), (0, 0, w, h), border_radius=18)
        out = pygame.Surface((w, h), pygame.SRCALPHA)
        out.blit(img, (0, 0))
        out.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
        if len(_city_thumbs) > 12:
            _city_thumbs.clear()
        _city_thumbs[key] = out
    return _city_thumbs[key]


class WorldMapScene(Scene):
    music = "lobby"
    cloud_ok = True

    def __init__(self, app, cont=None, country=None):
        super().__init__(app)
        self.cont = cont
        self.country = country
        self.next = state.next_stage(app.save)

    def back(self):
        if self.country is not None:
            self.country = None
        elif self.cont is not None:
            self.cont = None
        else:
            from .lobby import LobbyScene
            self.app.switch(LobbyScene(self.app))

    def draw(self, surf):
        app = self.app
        if self.cont is None:
            surf.blit(map_surface(app.save), (0, 0))
            title = "Choose where to explore"
        else:
            menu_bg(surf, self.t, (40, 110, 180), (90, 190, 170), app.settings.get("reduce_motion"))
            title = CONT_DATA[self.cont]["name"] if self.country is None else WORLDS_DATA[self.cont][self.country]["name"]
        if header(app, surf, title, "globe"):
            app.audio.play("back")
            self.back()
            return
        if self.cont is None:
            self._continents(surf)
        elif self.country is None:
            self._countries(surf)
        else:
            self._cities(surf)

    # ------------------------------------------------------------------ the world
    def _continents(self, surf):
        app, ui, sv = self.app, self.app.ui, self.app.save
        rm = app.settings.get("reduce_motion")
        shp = shapes()
        # next-stop pin at the real city
        nc, nk, ns = self.next
        city = places.city(nc, nk, ns) or {}
        if city.get("lat") is not None:
            px, py = proj(city["lon"], city["lat"])
            bob = 0 if rm else math.sin(self.t * 2.0) * 4
            ring = 0 if rm else (self.t * 22) % 40
            pygame.draw.circle(surf, (255, 236, 160), (int(px), int(py)), int(10 + ring), 2)
            pin = [(px, py - 6 + bob), (px - 13, py - 30 + bob), (px + 13, py - 30 + bob)]
            pygame.draw.circle(surf, gfx.darker(GOLD, 0.6), (int(px), int(py - 33 + bob) + 2), 15)
            pygame.draw.polygon(surf, GOLD, pin)
            pygame.draw.circle(surf, GOLD, (int(px), int(py - 33 + bob)), 15)
            gfx.icon(surf, "star", (int(px), int(py - 33 + bob)), 18, WHITE)
        clicked = None
        for c in sorted(CONT_DATA):
            unlocked = str(c) in sv["unlocked"]
            ax, ay = proj(*LABEL_AT[c])
            d, n, stars = state.continent_progress(sv, c)
            name = CONT_DATA[c]["name"]
            prev = CONT_DATA.get(c - 1, {}).get("name", "")
            sub_w = gfx.measure(f"after {prev}", 20, "bold") + 46 if not unlocked else 0
            tw = max(gfx.measure(name, 26, "title") + 34, sub_w)
            r = pygame.Rect(0, 0, max(tw, 170), 74)
            r.center = (int(ax), int(ay))
            r.clamp_ip(pygame.Rect(8, MAP_TOP + 4, W - 16, H - MAP_TOP - 8))
            hov = ui.hover(r) and unlocked
            is_next = c == nc
            gfx.panel(surf, r, (40, 48, 92) if unlocked else (70, 76, 104), 18,
                      GOLD if is_next else (WHITE if hov else (110, 124, 170)), 3 if is_next else 2)
            if unlocked:
                gfx.text(surf, name, 26, WHITE, (r.centerx, r.y + 22), "center", "title")
                gfx.icon(surf, "star", (r.centerx - 38, r.y + 52), 24, STAR)
                gfx.text(surf, f"{stars}/{n * 3}", 22, WHITE, (r.centerx - 22, r.y + 52), "midleft", "title")
            else:
                gfx.text(surf, name, 25, (200, 206, 230), (r.centerx, r.y + 22), "center", "title")
                sw = gfx.measure(f"after {prev}", 20, "bold")
                gfx.icon(surf, "lock", (r.centerx - sw // 2 - 10, r.y + 52), 20, (200, 206, 230))
                gfx.text(surf, f"after {prev}", 20, (190, 196, 225), (r.centerx - sw // 2 + 4, r.y + 52), "midleft", "bold")
            if ui.clicked(r):
                clicked = (c, unlocked)
        if clicked is None and ui.click_pos is not None and not ui.consumed and ui.active:
            mx, my = ui.click_pos
            for c in (6, 2, 1, 3, 5, 4, 7):
                if any(point_in_poly(mx, my, poly) for poly in shp[c]):
                    ui.consumed = True
                    clicked = (c, str(c) in sv["unlocked"])
                    break
        # quick start: straight to the next stop
        r = pygame.Rect(16, H - 100, 500, 86)
        gfx.panel(surf, r, PANEL, 22, GOLD, 3)
        gfx.icon(surf, "pin", (r.x + 34, r.centery), 34, GOLD)
        nm = city.get("name") or WORLDS_DATA[nc][nk]["cities"][ns]
        gfx.text(surf, "Next stop", 22, (205, 212, 244), (r.x + 64, r.y + 24), "midleft", "bold")
        where = f"{nm}, {WORLDS_DATA[nc][nk]['name']}"
        gfx.text(surf, where, gfx.fit_size(where, 28, 280, "title"), WHITE, (r.x + 64, r.y + 58), "midleft", "title")
        if ui.button(surf, (r.right - 140, r.y + 12, 126, 62), "Go!", GREEN, icon="play", size=30):
            from .play import PlayScene
            app.switch(PlayScene(app, nc, nk, ns))
            return
        if clicked:
            c, unlocked = clicked
            if unlocked:
                app.audio.play("click")
                self.cont = c
            else:
                app.audio.play("denied")
                prev = CONT_DATA.get(c - 1, {}).get("name", "")
                app.toasts.push(f"{CONT_DATA[c]['name']} is still locked", f"Finish {prev} to fly there", "lock", GRAY_DARK, None)

    # ------------------------------------------------------------------ countries as postcards
    def _countries(self, surf):
        app, ui, sv = self.app, self.app.ui, self.app.save
        countries = WORLDS_DATA[self.cont]
        n = len(countries)
        for i, c in enumerate(countries):
            row = i // 3
            n_in_row = min(3, n - row * 3)
            cw, ch = 372, 266
            x0 = (W - (n_in_row * cw + (n_in_row - 1) * 22)) // 2
            r = pygame.Rect(x0 + (i % 3) * (cw + 22), 104 + row * (ch + 22), cw, ch)
            unlocked = i in sv["unlocked"].get(str(self.cont), [])
            held = ui.held(r) and unlocked
            rr = r.move(0, 4 if held else 0)
            self._postcard(surf, rr, i, c, unlocked, (self.next[0], self.next[1]) == (self.cont, i))
            if ui.clicked(r):
                if unlocked:
                    app.audio.play("click")
                    self.country = i
                else:
                    app.audio.play("denied")
                    prev = countries[i - 1]["name"] if i else ""
                    app.toasts.push("Locked", f"Finish the Gold city of {prev} first", "lock", GRAY_DARK, None)

    def _postcard(self, surf, rr, i, c, unlocked, is_next):
        sv = self.app.save
        info = places.country(self.cont, i) or {}
        c1, c2 = info.get("colors", ((200, 60, 60), (40, 80, 170)))
        gfx.shadow(surf, rr, 22, 5, 70)
        pygame.draw.rect(surf, (250, 246, 236), rr, border_radius=22)
        # airmail edge in the flag colours
        band = 10
        clip = surf.get_clip()
        surf.set_clip(rr)
        for k, x in enumerate(range(rr.x - 20, rr.right + 20, 24)):
            col = c1 if k % 2 == 0 else c2
            for y0 in (rr.y, rr.bottom - band):
                pygame.draw.polygon(surf, col, [(x, y0), (x + 12, y0), (x + 22, y0 + band), (x + 10, y0 + band)])
        surf.set_clip(clip)
        pygame.draw.rect(surf, GOLD if is_next else (214, 206, 190), rr, 4 if is_next else 2, border_radius=22)
        first = places.city(self.cont, i, 0) or {}
        lm = first.get("landmark")
        if lm:
            img = stamp_img(lm, 104, -6 if i % 2 else 5)
            surf.blit(img, img.get_rect(center=(rr.right - 70, rr.y + 82)))
        gfx.text(surf, c["name"], gfx.fit_size(c["name"], 32, rr.w - 170, "title"), INK, (rr.x + 22, rr.y + 26), "topleft", "title")
        hello = info.get("hello", "")
        if hello:
            gfx.text(surf, hello, 19, gfx.darker(c1, 0.8) if sum(c1) > 200 else (60, 70, 120), (rr.x + 22, rr.y + 68),
                     "topleft", "bold")
        for s in range(3):
            y = rr.y + 118 + s * 40
            stars = sv["stage_stars"].get(state.stage_key(self.cont, i, s), 0)
            pygame.draw.circle(surf, TIER_COLORS[s], (rr.x + 34, y + 12), 9)
            pygame.draw.circle(surf, gfx.darker(TIER_COLORS[s], 0.6), (rr.x + 34, y + 12), 9, 2)
            name = c["cities"][s]
            gfx.text(surf, name, gfx.fit_size(name, 21, 170, "title"), INK, (rr.x + 52, y + 12), "midleft", "title")
            for k in range(3):
                pygame.draw.polygon(surf, STAR if k < stars else (206, 200, 186),
                                    gfx.star_points(rr.x + 252 + k * 24, y + 12, 10, 4.5))
        if is_next:                                     # a gold sticker on the card's top edge
            tag = pygame.Rect(rr.x + 160, rr.y - 14, 124, 30)
            pygame.draw.rect(surf, gfx.darker(GOLD, 0.6), tag.move(0, 3), border_radius=14)
            pygame.draw.rect(surf, GOLD, tag, border_radius=14)
            gfx.text(surf, "Next stop", 17, INK, tag.center, "center", "title")
        if not unlocked:
            gfx.fill_alpha(surf, rr, (34, 38, 70, 150), 22)
            gfx.icon(surf, "lock", (rr.centerx, rr.centery), 56, (235, 235, 250))

    # ------------------------------------------------------------------ cities: their own scenes
    def _cities(self, surf):
        app, ui, sv = self.app, self.app.ui, self.app.save
        c = WORLDS_DATA[self.cont][self.country]
        for s in range(3):
            r = pygame.Rect(92 + s * 372, 104, 352, 560)
            unlocked = state.is_stage_unlocked(sv, self.cont, self.country, s)
            stars = sv["stage_stars"].get(state.stage_key(self.cont, self.country, s), 0)
            tc = TIER_COLORS[s]
            is_next = self.next == (self.cont, self.country, s)
            gfx.panel(surf, r, PANEL if unlocked else (56, 60, 96), 26, GOLD if is_next else (tc if unlocked else GRAY_DARK), 5)
            th = city_thumb(self.cont, self.country, s, r.w - 24, 186)
            surf.blit(th, (r.x + 12, r.y + 12))
            if not unlocked:
                gfx.fill_alpha(surf, (r.x + 12, r.y + 12, r.w - 24, 186), (20, 22, 50, 150), 18)
                gfx.icon(surf, "lock", (r.centerx, r.y + 105), 60, (220, 220, 240))
            rib = pygame.Rect(r.x + 24, r.y + 24, 112, 34)
            pygame.draw.rect(surf, gfx.darker(tc, 0.6), rib.move(0, 3), border_radius=12)
            pygame.draw.rect(surf, tc, rib, border_radius=12)
            gfx.text(surf, STAGE_TIERS[s], 20, INK, rib.center, "center", "title")
            city = places.city(self.cont, self.country, s) or {}
            name = c["cities"][s]
            gfx.text(surf, name, gfx.fit_size(name, 38, r.w - 30, "title"), WHITE, (r.centerx, r.y + 240), "center",
                     "title", shadow=(0, 0, 0), outline=2)
            tease = setpieces.teaser(self.cont, self.country, city.get("signature"))
            if tease:
                gfx.text(surf, tease, gfx.fit_size(tease, 20, r.w - 36, "bold"), (255, 226, 150), (r.centerx, r.y + 284),
                         "center", "bold")
            for i in range(3):
                pygame.draw.polygon(surf, STAR if i < stars else (40, 44, 80), gfx.star_points(r.centerx - 50 + i * 50, r.y + 340, 20, 9))
            gfx.text(surf, ["Gentle", "Medium", "Tricky"][s], 19, (200, 206, 240), (r.centerx, r.y + 384), "center", "bold")
            fact = city.get("fact", "")
            if fact and unlocked:
                lines = gfx.wrap(fact, 15, r.w - 44)
                if len(lines) > 2:                          # keep clear of the Play button
                    lines = lines[:2]
                    lines[1] = lines[1].rstrip(" .,") + "..."
                for j, ln in enumerate(lines):
                    gfx.text(surf, ln, 15, (190, 198, 230), (r.centerx, r.y + 414 + j * 22), "center", "body")
            if unlocked:
                if ui.button(surf, (r.x + 40, r.bottom - 84, r.w - 80, 64), "Replay" if stars else "Play",
                             GREEN if not stars else BLUE, icon="play", size=28):
                    from .play import PlayScene
                    app.switch(PlayScene(app, self.cont, self.country, s))
            else:
                gfx.text(surf, f"Finish {c['cities'][s - 1]} first", 20, (200, 206, 240), (r.centerx, r.bottom - 52), "center", "bold")
