"""Shared test helper: a realistic simulated play history (check-in + stages + moods)."""


def simulate(app, rng=None, stages=26):
    """Fills the save with a realistic check-in and play history."""
    import datetime
    import random
    rng = rng or random.Random(4)
    sv = app.save
    cog = app.cog
    sv['player_name'] = 'Pixel'
    # check-in: caregiver answers, baseline games and child self-report
    info = {"age": 8, "reading": "with_help", "diagnosis": "cae", "photosensitive": "no", "spells": "some",
            "sleep": "mixed", "school_support": "yes"}
    from ca.cognitive import instruments
    ratings = {it["id"]: rng.choice([1, 2, 2, 3]) if it["domain"] in ("attention", "anxiety") else rng.choice([0, 1, 1, 2])
               for it in instruments.PARENT_ITEMS}
    child = {it["id"]: rng.choice([0, 1, 2]) for it in instruments.CHILD_ITEMS}
    tasks = {"lightning": {"rts": [rng.randint(450, 900) for _ in range(6)]},
             "star_watch": {"targets": 27, "nontargets": 9, "omissions": 4, "commissions": 3,
                            "rts": [rng.randint(400, 900) for _ in range(20)]},
             "memory_path": {"span": 4}, "spot_it": {"s_per_item": 0.62, "accuracy": 0.9},
             "switch_sort": {"mixed_acc": 0.78}}
    cog.complete_assessment(info, ratings, child, tasks)
    start = datetime.date.today() - datetime.timedelta(days=20)
    for k in range(stages):
        day = start + datetime.timedelta(days=k * 20 // 26)
        specs = cog.plan_stage(1 + k // 9, k % 3, k % 3, boss=k % 3 == 2)
        exs = []
        for s in specs:
            if s["family"] == "boss":
                continue
            sc = min(1.0, max(0.1, rng.gauss(0.62 + k * 0.01, 0.15)))
            res = {"family": s["family"], "level": s["level"], "score": round(sc, 2), "passed": sc >= 0.5,
                   "rts": [rng.randint(500, 2500) for _ in range(5)], "lapses": 1 if rng.random() < 0.25 else 0,
                   "mode": "game", "hit_rate": round(rng.uniform(0.6, 1), 2), "conflict_ms": rng.randint(40, 160)}
            cog.ingest_exercise(res)
            if s["family"] not in cog.store["met"]:
                cog.store["met"].append(s["family"])
            exs.append(res)
        sv["stats"]["stages_completed"] = k + 1
        acc = round(100 * sum(e["score"] for e in exs) / max(1, len(exs)), 1)
        sv["sessions"].append({"ts": f"{day} 16:00:00", "date": day.isoformat(), "city": f"City {k}", "asked": len(exs),
                               "correct": sum(e["passed"] for e in exs), "acc": acc, "avg_rt_ms": 1800,
                               "lapses": sum(e["lapses"] for e in exs), "falls": rng.randint(0, 4),
                               "mood": rng.choice(["happy", "okay", "tired", "worried", "happy"]),
                               "time_s": rng.randint(180, 420), "calm_breaks": int(rng.random() < 0.2),
                               "memory_tasks": 1, "memory_score": int(acc), "reaction_ms": 700})
        sv["moods"].append({"date": day.isoformat(), "time": "16:00", "mood": sv["sessions"][-1]["mood"]})
    sv["surveys"].append({"date": datetime.date.today().isoformat(), "attention": 2, "anxiety": 4, "emotional": 3,
                          "memory": 3})
    cog.refresh()

