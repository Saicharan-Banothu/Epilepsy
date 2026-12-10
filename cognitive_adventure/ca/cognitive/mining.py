"""ANALYTICS & MINING LAYER - Exploratory Data Analysis + Association Rule Mining (Apriori).

The patent uses Apriori via the mlxtend library; mlxtend/pandas are not available in the
browser/Android build, so the same algorithm is implemented here in pure Python.
"""
import math
from itertools import combinations

from . import preprocessing as pre

# ----------------------------------------------------------------------------- EDA
def describe(values):
    v = [x for x in values if x is not None]
    if not v:
        return {"n": 0}
    s = sorted(v)
    m, sd = pre.mean_sd(v)

    def pct(p):
        k = (len(s) - 1) * p
        f, c = int(math.floor(k)), int(math.ceil(k))
        return s[f] if f == c else s[f] + (s[c] - s[f]) * (k - f)
    return {"n": len(v), "mean": m, "sd": sd, "min": s[0], "p25": pct(0.25), "median": pct(0.5),
            "p75": pct(0.75), "max": s[-1]}


def histogram(values, bins=10, lo=None, hi=None):
    v = [x for x in values if x is not None]
    if not v:
        return [], []
    lo = min(v) if lo is None else lo
    hi = max(v) if hi is None else hi
    if hi <= lo:
        hi = lo + 1
    w = (hi - lo) / bins
    counts = [0] * bins
    for x in v:
        i = int((x - lo) / w)
        counts[min(bins - 1, max(0, i))] += 1
    edges = [lo + i * w for i in range(bins + 1)]
    return counts, edges


def pearson(x, y):
    pairs = [(a, b) for a, b in zip(x, y) if a is not None and b is not None]
    n = len(pairs)
    if n < 3:
        return None
    mx = sum(a for a, _ in pairs) / n
    my = sum(b for _, b in pairs) / n
    sxy = sum((a - mx) * (b - my) for a, b in pairs)
    sxx = sum((a - mx) ** 2 for a, _ in pairs)
    syy = sum((b - my) ** 2 for _, b in pairs)
    if sxx <= 0 or syy <= 0:
        return None
    return sxy / math.sqrt(sxx * syy)


def corr_matrix(rows, fields):
    cols = {f: [r.get(f) for r in rows] for f in fields}
    return [[1.0 if a == b else pearson(cols[a], cols[b]) for b in fields] for a in fields]


def linear_trend(series):
    """Least-squares slope per step (None-safe)."""
    pts = [(i, v) for i, v in enumerate(series) if v is not None]
    n = len(pts)
    if n < 3:
        return None
    mx = sum(i for i, _ in pts) / n
    my = sum(v for _, v in pts) / n
    sxx = sum((i - mx) ** 2 for i, _ in pts)
    if sxx == 0:
        return None
    return sum((i - mx) * (v - my) for i, v in pts) / sxx


MOOD_SCORE = {"happy": 2, "okay": 1, "tired": 0, "worried": 0}


def session_features(sessions):
    """Numeric feature table (one row per stage) used by EDA and correlation analysis."""
    rows = []
    for r in sessions:
        hour = None
        try:
            hour = int(r.get("ts", "")[11:13])
        except (ValueError, TypeError):
            pass
        rows.append({
            "accuracy": r.get("acc") if r.get("asked") else None,
            "answer_time": (r.get("avg_rt_ms") or 0) / 1000 or None,
            "lapses": r.get("lapses", 0),
            "falls": r.get("falls", 0),
            "memory": r.get("memory_score") if r.get("memory_tasks") else None,
            "reaction": r.get("reaction_ms") or None,
            "mood": MOOD_SCORE.get(r.get("mood")),
            "difficulty": r.get("difficulty"),
            "hour": hour,
            "attention": r.get("attention_score"),
        })
    return rows


# ----------------------------------------------------------------------------- transactions (fusion -> items)
def _survey_items(survey):
    items = set()
    if not survey:
        return items
    c = survey.get("concern", {})
    if c.get("attention", 0) >= 0.55:
        items.add("Survey: short attention span")
    if c.get("anxiety", 0) >= 0.55:
        items.add("Survey: high anxiety")
    if c.get("emotional", 0) >= 0.55:
        items.add("Survey: low emotional stability")
    if c.get("memory", 0) >= 0.55:
        items.add("Survey: low memory capacity")
    if c.get("impulsivity", 0) >= 0.55:
        items.add("Survey: impulsive")
    return items


def transaction(rec, survey=None, child_info=None):
    """Discretise one stage record (+ survey valid at that date) into Apriori items."""
    t = set()
    if rec.get("asked"):
        acc = rec.get("acc", 0)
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
    if rec.get("memory_tasks"):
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
    att = rec.get("attention_score")
    if att is not None:
        if att < 0.55:
            t.add("Focus task: low")
        elif att >= 0.85:
            t.add("Focus task: high")
    if rec.get("commission_rate") is not None and rec["commission_rate"] > 0.35:
        t.add("Impulsive taps")
    if rec.get("falls", 0) >= 4:
        t.add("Falls: frequent")
    if rec.get("calm_breaks", 0):
        t.add("Needed calm break")
    if rec.get("false_starts", 0) >= 2:
        t.add("Impulsive starts")
    mood = rec.get("mood")
    if mood in ("tired", "worried", "happy"):
        t.add(f"Mood: {mood}")
    hour = rec.get("ts", "")[11:13]
    if hour.isdigit():
        h = int(hour)
        t.add("Time: morning" if h < 12 else ("Time: afternoon" if h < 17 else "Time: evening"))
    t |= _survey_items(survey)
    if child_info and child_info.get("sleep") == "poor":
        t.add("Sleep: often poor")
    return frozenset(t)


def transactions(save, last=80):
    surveys = save.get("cognitive", {}).get("surveys", []) + save.get("surveys", [])
    surveys = sorted(surveys, key=lambda s: s.get("date", ""))
    info = save.get("child", {})
    out = []
    for r in save.get("sessions", [])[-last:]:
        d = r.get("ts", r.get("date", ""))
        sv = None
        for s in surveys:
            if s.get("date", "") <= d and s.get("respondent", "caregiver") == "caregiver":
                sv = s
        out.append(transaction(r, sv, info))
    return out


# ----------------------------------------------------------------------------- Apriori
def apriori(txns, min_support=0.25, max_len=3):
    """Level-wise Apriori. Returns {frozenset(itemset): support}."""
    n = len(txns)
    if n == 0:
        return {}
    counts = {}
    for t in txns:
        for i in t:
            k = frozenset([i])
            counts[k] = counts.get(k, 0) + 1
    freq = {k: v / n for k, v in counts.items() if v / n >= min_support}
    result = dict(freq)
    k = 2
    prev = list(freq)
    while prev and k <= max_len:
        cands = set()
        for a, b in combinations(prev, 2):
            u = a | b
            if len(u) == k and all(frozenset(s) in freq for s in combinations(u, k - 1)):  # join + prune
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
            "Reaction: slow", "Reaction: fast", "Response: slow", "Falls: frequent", "Needed calm break",
            "Focus task: low", "Focus task: high", "Impulsive taps"}


def association_rules(itemsets, n_txn, min_conf=0.6, min_lift=1.05, min_count=3):
    rules = []
    for iset, sup in itemsets.items():
        if len(iset) < 2 or sup * n_txn < min_count:
            continue
        for r in range(1, len(iset)):
            for ante in combinations(iset, r):
                A = frozenset(ante)
                C = iset - A
                sa, sc = itemsets.get(A), itemsets.get(C)
                if not sa or not sc:
                    continue
                conf = sup / sa
                lift = conf / sc
                if conf >= min_conf and lift >= min_lift:
                    rules.append({"ante": sorted(A), "cons": sorted(C), "support": round(sup, 2),
                                  "confidence": round(conf, 2), "lift": round(lift, 2), "count": int(round(sup * n_txn))})
    rules.sort(key=lambda r: (any(c in OUTCOMES for c in r["cons"]), r["lift"] * r["confidence"], r["support"]), reverse=True)
    seen, out = set(), []
    for r in rules:
        key = frozenset(r["ante"]) | frozenset(r["cons"])
        if key in seen:
            continue
        seen.add(key)
        out.append(r)
    return out


def mine_rules(save, top=12):
    tx = transactions(save)
    if len(tx) < 5:
        return [], len(tx)
    sets = apriori(tx, min_support=0.25 if len(tx) < 20 else 0.18)
    return association_rules(sets, len(tx))[:top], len(tx)
