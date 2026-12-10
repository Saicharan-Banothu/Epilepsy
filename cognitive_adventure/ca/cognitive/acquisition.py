"""DATA ACQUISITION LAYER - survey-based assessment + game-based interaction (telemetry)."""
import datetime

from . import instruments, preprocessing as pre

EVENT_CAP = 600


def now_iso():
    return datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")


# ----------------------------------------------------------------------------- survey assessment
def score_parent_survey(info, ratings):
    """info: background answers, ratings: {item_id: 0..3}. Returns a survey record."""
    concern = pre.survey_domain_scores(ratings, instruments.PARENT_ITEMS, 3)
    return {"respondent": "caregiver", "date": now_iso(), "info": dict(info), "answers": dict(ratings),
            "concern": concern}


def score_child_survey(ratings):
    concern = pre.survey_domain_scores(ratings, instruments.CHILD_ITEMS, 2)
    return {"respondent": "child", "date": now_iso(), "answers": dict(ratings), "concern": concern}


# ----------------------------------------------------------------------------- baseline task scoring
def score_baseline(task_results, age):
    """Turn raw baseline mini-game results into performance measures + age-normalised z-scores.
    task_results: {task_id: result dict from the exercise}."""
    measures, z, report = {}, {}, {}
    lt = task_results.get("lightning")
    if lt:
        clean, rep = pre.clean_rts(lt.get("rts", []))
        report["lightning"] = rep
        if clean:
            m, _ = pre.mean_sd(clean)
            measures["simple_rt_ms"] = m
            z["processing_speed"] = pre.zscore(m, "simple_rt_ms", age, higher_is_better=False)
    sw = task_results.get("star_watch")
    if sw:
        go_n = max(1, sw.get("targets", 1))
        ng_n = max(1, sw.get("nontargets", 1))
        om = sw.get("omissions", 0) / go_n
        co = sw.get("commissions", 0) / ng_n
        clean, rep = pre.clean_rts(sw.get("rts", []))
        report["star_watch"] = rep
        rcv = pre.cv(clean) if len(clean) >= 4 else None
        measures.update({"gng_omission": om, "gng_commission": co})
        zs = [pre.zscore(om, "gng_omission", age, False)]
        if rcv is not None:
            measures["rt_cv"] = rcv
            zs.append(pre.zscore(rcv, "rt_cv", age, False))
        z["sustained_attention"] = sum(zs) / len(zs)
        z["inhibition"] = pre.zscore(co, "gng_commission", age, False)
    mp = task_results.get("memory_path")
    if mp:
        span = mp.get("span", 0)
        measures["corsi_span"] = span
        z["working_memory"] = pre.zscore(span, "corsi_span", age, True)
    si = task_results.get("spot_it")
    if si:
        spi = si.get("s_per_item")
        acc = si.get("accuracy", 1.0)
        if spi:
            measures["search_s_per_item"] = spi
            zz = pre.zscore(spi, "search_s_per_item", age, False)
            zz -= max(0.0, 0.9 - acc) * 4  # penalise many missed/false taps
            z["selective_attention"] = pre.clip(zz, -3, 3)
    ss = task_results.get("switch_sort")
    if ss and ss.get("mixed_acc") is not None:
        measures["dccs_mixed_acc"] = ss["mixed_acc"]
        z["flexibility"] = pre.zscore(ss["mixed_acc"], "dccs_mixed_acc", age, True)
    return {"measures": measures, "z": z, "cleaning": report}


# ----------------------------------------------------------------------------- game-based telemetry
class Telemetry:
    """Collects game-based interaction events into the save (capped)."""

    def __init__(self, store):
        self.store = store  # the save's "cognitive" dict

    @property
    def events(self):
        return self.store.setdefault("events", [])

    def log(self, kind, **data):
        ev = {"kind": kind, "ts": now_iso()}
        ev.update(data)
        self.events.append(ev)
        if len(self.events) > EVENT_CAP:
            del self.events[: len(self.events) - EVENT_CAP]
        return ev

    def exercise(self, result):
        """result: standard exercise result dict (see exercises/base.py)."""
        return self.log("exercise", **result)

    def lapse(self, context, duration_ms):
        return self.log("lapse", context=context, duration_ms=int(duration_ms))

    def mood(self, mood):
        return self.log("mood", mood=mood)

    def recent(self, kind=None, n=50):
        evs = [e for e in self.events if kind is None or e["kind"] == kind]
        return evs[-n:]
