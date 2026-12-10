"""DATA PREPROCESSING LAYER - cleaning, normalisation, encoding, noise removal, data fusion."""
import math

from . import instruments

ANTICIPATION_MS = 150     # faster than humanly possible to react -> anticipatory press
LAPSE_MS = 3000           # no response for this long during a response window -> possible lapse


# ----------------------------------------------------------------------------- cleaning
def median(values):
    v = sorted(values)
    n = len(v)
    if not n:
        return 0.0
    return v[n // 2] if n % 2 else (v[n // 2 - 1] + v[n // 2]) / 2.0


def mad(values):
    m = median(values)
    return median([abs(x - m) for x in values]) * 1.4826  # consistent with SD for normal data


def clean_rts(rts, lo=ANTICIPATION_MS, hi=LAPSE_MS):
    """Remove anticipations and lapses, then robust (median +/- 3 MAD) outliers.
    Returns (clean_list, report_dict)."""
    rts = [float(r) for r in rts if r is not None]
    anticip = [r for r in rts if r < lo]
    lapses = [r for r in rts if r > hi]
    kept = [r for r in rts if lo <= r <= hi]
    outliers = []
    if len(kept) >= 5:
        m, d = median(kept), mad(kept)
        if d > 0:
            outliers = [r for r in kept if abs(r - m) > 3 * d]
            kept = [r for r in kept if abs(r - m) <= 3 * d]
    return kept, {"n_raw": len(rts), "anticipations": len(anticip), "lapses": len(lapses),
                  "outliers": len(outliers), "n_clean": len(kept)}


def mean_sd(values):
    n = len(values)
    if n == 0:
        return 0.0, 0.0
    m = sum(values) / n
    if n == 1:
        return m, 0.0
    var = sum((x - m) ** 2 for x in values) / (n - 1)
    return m, math.sqrt(var)


def cv(values):
    m, s = mean_sd(values)
    return s / m if m > 0 else 0.0


# ----------------------------------------------------------------------------- normalisation
def clip(x, lo, hi):
    return lo if x < lo else hi if x > hi else x


def zscore(value, measure, age, higher_is_better=True):
    mean, sd = instruments.norm(measure, age)
    if sd <= 0:
        return 0.0
    z = (value - mean) / sd
    return clip(z if higher_is_better else -z, -3.0, 3.0)


def to_index(z):
    """z-score -> friendly 1..99 skill index (50 = typical for age)."""
    return int(round(clip(50 + 15 * z, 1, 99)))


def from_index(idx):
    return (idx - 50) / 15.0


# ----------------------------------------------------------------------------- survey scoring
def survey_domain_scores(answers, items, max_score):
    """answers: {item_id: int}. Returns {domain: concern 0..1} (1 = most concern)."""
    sums, counts = {}, {}
    for it in items:
        if it["id"] not in answers:
            continue
        v = answers[it["id"]]
        if it.get("reverse"):
            v = max_score - v
        sums[it["domain"]] = sums.get(it["domain"], 0) + v / max_score
        counts[it["domain"]] = counts.get(it["domain"], 0) + 1
    return {d: sums[d] / counts[d] for d in sums}


def concern_to_z(concern):
    """Map a 0..1 concern level to a z-like score (positive = fewer difficulties).
    ~'Sometimes' (0.33) is treated as typical; 'Often' (0.67) about -1.7 SD."""
    return clip(-(concern - 0.30) / 0.22, -3.0, 2.0)


# ----------------------------------------------------------------------------- encoding (for mining)
def level_of(index):
    if index is None:
        return None
    if index < 38:
        return "low"
    if index > 62:
        return "high"
    return "typical"


def encode_profile(indices):
    """{'attention': 41, ...} -> {'attention:typical', ...} discrete items."""
    out = set()
    for dom, idx in indices.items():
        lv = level_of(idx)
        if lv:
            out.add(f"{dom}:{lv}")
    return out


# ----------------------------------------------------------------------------- noise removal / smoothing
def ema(series, alpha=0.35):
    out, s = [], None
    for x in series:
        if x is None:
            out.append(s)
            continue
        s = x if s is None else alpha * x + (1 - alpha) * s
        out.append(s)
    return out


def moving_median(series, k=3):
    out = []
    for i in range(len(series)):
        win = [v for v in series[max(0, i - k + 1):i + 1] if v is not None]
        out.append(median(win) if win else None)
    return out


# ----------------------------------------------------------------------------- data fusion (Claim 3)
FUSION = {
    # fused domain: [(source, key, weight)]   source: perf (baseline/gameplay), parent, child
    "attention": [("perf", "sustained_attention", 0.30), ("perf", "selective_attention", 0.15),
                  ("parent", "attention", 0.40), ("child", "attention", 0.15)],
    "inhibition": [("perf", "inhibition", 0.60), ("parent", "impulsivity", 0.40)],
    "memory": [("perf", "working_memory", 0.60), ("parent", "memory", 0.30), ("child", "memory", 0.10)],
    "speed": [("perf", "processing_speed", 1.0)],
    "flexibility": [("perf", "flexibility", 1.0)],
    "emotional": [("parent", "emotional", 0.60), ("child", "emotional", 0.40)],
    "calm": [("parent", "anxiety", 0.60), ("child", "anxiety", 0.40)],
}
DOMAIN_LABELS = {
    "attention": "Focus", "inhibition": "Self-control", "memory": "Memory", "speed": "Speed",
    "flexibility": "Flexibility", "emotional": "Feelings", "calm": "Calm",
}


def fuse(perf_z, parent_concern, child_concern, child_age):
    """Weighted fusion of performance z-scores and survey concern levels into domain z-scores.
    Child self-report gets less weight for children under 8 (less reliable self-report)."""
    out = {}
    child_w = 1.0 if child_age >= 8 else 0.5
    for dom, sources in FUSION.items():
        tot, wsum = 0.0, 0.0
        for src, key, w in sources:
            z = None
            if src == "perf":
                z = perf_z.get(key)
            elif src == "parent" and key in parent_concern:
                z = concern_to_z(parent_concern[key])
            elif src == "child" and key in child_concern:
                z = concern_to_z(child_concern[key])
                w *= child_w
            if z is None:
                continue
            tot += z * w
            wsum += w
        out[dom] = (tot / wsum) if wsum > 0 else None
    return out
