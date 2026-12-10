"""Cute native guide animals (one per country). States: awake / sleep / happy.

Drawn procedurally from a small set of parameters + a few species-specific features.
"""
import math

import pygame

from .. import gfx

INK = (32, 34, 52)
W = (255, 255, 255)

# species: body, belly, ears, snout/beak, features
SPECIES = {
    "macaque":        dict(body=(176, 150, 130), face=(240, 160, 160), ears="round", snout="flat", feat=["red_face"]),
    "macaque_barbary": dict(body=(196, 170, 130), face=(236, 190, 170), ears="round", snout="flat"),
    "peacock":        dict(body=(30, 110, 190), belly=(40, 140, 210), bird=True, beak="short", feat=["crest", "fan"]),
    "panda":          dict(body=(246, 246, 246), ears="round_dark", snout="short", feat=["eye_patches"]),
    "tiger":          dict(body=(246, 150, 50), belly=(250, 240, 220), ears="round", snout="short", feat=["stripes"]),
    "elephant":       dict(body=(160, 166, 180), ears="big_flap", snout="trunk"),
    "robin":          dict(body=(140, 110, 80), belly=(240, 110, 60), bird=True, beak="short"),
    "rooster":        dict(body=(250, 248, 240), bird=True, beak="short", feat=["comb", "tail_feathers"]),
    "hedgehog":       dict(body=(150, 120, 90), face=(230, 200, 170), ears="tiny", snout="pointy", feat=["spikes"]),
    "wolf":           dict(body=(150, 150, 160), belly=(220, 220, 226), ears="pointy", snout="long"),
    "lynx":           dict(body=(210, 160, 100), belly=(246, 230, 200), ears="tufted", snout="short", feat=["spots"]),
    "camel":          dict(body=(214, 170, 110), ears="tiny", snout="long", feat=["hump"]),
    "springbok":      dict(body=(200, 140, 80), belly=(250, 246, 236), ears="long_side", snout="long", feat=["horns", "stripe"]),
    "crane":          dict(body=(100, 104, 120), belly=(240, 240, 244), bird=True, beak="long", feat=["crown_tuft"]),
    "giraffe":        dict(body=(240, 190, 90), ears="small_side", snout="long", feat=["giraffe_spots", "ossicones", "neck"]),
    "eagle":          dict(body=(110, 80, 60), head=(250, 250, 250), bird=True, beak="hook"),
    "beaver":         dict(body=(150, 100, 60), ears="tiny", snout="short", feat=["teeth", "flat_tail"]),
    "axolotl":        dict(body=(255, 180, 200), ears=None, snout="flat", feat=["gills"]),
    "tocororo":       dict(body=(40, 100, 180), belly=(230, 40, 50), head=(40, 100, 180), bird=True, beak="short", feat=["white_chest"]),
    "frog":           dict(body=(250, 200, 40), ears=None, snout="flat", feat=["frog_eyes", "dots"]),
    "toucan":         dict(body=(30, 30, 36), belly=(250, 240, 230), bird=True, beak="toucan"),
    "hornero":        dict(body=(190, 120, 70), belly=(240, 210, 170), bird=True, beak="short"),
    "condor":         dict(body=(40, 40, 46), head=(220, 150, 140), bird=True, beak="hook", feat=["collar"]),
    "bear":           dict(body=(60, 50, 46), face=(230, 210, 170), ears="round", snout="short", feat=["spectacles"]),
    "llama":          dict(body=(246, 240, 226), ears="long_up", snout="long", feat=["fluffy", "neck"]),
    "kangaroo":       dict(body=(200, 130, 80), belly=(240, 210, 170), ears="long_up", snout="long"),
    "kiwi":           dict(body=(140, 100, 70), bird=True, beak="kiwi", feat=["no_wings"]),
    "iguana":         dict(body=(110, 190, 100), ears=None, snout="long", feat=["crest_spikes", "bands"]),
    "birdofparadise": dict(body=(250, 200, 50), head=(80, 160, 90), bird=True, beak="short", feat=["plumes"]),
    "manumea":        dict(body=(60, 70, 90), belly=(160, 80, 70), bird=True, beak="tooth", feat=[]),
    "penguin":        dict(body=(32, 36, 50), belly=(250, 250, 250), bird=True, beak="short", feat=["orange_ears", "flippers"]),
}

NAMES = {
    "macaque": "Japanese macaque", "macaque_barbary": "Barbary macaque", "peacock": "Indian peacock", "panda": "giant panda",
    "tiger": "Korean tiger", "elephant": "Asian elephant", "robin": "European robin", "rooster": "Gallic rooster",
    "hedgehog": "hedgehog", "wolf": "Italian wolf", "lynx": "Iberian lynx", "camel": "camel", "springbok": "springbok",
    "crane": "crowned crane", "giraffe": "giraffe", "eagle": "bald eagle", "beaver": "beaver", "axolotl": "axolotl",
    "tocororo": "tocororo bird", "frog": "golden frog", "toucan": "toucan", "hornero": "hornero bird", "condor": "Andean condor",
    "bear": "spectacled bear", "llama": "llama", "kangaroo": "kangaroo", "kiwi": "kiwi bird", "iguana": "crested iguana",
    "birdofparadise": "bird of paradise", "manumea": "manumea pigeon", "penguin": "emperor penguin",
}


def _eyes(s, cx, cy, r, state, gap, t):
    for sx in (-1, 1):
        ex = cx + sx * gap
        if state == "sleep":
            pygame.draw.arc(s, INK, (ex - r, cy - r * 0.4, r * 2, r * 1.2), math.pi + 0.3, 2 * math.pi - 0.3, max(2, int(r * 0.35)))
        elif state == "happy":
            pygame.draw.arc(s, INK, (ex - r, cy - r * 0.6, r * 2, r * 1.6), 0.3, math.pi - 0.3, max(2, int(r * 0.35)))
        else:
            pygame.draw.circle(s, W, (int(ex), int(cy)), int(r * 1.15))
            pygame.draw.circle(s, INK, (int(ex + r * 0.15), int(cy + r * 0.1)), int(r * 0.75))
            pygame.draw.circle(s, W, (int(ex + r * 0.4), int(cy - r * 0.25)), max(1, int(r * 0.3)))


def draw_critter(surf, species, center, size, state="awake", t=0.0, wave=False):
    """Draw a guide animal centred at `center`, roughly `size` px tall."""
    sp = SPECIES.get(species, SPECIES["panda"])
    cx, cy = center
    u = size / 100.0          # unit
    body = sp["body"]
    belly = sp.get("belly", gfx.lighter(body, 0.45))
    head_col = sp.get("head", body)
    bob = math.sin(t * 2.4) * 2 * u if state != "sleep" else math.sin(t * 1.2) * 1.2 * u
    feat = sp.get("feat", [])
    s = surf
    by = cy + 14 * u + bob        # body centre
    hy = cy - 16 * u + bob        # head centre
    if "neck" in feat:
        hy -= 16 * u
    # ------------------------------------------------ behind-body features
    if "fan" in feat:
        for i in range(9):
            a = math.pi * (0.1 + 0.8 * i / 8)
            ex, ey = cx + math.cos(a) * 46 * u, by - math.sin(a) * 40 * u
            pygame.draw.line(s, (40, 130, 90), (cx, by), (ex, ey), max(2, int(5 * u)))
            pygame.draw.circle(s, (40, 160, 120), (int(ex), int(ey)), int(7 * u))
            pygame.draw.circle(s, (240, 200, 60), (int(ex), int(ey)), int(4 * u))
            pygame.draw.circle(s, (30, 80, 170), (int(ex), int(ey)), int(2 * u))
    if "plumes" in feat:
        for i in range(7):
            a = math.pi * (0.55 + 0.5 * i / 6)
            ex, ey = cx + math.cos(a) * 50 * u, by + 26 * u + math.sin(a) * 10 * u
            pygame.draw.line(s, (250, 230, 120), (cx, by), (ex, ey), max(2, int(4 * u)))
    if "tail_feathers" in feat:
        for i, col in enumerate(((40, 90, 60), (200, 60, 40), (30, 40, 70))):
            pygame.draw.arc(s, col, (cx - 40 * u - i * 4 * u, by - 34 * u, 40 * u, 50 * u), 0.6, 2.4, max(2, int(5 * u)))
    if "flat_tail" in feat:
        pygame.draw.ellipse(s, (90, 70, 50), (cx + 12 * u, by + 10 * u, 34 * u, 16 * u))
    if "hump" in feat:
        pygame.draw.ellipse(s, gfx.darker(body, 0.92), (cx + 2 * u, by - 44 * u, 36 * u, 34 * u))
    if "neck" in feat:
        pygame.draw.rect(s, body, (cx - 9 * u, hy, 18 * u, by - hy))
    # ------------------------------------------------ body
    pygame.draw.ellipse(s, gfx.darker(body, 0.75), (cx - 30 * u, by - 26 * u + 2 * u, 60 * u, 54 * u))
    pygame.draw.ellipse(s, body, (cx - 30 * u, by - 26 * u, 60 * u, 52 * u))
    if "fluffy" in feat:
        for k in range(6):
            pygame.draw.circle(s, gfx.lighter(body, 0.3), (int(cx - 22 * u + k * 9 * u), int(by - 18 * u)), int(8 * u))
    pygame.draw.ellipse(s, belly, (cx - 18 * u, by - 12 * u, 36 * u, 34 * u))
    if "white_chest" in feat:
        pygame.draw.ellipse(s, W, (cx - 14 * u, by - 20 * u, 28 * u, 14 * u))
    if "spikes" in feat:
        for i in range(9):
            a = math.pi * (0.95 + 1.1 * i / 8)
            px, py = cx + math.cos(a) * 32 * u, by + math.sin(a) * 26 * u
            pygame.draw.polygon(s, gfx.darker(body, 0.7), [(px, py), (px + math.cos(a) * 12 * u - 4 * u, py + math.sin(a) * 12 * u),
                                                           (px + math.cos(a) * 12 * u + 4 * u, py + math.sin(a) * 12 * u)])
    if "giraffe_spots" in feat:
        for (dx, dy) in ((-14, -8), (10, -12), (-4, 8), (14, 8), (-20, 6)):
            pygame.draw.ellipse(s, (180, 110, 50), (cx + dx * u - 5 * u, by + dy * u - 4 * u, 10 * u, 8 * u))
    if "stripes" in feat:
        for dx in (-18, -6, 6, 18):
            pygame.draw.line(s, (40, 30, 30), (cx + dx * u, by - 20 * u), (cx + dx * u + 4 * u, by - 6 * u), max(2, int(3 * u)))
    if "bands" in feat:
        for dx in (-16, 0, 16):
            pygame.draw.line(s, gfx.darker(body, 0.7), (cx + dx * u, by - 24 * u), (cx + dx * u, by + 20 * u), max(2, int(3 * u)))
    if "dots" in feat:
        for (dx, dy) in ((-14, -6), (12, -10), (16, 10), (-10, 12)):
            pygame.draw.circle(s, (40, 30, 30), (int(cx + dx * u), int(by + dy * u)), int(3 * u))
    # wings / arms
    if sp.get("bird") and "no_wings" not in feat:
        wing = gfx.darker(body, 0.8)
        lift = -10 * u if wave else 0
        pygame.draw.ellipse(s, wing, (cx - 36 * u, by - 14 * u + lift, 16 * u, 30 * u))
        pygame.draw.ellipse(s, wing, (cx + 20 * u, by - 14 * u, 16 * u, 30 * u))
    elif not sp.get("bird"):
        arm_y = by - 4 * u
        if wave and state != "sleep":
            ang = -1.2 + 0.35 * math.sin(t * 8)
            ex, ey = cx + 28 * u + math.cos(ang) * 20 * u, arm_y + math.sin(ang) * 20 * u
            pygame.draw.line(s, gfx.darker(body, 0.85), (cx + 24 * u, arm_y), (ex, ey), max(3, int(9 * u)))
            pygame.draw.circle(s, gfx.darker(body, 0.85), (int(ex), int(ey)), int(6 * u))
        for sx in (-1, 1) if not wave else (-1,):
            pygame.draw.ellipse(s, gfx.darker(body, 0.85), (cx + sx * 26 * u - 6 * u, arm_y, 12 * u, 18 * u))
    if "flippers" in feat:
        for sx in (-1, 1):
            pygame.draw.ellipse(s, body, (cx + sx * 30 * u - 6 * u, by - 10 * u, 12 * u, 30 * u))
    # feet
    for sx in (-1, 1):
        fcol = (250, 170, 60) if sp.get("bird") else gfx.darker(body, 0.8)
        pygame.draw.ellipse(s, fcol, (cx + sx * 14 * u - 9 * u, by + 22 * u, 18 * u, 8 * u))
    # ------------------------------------------------ head
    hr = 26 * u
    ears = sp.get("ears")
    ear_col = gfx.darker(head_col, 0.85)
    if ears in ("round", "round_dark"):
        ec = (40, 40, 46) if ears == "round_dark" else ear_col
        for sx in (-1, 1):
            pygame.draw.circle(s, ec, (int(cx + sx * 19 * u), int(hy - 18 * u)), int(10 * u))
    elif ears in ("pointy", "tufted"):
        for sx in (-1, 1):
            pygame.draw.polygon(s, ear_col, [(cx + sx * 8 * u, hy - 20 * u), (cx + sx * 26 * u, hy - 14 * u), (cx + sx * 20 * u, hy - 40 * u)])
            if ears == "tufted":
                pygame.draw.line(s, INK, (cx + sx * 20 * u, hy - 40 * u), (cx + sx * 22 * u, hy - 50 * u), max(2, int(3 * u)))
    elif ears in ("long_up",):
        for sx in (-1, 1):
            pygame.draw.ellipse(s, ear_col, (cx + sx * 12 * u - 6 * u, hy - 48 * u, 12 * u, 30 * u))
    elif ears in ("long_side", "small_side"):
        for sx in (-1, 1):
            pygame.draw.ellipse(s, ear_col, (cx + sx * 26 * u - 10 * u, hy - 14 * u, 20 * u, 10 * u))
    elif ears == "big_flap":
        for sx in (-1, 1):
            pygame.draw.ellipse(s, gfx.darker(head_col, 0.9), (cx + sx * 26 * u - 18 * u, hy - 20 * u, 36 * u, 42 * u))
            pygame.draw.ellipse(s, (230, 170, 180), (cx + sx * 26 * u - 11 * u, hy - 12 * u, 22 * u, 26 * u))
    elif ears == "tiny":
        for sx in (-1, 1):
            pygame.draw.circle(s, ear_col, (int(cx + sx * 18 * u), int(hy - 20 * u)), int(5 * u))
    if "horns" in feat:
        for sx in (-1, 1):
            pygame.draw.lines(s, (60, 50, 40), False, [(cx + sx * 6 * u, hy - 20 * u), (cx + sx * 12 * u, hy - 40 * u), (cx + sx * 6 * u, hy - 52 * u)], max(2, int(4 * u)))
    if "ossicones" in feat:
        for sx in (-1, 1):
            pygame.draw.line(s, (180, 110, 50), (cx + sx * 8 * u, hy - 20 * u), (cx + sx * 10 * u, hy - 36 * u), max(2, int(4 * u)))
            pygame.draw.circle(s, (140, 80, 40), (int(cx + sx * 10 * u), int(hy - 38 * u)), int(4 * u))
    if "gills" in feat:
        for sx in (-1, 1):
            for k in range(3):
                pygame.draw.line(s, (240, 90, 140), (cx + sx * 20 * u, hy - 4 * u + k * 6 * u), (cx + sx * 36 * u, hy - 14 * u + k * 10 * u), max(2, int(4 * u)))
    pygame.draw.circle(s, gfx.darker(head_col, 0.8), (int(cx), int(hy + 2 * u)), int(hr))
    pygame.draw.circle(s, head_col, (int(cx), int(hy)), int(hr))
    face = sp.get("face")
    if face:
        pygame.draw.ellipse(s, face, (cx - 18 * u, hy - 10 * u, 36 * u, 30 * u))
    if "eye_patches" in feat:
        for sx in (-1, 1):
            pygame.draw.ellipse(s, (40, 40, 46), (cx + sx * 10 * u - 8 * u, hy - 8 * u, 16 * u, 18 * u))
    if "spectacles" in feat:
        for sx in (-1, 1):
            pygame.draw.circle(s, (236, 220, 180), (int(cx + sx * 10 * u), int(hy - 2 * u)), int(9 * u), max(2, int(3 * u)))
    if "red_face" in feat:
        pygame.draw.ellipse(s, (236, 120, 130), (cx - 16 * u, hy - 8 * u, 32 * u, 26 * u))
    if "comb" in feat:
        for k in range(3):
            pygame.draw.circle(s, (230, 50, 50), (int(cx - 6 * u + k * 6 * u), int(hy - hr + 2 * u)), int(6 * u))
        pygame.draw.ellipse(s, (230, 50, 50), (cx - 4 * u, hy + 14 * u, 8 * u, 12 * u))
    if "crest" in feat:
        for k in range(3):
            x = cx - 6 * u + k * 6 * u
            pygame.draw.line(s, INK, (x, hy - hr), (x, hy - hr - 12 * u), 1)
            pygame.draw.circle(s, (40, 140, 200), (int(x), int(hy - hr - 12 * u)), int(3 * u))
    if "crown_tuft" in feat:
        for k in range(7):
            a = math.pi * (0.25 + 0.5 * k / 6)
            pygame.draw.line(s, (240, 200, 90), (cx, hy - hr + 4 * u), (cx + math.cos(a) * 16 * u, hy - hr - math.sin(a) * 14 * u), max(1, int(2 * u)))
    if "collar" in feat:
        pygame.draw.ellipse(s, W, (cx - 22 * u, hy + 16 * u, 44 * u, 12 * u))
    if "orange_ears" in feat:
        for sx in (-1, 1):
            pygame.draw.ellipse(s, (250, 190, 60), (cx + sx * 16 * u - 5 * u, hy + 2 * u, 10 * u, 12 * u))
    if "crest_spikes" in feat:
        for k in range(5):
            x = cx - 12 * u + k * 6 * u
            pygame.draw.polygon(s, (60, 140, 70), [(x - 3 * u, hy - hr + 4 * u), (x + 3 * u, hy - hr + 4 * u), (x, hy - hr - 8 * u)])
    # eyes
    if "frog_eyes" in feat:
        for sx in (-1, 1):
            pygame.draw.circle(s, head_col, (int(cx + sx * 12 * u), int(hy - 18 * u)), int(10 * u))
        _eyes(s, cx, hy - 18 * u, 6 * u, state, 12 * u, t)
    else:
        _eyes(s, cx, hy - 3 * u, 6 * u, state, 10 * u, t)
    # snout / beak
    beak = sp.get("beak")
    snout = sp.get("snout")
    my = hy + 10 * u
    if beak == "short":
        pygame.draw.polygon(s, (250, 170, 50), [(cx - 6 * u, my - 2 * u), (cx + 6 * u, my - 2 * u), (cx, my + 8 * u)])
    elif beak == "long":
        pygame.draw.polygon(s, (60, 60, 70), [(cx - 4 * u, my - 2 * u), (cx + 4 * u, my - 2 * u), (cx + 24 * u, my + 6 * u)])
    elif beak == "hook":
        pygame.draw.polygon(s, (250, 200, 60), [(cx - 7 * u, my - 4 * u), (cx + 7 * u, my - 4 * u), (cx + 10 * u, my + 6 * u), (cx, my + 10 * u)])
    elif beak == "toucan":
        pygame.draw.ellipse(s, (250, 160, 40), (cx - 2 * u, my - 8 * u, 40 * u, 16 * u))
        pygame.draw.ellipse(s, (240, 70, 50), (cx + 26 * u, my - 6 * u, 14 * u, 12 * u))
    elif beak == "kiwi":
        pygame.draw.line(s, (220, 190, 140), (cx + 4 * u, my - 2 * u), (cx + 30 * u, my + 14 * u), max(2, int(4 * u)))
    elif beak == "tooth":
        pygame.draw.polygon(s, (230, 120, 50), [(cx - 7 * u, my - 4 * u), (cx + 7 * u, my - 4 * u), (cx + 4 * u, my + 8 * u), (cx - 2 * u, my + 10 * u)])
    elif snout == "trunk":
        pts = [(cx, my - 4 * u), (cx + 4 * u, my + 10 * u), (cx + 2 * u, my + 22 * u), (cx + 12 * u, my + 28 * u)]
        pygame.draw.lines(s, gfx.darker(head_col, 0.9), False, pts, max(3, int(9 * u)))
    elif snout in ("short", "long", "pointy", "flat"):
        w = {"short": 18, "long": 24, "pointy": 14, "flat": 22}[snout] * u
        pygame.draw.ellipse(s, gfx.lighter(head_col, 0.4) if snout != "flat" else gfx.lighter(head_col, 0.2),
                            (cx - w / 2, my - 6 * u, w, 13 * u))
        pygame.draw.circle(s, INK, (int(cx), int(my - 3 * u)), max(2, int(3 * u)))
        if state == "happy" or state == "awake":
            pygame.draw.arc(s, INK, (cx - 5 * u, my - 2 * u, 10 * u, 7 * u), math.pi + 0.4, 2 * math.pi - 0.4, max(1, int(2 * u)))
    if "teeth" in feat:
        pygame.draw.rect(s, W, (cx - 4 * u, my + 4 * u, 8 * u, 6 * u))
    # sleep z's (gentle float, no flashing)
    if state == "sleep":
        for k in range(3):
            ph = (t * 0.6 + k / 3) % 1.0
            zx = cx + 26 * u + ph * 18 * u
            zy = hy - 26 * u - ph * 30 * u
            gfx.text(surf, "z", int((12 + k * 4) * u) + 6, (90, 110, 170), (zx, zy), "center", "title")


def critter_icon(species, size, state="awake"):
    s = pygame.Surface((size, size), pygame.SRCALPHA)
    draw_critter(s, species, (size // 2, int(size * 0.52)), size * 0.82, state, 0.0)
    return s


# friendly guide names, inspired by each country's language (e.g. "Twiga" = giraffe in Swahili,
# "Kumul" = bird of paradise in Tok Pisin, "Horang-i" = tiger in Korean)
GUIDE_NAMES = {
    "macaque": "Momo", "peacock": "Mayur", "panda": "Bao", "tiger": "Horang-i", "elephant": "Chang",
    "robin": "Rosie", "rooster": "Coco", "hedgehog": "Igel", "wolf": "Lupo", "lynx": "Lince",
    "camel": "Jamal", "springbok": "Bokkie", "crane": "Ada", "giraffe": "Twiga", "macaque_barbary": "Simo",
    "eagle": "Hal", "beaver": "Castor", "axolotl": "Xolo", "tocororo": "Toco", "frog": "Oro",
    "toucan": "Tuca", "hornero": "Pancho", "condor": "Kuntur", "bear": "Ukuku", "llama": "Pacha",
    "kangaroo": "Joey", "kiwi": "Kiri", "iguana": "Vou", "birdofparadise": "Kumul", "manumea": "Manu",
    "penguin": "Pebble",
}


def guide_name(species):
    return GUIDE_NAMES.get(species, "Buddy")
