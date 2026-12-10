"""Player save model: defaults, migration from the v1 save format, helpers."""
import copy
import datetime
import hashlib
import json
import os

from . import host, items
from .config import WORLDS_DATA

SAVE_KEY = "save_v2.json"

DEFAULT_SETTINGS = {
    "music_vol": 0.5,
    "sfx_vol": 0.8,
    "voice": True,             # read questions aloud
    "chatter": False,          # avatar speaks random lines in the lobby
    "reduce_motion": False,
    "screen_shake": True,
    "particles": "high",      # low / medium / high
    "break_minutes": 20,      # gentle break reminder; 0 = off
    "touch_controls": "auto",  # auto / on / off
    "button_size": "medium",  # small / medium / large
    "left_handed": False,
    "game_speed": "normal",   # relaxed / normal
    "fullscreen": False,
    "show_fps": False,
    "view_size": "auto",      # gameplay camera: auto (bigger on phones) / normal / big / bigger
    "show_tracker": True,     # mission tracker in the HUD
}

DEFAULT_STATS = {
    "coins_collected": 0, "correct_answers": 0, "first_try": 0, "memory_perfect": 0, "fast_reactions": 0,
    "stages_completed": 0, "three_star_stages": 0, "breathing_done": 0, "items_owned": 1, "bounces": 0,
    "mystery_boxes": 0, "gates_opened": 0, "jumps": 0, "daily_claimed": 0, "best_streak": 0,
    "continents_unlocked": 1, "play_seconds": 0, "no_fall_stages": 0, "logic_correct": 0,
    "geo_correct": 0, "math_correct": 0, "questions_answered": 0, "best_reaction_ms": 0,
    "best_memory_len": 0, "calm_breaks": 0, "false_starts": 0,
}


def default_save():
    return {
        "version": 2,
        "player_name": "Explorer",
        "coins": 0, "stars": 0, "xp": 0, "level": 1,
        "unlocked": {"1": [0]},
        "unlocked_stages": {"1-0": [0]},
        "stage_stars": {},
        "owned": list(items.DEFAULT_OWNED),
        "outfit": dict(items.DEFAULT_OUTFIT),
        "seen_items": [],
        "settings": dict(DEFAULT_SETTINGS),
        "stats": dict(DEFAULT_STATS),
        "missions": {},
        "achievements": {},
        "history_log": [],
        "sessions": [],
        "surveys": [],
        "moods": [],
        "difficulty": 1,
        "session_number": 0,
        "last_play_date": "",
        "play_streak": 0,
        "seen_questions": [],
        "therapist_pin": "1234",
        "tutorial_done": False,
        "created": datetime.date.today().isoformat(),
    }


def _merge_defaults(data, defaults):
    for k, v in defaults.items():
        if k not in data:
            data[k] = copy.deepcopy(v)
        elif isinstance(v, dict) and isinstance(data[k], dict) and k in ("settings", "stats", "outfit"):
            for k2, v2 in v.items():
                data[k].setdefault(k2, v2)
    return data


def migrate_v1(old):
    """Convert the original game's save_data.json into the v2 format."""
    s = default_save()
    s["coins"] = int(old.get("total_coins", 0))
    s["stars"] = int(old.get("insight_stars", old.get("intellect_stars", old.get("memory_shards", 0))))
    s["xp"] = int(old.get("exp", 0))
    s["level"] = int(old.get("level", 1))
    uw = old.get("unlocked_worlds")
    if isinstance(uw, dict) and uw:
        s["unlocked"] = {str(k): sorted(set(int(x) for x in v)) for k, v in uw.items()}
    us = old.get("unlocked_stages")
    if isinstance(us, dict) and us:
        s["unlocked_stages"] = {k: sorted(set(int(x) for x in v)) for k, v in us.items()}
    owned = set(items.DEFAULT_OWNED)
    for o in old.get("owned_items", []):
        if o in items.LEGACY_MAP:
            owned.add(items.LEGACY_MAP[o])
    s["owned"] = sorted(owned)
    col = old.get("equipped_color", old.get("equipped_item", "default"))
    if col in ("ruby", "sapphire", "gold_slime"):
        s["outfit"]["skin"] = col
    if old.get("equipped_hat") in ("cap", "crown"):
        s["outfit"]["hat"] = old["equipped_hat"]
    if old.get("equipped_glasses") in ("sun", "nerd"):
        s["outfit"]["eyes"] = old["equipped_glasses"]
    s["settings"]["music_vol"] = float(old.get("vol_music", 0.5))
    s["settings"]["sfx_vol"] = max(0.5, float(old.get("vol_sfx", 0.8)))
    s["history_log"] = [h for h in old.get("history_log", []) if isinstance(h, dict)]
    for h in s["history_log"]:
        key = f"{h.get('w', 1)}-{h.get('c', 0)}-{h.get('s', 0)}"
        s["stage_stars"][key] = max(s["stage_stars"].get(key, 0), 1)
    s["difficulty"] = int(old.get("difficulty_level", 1))
    s["session_number"] = int(old.get("session_number", 0))
    s["last_play_date"] = old.get("last_play_date", "")
    s["play_streak"] = int(old.get("play_streak", 0))
    s["seen_questions"] = list(old.get("seen_questions", []))[-200:]
    st = s["stats"]
    st["stages_completed"] = len(s["history_log"])
    st["items_owned"] = len(s["owned"])
    st["best_streak"] = s["play_streak"]
    st["continents_unlocked"] = len(s["unlocked"])
    return s


def load(key=SAVE_KEY, legacy_import=True):
    """Load one child's save. A missing save starts fresh (or, for the very first profile on a
    desktop that still has the original game's save_data.json, imports that)."""
    data = host.load_json(key)
    if data is None:
        # first launch of v2: look for the original game's save next to the project
        legacy = None
        if legacy_import and not host.IS_WEB:
            for p in (os.path.join(host.BASE_DIR, "..", "save_data.json"), os.path.join(host.BASE_DIR, "..", "saves", "save_data.json")):
                if os.path.exists(p):
                    try:
                        with open(p, "r", encoding="utf-8") as f:
                            legacy = json.load(f)
                        break
                    except (OSError, ValueError):
                        pass
        data = migrate_v1(legacy) if legacy else default_save()
    return normalize(data)


def normalize(data):
    """Fill in missing fields and repair references (also used for saves restored from the cloud)."""
    if not isinstance(data, dict):
        data = default_save()
    data = _merge_defaults(data, default_save())
    # never let a broken outfit reference crash rendering
    for slot, val in list(data["outfit"].items()):
        if val is not None and (slot, val) not in items.BY_ID:
            data["outfit"][slot] = items.DEFAULT_OUTFIT.get(slot)
    return data


def trim(data):
    """Keep the save compact: cap the long-running logs."""
    data["history_log"] = data["history_log"][-300:]
    data["sessions"] = data["sessions"][-300:]
    data["moods"] = data["moods"][-200:]
    data["seen_questions"] = data["seen_questions"][-250:]
    return data


def save(data, key=SAVE_KEY):
    return host.save_json(key, trim(data))


def progress_fingerprint(data):
    """Short hash of the parts of a save that only change when the child actually plays or a
    grown-up changes something - not the bookkeeping done at every app start (session counter,
    login streak, daily missions) and not device preferences (volume, full screen). Cloud sync
    uses it to tell "this device has new progress" from "this device was only opened"."""
    cog = data.get("cognitive") or {}
    sess = data.get("sessions") or []
    evs = cog.get("events") or []
    key = [
        data.get("player_name"), data.get("coins"), data.get("stars"), data.get("xp"), data.get("level"),
        data.get("unlocked"), data.get("unlocked_stages"), data.get("stage_stars"), sorted(data.get("owned") or []),
        data.get("outfit"), data.get("achievements"), data.get("child"), data.get("checkin_done"),
        data.get("tutorial_done"), len(sess), sess[-1].get("ts", "") if sess else "",
        len(data.get("moods") or []), len(data.get("surveys") or []), len(cog.get("assessments") or []),
        len(evs), evs[-1].get("ts", "") if evs else "",
    ]
    raw = json.dumps(key, sort_keys=True, default=str, separators=(",", ":"))
    return hashlib.sha1(raw.encode("utf-8")).hexdigest()[:16]


def summary(data):
    """What a profile card shows without loading the whole save."""
    stars = data.get("stage_stars") or {}
    return {
        "name": data.get("player_name", "Explorer"), "level": int(data.get("level", 1)),
        "stars": int(data.get("stars", 0)), "coins": int(data.get("coins", 0)),
        "stages": len([k for k, v in stars.items() if v]), "outfit": dict(data.get("outfit") or {}),
        "age": (data.get("child") or {}).get("age"), "checkin": bool(data.get("checkin_done")),
        "last_played": data.get("last_play_date", ""),
    }


# ----------------------------------------------------------------------------- helpers
def xp_needed(level):
    return 100 + (level - 1) * 40


LEVEL_TITLES = [
    (1, "Curious Cub"), (3, "Bright Explorer"), (5, "Puzzle Pathfinder"), (8, "Memory Ranger"),
    (12, "Focus Hero"), (16, "Wisdom Voyager"), (20, "Legendary Thinker"),
]


def level_title(level):
    t = LEVEL_TITLES[0][1]
    for lv, name in LEVEL_TITLES:
        if level >= lv:
            t = name
    return t


def stage_key(c, k, s):
    return f"{c}-{k}-{s}"


def total_stages():
    return sum(len(v) * 3 for v in WORLDS_DATA.values())


def is_stage_unlocked(data, c, k, s):
    return s in data["unlocked_stages"].get(f"{c}-{k}", [])


def next_stage(data):
    """The next unfinished, unlocked stage in world order (the 'story' destination)."""
    for c in sorted(WORLDS_DATA):
        for k in range(len(WORLDS_DATA[c])):
            for s in range(3):
                if is_stage_unlocked(data, c, k, s) and stage_key(c, k, s) not in data["stage_stars"]:
                    return c, k, s
    # everything done: replay the hardest unlocked stage for 3 stars
    for c in sorted(WORLDS_DATA, reverse=True):
        for k in range(len(WORLDS_DATA[c]) - 1, -1, -1):
            for s in (2, 1, 0):
                if is_stage_unlocked(data, c, k, s) and data["stage_stars"].get(stage_key(c, k, s), 0) < 3:
                    return c, k, s
    return 1, 0, 0


def continent_progress(data, c):
    n = len(WORLDS_DATA[c]) * 3
    done = sum(1 for k in range(len(WORLDS_DATA[c])) for s in range(3) if stage_key(c, k, s) in data["stage_stars"])
    stars = sum(data["stage_stars"].get(stage_key(c, k, s), 0) for k in range(len(WORLDS_DATA[c])) for s in range(3))
    return done, n, stars


def unlock_after(data, c, k, s):
    """Unlock the next stage/country/continent. Returns a description of what opened (or None)."""
    if s < 2:
        lst = data["unlocked_stages"].setdefault(f"{c}-{k}", [])
        if s + 1 not in lst:
            lst.append(s + 1)
            return ("stage", c, k, s + 1)
        return None
    if k < len(WORLDS_DATA[c]) - 1:
        lst = data["unlocked"].setdefault(str(c), [])
        if k + 1 not in lst:
            lst.append(k + 1)
            data["unlocked_stages"].setdefault(f"{c}-{k + 1}", [0])
            return ("country", c, k + 1, 0)
        return None
    if c + 1 in WORLDS_DATA and str(c + 1) not in data["unlocked"]:
        data["unlocked"][str(c + 1)] = [0]
        data["unlocked_stages"].setdefault(f"{c + 1}-0", [0])
        data["stats"]["continents_unlocked"] = len(data["unlocked"])
        return ("continent", c + 1, 0, 0)
    return None


def today():
    return datetime.date.today().isoformat()
