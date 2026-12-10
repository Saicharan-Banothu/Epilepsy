"""Geometric reachability check for generated levels.

Simulates the real jump arc (same constants as the game) to get the reach envelope, then
checks every consecutive pair of standable platforms in thousands of generated stages.
A jump is flagged if it needs more than SAFETY of the theoretical maximum reach.
Run:  .venv/Scripts/python.exe tools/reach_check.py
"""
import os
import sys
from collections import Counter

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "cognitive_adventure"))
import pygame  # noqa: E402

pygame.init()
from ca import level as lv  # noqa: E402

SAFETY = 0.85  # children: never require more than 85% of the perfect-jump distance


def envelope(vy0, vx=lv.RUN_MAX):
    """max horizontal travel while the feet are still at or above height h (h>0 = higher)."""
    pts, x, y, vy = [], 0.0, 0.0, vy0
    for _ in range(200):
        vy = min(lv.MAX_FALL, vy + lv.GRAVITY)
        x += vx
        y += vy
        pts.append((x, -y))
        if -y < -400:
            break
    def reach(h):
        best = 0.0
        for px, py in pts:
            if py >= h:
                best = px
        return best
    return reach


JUMP = envelope(lv.JUMP_V)
BOUNCE = envelope(lv.BOUNCE_V)
print(f"flat jump reach {JUMP(0):.0f}px, +65 {JUMP(65):.0f}px, +100 {JUMP(100):.0f}px, apex ~{max(h for h in range(0, 300) if JUMP(h) > 0)}px")


SAFETY_FLOORS = ("road", "rails", "steps", "pit")   # catch-floors under set pieces, not the path


def standable(lvl):
    out = []
    for p in lvl.platforms:
        if p.kind in ("spike", "box", "bounce", "rock") or p.skin in SAFETY_FLOORS + ("trapdoor",):
            continue                       # rock walls / overhangs / pillars are obstacles, not path;
                                           # a trapdoor is dropped through, never jumped from
        out.append(p)
    # drop floors that lie fully underneath another platform's span (e.g. pit floors)
    res = []
    for p in out:
        covered = any(q is not p and q.rect.y < p.rect.y - 60 and q.rect.x <= p.rect.x and q.rect.right >= p.rect.x + 40
                      for q in out)
        if p.rect.y >= 560 and covered:
            continue
        res.append(p)
    return sorted(res, key=lambda p: p.rect.x)


bad = Counter()
worst = []
piece_bad = Counter()
APEX = max(h for h in range(0, 300) if JUMP(h) > 0)
WATER_RISE = sum(range(1, 1)) or 0
vy, WATER_RISE = lv.WATER_JUMP_V, 0.0
while vy < 0:
    WATER_RISE -= vy
    vy += lv.GRAVITY
print(f"jump out of water rises {WATER_RISE:.0f}px; crouched {lv.CROUCH_H}px / standing {lv.STAND_H}px; tunnels {lv.TUNNEL_H}px")


def ladder_between(lvl, a, b):
    for z in lvl.zones:
        if z.kind != "ladder":
            continue
        tops = {round(a.rect.y), round(b.rect.y)}
        if (abs(z.rect.top - min(tops)) <= 4 and abs(z.rect.bottom - max(tops)) <= 4
                and a.rect.x - 120 <= z.rect.centerx <= b.rect.right + 120):
            return True
    return False


def pool_between(lvl, a, b):
    return any(z.kind == "pool" and a.rect.right <= z.rect.x + 12 and b.rect.x >= z.rect.right - 12 for z in lvl.zones)


def check_pieces(lvl):
    """Geometry of the UP / DOWN pieces (see ca/moves.py)."""
    plats = [p for p in lvl.platforms if p.kind not in ("spike", "box", "bounce")]
    for z in lvl.zones:
        if z.kind == "ladder":
            span = (z.rect.x - 10, z.rect.right + 10)
            top_ok = any(p.kind != "rock" and abs(p.rect.y - z.rect.top) <= 2 and p.rect.x <= span[1] and p.rect.right >= span[0]
                         for p in plats)
            bot_ok = any(p.kind != "rock" and abs(p.rect.y - z.rect.bottom) <= 2 and p.rect.x <= z.rect.centerx <= p.rect.right
                         for p in plats)
            if not (top_ok and bot_ok):
                piece_bad["ladder ends"] += 1
        if z.kind == "pool":
            banks = [p for p in plats if p.kind == "ground" and p.rect.y < z.rect.top
                     and (abs(p.rect.right - z.rect.x) <= 2 or abs(p.rect.x - z.rect.right) <= 2)]
            for bk in banks:
                if z.rect.top - bk.rect.y > WATER_RISE - lv.STAND_H:
                    piece_bad["pool bank too high"] += 1
            for q in lvl.platforms:
                if q.kind == "rock" and z.rect.x < q.rect.centerx < z.rect.right:
                    passage = (z.rect.bottom) - q.rect.bottom
                    if passage < lv.STAND_H + 20:
                        piece_bad["dive passage"] += 1
                    if z.rect.top - q.rect.top < WATER_RISE + 20:
                        piece_bad["pillar can be jumped"] += 1
    for q in lvl.platforms:
        if q.kind == "rock" and q.skin == "overhang":
            floor = [p for p in plats if p.kind == "ground" and p.rect.x <= q.rect.x and p.rect.right >= q.rect.right
                     and p.rect.y >= q.rect.bottom]
            if not floor:
                piece_bad["tunnel floor"] += 1
                continue
            gap = min(p.rect.y for p in floor) - q.rect.bottom
            if not (lv.CROUCH_H + 6 <= gap <= lv.STAND_H - 4):
                piece_bad["tunnel clearance"] += 1
            if min(p.rect.y for p in floor) - q.rect.top <= APEX + 20:
                piece_bad["overhang can be jumped"] += 1
        elif q.kind == "rock" and q.skin is None:            # wall over a drop-shaft corridor
            floor = [p for p in plats if p.kind == "ground" and p.rect.x <= q.rect.x and p.rect.right >= q.rect.right]
            if floor and min(p.rect.y for p in floor) - q.rect.bottom < lv.STAND_H + 20:
                piece_bad["corridor height"] += 1
    thin = [p for p in plats if p.kind == "thin" and p.skin != "trapdoor"]
    for t in thin:                                           # planks stacked over a floor: jumpable steps
        below = [p for p in plats if p is not t and p.kind != "rock" and p.rect.y > t.rect.y
                 and p.rect.x < t.rect.right + 40 and p.rect.right > t.rect.x - 40]   # a short hop sideways is fine
        if below:
            step = min(p.rect.y for p in below) - t.rect.y
            if step > APEX * SAFETY and not any(z.kind == "ladder" and z.rect.colliderect(t.rect.inflate(20, 20))
                                                for z in lvl.zones):
                piece_bad["plank step too tall"] += 1
n_levels = 0
from ca.config import WORLDS_DATA  # noqa: E402
import random  # noqa: E402
lift_bad = 0
for c in range(1, 8):
    for k in range(len(WORLDS_DATA[c])):
     for s in range(3):
        for d in (1, 4, 7, 10):
            for rel in (False, True):
                for seed in range(2):
                    random.seed(seed * 1000 + c * 100 + k * 50 + s * 10 + d)
                    lvl = lv.Level(c, k, s, d, rel)
                    lvl.rng.seed(seed * 7919 + c * 131 + s * 17 + d)
                    lvl.platforms.clear(); lvl.coins.clear(); lvl.gates.clear(); lvl.checkpoints.clear()
                    lvl.zones.clear(); lvl.decor.clear(); lvl.safe_points.clear()
                    lvl._build()
                    n_levels += 1
                    plats = standable(lvl)
                    bounce_tops = [p for p in lvl.platforms if p.kind == "bounce"]
                    updrafts = [z for z in lvl.zones if z.kind == "updraft"]
                    for i, p in enumerate(plats):      # lifts: flush with the floor below and the ledge above
                        if p.kind == "lift":
                            prev, nxt = plats[i - 1], plats[i + 1]
                            if prev.rect.right != p.rect.x or prev.rect.y != p.y0 or nxt.rect.x != p.rect.right                                     or nxt.rect.y != p.y0 - p.range_y:
                                lift_bad += 1
                    check_pieces(lvl)
                    for a, b in zip(plats, plats[1:]):
                        if a.kind in ("moving", "lift") or b.kind in ("moving", "lift"):
                            continue  # rider can wait for the best moment; checked separately below
                        if ladder_between(lvl, a, b) or pool_between(lvl, a, b):
                            continue  # climbed or swum, checked in check_pieces
                        if any(z.rect.x <= a.rect.centerx <= z.rect.right for z in updrafts):
                            continue  # the warm wind column carries you up to the ledge
                        gap = b.rect.x - a.rect.right
                        if gap <= 0:
                            continue
                        rise = a.rect.y - b.rect.y
                        has_bounce = any(a.rect.x <= bp.rect.x <= a.rect.right for bp in bounce_tops)
                        reach = (BOUNCE if has_bounce else JUMP)(rise)
                        if gap > reach * SAFETY:
                            key = (a.kind, b.kind, "bounce" if has_bounce else "jump")
                            bad[key] += 1
                            worst.append((gap, rise, round(reach), c, s, d, rel))
                    # moving platform: nearest approach to each neighbour
                    for i, p in enumerate(plats):
                        if p.kind != "moving":
                            continue
                        prev = plats[i - 1] if i else None
                        nxt = plats[i + 1] if i + 1 < len(plats) else None
                        lo, hi = p.x0, p.x0 + p.range
                        if prev and lo - prev.rect.right > JUMP(prev.rect.y - p.rect.y) * SAFETY:
                            bad[("ground", "moving", "approach")] += 1
                            if os.environ.get("CA_REACH_DEBUG") and len(worst) < 400:
                                print("approach:", prev.kind, prev.skin, prev.rect, "->", p.rect, "x0", p.x0,
                                      "prev2", plats[i - 2].kind if i > 1 else None, plats[i - 2].rect if i > 1 else None)
                        if nxt and nxt.rect.x - (hi + p.rect.w) > JUMP(p.rect.y - nxt.rect.y) * SAFETY:
                            bad[("moving", "ground", "exit")] += 1
print(f"checked {n_levels} generated stages (every country, so every city set piece)")
print("lift alignment problems:", lift_bad)
print("UP/DOWN piece problems:", dict(piece_bad) or "none")
if bad:
    print("UNSAFE JUMPS:", dict(bad))
    for w in sorted(worst, reverse=True)[:8]:
        print("  gap=%d rise=%d reach=%d  cont=%d stage=%d diff=%d relaxed=%s" % w)
else:
    print("all jumps within the safe envelope")
