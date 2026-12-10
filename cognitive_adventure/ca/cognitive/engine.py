"""The Analytical Engine - wires the architecture layers together.

    survey + game interaction --> acquisition --> preprocessing --> mining (EDA, Apriori)
        --> knowledge base --> decision engine --> recommendation engine --> feedback
"""
import datetime

from . import acquisition, catalog, decision, knowledge, learner, mining, preprocessing as pre
from .recommendation import StagePlanner, build_plan, DEFAULT_SESSION

DEFAULT_AGE = 9


class CognitiveEngine:
    def __init__(self, app):
        self.app = app
        self.bind(app.save)

    def bind(self, save):
        """(Re)attach to a save dict (also used after profile switches / cloud restores)."""
        self.save = save
        st = save.setdefault("cognitive", {})
        for k, v in (("version", 1), ("assessments", []), ("surveys", []), ("elo", {}), ("bandit", {}),
                     ("events", []), ("fatigue_model", {}), ("plan", {}), ("kb_learned", []),
                     ("last_stage_families", []), ("fired", []), ("unlocked", []), ("met", []),
                     ("twists_seen", {}), ("recent_stages", []), ("quiz_seen", [])):
            st.setdefault(k, v)
        self.store = st
        self.telemetry = acquisition.Telemetry(st)
        self.elo = learner.EloSkillModel(st["elo"])
        self.bandit = learner.LearningProgressBandit(st["bandit"])
        self.fatigue = learner.OnlineLogistic(st["fatigue_model"])
        self.planner = StagePlanner(self)
        self.session_results = []
        self.session_start = datetime.datetime.now()
        self.last_break = datetime.datetime.now()
        self._pending_fatigue = None
        if not st["plan"]:
            self.refresh()

    # ------------------------------------------------------------------ basics
    @property
    def age(self):
        return int(self.save.get("child", {}).get("age") or DEFAULT_AGE)

    @property
    def assessed(self):
        return bool(self.store["assessments"])

    @property
    def plan(self):
        return self.store["plan"]

    def latest_assessment(self):
        return self.store["assessments"][-1] if self.store["assessments"] else None

    def today_offset(self):
        mood = getattr(self.app, "session_mood", None)
        return -1 if mood in ("tired", "worried") else 0

    # ------------------------------------------------------------------ assessment (acquisition -> ...)
    def complete_assessment(self, parent_info, parent_ratings, child_ratings, task_results):
        info = dict(self.save.get("child", {}))
        info.update(parent_info or {})
        self.save["child"] = info
        age = self.age
        report = {"layers": []}
        self.store["unlocked"] = []          # growth areas may change the discovery order
        parent = acquisition.score_parent_survey(parent_info or {}, parent_ratings) if parent_ratings else None
        child = acquisition.score_child_survey(child_ratings) if child_ratings else None
        if parent:
            self.store["surveys"].append(parent)
        if child:
            self.store["surveys"].append(child)
        report["layers"].append(("Reading the answers", f"{len(parent_ratings or {})} answers from your grown-up "
                                 f"and {len(child_ratings or {})} from you"))
        base = acquisition.score_baseline(task_results, age)
        report["layers"].append(("Checking the mini-games", f"{len(task_results)} mini-games played - great effort!"))
        profile = decision.build_profile(base["z"], parent["concern"] if parent else {},
                                         child["concern"] if child else {}, age)
        report["layers"].append(("Finding your strengths", "Spotting what you're great at and what to practise"))
        # initialise / blend Elo abilities from the fused profile
        first = not self.assessed
        for f, d in catalog.FAMILIES.items():
            dom = d.get("domain")
            z = profile["z"].get(dom) if dom else None
            z = 0.0 if z is None else max(-2.0, min(2.0, z))
            old = self.elo.get(f)
            if first or not old or old.get("n", 0) == 0:
                self.elo.init_skill(f, age, z, force=True)
            else:
                new_theta = learner.level_difficulty(learner.age_base_level(age)) + learner.LOGIT_TARGET + 0.8 * z
                old["theta"] = round(0.6 * old["theta"] + 0.4 * new_theta, 3)
        arche = decision.PROTOTYPES[profile["archetype"]]
        report["layers"].append(("Choosing your explorer style", f"You're a {arche['kid']}!"))
        rec = {"date": acquisition.now_iso(), "age": age, "parent": parent, "child": child,
               "baseline": base, "profile": profile, "tasks": task_results}
        self.store["assessments"].append(rec)
        self.store["assessments"] = self.store["assessments"][-12:]
        self.refresh()
        nf = len(self.plan["focus"])
        report["layers"].append(("Planning your adventure", (f"{nf} special skill{'s' if nf != 1 else ''} to grow, with "
                                 "games picked just for you") if nf else "Games picked just for you"))
        report["layers"].append(("Ready!", "Your explorer card is ready - and your grown-up's page too"))
        report["profile"] = profile
        self.apply_session_settings()
        self.app.mark_dirty()
        return report

    def set_age(self, age):
        """Age known but no check-in yet: start every untouched skill at the age-typical level."""
        self.save.setdefault("child", {})["age"] = int(age)
        for f in catalog.FAMILIES:
            s = self.elo.get(f)
            if not s or s.get("n", 0) == 0:
                self.elo.init_skill(f, self.age, force=True)
        self.store["unlocked"] = []
        self.refresh()
        self.app.mark_dirty()

    def apply_session_settings(self):
        """Push the plan's presentation settings into the game settings (parents can still change them)."""
        s = self.plan.get("session", {})
        st = self.app.settings
        if s.get("read_aloud"):
            st["voice"] = True
        if s.get("reduce_motion"):
            st["reduce_motion"] = True
        if s.get("relaxed_speed"):
            st["game_speed"] = "relaxed"
        if s.get("break_minutes"):
            st["break_minutes"] = min(st.get("break_minutes", 20) or 99, s["break_minutes"])

    # ------------------------------------------------------------------ game-based interaction
    def ingest_exercise(self, result):
        """Called by every exercise when it finishes."""
        fam = catalog.FAMILIES.get(result.get("family"))
        if fam is None:
            return {}
        result.setdefault("skill", fam["skill"])
        self.telemetry.exercise(result)
        self.ensure_family(result["family"])
        surprise = self.elo.update(result["family"], result["level"], result["score"])
        self.bandit.record(result["family"], result["score"])
        # fatigue model: label the previous prediction with whether this activity had a lapse
        had_lapse = result.get("lapses", 0) > 0
        if self._pending_fatigue is not None:
            self.fatigue.update(self._pending_fatigue, had_lapse)
        self.session_results.append(result)
        self._pending_fatigue = self.fatigue_features()
        self.app.mark_dirty()
        return {"surprise": surprise, "next_level": self.elo.recommend_level(result["family"])}

    def log_lapse(self, context, duration_ms):
        self.telemetry.lapse(context, duration_ms)

    def log_calm(self, kind):
        self.telemetry.log("calm", activity=kind)
        self.last_break = datetime.datetime.now()

    def ingest_mood(self, mood):
        self.telemetry.mood(mood)

    def fatigue_features(self):
        now = datetime.datetime.now()
        res = self.session_results
        acc_drop = rt_rise = 0.0
        if len(res) >= 4:
            first = [r["score"] for r in res[:len(res) // 2]]
            last = [r["score"] for r in res[len(res) // 2:]]
            acc_drop = max(0.0, sum(first) / len(first) - sum(last) / len(last)) * 3
            def mrt(rs):
                v = [x for r in rs for x in r.get("rts", [])]
                return sum(v) / len(v) if v else 0
            a, b = mrt(res[:len(res) // 2]), mrt(res[len(res) // 2:])
            if a > 0:
                rt_rise = max(0.0, (b - a) / a) * 3
        return {"session_min": (now - self.session_start).seconds / 60 / 20,
                "acc_drop": acc_drop, "rt_rise": rt_rise,
                "tired": 1.0 if getattr(self.app, "session_mood", None) in ("tired", "worried") else 0.0,
                "since_break": (now - self.last_break).seconds / 60 / 15}

    def fatigue_risk(self):
        return self.fatigue.predict(self.fatigue_features())

    # ------------------------------------------------------------------ refresh (mining -> KB -> decision -> recommendation)
    def gameplay_z(self):
        """Ability evidence from gameplay (Elo) as z-scores on the baseline measure keys."""
        age = self.age
        ref = learner.level_difficulty(learner.age_base_level(age)) + learner.LOGIT_TARGET
        groups = {"sustained_attention": ["sustained_attention", "tracking", "focus_recovery"],
                  "selective_attention": ["selective_attention"], "inhibition": ["inhibition"],
                  "working_memory": ["wm_spatial", "wm_audiovisual", "wm_updating", "wm_verbal", "following_steps",
                                     "recall"],
                  "processing_speed": ["processing_speed", "alertness"],
                  "flexibility": ["flexibility", "planning", "reasoning"]}
        out = {}
        for key, skills in groups.items():
            zs = []
            for f, d in catalog.FAMILIES.items():
                if d["skill"] not in skills:
                    continue
                s = self.elo.get(f)
                if s and s.get("n", 0) >= 3:
                    zs.append((s["theta"] - ref) / 0.8)
            out[key] = max(-3.0, min(3.0, sum(zs) / len(zs))) if zs else None
        return out

    # ------------------------------------------------------------------ activities: ability & discovery
    def ensure_family(self, family):
        """Ability entry for an activity: carried over from an older save's skill estimate, else from
        the child's profile for that domain, else the age-typical start."""
        if self.elo.get(family):
            return self.elo.get(family)
        d = catalog.FAMILIES.get(family, {})
        legacy = self.elo.get(d.get("skill"))
        if legacy and legacy.get("n", 0) > 0:
            self.elo.store[family] = {"theta": legacy["theta"], "n": 0, "hist": []}
            return self.elo.store[family]
        z = 0.0
        a = self.latest_assessment()
        if a and d.get("domain"):
            z = (a.get("profile") or {}).get("z", {}).get(d["domain"]) or 0.0
            z = max(-2.0, min(2.0, z))
        return self.elo.init_skill(family, self.age, z, force=True)

    def level_for(self, family, target=None, offset=None):
        """Next level of an activity: the ability model's level, plus a visible staircase so a child
        who did really well moves up straight away (and never drops after a good result)."""
        ent = self.ensure_family(family)
        if target is None:
            target = self.session_param("target_success")
        if offset is None:
            offset = self.session_param("difficulty_offset") + self.today_offset()
        lvl = self.elo.recommend_level(family, target, 0)
        hist = (ent or {}).get("hist") or []
        if hist:
            last_lv, last_sc = int(hist[-1][1]), float(hist[-1][2])
            if last_sc >= 0.85:
                lvl = max(lvl, last_lv + 1)
            elif last_sc >= 0.6:
                lvl = max(lvl, last_lv)
            elif last_sc < 0.45:
                lvl = min(lvl, last_lv - 1)
        return int(max(1, min(10, round(lvl + offset))))

    def skill_index(self, skill):
        """1..99 index (50 = typical for age) for a skill, pooled over the activities that train it."""
        vals, wts = [], []
        for f, d in catalog.FAMILIES.items():
            if d["skill"] != skill:
                continue
            s = self.elo.get(f)
            if s and s.get("n", 0) > 0:
                vals.append(self.elo.index(f, self.age))
                wts.append(s["n"])
        if not vals:
            return None, 0
        return int(round(sum(v * w for v, w in zip(vals, wts)) / sum(wts))), sum(wts)

    def unlocked_quests(self):
        """Gate activities this child has unlocked so far, in discovery order. Six to start with,
        then one more per finished stage; the child's growth areas are discovered first."""
        st = self.store
        age = self.age
        allowed = set(catalog.families_for_age(age, gates_only=True))
        unlocked = [f for f in st.get("unlocked", []) if f in allowed]
        if not unlocked:                      # (re)build: activities already played stay unlocked
            unlocked = [f for f in st.get("met", []) if f in allowed]
        done = int(self.save.get("stats", {}).get("stages_completed", 0) or 0)
        want = min(len(allowed), 6 + done)          # six to start (variety from the first stage)
        if len(unlocked) < want:
            focus = set(self.plan.get("focus") or [])
            flags = set(self.plan.get("flags") or [])
            order = []
            for f in catalog.quest_order():
                if f not in allowed or f in unlocked:
                    continue
                d = catalog.FAMILIES[f]
                rank = d.get("unlock", 50)
                if d.get("domain") in focus:
                    rank -= 6                      # growth areas come first
                if d.get("cat") == "feelings" and ({"relaxation_first", "coping_prompts"} & flags):
                    rank -= 4
                order.append((rank, d.get("unlock", 50), f))
            order.sort()
            for _, _, f in order:
                if len(unlocked) >= want:
                    break
                unlocked.append(f)
            st["unlocked"] = unlocked
        return list(unlocked)

    def current_profile(self):
        a = self.latest_assessment()
        parent = child = {}
        perf = {}
        if a:
            perf = a["baseline"]["z"]
            parent = (a.get("parent") or {}).get("concern", {})
            child = (a.get("child") or {}).get("concern", {})
        return decision.build_profile(perf, parent, child, self.age, self.gameplay_z())

    def refresh(self):
        save = self.save
        mined, n = mining.mine_rules(save)
        learned = knowledge.learn_rules(mined)
        self.store["kb_learned"] = learned
        patterns = decision.attention_patterns(self.store["events"], save.get("sessions", []))
        a = self.latest_assessment()
        child_concern = ((a or {}).get("child") or {}).get("concern", {})
        emotion = decision.emotion_state(save.get("moods", []), child_concern, self.store["events"])
        profile = self.current_profile()
        facts = decision.facts_from(profile, save.get("child", {}), patterns, emotion,
                                    getattr(self.app, "session_mood", None))
        actions, fired = knowledge.infer(facts, knowledge.EXPERT_RULES + learned)
        plan = build_plan(self.age, profile, actions, fired, patterns, emotion)
        plan["updated"] = acquisition.now_iso()
        plan["facts"] = sorted(facts)
        plan["archetype"] = profile["archetype"]
        self.store["plan"] = plan
        self.store["fired"] = [r["id"] for r in fired]
        self._cache = {"rules": mined, "n_txn": n, "learned": learned, "patterns": patterns,
                       "emotion": emotion, "profile": profile, "facts": facts}
        return plan

    def insights(self):
        if not hasattr(self, "_cache"):
            self.refresh()
        return self._cache

    # ------------------------------------------------------------------ stages
    def plan_stage(self, cont, country, stage, boss=False):
        return self.planner.plan_stage(cont, country, stage, boss)

    def session_param(self, key):
        return self.plan.get("session", DEFAULT_SESSION).get(key, DEFAULT_SESSION.get(key))

    def has_flag(self, flag):
        return flag in self.plan.get("flags", [])
