"""Analytics engine (the patent's Data Fusion -> Mining -> Recommendation layers).

  * session records + research CSV logging (desktop file / browser storage)
  * data fusion: gameplay records + caregiver/therapist survey -> discrete cognitive items
  * Association Rule Mining with the Apriori algorithm (pure Python, runs on web/Android)
  * recommendation engine -> text advice for adults + adaptive weights for the game
  * skill profile (radar chart); the parent/therapist PDF reports are built in reports.py
"""
import csv
import io
from itertools import combinations

from . import host

CSV_KEY = "research_log_v2.csv"
CSV_COLUMNS = [
    "Timestamp", "Session ID", "Session Number", "Player", "Age", "Profile", "Mood", "Platform Difficulty",
    "Continent", "Country", "Stage", "City",
    "Exercises", "Passed", "Mean Score (%)", "Exercise Log (family:level:score)",
    "Attention Score", "Commission Rate", "Memory Tasks", "Memory Score (%)", "Memory Span/Length",
    "Reaction Trials", "Reaction Avg (ms)", "False Starts",
    "Avg Answer Time (ms)", "Min Answer Time (ms)", "Max Answer Time (ms)",
    "Possible Absences (lapses)", "Platform Falls", "Bounce Pad Uses", "Max Consec Fails", "Calm Breaks",
    "Time Taken (s)", "Coins Collected", "Stars",
]
SKILLS = ["Focus", "Memory", "Logic", "Math", "Knowledge", "Reaction"]


def _pct(cat, name):
    a, c = cat.get(name, [0, 0])
    return round(100.0 * c / a, 1) if a else ""


def csv_row(rec):
    g = rec.get
    log = ";".join(f"{e.get('f')}:L{e.get('lv')}:{e.get('s')}" for e in g("exercises", []))
    att, com = g("attention_score"), g("commission_rate")
    return [
        g("ts", ""), g("session_id", ""), g("session_no", ""), g("player", ""), g("age", ""), g("profile", ""),
        g("mood", ""), g("difficulty", ""), g("continent_name", ""), g("country_name", ""), g("stage", ""), g("city", ""),
        g("asked", 0), g("correct", 0), g("acc", ""), log,
        "" if att is None else att, "" if com is None else com, g("memory_tasks", 0), g("memory_score", 0), g("memory_len", 0),
        g("reaction_trials", 0), g("reaction_ms", 0), g("false_starts", 0),
        g("avg_rt_ms", 0), g("min_rt_ms", 0), g("max_rt_ms", 0),
        g("lapses", 0), g("falls", 0), g("bounces", 0), g("max_wrong", 0), g("calm_breaks", 0),
        g("time_s", 0), g("coins", 0), g("stars", 0),
    ]


def _csv_line(values):
    buf = io.StringIO()
    csv.writer(buf).writerow(values)
    return buf.getvalue()


def log_session(rec):
    """Append one row to the research log (header written on first use)."""
    existing = host.read_text(CSV_KEY)
    line = _csv_line(csv_row(rec))
    if not existing or not existing.startswith(CSV_COLUMNS[0]):
        existing = _csv_line(CSV_COLUMNS)
    text = existing + line
    if host.IS_WEB:  # browser storage is small: keep header + last 400 rows
        lines = text.splitlines(True)
        if len(lines) > 401:
            text = lines[0] + "".join(lines[-400:])
    host.write_text(CSV_KEY, text)


def full_csv(save):
    """Rebuild the CSV from the save's session records (used for export)."""
    return _csv_line(CSV_COLUMNS) + "".join(_csv_line(csv_row(r)) for r in save.get("sessions", []))


# ----------------------------------------------------------------------------- data fusion
def _survey_for(save, date):
    best = None
    for s in save.get("surveys", []):
        if s.get("date", "") <= date:
            best = s
    return best


def transaction(rec, survey=None):
    """Discretise one session (+ the survey valid at that date) into Apriori items."""
    t = set()
    acc = rec.get("acc", 0)
    if rec.get("asked", 0):
        if acc >= 85:
            t.add("Accuracy: high")
        elif acc < 60:
            t.add("Accuracy: low")
    rt = rec.get("avg_rt_ms", 0)
    if rt:
        if rt > 7000:
            t.add("Response: slow")
        elif rt < 3500:
            t.add("Response: fast")
    t.add("Attention lapses" if rec.get("lapses", 0) >= 1 else "No lapses")
    if rec.get("memory_tasks", 0):
        ms = rec.get("memory_score", 0)
        if ms < 60:
            t.add("Memory: weak")
        elif ms >= 90:
            t.add("Memory: strong")
    rms = rec.get("reaction_ms", 0)
    if rms:
        if rms > 800:
            t.add("Reaction: slow")
        elif rms < 500:
            t.add("Reaction: fast")
    if rec.get("falls", 0) >= 4:
        t.add("Falls: frequent")
    if rec.get("calm_breaks", 0):
        t.add("Needed calm break")
    if rec.get("false_starts", 0) >= 2:
        t.add("Impulsive starts")
    mood = rec.get("mood")
    if mood in ("tired", "worried", "happy"):
        t.add(f"Mood: {mood}")
    if survey:
        if survey.get("attention", 3) <= 2:
            t.add("Survey: short attention span")
        if survey.get("anxiety", 3) >= 4:
            t.add("Survey: high anxiety")
        if survey.get("emotional", 3) <= 2:
            t.add("Survey: low emotional stability")
        if survey.get("memory", 3) <= 2:
            t.add("Survey: low memory capacity")
    return frozenset(t)


def transactions(save, last=60):
    out = []
    for r in save.get("sessions", [])[-last:]:
        out.append(transaction(r, _survey_for(save, r.get("date", ""))))
    return out


# ----------------------------------------------------------------------------- Apriori
def apriori(txns, min_support=0.25, max_len=3):
    """Classic level-wise Apriori. Returns {frozenset(itemset): support}."""
    n = len(txns)
    if n == 0:
        return {}
    counts = {}
    for t in txns:
        for i in t:
            counts[frozenset([i])] = counts.get(frozenset([i]), 0) + 1
    freq = {k: v / n for k, v in counts.items() if v / n >= min_support}
    result = dict(freq)
    k = 2
    prev = list(freq)
    while prev and k <= max_len:
        # join step
        cands = set()
        for a, b in combinations(prev, 2):
            u = a | b
            if len(u) == k:
                # prune step: every (k-1)-subset must be frequent
                if all(frozenset(s) in freq for s in combinations(u, k - 1)):
                    cands.add(u)
        level = {}
        for c in cands:
            cnt = sum(1 for t in txns if c <= t)
            if cnt / n >= min_support:
                level[c] = cnt / n
        result.update(level)
        freq = level
        prev = list(level)
        k += 1
    return result


OUTCOMES = {"Accuracy: low", "Accuracy: high", "Attention lapses", "Memory: weak", "Memory: strong",
            "Reaction: slow", "Reaction: fast", "Response: slow", "Falls: frequent", "Needed calm break"}


def association_rules(itemsets, min_conf=0.6, min_lift=1.05):
    rules = []
    for iset, sup in itemsets.items():
        if len(iset) < 2:
            continue
        for r in range(1, len(iset)):
            for ante in combinations(iset, r):
                A = frozenset(ante)
                C = iset - A
                sa = itemsets.get(A)
                sc = itemsets.get(C)
                if not sa or not sc:
                    continue
                conf = sup / sa
                lift = conf / sc
                if conf >= min_conf and lift >= min_lift:
                    rules.append({"ante": sorted(A), "cons": sorted(C), "support": round(sup, 2),
                                  "confidence": round(conf, 2), "lift": round(lift, 2)})
    # prefer rules that explain a cognitive outcome, then strongest
    rules.sort(key=lambda r: (any(c in OUTCOMES for c in r["cons"]), r["lift"] * r["confidence"], r["support"]), reverse=True)
    # drop near-duplicates (same items, different direction)
    seen, out = set(), []
    for r in rules:
        key = frozenset(r["ante"]) | frozenset(r["cons"])
        if key in seen:
            continue
        seen.add(key)
        out.append(r)
    return out


def mine_rules(save):
    tx = transactions(save)
    if len(tx) < 5:
        return [], len(tx)
    sets = apriori(tx, min_support=0.25 if len(tx) < 20 else 0.18)
    return association_rules(sets)[:12], len(tx)


# ----------------------------------------------------------------------------- profile
def category_accuracy(save, last=15):
    agg = {}
    for r in save.get("sessions", [])[-last:]:
        for k, (a, c) in r.get("cat", {}).items():
            x = agg.setdefault(k, [0, 0])
            x[0] += a
            x[1] += c
    return {k: (100.0 * c / a if a else None) for k, (a, c) in agg.items()}


def skill_scores(save, last=15):
    """0..100 per skill for the radar chart (None = not enough data yet)."""
    sess = save.get("sessions", [])[-last:]
    if not sess:
        return {s: None for s in SKILLS}
    ca = category_accuracy(save, last)

    def avg(vals):
        vals = [v for v in vals if v is not None]
        return sum(vals) / len(vals) if vals else None

    lapses = sum(r.get("lapses", 0) for r in sess) / len(sess)
    att = ca.get("attention")
    overall = avg([r.get("acc") for r in sess if r.get("asked")])
    focus_base = att if att is not None else overall
    focus = None if focus_base is None else max(0.0, min(100.0, focus_base - lapses * 12))
    mem = avg([r.get("memory_score") for r in sess if r.get("memory_tasks")])
    rx = avg([r.get("reaction_ms") for r in sess if r.get("reaction_ms")])
    reaction = None if rx is None else max(5.0, min(100.0, 100 - (rx - 300) / 8))
    know = avg([ca.get("knowledge"), ca.get("geography")])
    return {"Focus": focus, "Memory": mem, "Logic": ca.get("logic"), "Math": ca.get("math"),
            "Knowledge": know, "Reaction": reaction}


# ----------------------------------------------------------------------------- recommendations
def recommendations(save, rules=None):
    """Returns (advice list for adults, adaptation dict for the game)."""
    sess = save.get("sessions", [])[-12:]
    adapt = {"q_weights": {}, "challenge": {"question": 1.0, "memory": 0.5, "reaction": 0.35}, "diff_offset": 0}
    advice = []
    if len(sess) < 3:
        advice.append("Keep playing: personalised recommendations appear after 3 completed stages.")
        return advice, adapt
    sk = skill_scores(save)
    ca = category_accuracy(save)
    lapses = sum(r.get("lapses", 0) for r in sess) / len(sess)
    moods = [m.get("mood") for m in save.get("moods", [])[-10:]]
    survey = save.get("surveys", [])[-1] if save.get("surveys") else None

    if sk.get("Memory") is not None and sk["Memory"] < 65:
        adapt["challenge"]["memory"] = 1.1
        advice.append(f"Memory practice: memory games average {sk['Memory']:.0f}%. The game now offers more memory activities.")
    if lapses >= 1.0:
        adapt["challenge"]["reaction"] = 0.8
        advice.append(f"Attention lapses: about {lapses:.1f} possible lapse(s) per stage. Shorter sessions with breaks "
                      "every 10-15 minutes are suggested. Share this trend with the child's neurologist.")
    elif lapses == 0:
        advice.append("Focus is steady: no prolonged attention lapses in recent stages.")
    if sk.get("Reaction") is not None and sk["Reaction"] < 45:
        adapt["challenge"]["reaction"] = max(adapt["challenge"]["reaction"], 0.7)
        advice.append("Reactions are slower than typical for this age: quick-thinking games will come up more often.")
    for cat, label in (("math", "Math"), ("logic", "Logic"), ("geography", "World knowledge"), ("knowledge", "General knowledge")):
        v = ca.get(cat)
        if v is not None and v < 60:
            adapt["q_weights"][cat] = 1.5
            advice.append(f"{label} accuracy is {v:.0f}%: more {label.lower()} questions will be offered at a gentler level.")
    worried = moods.count("worried") + moods.count("tired")
    if worried >= 4 or (survey and survey.get("anxiety", 3) >= 4):
        adapt["diff_offset"] = -1
        advice.append("Mood check-ins often report tired/worried feelings: start sessions with the breathing exercise; "
                      "difficulty is eased by one step.")
    if sk.get("Focus") and sk["Focus"] >= 85 and (sk.get("Memory") or 0) >= 80:
        advice.append("Strong focus and memory: the adaptive engine will keep raising the challenge.")
    from .cognitive.knowledge import plain_pattern
    for r in (rules or [])[:3]:
        if any(c in OUTCOMES for c in r["cons"]):
            advice.append("Pattern noticed: " + plain_pattern(r["ante"], r["cons"], r["confidence"]))
    return advice, adapt
