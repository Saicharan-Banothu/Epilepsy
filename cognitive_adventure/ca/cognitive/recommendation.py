"""RECOMMENDATION ENGINE - personalised training plan and the activities of every stage.

build_plan()   turns the profile + fired knowledge-base rules into a plan: activity weights,
               session settings (pacing, timers, success target), growth areas and the reasons.
StagePlanner   picks the gate activities of a stage for THIS child:
                 1. discovery - a newly unlocked activity is introduced the stage after it unlocks
                 2. growth    - one slot always trains one of the child's growth areas
                 3. variety   - the other slots avoid what was played in the last stages and mix
                                different kinds of activities (focus, memory, thinking, feelings ...)
               Each activity's level comes from that activity's own ability estimate, aimed at the
               plan's success target (about 75-85 %), so every quest keeps getting harder as the
               child improves - with new twists (rule changes) at higher levels.
"""
import random

from . import catalog
from .preprocessing import DOMAIN_LABELS

BASE_WEIGHTS = {
    # focus
    "lantern_watch": 1.0, "fish_school": 1.0, "shell_game": 0.9, "find_friend": 0.9, "fog_counter": 0.9,
    # self-control
    "sun_moon": 0.9, "signal_stop": 0.9, "guide_says": 0.8,
    # memory
    "backpack": 1.0, "little_chef": 1.0, "postcard": 0.7,
    # thinking & speed
    "star_trails": 0.8, "rule_detective": 0.7, "tower_planner": 0.8, "pattern_path": 0.8, "sorting_station": 0.7,
    # feelings
    "feelings": 0.7, "body_clues": 0.7, "thought_detective": 0.7, "brave_steps": 0.6, "friendship": 0.6,
    # learning
    "culture_quest": 0.8, "math_trail": 0.6,
}
DEFAULT_SESSION = {
    "stage_length": 1.0, "break_minutes": 20, "no_timers": False, "calm_visuals": False,
    "target_success": 0.75, "relaxed_speed": False, "extra_time": 1.0, "read_aloud": False,
    "reduce_motion": False, "difficulty_offset": 0,
}
CULTURE_SHARE = 0.38      # share of stages with a place quiz (it never repeats a question)


def build_plan(age, profile, actions, fired, patterns=None, emotion=None):
    fams = catalog.families_for_age(age, gates_only=True)
    weights = {f: max(0.05, BASE_WEIGHTS.get(f, 0.6) + actions["weights"].get(f, 0.0)) for f in fams}
    tot = sum(weights.values()) or 1.0
    weights = {f: round(w / tot, 4) for f, w in weights.items()}
    session = dict(DEFAULT_SESSION)
    session.update(actions["session"])
    focus = list((profile or {}).get("growth", []))
    strengths = list((profile or {}).get("strengths", []))
    advice = []
    for r in fired:
        advice.append({"text": r.get("plain", r["why"]), "why": r["why"], "evidence": r.get("evidence", ""),
                       "learned": bool(r.get("learned")), "id": r["id"]})
    if patterns and patterns.get("best_time"):
        advice.append({"text": f"Focus is usually best in the {patterns['best_time']} - a good time to play.",
                       "why": "Time-of-day pattern in this child's focus activities.",
                       "evidence": "This child's own results", "learned": True, "id": "T1"})
    if not advice:
        advice.append({"text": "Balanced profile: the game mixes all kinds of activities and steadily raises the challenge.",
                       "why": "", "evidence": "", "learned": False, "id": "B0"})
    return {"weights": weights, "session": session, "flags": actions["flags"], "focus": focus,
            "strengths": strengths, "advice": advice,
            "focus_labels": [DOMAIN_LABELS.get(d, d) for d in focus],
            "strength_labels": [DOMAIN_LABELS.get(d, d) for d in strengths]}


class StagePlanner:
    """Chooses the gate activities of a stage for this child."""

    def __init__(self, engine):
        self.engine = engine

    def _pick(self, pool, exclude, rng):
        eng = self.engine
        prior = {f: w for f, w in pool.items() if f not in exclude and w > 0}
        if not prior:
            return None
        return eng.bandit.sample(prior, rng=rng)

    def plan_stage(self, cont, country, stage, boss=False, rng=None):
        rng = rng or random.Random()
        eng = self.engine
        plan = eng.plan
        weights = dict(plan.get("weights") or {})
        unlocked = eng.unlocked_quests()
        pool = {f: weights.get(f, BASE_WEIGHTS.get(f, 0.5)) for f in unlocked}
        if not pool:
            pool = {"culture_quest": 1.0}
        # organic missions: games an unfinished daily mission needs come up more often today
        missions = getattr(getattr(eng, "app", None), "missions", None)
        need = missions.needed_families() if missions is not None else set()
        for f in need:
            if f in pool:
                pool[f] = pool[f] * 2.5 + 0.05
        recent = eng.store.get("recent_stages", [])
        last1 = set(recent[-1]) if recent else set()
        last2 = {f for st in recent[-2:] for f in st}
        met = set(eng.store.get("met", []))
        slots = 2 if boss else 3
        chosen = []

        def cat(f):
            return catalog.FAMILIES[f].get("cat")

        # 1) discovery: introduce a newly unlocked activity (postcard only on non-boss stages)
        fresh = [f for f in unlocked if f not in met and not (boss and f == "postcard")]
        if fresh:
            chosen.append(fresh[0])
        # 2) growth area (tailoring guarantee)
        focus = set(plan.get("focus") or [])
        growth = {f: w for f, w in pool.items() if catalog.FAMILIES[f].get("domain") in focus and f != "postcard"}
        if growth and not any(catalog.FAMILIES[f].get("domain") in focus for f in chosen):
            f = self._pick(growth, set(chosen) | last1, rng)      # never the same game two stages running
            if f:
                chosen.append(f)
        # 3) worries / feelings flagged: a feelings activity at least every other stage
        flags = set(plan.get("flags") or [])
        if ({"relaxation_first", "coping_prompts"} & flags) and len(chosen) < slots:
            feel = {f: w for f, w in pool.items() if cat(f) == "feelings"}
            if feel and not any(cat(f) == "feelings" for f in chosen) and not any(cat(f) == "feelings" for f in last1):
                f = self._pick(feel, set(chosen) | last2, rng) or self._pick(feel, set(chosen), rng)
                if f:
                    chosen.append(f)
        # 4) a place quiz in some stages (learning about the city) - never twice in a row
        want_quiz = ("culture_quest" in pool and len(chosen) < slots and "culture_quest" not in chosen and
                     "culture_quest" not in last1 and ("culture_quest" in need or rng.random() < CULTURE_SHARE))
        if want_quiz:
            chosen.append("culture_quest")
        # 5) variety: different kinds of activity, nothing from the last stage if possible
        while len(chosen) < slots:
            cats = {cat(f) for f in chosen}
            prior = {f: (w * (0.2 if cat(f) in cats else 1.0) * (0.35 if f in last2 else 1.0))
                     for f, w in pool.items() if f != "culture_quest"}
            if boss:
                prior.pop("postcard", None)
            f = self._pick(prior, set(chosen) | last1, rng) or self._pick(prior, set(chosen), rng)
            if f is None:
                break
            chosen.append(f)
        chosen = chosen[:slots]
        if "postcard" in chosen:                   # delayed recall: the LAST gate of the stage
            chosen.remove("postcard")
            chosen.append("postcard")
        session = plan.get("session", DEFAULT_SESSION)
        target = session.get("target_success", 0.75)
        offset = session.get("difficulty_offset", 0) + eng.today_offset()
        specs = []
        for f in chosen:
            fam = catalog.FAMILIES[f]
            lvl = eng.level_for(f, target, offset)
            spec = {"family": f, "skill": fam["skill"], "level": lvl, "place": (cont, country, stage),
                    "new": f not in met}
            if f == "postcard":
                from ..exercises.quests_memory import postcard_items
                spec["items"] = postcard_items(lvl, rng)
                spec["encoded"] = False
            specs.append(spec)
        parts = []
        if boss:
            # City Guardian: two skills the child already knows, one from a growth area
            known = [f for f in unlocked if f in met and f not in chosen and f != "postcard"]
            gpool = [f for f in known if catalog.FAMILIES[f].get("domain") in focus]
            if gpool:
                parts.append(rng.choice(gpool))
            others = [f for f in known if f not in parts and cat(f) not in {cat(p) for p in parts}]
            rng.shuffle(others)
            for f in others:
                if len(parts) >= 2:
                    break
                parts.append(f)
            for f in ("backpack", "lantern_watch", "sun_moon", "culture_quest"):
                if len(parts) >= 2:
                    break
                if f in pool and f not in parts and f not in chosen:
                    parts.append(f)
            specs.append({"family": "boss", "skill": None, "level": 0, "place": (cont, country, stage),
                          "parts": [{"family": f, "skill": catalog.FAMILIES[f]["skill"],
                                     "level": eng.level_for(f, target, offset)} for f in parts[:2]]})
        eng.store["recent_stages"] = (recent + [chosen + parts])[-4:]
        eng.store["last_stage_families"] = [s["family"] for s in specs]
        return specs
