"""Headless smoke test: drives every scene/overlay, plays levels with a bot, and saves
screenshots. Run:  .venv/Scripts/python.exe tools/smoke_test.py [screenshot_dir]

Uses a temporary userdata folder so real progress is never touched.
"""
import os
import random
import sys
import traceback

import pygame

from testkit import app, screen, tick, frames, press, key, Oracle, TMP  # noqa: E402  (headless game first)

from ca import host, items, state  # noqa: E402
from ca.config import W, H  # noqa: E402
from ca.scenes import (boot, lobby, wardrobe, missions_scene, profile, settings, worldmap, wellness,  # noqa: E402
                       therapist, play, checkin)

OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(TMP, "shots")
os.makedirs(OUT, exist_ok=True)
errors = []


def shot(name):
    pygame.image.save(screen, os.path.join(OUT, name + ".png"))


def click(x, y):
    press(x, y, settle=2)


def go(scene, n=40):
    app.switch(scene, fade=False)
    frames(n)


def step(name, fn):
    try:
        fn()
        print("ok  ", name)
    except Exception:
        errors.append(name)
        print("FAIL", name)
        traceback.print_exc()


def make_bot(sc):
    """Look-ahead bot: jumps over gaps/walls/spikes, times moving platforms."""
    t = {"n": 0, "last_ground": None}

    def solid_at(x, y):
        return any(pl.solid and pl.kind not in ("spike",) and pl.rect.collidepoint(x, y) for pl in sc.level.platforms)

    spikes = [pl for pl in sc.level.platforms if pl.kind == "spike"]
    covered = {id(pl) for pl in sc.level.platforms
               if pl.kind != "spike" and any(s.rect.colliderect(pl.rect.inflate(0, 40)) and s.rect.y <= pl.rect.y
                                             for s in spikes)}

    def next_static(p, maxd=320):
        best = None
        for pl in sc.level.platforms:
            if id(pl) in covered:
                continue
            if pl.solid and pl.kind not in ("moving", "lift", "spike", "box") and pl.rect.x >= p.rect.right - 4                     and pl.rect.x - p.rect.right < maxd and -140 < pl.rect.y - p.rect.bottom < 160:
                if best is None or pl.rect.x < best.rect.x:
                    best = pl
        return best

    hints = getattr(sc.level, "hints", [])
    zones = getattr(sc.level, "zones", [])

    def hint_at(p):
        box = p.rect.inflate(6, 6)
        for h in hints:
            if h["rect"].colliderect(box):
                return h
        return None

    def moves_bot(p):
        """UP / DOWN moves, guided by the level's hints (what a child reads from the signposts)."""
        h = hint_at(p)
        mv = h["move"] if h else None
        if p.climbing:
            if mv == "climb_down":
                return False, False, False, True
            return False, False, True, False
        if p.swimming:
            pool = p.pool
            pillars = [q for q in sc.level.platforms if q.kind == "rock" and q.skin == "pillar"
                       and pool.rect.x <= q.rect.centerx <= pool.rect.right]
            ahead = [q for q in pillars if q.rect.right > p.rect.x - 2]
            if ahead:
                q = min(ahead, key=lambda r: r.rect.x)
                low = p.rect.top >= q.rect.bottom + 4
                if q.rect.x - p.rect.right < 70 and not low:
                    return False, False, False, True          # dive first, then swim under
                return False, True, False, not low and q.rect.x - p.rect.right < 160
            near_exit = pool.rect.right - p.rect.right < 70
            if near_exit and p.rect.top <= pool.rect.top + 10:
                p.jump_buf = 8
            return False, True, True, False
        if not p.on_ground or mv is None:
            return None
        lad = p._ladder_at(zones)
        if mv == "climb_up" and lad is not None and p.rect.bottom > lad.rect.top + 4:
            return False, False, True, False
        if mv == "climb_down" and lad is not None and p.rect.bottom < lad.rect.bottom - 12:
            return False, False, False, True
        if mv == "drop" and p.ground is not None and p.ground.kind == "thin":
            p.down_buf = 8
            return False, False, False, True
        if mv == "crawl":
            return False, True, False, True
        if mv == "jump_through":
            planks = [q for q in sc.level.platforms if q.kind == "thin" and h["rect"].colliderect(q.rect)
                      and q.rect.top < p.rect.bottom - 10]
            if planks:
                tgt = max(planks, key=lambda q: q.rect.y)        # the lowest plank above our feet
                cx = p.rect.centerx
                if cx < tgt.rect.x + 12:
                    return False, True, False, False             # walk under it
                if cx > tgt.rect.right - 30:
                    return True, False, False, False             # went past it: walk back
                p.jump_buf = 8
                return False, False, True, False                 # jump straight up through it
        return None

    def bot():
        t["n"] += 1
        p = sc.player
        if p.on_ground:
            t["last_ground"] = p.ground.kind if p.ground else None
        mb = moves_bot(p)
        if mb is not None:
            return mb
        if not p.on_ground and not p.climbing and hint_at(p) and hint_at(p)["move"] == "jump_through":
            # in the air over the planks: hold UP while rising, keep over the plank we are landing on
            hr = hint_at(p)["rect"]
            planks = [q for q in sc.level.platforms if q.kind == "thin" and hr.colliderect(q.rect)
                      and q.rect.x - 10 < p.rect.centerx < q.rect.right + 10]
            under = [q for q in planks if q.rect.top >= p.rect.bottom - 2]
            if p.vy >= 0 and under:
                tgt = min(under, key=lambda q: q.rect.y)
                cx = p.rect.centerx
                return cx > tgt.rect.right - 24, cx < tgt.rect.x + 24, False, False
            return False, False, p.vy < 0, False
        left, right, jump = False, True, False
        g = p.ground if p.on_ground else None
        ahead_ground = solid_at(p.rect.right + 22, p.rect.bottom + 6)
        lifts = [pl for pl in sc.level.platforms if pl.kind == "lift" and -12 < pl.rect.x - p.rect.right < 40]
        skin = getattr(g, "skin", None) if g is not None else None
        wall = solid_at(p.rect.right + 8, p.rect.bottom - 30)
        spike_ahead = any(pl.kind == "spike" and pl.rect.x - 40 < p.rect.right + 30 < pl.rect.right
                          for pl in spikes if -10 < pl.rect.y - p.rect.bottom < 60)
        if skin in ("road", "rails"):          # fell into a ride cutting: back to the step on the left
            left, right = True, False
            jump = p.rect.x < g.rect.x + 120
        elif skin in ("steps", "pit"):          # climb out on the left
            left, right, jump = True, False, True
        elif g is not None and g.kind == "lift":
            right = g.rect.y <= g.y0 - g.range_y + 1     # ride up, step off at the top
        elif g is not None and lifts:
            right = abs(lifts[0].rect.y - p.rect.bottom) <= 3   # wait until the lift is level
        elif g is not None and g.kind == "moving":
            nxt = next_static(p)
            gap = (nxt.rect.x - p.rect.right) if nxt else 999
            if gap < 120:
                right = True
                jump = not ahead_ground
            else:
                right = p.rect.right < g.rect.right - 8  # wait at the front of the platform
        elif g is not None and not ahead_ground:
            nxt = next_static(p)
            movers = [pl for pl in sc.level.platforms if pl.kind == "moving" and -20 < pl.rect.x - p.rect.right < 480
                      and abs(pl.rect.y - p.rect.bottom) < 80]
            if (nxt is not None and nxt.rect.x - p.rect.right < 170 and nxt.rect.y <= p.rect.bottom + 70
                    and (not movers or nxt.rect.x < movers[0].rect.x)):
                jump = True     # a fixed platform is in reach: no need to wait for a mover
            elif movers:
                m = movers[0]
                gap = m.rect.x - p.rect.right
                if 0 < gap < 115 or (gap <= 0 and m.rect.right > p.rect.right + 50):
                    jump = gap > 0
                else:
                    right = False
            else:
                jump = True
        elif g is not None and (wall or spike_ahead):
            jump = True
        if g is not None and abs(p.vx) < 0.3 and right and t["n"] % 45 == 0 and g.kind != "lift" and not lifts:
            jump = True
        if g is None and p.vy > 1:
            # air control, like a child easing off: when coming down onto a narrow platform,
            # stop pushing right near its far end instead of overshooting into the gap
            below = [pl for pl in sc.level.platforms
                     if pl.solid and pl.kind != "spike" and id(pl) not in covered
                     and 0 <= pl.rect.y - p.rect.bottom < 220 and pl.rect.right > p.rect.centerx + 6
                     and pl.rect.x - 50 < p.rect.centerx]
            if below:
                tgt = min(below, key=lambda pl: pl.rect.y)
                if tgt.rect.w < 220 and tgt.kind not in ("moving", "lift") and p.rect.centerx > tgt.rect.right - 46:
                    right = False
                    left = p.rect.centerx > tgt.rect.right - 30
        if jump and (right or left) and g is not None:
            p.jump_buf = 8
        return left, right, p.vy < 0 or p.jump_buf > 0, False

    bot.state = t
    return bot


# ---------------------------------------------------------------------------------------------
def t_boot():
    go(boot.WelcomeScene(app))
    shot("01_welcome")
    go(boot.NameScene(app, first_run=True))
    click(640, 340)  # a key
    shot("02_name")
    app.daily_reward = {"streak": 3, "coins": 60, "stars": 1}
    go(boot.DailyChestScene(app))
    shot("03_chest_closed")
    click(640, 400)
    frames(40)
    shot("04_chest_open")


def run_exercise_until_done(e, rng, p=0.85, max_frames=60 * 200, shot_name=None):
    bot = Oracle(e, p, rng)
    for f in range(max_frames):
        bot.act()
        tick()
        if shot_name and f == 60 * 5:
            shot(shot_name)
        if e.finished:
            return f
    raise AssertionError(f"{e.family} did not finish")


def t_checkin():
    """First launch: name -> Explorer Check-in (consent, caregiver questions, camp games, feelings,
    analysis, explorer card, parent summary) -> lobby with a personalised plan."""
    rng = random.Random(5)
    app.daily_reward = None
    app.save.pop("checkin_done", None)
    sc = boot.NameScene(app, first_run=True)
    go(sc, 5)
    sc.name = "Maya"
    sc.finish()
    frames(40)
    sc = app.scene
    assert isinstance(sc, checkin.CheckinScene), f"first run did not open the check-in ({type(sc).__name__})"
    frames(20)
    shot("21_checkin_intro")
    sc.consent = True
    frames(2)
    click(W - 430 + 200, H - 112 + 42)       # Start check-in
    assert sc.page == "parent", sc.page
    frames(10)
    shot("22_checkin_age")
    click(800 + 65, 350 + 55)                 # age 9
    assert sc.parent_info.get("age") == 9, sc.parent_info
    shots = {"choice": False, "rating": False}
    while sc.page == "parent":
        it = sc.q_items[sc.qi]
        frames(3)
        if not shots.get(it["kind"], True):
            shot(f"23_checkin_{it['kind']}")
            shots[it["kind"]] = True
        n = 4 if it["kind"] == "rating" else len(it["options"])
        key(pygame.K_1 + rng.randrange(n))
    assert sc.page == "handoff", sc.page
    assert len(sc.parent_ratings) == 21, len(sc.parent_ratings)
    frames(20)
    shot("24_checkin_handoff")
    click(W // 2, H - 112 + 44)               # "I'm Maya! Let's go!"
    assert sc.page == "camp", sc.page
    n_tasks = len(sc.camp_tasks())
    for i in range(n_tasks):
        frames(20)
        if i in (0, 2):
            shot(f"25_checkin_camp_{i}")
        click(W - 430 + 195, H - 120 + 46)    # Play!
        assert sc.exercise is not None, "camp game did not start"
        run_exercise_until_done(sc.exercise, rng, shot_name=f"26_camp_{sc.exercise.family}" if i in (1, 2) else None)
        frames(2)
    assert len(sc.tasks) == n_tasks, sc.tasks.keys()
    frames(30)
    shot("27_checkin_badges")
    click(W // 2, H - 110 + 43)               # One last thing!
    assert sc.page == "feelings", sc.page
    frames(10)
    shot("28_checkin_feelings")
    while sc.page == "feelings":
        key(pygame.K_1 + rng.randrange(3))
        frames(2)
    assert sc.page == "analysis", sc.page
    frames(30)
    shot("29_checkin_analysis_mid")
    frames(int(60 * 0.9 * (len(sc.layers) + 1)))
    shot("30_checkin_analysis")
    click(W - 440 + 200, H - 100 + 40)        # See my explorer card
    assert sc.page == "reveal", sc.page
    frames(60)
    shot("31_checkin_card")
    click(W // 2 - 430 + 140, H - 112 + 40)   # For grown-ups
    frames(10)
    shot("32_checkin_parent_summary")
    prof = app.cog.store.get("profile") or {}
    print("     profile:", prof.get("archetype"), {k: v for k, v in (prof.get("index") or {}).items()})
    print("     plan focus:", app.cog.plan.get("focus"), "strengths:", app.cog.plan.get("strengths"))
    assert app.save.get("checkin_done")
    click(W - 440 + 200, H - 92 + 36)         # Start the adventure
    frames(40)
    assert isinstance(app.scene, lobby.LobbyScene), type(app.scene).__name__
    # skip path for another child: age only
    app.save.pop("checkin_done", None)
    sc2 = checkin.CheckinScene(app, back_to=lambda: lobby.LobbyScene(app))
    go(sc2, 5)
    click(300 + 145, H - 104 + 34)            # Skip for now
    assert sc2.page == "age_only", sc2.page
    frames(5)
    shot("33_checkin_age_only")
    click(200 + 3 * 150 + 65, 230 + 55)       # age 8
    click(W // 2, H - 120 + 42)               # Continue
    frames(40)
    assert app.save["child"]["age"] == 8 and app.save.get("checkin_skipped")
    app.save["checkin_done"] = True


def t_lobby():
    app.save["coins"], app.save["stars"] = 5000, 300
    go(lobby.LobbyScene(app), 60)
    click(640, 380)  # poke avatar
    frames(20)
    shot("05_lobby")


def t_wardrobe():
    sc = wardrobe.WardrobeScene(app)
    go(sc)
    app.save["level"] = 10
    for ti, (slot, _, _) in enumerate(items.SLOTS):
        sc.tab = ti
        for it in items.items_for(slot):
            if not it["unlock"]:
                sc.select(it)
                sc.buy(it)
        frames(5)
        shot(f"06_wardrobe_{slot}")
    app.save["outfit"].update({"skin": "galaxy", "hat": "wizard", "eyes": "nerd", "neck": "scarf", "back": "cape",
                               "trail": "stars", "pet": "robo"})
    sc.preview = dict(app.save["outfit"])
    frames(10)
    shot("06_wardrobe_outfit")


def t_missions():
    m = app.missions
    for ev in ("coin", "correct", "gate", "stage_complete", "mystery_box", "bounce", "breathing", "memory_perfect"):
        for _ in range(10):
            m.emit(ev, 5 if ev == "coin" else 1, category="logic", first_try=True, ms=500, falls=0, stars=3, acc=100)
    for cat in ("focus", "memory", "flex", "feelings", "explore", "maths"):
        for _ in range(10):
            m.emit("exercise", 1, family="x", category=cat, passed=True)
    for _ in range(10):
        m.emit("reaction", ms=520)
    # every brain mission that can be picked has a game that completes it, offered more while unfinished
    from ca import missions as msn
    for kind, fams in msn.MISSION_NEEDS.items():
        assert msn.DAILY_BY_KIND[kind]["group"] == "brain" and fams, kind
    for i, d in enumerate(m.daily()):
        assert d["progress"] >= d["target"], f"daily mission {d['kind']} not completable"
        m.claim_daily(i)
    m.claim_daily_bonus()
    app.save["stats"]["correct_answers"] = 150
    for tab in range(3):
        go(missions_scene.MissionsScene(app, tab), 30)
        shot(f"07_missions_{tab}")
    got = m.claim_ach("sharp_mind")
    got += m.claim_ach("sharp_mind")
    assert any(i["id"] == "grad_cap" for i in got), "achievement item unlock failed"


def t_play_levels():
    rng = random.Random(1)
    for (c, k, s) in [(1, 0, 0), (2, 1, 1), (4, 2, 2), (7, 0, 2), (3, 3, 1), (6, 1, 2)]:
        sc = play.PlayScene(app, c, k, s)
        go(sc, 5)
        print(f"     {c}-{k}-{s} {sc.ctx.city_name}: gates", [(g.spec or {}).get("family") for g in sc.level.gates])
        sc.read_input = make_bot(sc)
        bot_ex, seen = None, set()
        for f in range(60 * 60 * 12):
            ov = sc.overlay
            if isinstance(ov, play.ExerciseOverlay):
                if bot_ex is None or bot_ex.e is not ov.ex:
                    bot_ex = Oracle(ov.ex, 0.85, rng)
                bot_ex.act()
                if ov.ex.phase == "play" and ov.ex.t > 2.5 and ov.ex.family not in seen:
                    seen.add(ov.ex.family)
                    shot(f"08_ex_{c}{k}{s}_{ov.ex.family}")
            elif isinstance(ov, play.BossOverlay):
                if ov.state == "intro" and ov.st > 0.8:
                    if "boss" not in seen:
                        seen.add("boss")
                        shot(f"09_boss_intro_{c}{k}{s}")
                    key(pygame.K_RETURN)
                elif ov.state == "part" and ov.ex is not None:
                    if bot_ex is None or bot_ex.e is not ov.ex:
                        bot_ex = Oracle(ov.ex, 0.85, rng)
                    bot_ex.act()
                elif ov.state == "win" and "win" not in seen:
                    seen.add("win")
                    tick()
                    shot(f"09_boss_win_{c}{k}{s}")
            elif isinstance(ov, play.CalmOverlay) and ov.t > 1:
                tick()
                shot("11_calm")
                ov.finish()
            elif isinstance(ov, play.SummaryOverlay):
                frames(120)
                shot(f"12_summary_{c}{k}{s}")
                print(f"     bot finished {c}-{k}-{s} in {f / 60:.0f}s game time, falls={sc.m['falls']}, "
                      f"gates={sc.m['gates']}, exercises={len(sc.m['ex'])}")
                break
            tick(draw=ov is not None or f % 3 == 0)
            if f == 300:
                app.draw()
                shot(f"13_play_{c}{k}{s}")
        else:
            # bot could not finish: force-complete to still exercise the summary path
            print(f"     (bot did not reach the end of {c}-{k}-{s}; x={sc.player.rect.x}/{sc.level.end_x}; falls={sc.m['falls']}; forcing)")
            sc.overlay = None
            sc.complete()
            frames(60)
            shot(f"12_summary_{c}{k}{s}")
        sc.overlay = play.PauseOverlay(sc)
        frames(10)
        shot(f"14_pause_{c}{k}{s}")
    recs = app.save.get("sessions", [])
    assert recs and recs[-1].get("exercises"), "stage record has no exercises"
    csv = host.read_text("research_log_v2.csv") or ""
    assert csv.count("\n") >= 2, "research log v2 not written"


def t_other():
    go(profile.ProfileScene(app, 0), 50)
    shot("15_profile_0")
    go(profile.ProfileScene(app, 1), 60)
    shot("15_profile_1")
    go(profile.ProfileScene(app, 2), 30)
    shot("15_profile_2")
    go(settings.SettingsScene(app), 30)
    shot("16_settings")
    for cat in range(len(settings.CATS)):
        go(settings.SettingsScene(app, cat=cat), 10)
        shot(f"16_settings_cat{cat}")
    go(wellness.CalmCornerScene(app), 20)
    shot("19_calm_corner")
    sq = wellness.SqueezeScene(app)
    go(sq, 150)
    shot("19_squeeze")
    for _ in range(60 * 42):
        tick(draw=False)
    assert sq.done, "squeeze & relax did not finish"
    from ca.scenes import calm
    for cls in (calm.SandGarden, calm.MandalaColours, calm.StarHarp, calm.KoiPond, calm.CloudShapes, calm.HappyJar):
        go(cls(app), 90)
        shot("19_calm_" + cls.__name__.lower())
    go(worldmap.WorldMapScene(app), 30)
    shot("17_map_0")
    go(worldmap.WorldMapScene(app, 1), 30)
    shot("17_map_1")
    go(worldmap.WorldMapScene(app, 1, 0), 30)
    shot("17_map_2")
    go(wellness.MoodScene(app), 30)
    shot("18_mood")
    go(wellness.BreathingScene(app, voluntary=True), 150)
    shot("19_breathing")
    go(therapist.PinScene(app), 20)
    for d in "1234":
        app.scene.press(d)
    frames(30)
    assert isinstance(app.scene, therapist.TherapistScene), "PIN did not open dashboard"
    for tab in range(len(therapist.TABS)):
        go(therapist.TherapistScene(app, tab=tab), 20)
        shot(f"20_therapist_{tab}")
    from ca import analytics, reports
    host.export_file("t.csv", analytics.full_csv(app.save))
    for pdf in (reports.therapist_pdf(app), reports.parent_pdf(app)):
        assert pdf[:5] == b"%PDF-" and pdf.rstrip().endswith(b"%%EOF"), "report is not a valid PDF"


def t_save_roundtrip():
    app.save_now()
    from ca import profiles
    data = state.load(profiles.save_key(app.pid))
    assert data["coins"] == app.save["coins"]
    assert app.profiles.get(app.pid)["coins"] == app.save["coins"], "profile card not updated"
    # v1 migration from the original game's save
    old = {"total_coins": 907, "insight_stars": 12, "owned_items": ["default", "ruby", "cap", "sun"], "equipped_color": "ruby",
           "equipped_hat": "cap", "history_log": [{"w": 1, "c": 0, "s": 0, "acc": 100.0, "coins": 30}],
           "unlocked_worlds": {"1": [0, 1]}, "unlocked_stages": {"1-0": [0, 1, 2], "1-1": [0]}}
    s = state.migrate_v1(old)
    assert s["coins"] == 907 and "hat:cap" in s["owned"] and s["outfit"]["skin"] == "ruby"
    assert s["stage_stars"].get("1-0-0") == 1


def t_apriori():
    from ca import analytics
    rng = random.Random(3)
    sv = state.default_save()
    for i in range(30):
        tired = rng.random() < 0.4
        sv["sessions"].append({"date": "2026-01-%02d" % (i % 28 + 1), "asked": 5, "acc": 50 if tired else 95,
                               "avg_rt_ms": 9000 if tired else 2500, "lapses": 2 if tired else 0, "memory_tasks": 1,
                               "memory_score": 40 if tired else 100, "reaction_ms": 900 if tired else 400, "falls": 1,
                               "calm_breaks": 0, "false_starts": 0, "mood": "tired" if tired else "happy",
                               "cat": {"math": [2, 1 if tired else 2]}})
    rules, n = analytics.mine_rules(sv)
    assert rules, "no rules mined"
    print("     top rule:", rules[0])
    advice, adapt = analytics.recommendations(sv, rules)
    print("     adapt:", adapt)


if __name__ == "__main__":
    for name, fn in [("boot", t_boot), ("check-in", t_checkin), ("lobby", t_lobby), ("wardrobe", t_wardrobe), ("missions", t_missions),
                     ("play levels", t_play_levels), ("other scenes", t_other), ("save/migration", t_save_roundtrip),
                     ("apriori", t_apriori)]:
        step(name, fn)
    print()
    print("screenshots:", OUT)
    print("RESULT:", "FAILED " + ", ".join(errors) if errors else "ALL PASSED")
    sys.exit(1 if errors else 0)
