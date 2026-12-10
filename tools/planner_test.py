"""Simulates a child's journey through the stage planner and checks variety, discovery and tailoring.

Run: .venv/Scripts/python.exe tools/planner_test.py
"""
import random
import sys
from collections import Counter

from testkit import app  # noqa: E402
from ca.cognitive import catalog  # noqa: E402


def journey(age, growth, flags=(), n=40, seed=1, verbose=False):
    cog = app.cog
    save = app.save
    save["child"] = {"age": age}
    cog.store.update({"unlocked": [], "met": [], "twists_seen": {}, "recent_stages": [], "elo": {}, "bandit": {}})
    cog.store["plan"]["focus"] = list(growth)
    cog.store["plan"]["flags"] = list(flags)
    save["stats"]["stages_completed"] = 0
    rng = random.Random(seed)
    seen_order, problems, rows = [], [], []
    prev = []
    cats_per_stage = []
    for k in range(n):
        boss = k % 3 == 2
        specs = cog.plan_stage(1, 0, k % 3, boss=boss)
        fams = [s["family"] for s in specs if s["family"] != "boss"]
        boss_parts = [p["family"] for s in specs if s["family"] == "boss" for p in s["parts"]]
        if len(set(fams)) != len(fams):
            problems.append(f"stage {k}: repeat inside a stage {fams}")
        if "postcard" in fams and fams[-1] != "postcard":
            problems.append(f"stage {k}: postcard not last {fams}")
        for f in fams + boss_parts:
            if f in catalog.CHECKIN_FAMILIES:
                problems.append(f"stage {k}: check-in task at a gate: {f}")
            if f not in cog.store["met"]:
                cog.store["met"].append(f)
                seen_order.append(f)
        # play them: pretend the child scored ~0.8
        for s in specs:
            if s["family"] == "boss":
                continue
            res = {"family": s["family"], "level": s["level"], "score": min(1.0, max(0.0, rng.gauss(0.8, 0.12))),
                   "rts": [800], "lapses": 0, "passed": True}
            cog.ingest_exercise(res)
        save["stats"]["stages_completed"] = k + 1
        rows.append((k, fams, boss_parts, [s["level"] for s in specs if s["family"] != "boss"]))
        cats_per_stage.append({catalog.FAMILIES[f]["cat"] for f in fams})
        overlap = set(prev) & set(fams)
        if overlap and k >= 1:
            problems.append(f"stage {k}: repeated from last stage {overlap}")
        prev = fams
    if verbose:
        for k, fams, bp, lv in rows:
            print(f"  stage {k:2d}: {', '.join(f'{f}(L{l})' for f, l in zip(fams, lv))}" + (f"  + guardian {bp}" if bp else ""))
    counts = Counter(f for _, fams, _, _ in rows for f in fams)
    return seen_order, problems, counts, rows


ok = True
for age, growth, flags in ((9, ["attention"], ()), (7, ["memory", "calm"], ("relaxation_first",)), (12, [], ()),
                           (5, ["inhibition"], ())):
    order, problems, counts, rows = journey(age, growth, flags, verbose=(age == 9))
    print(f"age {age}, growth {growth}: discovered {len(order)} activities in this order:")
    print("   ", order)
    print("    most played:", counts.most_common(6))
    gslot = sum(1 for _, fams, _, _ in rows if any(catalog.FAMILIES[f].get("domain") in growth for f in fams))
    print(f"    stages training a growth area: {gslot}/{len(rows)}")
    if problems:
        ok = False
        print("    PROBLEMS:", problems[:8])
print("OK" if ok else "FAIL")
sys.exit(0 if ok else 1)
