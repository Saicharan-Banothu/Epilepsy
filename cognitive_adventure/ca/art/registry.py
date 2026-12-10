"""Landmark registry: lookup, layer classification, drawing helpers and cached icons."""
import functools

import pygame

from .pen import Pen
from .landmarks_a import REGISTRY_A, skyline
from .landmarks_b import REGISTRY_B, hill


def _skyline(style, seed, hmin, hmax):
    def f(p):
        skyline(p, style, 760, seed, hmin, hmax)
    return (f, 760, hmax + 40)


def _hills(pts, col):
    def f(p):
        hill(p, pts, col)
    return (f, 760, max(y for _, y in pts) + 10)


GENERIC = {
    "skyline_jp": _skyline("modern", 3, 80, 240), "skyline_in": _skyline("warm", 5, 60, 180),
    "skyline_modern": _skyline("modern", 9, 90, 260), "skyline_cn": _skyline("modern", 13, 100, 280),
    "skyline_th": _skyline("warm", 17, 70, 200), "skyline_uk": _skyline("brick", 19, 60, 170),
    "skyline_de": _skyline("warm", 23, 60, 170), "skyline_eg": _skyline("warm", 29, 50, 150),
    "skyline_sa": _skyline("modern", 37, 60, 200), "skyline_ng": _skyline("modern", 43, 70, 220),
    "skyline_ke": _skyline("modern", 47, 70, 210), "skyline_ma": _skyline("white", 53, 40, 120),
    "hills_green": _hills([(-380, 40), (-240, 120), (-100, 90), (40, 150), (200, 110), (380, 50)], (100, 150, 100)),
    "haze_hills": _hills([(-380, 30), (-200, 70), (0, 50), (200, 80), (380, 40)], (190, 170, 150)),
    "hills_sa": _hills([(-380, 40), (-220, 100), (-60, 80), (100, 120), (260, 90), (380, 50)], (130, 150, 100)),
}
ALIASES = {
    "suva_harbour": "colonial_suva", "huon_gulf": "lae_port", "hollywood_sign": "hollywood_hills",
}

LANDMARKS = {}
LANDMARKS.update(REGISTRY_A)
LANDMARKS.update(REGISTRY_B)
LANDMARKS.update(GENERIC)

FAR_PREFIX = ("skyline_", "hills_", "mountain", "alps", "andes", "sierra", "atlas", "dunes", "sahel", "cerrado",
              "jungle", "volcanoes", "haze_", "ice_mountains", "rainforest", "highlands", "great_wall", "fuji",
              "volcano_cone", "coffee_hills")
NEAR_KEYS = {"cherry", "palm", "neem", "rain_tree", "willow", "cypress", "orange_tree", "jacaranda", "savanna_trees",
             "tinajones", "dye_pits", "cane_fields", "gardens", "penguins", "felucca", "dhow", "longtail_boats",
             "tram_stop", "cloud_gate", "gato_rio", "round_houses", "inca_wall", "sphinx", "funicular"}


def resolve(key):
    return ALIASES.get(key, key)


def get(key):
    return LANDMARKS.get(resolve(key))


def layer_of(key):
    k = resolve(key)
    if k in NEAR_KEYS:
        return "near"
    if k.startswith(FAR_PREFIX):
        return "far"
    return "mid"


def draw(surf, key, cx, ground_y, scale=1.0, mono=None, haze=None, haze_amt=0.0, flip=False):
    entry = get(key)
    if entry is None:
        return False
    fn, w, h = entry
    fn(Pen(surf, cx, ground_y, scale, mono, haze, haze_amt, flip))
    return True


@functools.lru_cache(maxsize=256)
def icon(key, size, frame=False):
    """Landmark fitted into a size x size transparent tile (postcards, exercises, map pins)."""
    entry = get(key)
    s = pygame.Surface((size, size), pygame.SRCALPHA)
    if entry is None:
        pygame.draw.circle(s, (200, 200, 220), (size // 2, size // 2), size // 3)
        return s
    fn, w, h = entry
    pad = size * 0.08
    sc = min((size - 2 * pad) / w, (size - 2 * pad) / h)
    fn(Pen(s, size / 2, size - pad - (size - 2 * pad - h * sc) / 2, sc))
    return s


def postcard(key, size, col_top=(130, 180, 240), col_bot=(220, 236, 255)):
    """Postage-stamp style card with the landmark (souvenir stamps, map, rewards)."""
    from .. import gfx
    card = pygame.Surface((size, size), pygame.SRCALPHA)
    r = card.get_rect()
    pygame.draw.rect(card, (250, 248, 240), r, border_radius=size // 10)
    inner = r.inflate(-size * 0.16, -size * 0.16)
    card.blit(gfx.vgrad(inner.w, inner.h, col_top, col_bot), inner.topleft)
    ic = icon(key, int(inner.w))
    card.blit(ic, inner.topleft)
    # perforated stamp edge
    for i in range(0, size, max(6, size // 12)):
        for (x, y) in ((i, 0), (i, size), (0, i), (size, i)):
            pygame.draw.circle(card, (0, 0, 0, 0), (x, y), max(2, size // 40))
    return card
