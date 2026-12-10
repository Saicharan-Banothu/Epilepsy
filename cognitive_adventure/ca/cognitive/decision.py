"""COGNITIVE INTELLIGENCE & DECISION ENGINE
  * Cognitive profiling       - fused domain scores + soft prototype classification
  * Attention pattern analysis - lapse detection, focus consistency, best time of day
  * Emotion & anxiety mapping  - mood check-ins, self-report and behaviour -> emotional state
  * Rule-based reasoning       - facts -> knowledge-base inference (see knowledge.py)
"""
import math

from . import preprocessing as pre

DOMAINS = ["attention", "inhibition", "memory", "speed", "flexibility", "emotional", "calm"]
# activities with a steady stream of timed responses (used for focus-consistency)
RT_FAMILIES = ("focus_watch", "go_nogo", "lightning", "n_back", "lantern_watch", "fish_school", "sun_moon",
               "signal_stop", "sorting_station")

# Strength-based archetypes (kid-facing names are always positive).
PROTOTYPES = {
    "all_rounder": {"name": "All-Round Explorer", "kid": "Super Explorer", "vec": {},
                    "about": "Skills are balanced; the game keeps raising the challenge."},
    "focus_builder": {"name": "Focus Builder", "kid": "Eagle-Eye Explorer in training", "vec": {"attention": -1.4, "speed": -0.4},
                      "about": "Attention practice first: short stages, focus games, regular breaks."},
    "steady_stopper": {"name": "Self-Control Builder", "kid": "Wise Owl Explorer in training", "vec": {"inhibition": -1.4, "attention": -0.6},
                       "about": "Practising 'stop and think' with wait-and-go games."},
    "memory_builder": {"name": "Memory Builder", "kid": "Elephant-Memory Explorer in training", "vec": {"memory": -1.4},
                       "about": "Working-memory practice with sights and sounds together."},
    "calm_builder": {"name": "Calm Builder", "kid": "Brave Turtle Explorer", "vec": {"calm": -1.4, "emotional": -0.5},
                     "about": "Calm, timer-free play with relaxation and confidence-building successes."},
    "feelings_builder": {"name": "Feelings Builder", "kid": "Big-Heart Explorer", "vec": {"emotional": -1.4, "calm": -0.4},
                         "about": "Recognising feelings and practising coping strategies."},
    "steady_pace": {"name": "Steady-Pace Builder", "kid": "Steady Tortoise Explorer", "vec": {"speed": -1.4, "attention": -0.3},
                    "about": "Extra time on every task with gentle speed practice."},
    "flex_builder": {"name": "Flexibility Builder", "kid": "Shape-Shifter Explorer", "vec": {"flexibility": -1.4},
                     "about": "Rule-switching games to build flexible thinking."},
}


# ----------------------------------------------------------------------------- profiling
def classify(domain_z, tau=0.9):
    """Soft nearest-prototype classification (Gaussian kernel over the 7-D domain space).
    Missing domains are ignored. Returns [(proto_id, probability)] sorted."""
    known = {d: z for d, z in domain_z.items() if z is not None}
    if not known:
        return [("all_rounder", 1.0)]
    scores = {}
    for pid, p in PROTOTYPES.items():
        d2 = 0.0
        for d, z in known.items():
            target = p["vec"].get(d, 0.0 if pid != "all_rounder" else max(0.0, z))
            d2 += (z - target) ** 2
        scores[pid] = -d2 / (2 * tau * tau)
    m = max(scores.values())
    ex = {k: math.exp(v - m) for k, v in scores.items()}
    tot = sum(ex.values())
    return sorted(((k, v / tot) for k, v in ex.items()), key=lambda kv: -kv[1])


def strengths_and_growth(domain_z):
    s = sorted(((d, z) for d, z in domain_z.items() if z is not None), key=lambda kv: -kv[1])
    strengths = [d for d, z in s if z >= 0.4][:3]
    growth = [d for d, z in reversed(s) if z <= -0.5][:3]
    return strengths, growth


def build_profile(perf_z, parent_concern, child_concern, age, gameplay_z=None):
    """Fuse sources (Claim 3), optionally blending in recent gameplay evidence."""
    perf = dict(perf_z or {})
    if gameplay_z:
        for k, gz in gameplay_z.items():
            if gz is None:
                continue
            perf[k] = gz if k not in perf or perf[k] is None else 0.5 * perf[k] + 0.5 * gz
    dz = pre.fuse(perf, parent_concern or {}, child_concern or {}, age)
    probs = classify(dz)
    strengths, growth = strengths_and_growth(dz)
    return {
        "z": {d: (None if z is None else round(z, 2)) for d, z in dz.items()},
        "index": {d: (None if z is None else pre.to_index(z)) for d, z in dz.items()},
        "archetype": probs[0][0], "archetypes": [(k, round(v, 3)) for k, v in probs[:3]],
        "strengths": strengths, "growth": growth,
    }


# ----------------------------------------------------------------------------- attention patterns
def detect_lapses(rts, missed=0, baseline_median=None):
    """Robust lapse detection in one response series: RT > max(2500 ms, 3x child's median)."""
    v = [r for r in rts if r]
    med = baseline_median or (pre.median(v) if v else 800)
    thr = max(2500.0, 3.0 * med)
    return sum(1 for r in v if r > thr) + missed


def attention_patterns(events, sessions):
    """Summaries for the dashboard and the reasoner."""
    ex = [e for e in events if e.get("kind") == "exercise"]
    lapses = [e for e in events if e.get("kind") == "lapse"]
    recent = sessions[-10:]
    lapse_rate = (sum(r.get("lapses", 0) for r in recent) / len(recent)) if recent else 0.0
    # focus consistency: CV of RTs in attention exercises (lower = steadier)
    cvs = []
    for e in ex[-30:]:
        if e.get("family") in RT_FAMILIES and len(e.get("rts", [])) >= 4:
            clean, _ = pre.clean_rts(e["rts"])
            if len(clean) >= 4:
                cvs.append(pre.cv(clean))
    # best time of day (mean exercise score by period)
    periods = {}
    for e in ex:
        try:
            h = int(e["ts"][11:13])
        except (KeyError, ValueError, TypeError):
            continue
        p = "morning" if h < 12 else ("afternoon" if h < 17 else "evening")
        periods.setdefault(p, []).append(e.get("score", 0))
    best = None
    if len(periods) >= 2:
        avg = {p: sum(v) / len(v) for p, v in periods.items() if len(v) >= 3}
        if len(avg) >= 2:
            best = max(avg, key=avg.get)
    return {"lapse_rate": round(lapse_rate, 2), "lapse_events": len(lapses),
            "focus_cv": round(sum(cvs) / len(cvs), 3) if cvs else None, "focus_cv_series": [round(c, 3) for c in cvs],
            "best_time": best}


# ----------------------------------------------------------------------------- emotion & anxiety mapping
def emotion_state(moods, child_concern, events):
    recent = [m.get("mood") for m in moods[-10:]]
    n = len(recent) or 1
    worried = (recent.count("worried") + recent.count("tired")) / n
    happy = recent.count("happy") / n
    anx = (child_concern or {}).get("anxiety")
    calm_breaks = sum(1 for e in events[-80:] if e.get("kind") == "calm")
    state = "steady"
    if worried >= 0.5 or (anx is not None and anx >= 0.6):
        state = "needs_calm"
    elif happy >= 0.6:
        state = "positive"
    return {"state": state, "worried_ratio": round(worried, 2), "happy_ratio": round(happy, 2),
            "calm_activities": calm_breaks}


def mood_performance(sessions):
    """Average stage accuracy per mood (emotion -> performance mapping)."""
    out = {}
    for r in sessions:
        m = r.get("mood")
        if m in ("happy", "okay", "tired", "worried") and r.get("asked"):
            out.setdefault(m, []).append(r.get("acc", 0))
    return {m: round(sum(v) / len(v), 1) for m, v in out.items() if v}


# ----------------------------------------------------------------------------- facts for the reasoner
def facts_from(profile, child_info, patterns, emotion, today_mood=None, fatigue=None):
    f = set()
    for d, idx in (profile or {}).get("index", {}).items():
        lv = pre.level_of(idx)
        if lv:
            f.add(f"{d}:{lv}")
    zs = [z for z in (profile or {}).get("z", {}).values() if z is not None]
    if zs and min(zs) > -0.3:
        f.add("profile:strong")
    info = child_info or {}
    for key in ("reading", "photosensitive", "spells", "sleep", "diagnosis"):
        if info.get(key):
            f.add(f"{key}:{info[key]}")
    if patterns and patterns.get("lapse_rate", 0) >= 1.0:
        f.add("lapses:frequent")
    if emotion and emotion.get("state") == "needs_calm":
        f.add("calm:low")
    if today_mood:
        f.add(f"mood:{today_mood}")
    if fatigue is not None and fatigue >= 0.6:
        f.add("fatigue:high")
    return f
