"""Static configuration: screen, palette, world data.

PHOTOSENSITIVITY SAFETY RULES (apply to every visual in this game)
------------------------------------------------------------------
The players are children with epilepsy. Every effect follows the WCAG 2.3.1 /
Harding-test guidance:
  * never more than 3 luminance flashes per second, anywhere on screen
  * no full-screen flashes at all (feedback uses soft vignettes / panel tints)
  * no saturated-red flashing, no high-contrast stripes or checkerboards
  * pulsing/glowing effects are slow (<= 1 Hz) and low amplitude
  * "Reduce motion" setting removes camera shake and most particles
"""

W, H = 1280, 720
FPS = 60
DT = 1.0 / FPS

# ----------------------------------------------------------------------------- screen shape
# Every menu, dialog and HUD is designed on the 1280x720 "stage" (W x H). Phones are wider than
# 16:9 (20:9 is common), so on the web build and in the Android app the real screen is SW x H:
# the stage sits in the middle (offset OX) and the game world and backgrounds fill the full width,
# so there are no black bars at the sides. Desktop keeps 16:9 (CA_SCREEN_W tests other shapes).
MAX_SW = 1720           # 21.5:9 - wider screens get thin bars rather than a stretched layout


def _screen_width():
    import os
    env = os.environ.get("CA_SCREEN_W")
    if env:
        try:
            return max(W, min(MAX_SW, int(env) // 2 * 2))
        except ValueError:
            return W
    from . import host
    if not host.IS_WEB:
        return W
    js = ("(function(){var w=window.innerWidth||0,h=window.innerHeight||0;"
          # the Android app always runs full screen in landscape: use the panel's real shape (the
          # page may be measured a moment before the navigation bar has slid away)
          "if(window.CA_APP&&window.screen&&screen.width&&screen.height){"
          "return Math.max(screen.width,screen.height)/Math.min(screen.width,screen.height);}"
          "return (w>0&&h>0)?w/h:1.7778;})()")
    try:
        aspect = float(host._js_eval(js) or 0)
    except (TypeError, ValueError):
        aspect = 0
    if not aspect or aspect != aspect:
        return W
    return max(W, min(MAX_SW, int(round(H * aspect / 2)) * 2))


SW = _screen_width()
OX = (SW - W) // 2

# ----------------------------------------------------------------------------- palette
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
INK = (28, 32, 58)            # main dark text / outlines
INK_SOFT = (70, 78, 118)
BG_DEEP = (22, 26, 52)
PANEL = (40, 46, 86)
PANEL_LIGHT = (58, 66, 118)
PANEL_EDGE = (96, 108, 180)
CREAM = (255, 248, 231)
PAPER = (246, 243, 255)

GOLD = (255, 200, 40)
GOLD_DARK = (214, 150, 20)
STAR = (255, 214, 92)
SKY = (120, 200, 255)
BLUE = (66, 135, 245)
BLUE_DARK = (40, 92, 190)
GREEN = (76, 201, 120)
GREEN_DARK = (40, 150, 84)
MINT = (90, 220, 170)
RED = (240, 84, 84)           # used for UI only - never flashed
RED_DARK = (186, 52, 64)
ORANGE = (255, 152, 56)
ORANGE_DARK = (214, 108, 24)
PURPLE = (150, 100, 240)
PURPLE_DARK = (104, 64, 190)
PINK = (255, 120, 180)
TEAL = (40, 190, 200)
GRAY = (150, 156, 180)
GRAY_DARK = (92, 98, 124)
LOCK = (70, 76, 104)

RARITY = {
    "common":    {"name": "Common",    "col": (150, 190, 220)},
    "rare":      {"name": "Rare",      "col": (80, 170, 255)},
    "epic":      {"name": "Epic",      "col": (190, 110, 255)},
    "legendary": {"name": "Legendary", "col": (255, 190, 50)},
}

# ----------------------------------------------------------------------------- world data
CONT_DATA = {
    1: {"name": "Asia",          "sky": ((255, 196, 214), (255, 236, 210)), "hill": (214, 140, 170), "far": (238, 178, 196), "theme": "asia"},
    2: {"name": "Europe",        "sky": ((140, 190, 255), (220, 236, 255)), "hill": (96, 150, 110),  "far": (150, 190, 170), "theme": "europe"},
    3: {"name": "Africa",        "sky": ((255, 170, 90),  (255, 226, 160)), "hill": (206, 140, 70),  "far": (236, 186, 120), "theme": "africa"},
    4: {"name": "North America", "sky": ((110, 170, 240), (200, 230, 255)), "hill": (70, 130, 120),  "far": (130, 176, 190), "theme": "namerica"},
    5: {"name": "South America", "sky": ((120, 210, 200), (220, 250, 220)), "hill": (60, 150, 90),   "far": (120, 196, 140), "theme": "samerica"},
    6: {"name": "Oceania",       "sky": ((90, 200, 255),  (210, 245, 255)), "hill": (230, 170, 90),  "far": (240, 206, 150), "theme": "oceania"},
    7: {"name": "Antarctica",    "sky": ((60, 80, 150),   (170, 210, 250)), "hill": (210, 230, 250), "far": (160, 190, 230), "theme": "antarctica"},
}

WORLDS_DATA = {
    1: [
        {"name": "Japan", "cities": ["Tokyo", "Kyoto", "Osaka"], "plat": (232, 120, 160), "plat_top": (120, 200, 110)},
        {"name": "India", "cities": ["Mumbai", "Delhi", "Bengaluru"], "plat": (214, 128, 56), "plat_top": (120, 200, 90)},
        {"name": "China", "cities": ["Beijing", "Shanghai", "Shenzhen"], "plat": (190, 80, 70), "plat_top": (240, 196, 80)},
        {"name": "South Korea", "cities": ["Seoul", "Busan", "Incheon"], "plat": (110, 120, 170), "plat_top": (120, 210, 220)},
        {"name": "Thailand", "cities": ["Bangkok", "Chiang Mai", "Phuket"], "plat": (150, 104, 70), "plat_top": (110, 200, 90)},
    ],
    2: [
        {"name": "United Kingdom", "cities": ["London", "Manchester", "Edinburgh"], "plat": (120, 124, 160), "plat_top": (110, 190, 100)},
        {"name": "France", "cities": ["Paris", "Lyon", "Marseille"], "plat": (110, 150, 200), "plat_top": (130, 200, 110)},
        {"name": "Germany", "cities": ["Berlin", "Munich", "Hamburg"], "plat": (120, 110, 100), "plat_top": (230, 196, 80)},
        {"name": "Italy", "cities": ["Rome", "Milan", "Venice"], "plat": (200, 150, 100), "plat_top": (120, 196, 100)},
        {"name": "Spain", "cities": ["Madrid", "Barcelona", "Valencia"], "plat": (210, 120, 80), "plat_top": (240, 200, 90)},
    ],
    3: [
        {"name": "Egypt", "cities": ["Cairo", "Alexandria", "Giza"], "plat": (214, 170, 100), "plat_top": (246, 214, 140)},
        {"name": "South Africa", "cities": ["Cape Town", "Pretoria", "Durban"], "plat": (120, 150, 90), "plat_top": (240, 170, 80)},
        {"name": "Nigeria", "cities": ["Lagos", "Abuja", "Kano"], "plat": (100, 150, 90), "plat_top": (170, 220, 120)},
        {"name": "Kenya", "cities": ["Nairobi", "Mombasa", "Kisumu"], "plat": (170, 100, 70), "plat_top": (150, 200, 90)},
        {"name": "Morocco", "cities": ["Casablanca", "Rabat", "Marrakesh"], "plat": (200, 100, 80), "plat_top": (110, 180, 110)},
    ],
    4: [
        {"name": "USA", "cities": ["New York", "Los Angeles", "Chicago"], "plat": (90, 110, 180), "plat_top": (120, 200, 110)},
        {"name": "Canada", "cities": ["Toronto", "Vancouver", "Montreal"], "plat": (180, 90, 90), "plat_top": (236, 240, 246)},
        {"name": "Mexico", "cities": ["Mexico City", "Cancun", "Guadalajara"], "plat": (110, 160, 100), "plat_top": (236, 180, 80)},
        {"name": "Cuba", "cities": ["Havana", "Santiago", "Camagüey"], "plat": (90, 140, 200), "plat_top": (120, 210, 150)},
        {"name": "Panama", "cities": ["Panama City", "Colón", "David"], "plat": (90, 150, 190), "plat_top": (130, 210, 120)},
    ],
    5: [
        {"name": "Brazil", "cities": ["Rio de Janeiro", "São Paulo", "Brasília"], "plat": (70, 150, 90), "plat_top": (240, 210, 80)},
        {"name": "Argentina", "cities": ["Buenos Aires", "Córdoba", "Rosario"], "plat": (120, 170, 220), "plat_top": (236, 240, 250)},
        {"name": "Chile", "cities": ["Santiago", "Valparaíso", "Concepción"], "plat": (170, 90, 100), "plat_top": (120, 170, 220)},
        {"name": "Colombia", "cities": ["Bogotá", "Medellín", "Cali"], "plat": (200, 170, 70), "plat_top": (110, 190, 110)},
        {"name": "Peru", "cities": ["Lima", "Cusco", "Arequipa"], "plat": (170, 110, 90), "plat_top": (140, 200, 110)},
    ],
    6: [
        {"name": "Australia", "cities": ["Sydney", "Melbourne", "Brisbane"], "plat": (210, 140, 70), "plat_top": (140, 196, 90)},
        {"name": "New Zealand", "cities": ["Auckland", "Wellington", "Christchurch"], "plat": (90, 130, 110), "plat_top": (150, 220, 130)},
        {"name": "Fiji", "cities": ["Suva", "Nadi", "Lautoka"], "plat": (90, 170, 210), "plat_top": (246, 226, 170)},
        {"name": "Papua New Guinea", "cities": ["Port Moresby", "Lae", "Mount Hagen"], "plat": (150, 110, 80), "plat_top": (120, 200, 100)},
        {"name": "Samoa", "cities": ["Apia", "Asau", "Mulifanua"], "plat": (110, 150, 200), "plat_top": (246, 220, 160)},
    ],
    7: [
        {"name": "Antarctica", "cities": ["Ice Shelf", "Glacier", "South Pole"], "plat": (150, 190, 230), "plat_top": (240, 250, 255)},
    ],
}



def _sync_city_names():
    """content/places.py is the single source of truth for place names (accents included)."""
    from .content import places
    for c, countries in WORLDS_DATA.items():
        for k, d in enumerate(countries):
            pc = places.country(c, k)
            if pc:
                d["name"] = pc["name"]
            for s in range(len(d["cities"])):
                ci = places.city(c, k, s)
                if ci:
                    d["cities"][s] = ci["name"]


_sync_city_names()

STAGE_TIERS = ["Bronze", "Silver", "Gold"]
TIER_COLORS = [(205, 127, 50), (190, 196, 210), (255, 200, 40)]

LOBBY_LINES = [
    "My brain is ready for puzzles!",
    "Let's explore the world together!",
    "Insight stars make me glow inside.",
    "Every challenge makes us stronger!",
    "Did you know? Practice grows your brain!",
    "I'd love a new hat from the wardrobe.",
    "Remember: it's okay to take a break.",
    "Where should we travel today?",
]
