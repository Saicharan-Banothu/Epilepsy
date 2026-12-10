"""Machine-learning models used by the decision & recommendation layers (all on-device).

1. EloSkillModel   - Elo / 1-PL IRT ability tracking per skill with on-the-fly calibration
                     (computerised adaptive practice as in Math Garden, Klinkenberg et al. 2011).
                     Chooses the level a child is predicted to succeed at ~75% of the time.
2. LearningProgressBandit - multi-armed bandit over exercise families that prefers activities
                     where the child is currently making the most progress (ZPDES, Clement et al. 2015).
3. OnlineLogistic  - personalised online logistic regression predicting the risk of an attention
                     lapse in the next activity (fatigue model); trained by SGD on the child's own data.
"""
import math
import random

LEVELS = range(1, 11)
LOGIT_TARGET = math.log(0.75 / 0.25)  # θ - b at 75 % expected success


def sigmoid(x):
    if x < -30:
        return 0.0
    if x > 30:
        return 1.0
    return 1.0 / (1.0 + math.exp(-x))


def level_difficulty(level):
    """b parameter of a difficulty level (1..10)."""
    return (level - 5.5) * 0.55


def age_base_level(age):
    """Typical starting level for a child of this age (no other information)."""
    return max(1.0, min(8.5, 1.0 + (age - 6) * 0.9))


class EloSkillModel:
    """Per-skill ability (theta) with an uncertainty-driven K factor."""

    def __init__(self, store):
        self.store = store  # save["cognitive"]["elo"]

    def get(self, skill):
        return self.store.get(skill)

    def init_skill(self, skill, age, z=0.0, force=False):
        if skill in self.store and not force:
            return self.store[skill]
        theta = level_difficulty(age_base_level(age)) + LOGIT_TARGET + 0.8 * z
        self.store[skill] = {"theta": round(theta, 3), "n": 0, "hist": []}
        return self.store[skill]

    def expected(self, skill, level):
        s = self.store.get(skill)
        if not s:
            return 0.75
        return sigmoid(s["theta"] - level_difficulty(level))

    def recommend_level(self, skill, target=0.75, offset=0):
        s = self.store.get(skill)
        if not s:
            return 3
        logit = math.log(target / (1 - target))
        b = s["theta"] - logit
        lvl = b / 0.55 + 5.5 + offset
        return int(max(1, min(10, round(lvl))))

    def update(self, skill, level, score):
        """score in [0,1] (partial credit). Returns the surprise (score - expected)."""
        s = self.store.get(skill)
        if s is None:
            s = self.store[skill] = {"theta": level_difficulty(level) + LOGIT_TARGET, "n": 0, "hist": []}
        p = sigmoid(s["theta"] - level_difficulty(level))
        n = s["n"]
        k = 0.9 / (1 + n / 6.0) + 0.18          # large steps early, smaller as evidence grows
        surprise = score - p
        if abs(surprise) > 0.45:
            k *= 1.25                           # adapt faster after big surprises (dynamic K)
        s["theta"] = round(s["theta"] + k * surprise, 4)
        s["n"] = n + 1
        s["hist"] = (s["hist"] + [[round(s["theta"], 3), level, round(score, 2)]])[-40:]
        return surprise

    def index(self, skill, age):
        """Ability relative to the typical child of this age, as a 1..99 skill index."""
        s = self.store.get(skill)
        if not s:
            return None
        ref = level_difficulty(age_base_level(age)) + LOGIT_TARGET
        z = (s["theta"] - ref) / 0.8
        return int(round(max(1, min(99, 50 + 15 * z))))


class LearningProgressBandit:
    """ZPDES-style learning-progress bandit."""

    def __init__(self, store, window=3, explore=0.15):
        self.store = store  # save["cognitive"]["bandit"] : {family: [scores]}
        self.window = window
        self.explore = explore

    def record(self, family, score):
        h = self.store.setdefault(family, [])
        h.append(round(score, 3))
        if len(h) > 24:
            del h[:-24]

    def progress(self, family):
        h = self.store.get(family, [])
        w = self.window
        if len(h) < 2:
            return 0.5  # unexplored: optimistic
        recent = h[-w:]
        older = h[-2 * w:-w] or h[:1]
        return abs(sum(recent) / len(recent) - sum(older) / len(older))

    def weights(self, prior):
        """prior: {family: weight from the training plan}. Returns sampling weights."""
        out = {}
        for f, w in prior.items():
            # learning progress boosts an activity, but the plan's priorities stay dominant
            out[f] = w * (0.6 + 1.2 * self.progress(f))
        tot = sum(out.values()) or 1.0
        k = len(out) or 1
        return {f: (1 - self.explore) * v / tot + self.explore / k for f, v in out.items()}

    def sample(self, prior, exclude=(), rng=random):
        w = {f: v for f, v in self.weights(prior).items() if f not in exclude}
        if not w:
            return None
        r = rng.random() * sum(w.values())
        acc = 0.0
        for f, v in w.items():
            acc += v
            if r <= acc:
                return f
        return next(iter(w))


class OnlineLogistic:
    """Tiny online logistic regression (SGD with L2) - personalised lapse/fatigue risk."""
    FEATURES = ["bias", "session_min", "acc_drop", "rt_rise", "tired", "since_break"]

    def __init__(self, store, lr=0.15, l2=0.01):
        self.store = store  # save["cognitive"]["fatigue_model"]
        if "w" not in store:
            # sensible priors: risk grows with time in session, accuracy drop, RT rise, tiredness
            store["w"] = [-2.0, 0.6, 1.2, 1.0, 0.8, 0.5]
            store["n"] = 0
        self.lr, self.l2 = lr, l2

    def _vec(self, f):
        return [1.0] + [float(f.get(k, 0.0)) for k in self.FEATURES[1:]]

    def predict(self, feats):
        x = self._vec(feats)
        return sigmoid(sum(w * xi for w, xi in zip(self.store["w"], x)))

    def update(self, feats, label):
        x = self._vec(feats)
        p = self.predict(feats)
        g = p - (1.0 if label else 0.0)
        self.store["w"] = [round(w - self.lr * (g * xi + self.l2 * w), 5) for w, xi in zip(self.store["w"], x)]
        self.store["n"] = self.store.get("n", 0) + 1
        return p
