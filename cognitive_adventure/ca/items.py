"""Wardrobe catalogue.

Every item has: id, name, slot, rarity, price (coins or stars) OR an unlock requirement
(achievement tier / player level). No randomised loot boxes - children always know
exactly what they are getting (Google Play "Families" policy friendly).
"""

SLOTS = [
    ("skin", "Colors", "palette"),
    ("hat", "Hats", "crown"),
    ("eyes", "Eyewear", "eye"),
    ("neck", "Neckwear", "heart"),
    ("back", "Back", "sparkle"),
    ("trail", "Trails", "wind"),
    ("pet", "Buddies", "star"),
]
SLOT_NAMES = {s: n for s, n, _ in SLOTS}

# skins: base colour + optional pattern
SKINS = {
    "mint":       {"col": (72, 214, 150)},
    "ruby":       {"col": (232, 86, 96)},
    "sapphire":   {"col": (72, 128, 240)},
    "gold_slime": {"col": (252, 196, 60)},
    "grape":      {"col": (160, 104, 232)},
    "bubblegum":  {"col": (255, 140, 196)},
    "lime":       {"col": (160, 214, 60)},
    "cocoa":      {"col": (170, 116, 84)},
    "snow":       {"col": (232, 240, 252)},
    "tangerine":  {"col": (255, 152, 64)},
    "ocean":      {"col": (60, 150, 230), "pattern": "gradient", "col2": (70, 220, 210)},
    "sunset":     {"col": (255, 150, 90), "pattern": "gradient", "col2": (240, 100, 170)},
    "ladybug":    {"col": (232, 80, 80), "pattern": "spots", "col2": (60, 40, 60)},
    "dalmatian":  {"col": (244, 244, 250), "pattern": "spots", "col2": (70, 70, 90)},
    "galaxy":     {"col": (50, 46, 120), "pattern": "galaxy", "col2": (150, 90, 220)},
    "pastel":     {"col": (255, 190, 210), "pattern": "pastel"},
    "aurora":     {"col": (60, 210, 190), "pattern": "gradient", "col2": (140, 90, 240)},
}

_I = []


def _add(id, name, slot, rarity, price=0, cur="coins", desc="", unlock=None, min_level=1):
    _I.append({"id": id, "name": name, "slot": slot, "rarity": rarity, "price": price, "cur": cur,
               "desc": desc, "unlock": unlock, "min_level": min_level})


# --- colours
_add("mint", "Mint", "skin", "common", 0, desc="The classic Cogni look.")
_add("ruby", "Ruby", "skin", "common", 80)
_add("sapphire", "Sapphire", "skin", "common", 80)
_add("lime", "Lime", "skin", "common", 90)
_add("bubblegum", "Bubblegum", "skin", "common", 90)
_add("tangerine", "Tangerine", "skin", "common", 100)
_add("cocoa", "Cocoa", "skin", "common", 100)
_add("grape", "Grape", "skin", "rare", 220)
_add("snow", "Snowball", "skin", "rare", 240)
_add("gold_slime", "Golden", "skin", "rare", 8, "stars", "Shine like a star!")
_add("ocean", "Ocean Wave", "skin", "epic", 450, desc="Blue to turquoise, like the sea.")
_add("sunset", "Sunset", "skin", "epic", 450)
_add("ladybug", "Ladybug", "skin", "epic", 520, min_level=3)
_add("dalmatian", "Dalmatian", "skin", "epic", 520, min_level=3)
_add("pastel", "Cotton Candy", "skin", "epic", 18, "stars", min_level=4)
_add("galaxy", "Galaxy", "skin", "legendary", 40, "stars", "A whole universe inside!", min_level=6)
_add("aurora", "Aurora", "skin", "legendary", 0, desc="Reward: Globe Trotter (Gold).", unlock={"ach": "globe_trotter", "tier": 3})

# --- hats
_add("cap", "Red Cap", "hat", "common", 100)
_add("beanie", "Cozy Beanie", "hat", "common", 120)
_add("party", "Party Hat", "hat", "common", 120)
_add("cat_ears", "Kitty Ears", "hat", "common", 140)
_add("bunny", "Bunny Ears", "hat", "rare", 260)
_add("chef", "Chef Hat", "hat", "rare", 280)
_add("cowboy", "Cowboy Hat", "hat", "rare", 300)
_add("headphones", "Headphones", "hat", "rare", 320)
_add("explorer", "Explorer Hat", "hat", "rare", 340, desc="Perfect for a world tour.")
_add("flower_crown", "Flower Crown", "hat", "epic", 480, min_level=3)
_add("propeller", "Propeller Cap", "hat", "epic", 520, min_level=3)
_add("tophat", "Top Hat", "hat", "epic", 560, min_level=4)
_add("viking", "Viking Helmet", "hat", "epic", 15, "stars", min_level=4)
_add("wizard", "Wizard Hat", "hat", "epic", 20, "stars", min_level=5)
_add("crown", "Royal Crown", "hat", "legendary", 30, "stars", min_level=5)
_add("space_helmet", "Space Helmet", "hat", "legendary", 45, "stars", "Ready for lift-off!", min_level=7)
_add("grad_cap", "Scholar Cap", "hat", "legendary", 0, desc="Reward: Sharp Mind (Silver).", unlock={"ach": "sharp_mind", "tier": 2})
_add("halo", "Calm Halo", "hat", "legendary", 0, desc="Reward: Calm Champion (Silver).", unlock={"ach": "calm_master", "tier": 2})

# --- eyewear
_add("nerd", "Smart Specs", "eyes", "common", 80)
_add("sun", "Sunglasses", "eyes", "common", 130)
_add("heart_glasses", "Heart Glasses", "eyes", "rare", 260)
_add("goggles", "Swim Goggles", "eyes", "rare", 280)
_add("monocle", "Monocle", "eyes", "rare", 300)
_add("retro3d", "3D Glasses", "eyes", "epic", 460, min_level=3)
_add("visor", "Cyber Visor", "eyes", "epic", 16, "stars", min_level=4)
_add("star_glasses", "Star Glasses", "eyes", "legendary", 0, desc="Reward: Star Student (Silver).", unlock={"ach": "star_student", "tier": 2})
_add("shades_gold", "Golden Shades", "eyes", "legendary", 0, desc="Reward: Coin Collector (Gold).", unlock={"ach": "coin_collector", "tier": 3})

# --- neckwear
_add("bowtie", "Bow Tie", "neck", "common", 90)
_add("bandana", "Bandana", "neck", "common", 110)
_add("scarf", "Winter Scarf", "neck", "rare", 240)
_add("pearls", "Pearl Necklace", "neck", "rare", 280)
_add("lei", "Flower Lei", "neck", "epic", 420, desc="Aloha from Oceania!", min_level=3)
_add("medal", "Gold Medal", "neck", "legendary", 0, desc="Reward: Daily Hero (Silver).", unlock={"ach": "daily_hero", "tier": 2})

# --- back
_add("backpack", "Backpack", "back", "common", 140)
_add("cape", "Hero Cape", "back", "rare", 320)
_add("butterfly", "Butterfly Wings", "back", "epic", 540, min_level=3)
_add("angel", "Angel Wings", "back", "epic", 22, "stars", min_level=4)
_add("jetpack", "Jetpack", "back", "epic", 25, "stars", min_level=5)
_add("dragon_wings", "Dragon Wings", "back", "legendary", 45, "stars", min_level=7)
_add("phoenix", "Phoenix Wings", "back", "legendary", 0, desc="Reward: Super Streak (Gold).", unlock={"ach": "streak", "tier": 3})

# --- trails
_add("sparkle", "Sparkle Trail", "trail", "common", 150)
_add("bubbles", "Bubble Trail", "trail", "rare", 260)
_add("leaves", "Leaf Trail", "trail", "rare", 260)
_add("hearts", "Heart Trail", "trail", "rare", 300)
_add("snow", "Snow Trail", "trail", "epic", 420, min_level=3)
_add("stars", "Star Trail", "trail", "epic", 18, "stars", min_level=4)
_add("rainbow", "Pastel Rainbow", "trail", "legendary", 40, "stars", min_level=6)
_add("bolts", "Spark Trail", "trail", "legendary", 0, desc="Reward: Quick Reflexes (Silver).", unlock={"ach": "quick_reflex", "tier": 2})

# --- pets
_add("birdie", "Birdie", "pet", "rare", 380, desc="A chirpy travel buddy.")
_add("kitty", "Kitty", "pet", "rare", 420)
_add("fishbowl", "Bubbles the Fish", "pet", "epic", 600, min_level=3)
_add("ghosty", "Ghosty", "pet", "epic", 640, min_level=3)
_add("robo", "Robo Drone", "pet", "epic", 25, "stars", min_level=5)
_add("star_sprite", "Star Sprite", "pet", "legendary", 40, "stars", min_level=6)
_add("brain_buddy", "Brain Buddy", "pet", "legendary", 0, desc="Reward: Memory Master (Gold).", unlock={"ach": "memory_master", "tier": 3})
_add("dragonling", "Dragonling", "pet", "legendary", 0, desc="Reward: Explorer (Silver).", unlock={"ach": "explorer", "tier": 2})

ITEMS = _I
BY_ID = {}
for _it in ITEMS:
    BY_ID[(_it["slot"], _it["id"])] = _it

RARITY_ORDER = {"common": 0, "rare": 1, "epic": 2, "legendary": 3}


def items_for(slot):
    lst = [i for i in ITEMS if i["slot"] == slot]
    return sorted(lst, key=lambda i: (RARITY_ORDER[i["rarity"]], i["unlock"] is not None, i["cur"] == "stars", i["price"]))


def item_key(slot, item_id):
    return f"{slot}:{item_id}"


DEFAULT_OUTFIT = {"skin": "mint", "hat": None, "eyes": None, "neck": None, "back": None, "trail": None, "pet": None}
DEFAULT_OWNED = ["skin:mint"]

# old save ids -> new keys
LEGACY_MAP = {
    "default": "skin:mint", "ruby": "skin:ruby", "sapphire": "skin:sapphire", "gold_slime": "skin:gold_slime",
    "cap": "hat:cap", "crown": "hat:crown", "sun": "eyes:sun", "nerd": "eyes:nerd",
}
