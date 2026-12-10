"""Plain-language insights for parents and therapists.

One place that turns the engine's data into simple words, stars and charts - used by the parent
dashboard and by the PDF reports, so both always say the same thing. No technical vocabulary is
shown to families; the therapist report adds a methods appendix.
"""
import datetime

from .cognitive import catalog

# (key, name, skills, icon, colour, what it means for a family)
AREAS = [
    ("focus", "Focus", ["sustained_attention", "selective_attention", "tracking", "focus_recovery"], "eye",
     (70, 160, 240), "Keeping attention on a task, ignoring distractions and getting back on track after a pause"),
    ("control", "Self-control", ["inhibition"], "hand", (240, 150, 70),
     "Stopping to think before acting, and waiting when needed"),
    ("memory", "Memory", ["wm_verbal", "following_steps", "recall", "wm_spatial", "wm_audiovisual", "wm_updating"],
     "cards", (90, 190, 150), "Remembering lists, steps and pictures - for a few seconds and for longer"),
    ("thinking", "Thinking", ["flexibility", "planning", "reasoning"], "bulb", (150, 120, 240),
     "Switching between rules, planning ahead and spotting patterns"),
    ("speed", "Speed", ["processing_speed", "alertness"], "bolt", (250, 190, 60),
     "Deciding quickly and accurately"),
    ("feelings", "Feelings", ["emotion", "coping", "brave_thinking", "social"], "heart", (250, 120, 160),
     "Naming feelings, calming down, brave thinking and friendship skills"),
    ("learning", "World & maths", ["knowledge", "math"], "globe", (80, 150, 240),
     "Learning about the world and solving money problems"),
]
AREA_BY_KEY = {a[0]: a for a in AREAS}
STAR_WORDS = {1: "just starting", 2: "growing", 3: "on track for age", 4: "strong", 5: "a real strength"}


def _area_of_family(f):
    sk = catalog.FAMILIES.get(f, {}).get("skill")
    for a in AREAS:
        if sk in a[2]:
            return a[0]
    return None


def stars_for(index):
    if index is None:
        return 0
    if index <= 35:
        return 1
    if index <= 45:
        return 2
    if index <= 56:
        return 3
    if index <= 66:
        return 4
    return 5


def _events(app, kind="exercise"):
    return [e for e in app.cog.store.get("events", []) if e.get("kind") == kind]


def area_summary(app):
    """Per area: index (50 = typical for age), stars 1-5, trend and how often it was practised."""
    cog = app.cog
    ex = _events(app)
    out = []
    for key, name, skills, icon, col, meaning in AREAS:
        vals, wts = [], []
        for sk in skills:
            ix, n = cog.skill_index(sk)
            if ix is not None:
                vals.append(ix)
                wts.append(n)
        index = int(round(sum(v * w for v, w in zip(vals, wts)) / sum(wts))) if vals else None
        scores = [e.get("score", 0) for e in ex if catalog.FAMILIES.get(e.get("family"), {}).get("skill") in skills]
        trend = None
        if len(scores) >= 6:
            k = min(6, len(scores) // 2)
            a, b = sum(scores[-2 * k:-k]) / k, sum(scores[-k:]) / k
            trend = "up" if b - a > 0.06 else ("down" if a - b > 0.08 else "steady")
        fams = sorted({e.get("family") for e in ex if catalog.FAMILIES.get(e.get("family"), {}).get("skill") in skills})
        out.append({"key": key, "name": name, "icon": icon, "color": col, "meaning": meaning, "index": index,
                    "stars": stars_for(index), "trend": trend, "plays": len(scores),
                    "activities": [catalog.FAMILIES[f]["name"] for f in fams if f in catalog.FAMILIES]})
    return out


def kpis(app):
    sv = app.save
    sess = sv.get("sessions", [])
    today = datetime.date.today()
    week_ago = (today - datetime.timedelta(days=6)).isoformat()
    minutes_week = sum(s.get("time_s", 0) for s in sess if s.get("date", "") >= week_ago) / 60.0
    days = sorted({s.get("date") for s in sess if s.get("date")})
    recent = sess[-10:]
    pauses = sum(s.get("lapses", 0) for s in recent) / len(recent) if recent else None
    return {"days_played": len(days), "minutes_week": int(round(minutes_week)), "stages": len(sess),
            "calm_breaks": sum(s.get("calm_breaks", 0) for s in sess) + sv["stats"].get("breathing_done", 0),
            "streak": sv.get("play_streak", 0), "found": len(app.cog.store.get("met", [])),
            "total_quests": len(catalog.families_for_age(app.cog.age, gates_only=True)),
            "pauses_per_stage": None if pauses is None else round(pauses, 1)}


def headline(app):
    """Two or three friendly sentences about the last week."""
    name = app.save.get("player_name", "Your child")
    k = kpis(app)
    areas = area_summary(app)
    lines = []
    if k["stages"] == 0:
        return [f"{name} hasn't played a stage yet. The first stages will show how each skill is doing."]
    lines.append(f"{name} has played {k['stages']} stage{'s' if k['stages'] != 1 else ''} on {k['days_played']} "
                 f"day{'s' if k['days_played'] != 1 else ''}, about {k['minutes_week']} minutes in the last 7 days.")
    ups = [a["name"].lower() for a in areas if a["trend"] == "up"]
    strong = [a["name"].lower() for a in areas if a["stars"] >= 4]
    if ups:
        lines.append(f"Getting better at: {', '.join(ups)}.")
    if strong:
        lines.append(f"Strengths: {', '.join(strong)}.")
    if k["pauses_per_stage"]:
        if k["pauses_per_stage"] >= 1:
            lines.append(f"There were about {k['pauses_per_stage']} 'pauses' (long gaps with no answer) per stage. "
                         "The game never counts these against your child.")
        else:
            lines.append("Very few 'pauses' (long gaps with no answer) recently.")
    return lines


def progress_series(app, last=20):
    sess = app.save.get("sessions", [])[-last:]
    return {"score": [s.get("acc") if s.get("asked") else None for s in sess],
            "pauses": [s.get("lapses", 0) for s in sess],
            "labels": [s.get("date", "")[5:] for s in sess]}


def minutes_by_day(app, days=14):
    sess = app.save.get("sessions", [])
    today = datetime.date.today()
    out = []
    for d in range(days - 1, -1, -1):
        day = (today - datetime.timedelta(days=d)).isoformat()
        out.append((day[5:], sum(s.get("time_s", 0) for s in sess if s.get("date") == day) / 60.0))
    return out


def plan_points(app):
    """What the game is doing for this child, in plain words."""
    plan = app.cog.plan
    pts = []
    for a in plan.get("advice", []):
        pts.append(a.get("text", ""))
    ses = plan.get("session", {})
    bits = [f"a break reminder every {ses.get('break_minutes', 20)} minutes"]
    if ses.get("no_timers"):
        bits.append("no visible timers")
    if ses.get("read_aloud"):
        bits.append("questions read aloud")
    if ses.get("relaxed_speed"):
        bits.append("relaxed platform speed")
    if ses.get("stage_length", 1.0) < 1:
        bits.append("shorter stages")
    pts.append("Settings for calm, steady play: " + ", ".join(bits) + ".")
    return [p for p in pts if p]


def growth_and_strengths(app):
    plan = app.cog.plan
    return ([catalog.DOMAIN_PLAIN.get(d, d) for d in plan.get("focus", [])],
            [catalog.DOMAIN_PLAIN.get(d, d) for d in plan.get("strengths", [])])


def patterns(app):
    """Patterns found in this child's own play, in plain words (empty until there is enough play)."""
    out = []
    cache = app.cog.insights()
    from .cognitive.knowledge import plain_pattern
    for r in cache.get("rules", [])[:6]:
        out.append(plain_pattern(r["ante"], r["cons"], r.get("confidence")))
    pat = cache.get("patterns") or {}
    if pat.get("best_time"):
        out.append(f"Focus games usually go best in the {pat['best_time']}.")
    moods = [m.get("mood") for m in app.save.get("moods", [])[-14:]]
    if moods:
        happy = moods.count("happy")
        low = moods.count("tired") + moods.count("worried")
        if low >= max(3, len(moods) // 2):
            out.append("Many recent mood check-ins were 'tired' or 'worried'. The game starts gently on those days.")
        elif happy >= max(3, len(moods) // 2):
            out.append("Most recent mood check-ins were 'happy'.")
    return out


TIPS = {
    "attention": "Short, focused activities at home help: a 5-minute puzzle, then a break. Praise steady effort.",
    "inhibition": "Play 'stop and go' games like Simon Says or musical statues - they train stop-and-think skills.",
    "memory": "Give one or two steps at a time, ask your child to say them back, and use pictures or lists.",
    "flexibility": "Play games where the rules change, like card games with a 'switch' rule.",
    "speed": "Allow extra time and avoid rushing - speed grows with confidence and practice.",
    "emotional": "Name feelings together during the day ('You look frustrated - want a break?').",
    "calm": "Practise slow, gentle breathing together and talk about worries at a calm time of day.",
}


def home_tips(app):
    focus = app.cog.plan.get("focus", [])
    tips = [TIPS[d] for d in focus if d in TIPS]
    tips.append("Regular sleep and short daily play sessions help focus more than one long session.")
    return tips[:4]


def activity_table(app):
    """Every activity the child has met: plays, level, last score."""
    cog = app.cog
    rows = []
    for f in cog.store.get("met", []):
        d = catalog.FAMILIES.get(f)
        if not d:
            continue
        s = cog.elo.get(f) or {}
        hist = s.get("hist") or []
        scores = cog.bandit.store.get(f, [])
        rows.append({"family": f, "name": d["name"], "area": AREA_BY_KEY.get(_area_of_family(f), (None, "-"))[1],
                     "plays": len(scores), "level": int(hist[-1][1]) if hist else None,
                     "last": int(round(100 * scores[-1])) if scores else None,
                     "avg": int(round(100 * sum(scores) / len(scores))) if scores else None,
                     "trains": d.get("trains", ""), "basis": d.get("basis", "")})
    rows.sort(key=lambda r: -r["plays"])
    return rows
