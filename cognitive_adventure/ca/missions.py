"""Mission system: Journey (story) quests, Daily missions, tiered Achievements.

Everything is event driven - the game calls `emit()` whenever something happens and
progress updates live, so missions are always trackable in the HUD while playing.
"""
import random

from . import state, items
from .config import WORLDS_DATA, GOLD, STAR, GREEN, BLUE, PURPLE, ORANGE, PINK, TEAL

# ----------------------------------------------------------------------------- daily templates
# group: play / brain / special  (one of each is picked every day)
DAILY = [
    {"kind": "coins", "group": "play", "event": "coin", "text": "Collect {n} coins", "range": (30, 80), "icon": "coin", "col": GOLD},
    {"kind": "stages", "group": "play", "event": "stage_complete", "text": "Complete {n} stages", "range": (2, 3), "icon": "flag", "col": GREEN},
    {"kind": "gates", "group": "play", "event": "gate", "text": "Open {n} gates", "range": (4, 7), "icon": "lock", "col": TEAL},
    {"kind": "exercises", "group": "brain", "event": "exercise", "text": "Finish {n} brain games", "range": (3, 6), "icon": "brain", "col": PINK},
    {"kind": "focus", "group": "brain", "event": "exercise", "filter": "focus", "text": "Play {n} focus games", "range": (2, 4), "icon": "target", "col": BLUE},
    {"kind": "explore", "group": "brain", "event": "exercise", "filter": "explore", "text": "Finish {n} Explorer Quizzes", "range": (1, 3), "icon": "globe", "col": BLUE},
    {"kind": "feelings", "group": "brain", "event": "exercise", "filter": "feelings", "text": "Help {n} friends feel better", "range": (1, 2), "icon": "heart", "col": PINK},
    {"kind": "maths", "group": "brain", "event": "exercise", "filter": "maths", "text": "Solve {n} maths trails", "range": (1, 2), "icon": "coin", "col": GOLD},
    {"kind": "memory", "group": "brain", "event": "memory_perfect", "text": "Perfect {n} memory games", "range": (1, 2), "icon": "cards", "col": PURPLE},
    {"kind": "thinking", "group": "brain", "event": "exercise", "filter": "thinking", "text": "Solve {n} thinking puzzles", "range": (1, 3), "icon": "bulb", "col": PURPLE},
    {"kind": "control", "group": "brain", "event": "exercise", "filter": "control", "text": "Play {n} stop & think games", "range": (1, 3), "icon": "hand", "col": ORANGE},
    # legacy kinds: never picked any more, kept so a mission list saved by an older version still loads
    {"kind": "correct", "group": "legacy", "event": "correct", "text": "Answer {n} questions correctly", "range": (4, 8), "icon": "brain", "col": PINK},
    {"kind": "first_try", "group": "legacy", "event": "correct", "filter": "first_try", "text": "Get {n} answers right on the first try", "range": (3, 5), "icon": "target", "col": PINK},
    {"kind": "logic", "group": "legacy", "event": "correct", "filter": "logic", "text": "Solve {n} logic puzzles", "range": (2, 4), "icon": "bulb", "col": PURPLE},
    {"kind": "geo", "group": "legacy", "event": "correct", "filter": "geography", "text": "Answer {n} world questions", "range": (2, 4), "icon": "globe", "col": BLUE},
    {"kind": "reaction", "group": "brain", "event": "reaction", "filter": "fast", "text": "React super fast {n} times", "range": (2, 4), "icon": "bolt", "col": ORANGE},
    {"kind": "no_fall", "group": "special", "event": "stage_complete", "filter": "no_fall", "text": "Finish a stage with no falls", "range": (1, 1), "icon": "heart", "col": PINK},
    {"kind": "three_star", "group": "special", "event": "stage_complete", "filter": "three_star", "text": "Earn 3 stars on a stage", "range": (1, 1), "icon": "star", "col": STAR},
    {"kind": "boxes", "group": "special", "event": "mystery_box", "text": "Open {n} mystery boxes", "range": (2, 4), "icon": "gift", "col": ORANGE},
    {"kind": "bounce", "group": "special", "event": "bounce", "text": "Use {n} bounce pads", "range": (3, 6), "icon": "sparkle", "col": PINK},
    {"kind": "calm", "group": "special", "event": "breathing", "text": "Relax on Calm Island", "range": (1, 1), "icon": "wind", "col": TEAL},
]
DAILY_BY_KIND = {d["kind"]: d for d in DAILY}
# the exercise families that can complete each brain mission: a mission is only picked when the
# child's age gives access to them, and the stage planner offers them more often until it is done
MISSION_NEEDS = {
    "focus": ("lantern_watch", "fish_school", "shell_game", "find_friend", "fog_counter"),
    "explore": ("culture_quest",), "maths": ("math_trail",),
    "feelings": ("feelings", "body_clues", "thought_detective", "brave_steps", "friendship"),
    "memory": ("backpack", "little_chef", "postcard"),
    "reaction": ("sorting_station", "signal_stop"),
    "thinking": ("star_trails", "rule_detective", "tower_planner", "pattern_path"),
    "control": ("sun_moon", "signal_stop", "guide_says"),
}
DAILY_BONUS = {"coins": 100, "stars": 3}

# ----------------------------------------------------------------------------- achievements
ACHIEVEMENTS = [
    {"id": "coin_collector", "name": "Coin Collector", "stat": "coins_collected", "tiers": [100, 500, 2000], "icon": "coin", "desc": "Collect coins"},
    {"id": "sharp_mind", "name": "Sharp Mind", "stat": "correct_answers", "tiers": [20, 100, 300], "icon": "brain", "desc": "Brain challenges completed"},
    {"id": "memory_master", "name": "Memory Master", "stat": "memory_perfect", "tiers": [3, 15, 40], "icon": "cards", "desc": "Perfect memory games"},
    {"id": "quick_reflex", "name": "Quick Reflexes", "stat": "fast_reactions", "tiers": [3, 12, 30], "icon": "bolt", "desc": "Reactions under 0.7 s"},
    {"id": "globe_trotter", "name": "Globe Trotter", "stat": "stages_completed", "tiers": [5, 25, 60], "icon": "globe", "desc": "Complete stages"},
    {"id": "star_student", "name": "Star Student", "stat": "three_star_stages", "tiers": [3, 12, 30], "icon": "star", "desc": "3-star stages"},
    {"id": "daily_hero", "name": "Daily Hero", "stat": "daily_claimed", "tiers": [5, 20, 50], "icon": "scroll", "desc": "Daily missions done"},
    {"id": "streak", "name": "Super Streak", "stat": "best_streak", "tiers": [3, 7, 14], "icon": "flame", "desc": "Days played in a row"},
    {"id": "calm_master", "name": "Calm Champion", "stat": "breathing_done", "tiers": [3, 10, 25], "icon": "wind", "desc": "Calm breaks taken"},
    {"id": "fashionista", "name": "Fashionista", "stat": "items_owned", "tiers": [5, 15, 30], "icon": "shirt", "desc": "Wardrobe items owned"},
    {"id": "explorer", "name": "Explorer", "stat": "continents_unlocked", "tiers": [2, 4, 7], "icon": "map", "desc": "Continents reached"},
    {"id": "bouncer", "name": "Bounce Master", "stat": "bounces", "tiers": [10, 50, 150], "icon": "sparkle", "desc": "Bounce pads used"},
]
ACH_BY_ID = {a["id"]: a for a in ACHIEVEMENTS}
TIER_REWARD = [{"coins": 50, "stars": 1}, {"coins": 120, "stars": 3}, {"coins": 250, "stars": 6}]
TIER_NAMES = ["Bronze", "Silver", "Gold"]


def item_rewards_for(ach_id, tier):
    return [i for i in items.ITEMS if i["unlock"] and i["unlock"].get("ach") == ach_id and i["unlock"].get("tier") == tier]


class Missions:
    def __init__(self, app):
        self.app = app
        self.pulse = {}  # key -> frames of HUD highlight after progress

    @property
    def save(self):
        return self.app.save

    @property
    def m(self):
        return self.save.setdefault("missions", {})

    # ------------------------------------------------------------------ daily
    def ensure_daily(self):
        today = state.today()
        if self.m.get("daily_date") == today and self.m.get("daily"):
            return
        rng = random.Random(today + self.save.get("player_name", ""))
        diff = self.save.get("difficulty", 1)
        f = min(1.0, (diff - 1) / 9.0)
        from .cognitive import catalog
        age = int((self.save.get("child") or {}).get("age") or 9)
        allowed = set(catalog.families_for_age(age, gates_only=True))
        picks = []
        for grp in ("play", "brain", "special"):
            opts = [d for d in DAILY if d["group"] == grp
                    and (d["kind"] not in MISSION_NEEDS or allowed & set(MISSION_NEEDS[d["kind"]]))]
            picks.append(rng.choice(opts))
        lst = []
        for d in picks:
            lo, hi = d["range"]
            n = int(round(lo + (hi - lo) * f))
            reward = {"coins": 40 + 10 * (n if n < 10 else n // 10) + int(f * 30), "stars": 1 + (1 if d["group"] == "brain" else 0)}
            lst.append({"kind": d["kind"], "target": n, "progress": 0, "claimed": False, "reward": reward})
        self.m["daily_date"] = today
        self.m["daily"] = lst
        self.m["daily_bonus_claimed"] = False

    def daily(self):
        self.ensure_daily()
        return self.m["daily"]

    def needed_families(self):
        """Exercise families that unfinished daily missions are waiting for (stage planner hint)."""
        need = set()
        for d in self.m.get("daily") or []:
            if d["progress"] < d["target"]:
                need.update(MISSION_NEEDS.get(d["kind"], ()))
        return need

    def daily_text(self, d):
        n = d["target"]
        txt = DAILY_BY_KIND[d["kind"]]["text"]
        if n == 1 and "{n}" in txt:                       # "Finish 1 Explorer Quiz", not "1 Explorer Quizzes"
            head, _, tail = txt.partition("{n}")
            words = tail.split(" ")
            for i, w in enumerate(words):
                if w in ("maths", "focus", "s", "") or not w.endswith("s"):
                    continue
                words[i] = w[:-3] if w.endswith("zzes") else w[:-2] if w.endswith("xes") else w[:-1]
                break
            txt = head + "{n}" + " ".join(words)
        return txt.format(n=n)

    # ------------------------------------------------------------------ story
    def story(self):
        """Current journey quest derived from progression."""
        c, k, s = state.next_stage(self.save)
        country = WORLDS_DATA[c][k]
        city = country["cities"][s]
        done = state.stage_key(c, k, s) in self.save["stage_stars"]
        if done:  # replaying for stars
            stars = self.save["stage_stars"].get(state.stage_key(c, k, s), 0)
            return {"key": "story", "text": f"Earn 3 stars in {city}", "progress": stars, "target": 3, "icon": "star",
                    "col": STAR, "dest": (c, k, s)}
        return {"key": "story", "text": f"Travel to {city}, {country['name']}", "progress": 0, "target": 1, "icon": "pin",
                "col": GREEN, "dest": (c, k, s)}

    def chapter(self):
        c, k, s = state.next_stage(self.save)
        country = WORLDS_DATA[c][k]
        done = sum(1 for i in range(3) if state.stage_key(c, k, i) in self.save["stage_stars"])
        return {"key": "chapter", "text": f"Explore all of {country['name']}", "progress": done, "target": 3, "icon": "map",
                "col": BLUE}

    # ------------------------------------------------------------------ achievements
    def ach_status(self, a):
        """(claimed_tier, reachable_tier, value, next_target)"""
        val = self.save["stats"].get(a["stat"], 0)
        claimed = self.save["achievements"].get(a["id"], 0)
        reach = sum(1 for t in a["tiers"] if val >= t)
        nxt = a["tiers"][min(claimed, 2)]
        return claimed, reach, val, nxt

    def claimable_count(self):
        n = sum(1 for d in self.daily() if d["progress"] >= d["target"] and not d["claimed"])
        if self.daily_all_claimed() and not self.m.get("daily_bonus_claimed"):
            n += 1
        for a in ACHIEVEMENTS:
            claimed, reach, _, _ = self.ach_status(a)
            if reach > claimed:
                n += 1
        return n

    def daily_all_claimed(self):
        return all(d["claimed"] for d in self.daily())

    # ------------------------------------------------------------------ events
    def emit(self, event, amount=1, **ctx):
        self.ensure_daily()
        for i, d in enumerate(self.m["daily"]):
            tpl = DAILY_BY_KIND[d["kind"]]
            if tpl["event"] != event or d["progress"] >= d["target"]:
                continue
            flt = tpl.get("filter")
            if flt == "first_try" and not ctx.get("first_try"):
                continue
            if flt in ("logic", "geography", "focus", "explore", "feelings", "maths") and ctx.get("category") != flt:
                continue
            if flt == "fast" and not (0 < ctx.get("ms", 99999) < 700):
                continue
            if flt == "no_fall" and ctx.get("falls", 1) != 0:
                continue
            if flt == "three_star" and ctx.get("stars", 0) < 3:
                continue
            d["progress"] = min(d["target"], d["progress"] + amount)
            self.pulse[f"daily:{i}"] = 40
            if d["progress"] >= d["target"]:
                self.app.toasts.push("Mission complete!", self.daily_text(d), tpl["icon"], tpl["col"], "mission")
        self.check_achievements()
        self.app.mark_dirty()

    def check_achievements(self):
        notified = self.m.setdefault("ach_notified", {})
        for a in ACHIEVEMENTS:
            _, reach, _, _ = self.ach_status(a)
            if reach > notified.get(a["id"], 0):
                notified[a["id"]] = reach
                self.app.toasts.push(f"Badge earned: {a['name']} {TIER_NAMES[reach - 1]}!",
                                     "Claim your reward in Missions", a["icon"], GOLD, "star")

    # ------------------------------------------------------------------ claiming
    def claim_daily(self, i):
        d = self.m["daily"][i]
        if d["claimed"] or d["progress"] < d["target"]:
            return False
        d["claimed"] = True
        self.save["stats"]["daily_claimed"] += 1
        self.app.grant(d["reward"]["coins"], d["reward"]["stars"])
        self.check_achievements()
        return True

    def claim_daily_bonus(self):
        if not self.daily_all_claimed() or self.m.get("daily_bonus_claimed"):
            return False
        self.m["daily_bonus_claimed"] = True
        self.app.grant(DAILY_BONUS["coins"], DAILY_BONUS["stars"])
        return True

    def claim_ach(self, ach_id):
        a = ACH_BY_ID[ach_id]
        claimed, reach, _, _ = self.ach_status(a)
        if reach <= claimed:
            return []
        tier = claimed + 1
        self.save["achievements"][ach_id] = tier
        r = TIER_REWARD[tier - 1]
        self.app.grant(r["coins"], r["stars"])
        unlocked = []
        for it in item_rewards_for(ach_id, tier):
            key = items.item_key(it["slot"], it["id"])
            if key not in self.save["owned"]:
                self.save["owned"].append(key)
                self.save["stats"]["items_owned"] = len(self.save["owned"])
                unlocked.append(it)
        self.check_achievements()
        return unlocked

    # ------------------------------------------------------------------ HUD tracker
    def tracked(self):
        """Up to two entries for the in-game tracker."""
        out = []
        key = self.m.get("tracked", "story")
        if key.startswith("daily:"):
            i = int(key.split(":")[1])
            if i < len(self.daily()) and not self.daily()[i]["claimed"]:
                out.append(self._daily_entry(i))
        elif key.startswith("ach:"):
            a = ACH_BY_ID.get(key[4:])
            if a:
                claimed, reach, val, nxt = self.ach_status(a)
                if claimed < 3:
                    out.append({"key": key, "text": f"{a['name']}: {a['desc']}", "progress": min(val, nxt), "target": nxt,
                                "icon": a["icon"], "col": GOLD})
        if not out:
            out.append(self.story())
        # add the daily mission closest to completion (not yet done)
        best, best_f = None, -1
        for i, d in enumerate(self.daily()):
            if d["progress"] >= d["target"]:
                continue
            f = d["progress"] / d["target"]
            if f > best_f and f"daily:{i}" != out[0]["key"]:
                best, best_f = i, f
        if best is not None:
            out.append(self._daily_entry(best))
        return out

    def _daily_entry(self, i):
        d = self.daily()[i]
        tpl = DAILY_BY_KIND[d["kind"]]
        return {"key": f"daily:{i}", "text": self.daily_text(d), "progress": d["progress"], "target": d["target"],
                "icon": tpl["icon"], "col": tpl["col"]}

    def tick(self):
        for k in list(self.pulse):
            self.pulse[k] -= 1
            if self.pulse[k] <= 0:
                del self.pulse[k]
