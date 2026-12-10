"""PDF reports for parents and therapists (built with ca/pdf.py - no external libraries).

Parent report    : friendly, plain words: at a glance, skill stars, progress charts, what the game is
                   doing and ideas for home.
Therapist report : the same picture plus baseline check-in details, domain profile, per-activity
                   results with their measures, attention-lapse trend, mined patterns with statistics,
                   the plan's rationale with evidence, session log, caregiver check-ins and methods.
"""
import datetime
import os

from . import host, insights
from .cognitive import catalog, decision, instruments
from .pdf import PDF

INK = (30, 34, 58)
SOFT = (88, 96, 130)
LINE = (214, 218, 232)
BRAND = (78, 92, 200)
GOLD = (250, 196, 60)
PALE = (244, 246, 252)
GREEN = (60, 170, 100)
ORANGE = (230, 140, 50)


class Doc:
    """Layout helper: a top-to-bottom cursor with automatic page breaks."""

    def __init__(self, title, accent=BRAND):
        self.pdf = PDF(os.path.join(host.BASE_DIR, "assets", "fonts"), title=title)
        self.accent = accent
        self.x0 = 42
        self.x1 = self.pdf.w - 42
        self.width = self.x1 - self.x0
        self.y = 0
        self.title = title
        self.pdf.footer = self._footer
        self.new_page(first=True)

    def _footer(self, pdf, n, total):
        pdf.line(self.x0, pdf.h - 36, self.x1, pdf.h - 36, LINE, 0.8)
        pdf.text(self.x0, pdf.h - 22, "Cognitive Adventure  -  a practice game, not a medical test", 8.5, "body", SOFT)
        pdf.text(self.x1, pdf.h - 22, f"Page {n} of {total}", 8.5, "body", SOFT, "right")

    def new_page(self, first=False):
        self.pdf.add_page()
        self.y = 40 if first else 48
        if not first:
            self.pdf.text(self.x0, 30, self.title, 9, "title", SOFT)

    def ensure(self, h):
        if self.y + h > self.pdf.h - 52:
            self.new_page()

    # ------------------------------------------------------------------ blocks
    def banner(self, title, sub, sub2=""):
        p = self.pdf
        p.rect(0, 0, p.w, 118, fill=self.accent)
        p.circle(p.w - 70, 30, 70, fill=tuple(min(255, c + 30) for c in self.accent))
        p.circle(p.w - 170, 92, 24, fill=tuple(min(255, c + 18) for c in self.accent))
        p.text(self.x0, 54, title, 26, "title", (255, 255, 255))
        p.text(self.x0, 80, sub, 13, "bold", (236, 240, 255))
        if sub2:
            p.text(self.x0, 100, sub2, 10.5, "body", (226, 232, 255))
        self.y = 140

    def section(self, title, color=None, keep=90):
        self.ensure(46 + keep)                 # never leave a heading alone at the bottom of a page
        self.y += 8
        p = self.pdf
        p.rect(self.x0, self.y + 2, 5, 18, fill=color or self.accent, radius=2)
        p.text(self.x0 + 14, self.y + 17, title, 15, "title", INK)
        self.y += 30

    def para(self, text, size=10.5, color=INK, font="body", indent=0, gap=6):
        h = self.pdf.para_height(text, size, self.width - indent, font)
        self.ensure(h)
        self.y = self.pdf.paragraph(self.x0 + indent, self.y, self.width - indent, text, size, font, color) + gap

    def bullets(self, items, size=10.5, color=INK):
        for it in items:
            h = self.pdf.para_height(it, size, self.width - 18)
            self.ensure(h + 4)
            self.pdf.circle(self.x0 + 5, self.y + size * 0.72, 2.4, fill=self.accent)
            self.y = self.pdf.paragraph(self.x0 + 16, self.y, self.width - 18, it, size, "body", color) + 4
        self.y += 4

    def tiles(self, items):
        """items: (value, label, colour) - a row of rounded KPI tiles."""
        n = len(items)
        gap = 10
        w = (self.width - gap * (n - 1)) / n
        self.ensure(70)
        p = self.pdf
        for i, (val, lab, col) in enumerate(items):
            x = self.x0 + i * (w + gap)
            p.rect(x, self.y, w, 62, fill=PALE, stroke=col, radius=10, width=1.4)
            p.text(x + w / 2, self.y + 30, str(val), 20, "title", col, "center")
            p.text(x + w / 2, self.y + 50, lab, 8.8, "body", SOFT, "center")
        self.y += 74

    def stars(self, x, y, n, size=6.5):
        for i in range(5):
            self.pdf.star(x + i * size * 2.3 + size, y, size, GOLD if i < n else (220, 222, 234))

    def table(self, header, rows, widths, size=9.3, zebra=True, aligns=None):
        """Simple table with wrapping cells; widths are fractions of the page width."""
        p = self.pdf
        cols = [w * self.width for w in widths]
        aligns = aligns or ["left"] * len(cols)

        def draw_header():
            self.ensure(26)
            p.rect(self.x0, self.y, self.width, 22, fill=self.accent, radius=4)
            x = self.x0
            for h, w, al in zip(header, cols, aligns):
                tx = x + 6 if al == "left" else (x + w - 6 if al == "right" else x + w / 2)
                p.text(tx, self.y + 15, h, size, "bold", (255, 255, 255), al)
                x += w
            self.y += 24

        draw_header()
        for ri, row in enumerate(rows):
            lines = [p.wrap(str(c), size, w - 12) for c, w in zip(row, cols)]
            h = max(len(ls) for ls in lines) * size * 1.3 + 8
            if self.y + h > p.h - 52:
                self.new_page()
                draw_header()
            if zebra and ri % 2 == 0:
                p.rect(self.x0, self.y, self.width, h, fill=PALE)
            x = self.x0
            for ls, w, al in zip(lines, cols, aligns):
                yy = self.y + 4
                for ln in ls:
                    tx = x + 6 if al == "left" else (x + w - 6 if al == "right" else x + w / 2)
                    p.text(tx, yy + size, ln, size, "body", INK, al)
                    yy += size * 1.3
                x += w
            self.y += h
        p.line(self.x0, self.y, self.x1, self.y, LINE, 0.8)
        self.y += 10

    # ------------------------------------------------------------------ charts
    def line_chart(self, title, values, color, ymax=100, height=150, unit=""):
        vals = [v for v in values if v is not None]
        self.ensure(height + 40)
        p = self.pdf
        p.text(self.x0, self.y + 12, title, 11, "bold", INK)
        top = self.y + 22
        left = self.x0 + 34
        w = self.width - 40
        h = height - 30
        p.rect(self.x0, top - 4, self.width, h + 30, fill=(250, 251, 255), stroke=LINE, radius=8, width=0.8)
        for i in range(5):
            yy = top + h - h * i / 4
            p.line(left, yy, left + w - 10, yy, LINE, 0.6)
            p.text(left - 6, yy + 3, f"{int(ymax * i / 4)}{unit}", 7.5, "body", SOFT, "right")
        if len(vals) < 2:
            p.text(left + w / 2, top + h / 2, "Not enough play yet for a chart", 10, "body", SOFT, "center")
        else:
            pts = []
            for i, v in enumerate(values):
                if v is None:
                    continue
                pts.append((left + (w - 10) * i / max(1, len(values) - 1), top + h - h * min(1.0, v / ymax)))
            p.polygon(pts + [(pts[-1][0], top + h), (pts[0][0], top + h)], fill=tuple(int(c + (255 - c) * 0.8) for c in color))
            p.polyline(pts, color, 2.2)
            for x, y in pts:
                p.circle(x, y, 2.6, fill=(255, 255, 255), stroke=color, width=1.2)
        p.text(left + (w - 10) / 2, top + h + 18, "older stages  ->  most recent", 7.8, "body", SOFT, "center")
        self.y = top + h + 34

    def bar_chart(self, title, values, color, labels=None, height=130, fmt="{:.0f}"):
        vals = [v or 0 for v in values]
        self.ensure(height + 36)
        p = self.pdf
        p.text(self.x0, self.y + 12, title, 11, "bold", INK)
        top = self.y + 22
        h = height - 34
        p.rect(self.x0, top - 4, self.width, h + 36, fill=(250, 251, 255), stroke=LINE, radius=8, width=0.8)
        n = max(1, len(vals))
        vmax = max(vals) if vals and max(vals) > 0 else 1
        slot = (self.width - 20) / n
        bw = min(26, slot * 0.7)
        for i, v in enumerate(vals):
            bh = h * v / vmax
            x = self.x0 + 10 + i * slot + (slot - bw) / 2
            if v > 0:
                p.rect(x, top + h - bh, bw, max(1.5, bh), fill=color, radius=2.5)
                p.text(x + bw / 2, top + h - bh - 3, fmt.format(v), 7.5, "body", SOFT, "center")
            if labels and (i % max(1, n // 10) == 0 or i == n - 1):
                p.text(x + bw / 2, top + h + 14, str(labels[i]), 7.3, "body", SOFT, "center")
        if not vals or max(vals) <= 0:
            p.text(self.x0 + self.width / 2, top + h / 2, "Nothing to show yet", 10, "body", SOFT, "center")
        self.y = top + h + 40


# ============================================================================= shared pieces
def _child_line(app):
    sv = app.save
    name = sv.get("player_name", "Explorer")
    age = app.cog.age
    return name, f"{name}, age {age}"


def _period(app):
    sess = app.save.get("sessions", [])
    if not sess:
        return "No stages played yet"
    return f"Play from {sess[0].get('date', '?')} to {sess[-1].get('date', '?')}"


def _skill_areas(d, app, detail=False):
    areas = insights.area_summary(app)
    p = d.pdf
    for a in areas:
        h = 46 if not detail else 52
        d.ensure(h + 4)
        p.rect(d.x0, d.y, d.width, h, fill=PALE, radius=8)
        p.circle(d.x0 + 16, d.y + h / 2, 7, fill=a["color"])
        p.text(d.x0 + 30, d.y + 19, a["name"], 12, "title", INK)
        if a["stars"]:
            d.stars(d.x0 + 150, d.y + 15, a["stars"], 6.2)
            p.text(d.x0 + 226, d.y + 19, insights.STAR_WORDS[a["stars"]], 9.5, "bold", SOFT)
            tr = {"up": ("improving", GREEN), "down": ("a little lower lately", ORANGE), "steady": ("steady", SOFT)}.get(a["trend"])
            if tr:
                p.text(d.x1 - 10, d.y + 19, tr[0], 9.5, "bold", tr[1], "right")
            if detail and a["index"] is not None:
                p.text(d.x1 - 10, d.y + 36, f"score {a['index']} (50 = typical)", 8.5, "body", SOFT, "right")
        else:
            p.text(d.x0 + 150, d.y + 19, "not played yet", 9.5, "body", SOFT)
        p.text(d.x0 + 30, d.y + 36, a["meaning"], 8.6, "body", SOFT)
        d.y += h + 5
    d.y += 6


def _activities_table(d, app, detail=False):
    rows = insights.activity_table(app)
    if not rows:
        d.para("No activities played yet.", color=SOFT)
        return
    if detail:
        d.table(["Activity", "Area", "Played", "Level", "Average", "Research basis"],
                [[r["name"], r["area"], r["plays"], r["level"] or "-", f"{r['avg']}%" if r["avg"] is not None else "-",
                  r["basis"]] for r in rows],
                [0.2, 0.13, 0.08, 0.08, 0.1, 0.41], aligns=["left", "left", "right", "right", "right", "left"])
    else:
        d.table(["Activity", "Area", "Times played", "Level (1-10)", "Average score"],
                [[r["name"], r["area"], r["plays"], r["level"] or "-", f"{r['avg']}%" if r["avg"] is not None else "-"]
                 for r in rows], [0.32, 0.2, 0.16, 0.16, 0.16], aligns=["left", "left", "right", "right", "right"])


# ============================================================================= parent report
def parent_pdf(app):
    name, who = _child_line(app)
    d = Doc(f"Progress report - {name}", (86, 110, 220))
    today = datetime.date.today().strftime("%d %B %Y")
    d.banner("Progress Report", who, f"{today}  -  {_period(app)}")
    k = insights.kpis(app)
    d.section("At a glance")
    d.tiles([(k["days_played"], "days played", (70, 150, 230)), (k["minutes_week"], "minutes this week", GREEN),
             (k["stages"], "stages finished", (140, 110, 230)),
             (f"{k['found']}/{k['total_quests']}", "quests discovered", ORANGE), (k["calm_breaks"], "calm breaks", (60, 170, 180))])
    d.section("In plain words")
    d.bullets(insights.headline(app), 11)
    d.section("Skill areas")
    d.para("Three stars means about the same as most children of the same age. Stars come from the games, "
           "not from a test, and they change as your child plays.", 9.5, SOFT)
    _skill_areas(d, app)
    ser = insights.progress_series(app)
    d.section("Progress over time")
    d.line_chart("Scores per stage (out of 100)", ser["score"], (70, 150, 230))
    days = insights.minutes_by_day(app, 14)
    d.bar_chart("Minutes played per day (last 14 days)", [m for _, m in days], GREEN, [x for x, _ in days])
    if any(ser["pauses"]):
        d.bar_chart("Pauses per stage (long gaps with no answer)", ser["pauses"], (230, 110, 150))
        d.para("A 'pause' is a long gap with no answer. It can mean a moment of lost focus or a blank spell. The game "
               "never counts pauses against your child. If you notice many, please mention it to your child's doctor.",
               9.5, SOFT)
    d.section("What the game is doing for " + name)
    d.bullets(insights.plan_points(app), 10.5)
    d.section("Ideas for home")
    d.bullets(insights.home_tips(app), 10.5)
    d.section("Activities played")
    _activities_table(d, app)
    d.section("About this report", (150, 156, 180))
    d.para("Cognitive Adventure is a practice game. It does not diagnose or treat epilepsy and does not replace your "
           "child's doctor or therapist. Everything in this report comes from play on this device.", 9.5, SOFT)
    return d.pdf.output()


# ============================================================================= therapist report
LEVELS = {0: "typical", 1: "some concern", 2: "marked concern"}


def _concern_word(v):
    if v is None:
        return "-"
    return "typical range" if v < 0.42 else ("some concern" if v < 0.62 else "marked concern")


def therapist_pdf(app):
    name, who = _child_line(app)
    cog = app.cog
    d = Doc(f"Therapist progress report - {name}", (40, 76, 150))
    today = datetime.date.today().strftime("%d %B %Y")
    d.banner("Therapist Progress Report", who, f"Prepared {today}  -  {_period(app)}")
    k = insights.kpis(app)
    d.section("Summary")
    d.tiles([(k["stages"], "stages", (70, 150, 230)), (k["days_played"], "days played", GREEN),
             (k["minutes_week"], "min / last 7 days", (140, 110, 230)),
             (k["pauses_per_stage"] if k["pauses_per_stage"] is not None else "-", "pauses / stage (last 10)", (230, 110, 150)),
             (k["calm_breaks"], "calm breaks", (60, 170, 180))])
    d.bullets(insights.headline(app), 10.5)

    # ---- baseline check-in
    a = cog.latest_assessment()
    d.section("Explorer Check-in (starting point)")
    if not a:
        d.para("No check-in has been completed yet. Starting levels were set from the child's age.", 10, SOFT)
    else:
        d.para(f"Completed on {a.get('date', '')[:10]} at age {a.get('age')}. Caregiver questionnaire (21 ratings), "
               "five short starting games and the child's own answers were combined into one profile.", 10)
        info = ((a.get("parent") or {}).get("info") or {})
        labels = {q["id"]: q for q in instruments.PARENT_INFO}
        rows = []
        for key in ("diagnosis", "photosensitive", "spells", "sleep", "reading", "school_support"):
            if key in info and key in labels:
                opt = dict(labels[key].get("options", []))
                rows.append([labels[key]["text"], opt.get(info[key], str(info[key]))])
        if rows:
            d.table(["Background question", "Caregiver answer"], rows, [0.62, 0.38])
        pc = (a.get("parent") or {}).get("concern") or {}
        cc = (a.get("child") or {}).get("concern") or {}
        rows = [[instruments.DOMAIN_NAMES.get(dm, dm), _concern_word(pc.get(dm)),
                 _concern_word(cc.get(dm)) if dm in cc else "-"]
                for dm in ("attention", "impulsivity", "memory", "anxiety", "emotional")]
        d.table(["Area", "Caregiver's answers", "Child's own answers"], rows, [0.4, 0.3, 0.3])
        meas = ((a.get("baseline") or {}).get("measures") or {})
        z = ((a.get("baseline") or {}).get("z") or {})
        names = {"simple_rt_ms": "Reaction time (milliseconds)", "gng_omission": "Missed 'go' signals (share)",
                 "gng_commission": "Taps on 'stop' signals (share)", "rt_cv": "Reaction-time spread (lower = steadier)",
                 "corsi_span": "Places remembered in a row", "search_s_per_item": "Searching (seconds per item)",
                 "dccs_mixed_acc": "Rule switching accuracy"}
        zkey = {"simple_rt_ms": "processing_speed", "gng_omission": "sustained_attention", "gng_commission": "inhibition",
                "corsi_span": "working_memory", "search_s_per_item": "selective_attention", "dccs_mixed_acc": "flexibility"}
        rows = []
        for mk, label in names.items():
            if mk in meas:
                v = meas[mk]
                zz = z.get(zkey.get(mk, ""))
                idx = "-" if zz is None else str(int(round(max(1, min(99, 50 + 15 * zz)))))
                txt = str(int(round(v))) if mk == "simple_rt_ms" else (f"{v:.2f}" if isinstance(v, float) else str(v))
                rows.append([label, txt, idx])
        if rows:
            d.table(["Starting measure", "Result", "Score (50 = typical for age)"], rows, [0.5, 0.2, 0.3],
                    aligns=["left", "right", "right"])
        arch = decision.PROTOTYPES.get((a.get("profile") or {}).get("archetype"), {})
        if arch:
            d.para(f"Explorer style: {arch.get('name', '')} - {arch.get('about', '')}", 10)

    # ---- current domain profile
    prof = cog.current_profile()
    d.section("Where the child is now (check-in and gameplay together)")
    idx = prof.get("index") or {}
    rows = [[catalog.DOMAIN_PLAIN.get(dm, dm), "-" if idx.get(dm) is None else idx[dm],
             "-" if idx.get(dm) is None else insights.STAR_WORDS[insights.stars_for(idx[dm])]]
            for dm in decision.DOMAINS]
    d.table(["Area", "Score (50 = typical for age)", "In words"], rows, [0.36, 0.3, 0.34],
            aligns=["left", "right", "left"])
    d.para("Scores combine the caregiver's answers, the child's own answers, the starting mini-games and how the child "
           "is doing in the game now. Age expectations are early estimates from published research and are not yet "
           "clinically checked.", 8.8, SOFT)

    d.section("Skill areas from gameplay")
    _skill_areas(d, app, detail=True)

    d.section("Activity results")
    _activities_table(d, app, detail=True)
    _measures(d, app)

    # ---- attention lapses
    ser = insights.progress_series(app)
    d.section("Attention lapses ('pauses')")
    d.bar_chart("Pauses per stage (no response for a long time, or two missed targets in a row)", ser["pauses"],
                (230, 110, 150))
    pat = cog.insights().get("patterns") or {}
    bits = [f"Average pauses per stage (last 10): {pat.get('lapse_rate', 0)}",
            f"Pause events recorded: {pat.get('lapse_events', 0)}"]
    if pat.get("focus_cv") is not None:
        bits.append(f"Reaction-time spread in timed focus games: {pat['focus_cv']} (lower is steadier)")
    if pat.get("best_time"):
        bits.append(f"Best time of day for focus games: {pat['best_time']}")
    d.bullets(bits, 10)
    d.para("Pauses are behavioural flags, not a diagnosis of absence seizures. Please interpret them alongside "
           "clinical observation and EEG.", 9, SOFT)
    d.line_chart("Average activity score per stage (%)", ser["score"], (70, 150, 230))

    # ---- mood
    moods = [m.get("mood") for m in app.save.get("moods", [])[-30:]]
    if moods:
        d.section("Mood check-ins (last 30)")
        d.table(["Mood", "Times"], [[m.capitalize(), moods.count(m)] for m in ("happy", "okay", "tired", "worried")],
                [0.6, 0.4], aligns=["left", "right"])

    # ---- mined patterns
    rules = cog.insights().get("rules", [])
    d.section("Patterns in this child's data")
    if rules:
        from .cognitive.knowledge import plain_pattern
        d.table(["Pattern", "Seen in", "Holds", "Link"],
                [[plain_pattern(r["ante"], r["cons"]), f"{int(round(100 * r['support']))}% of stages",
                  f"{int(round(10 * r['confidence']))} in 10", f"x{r['lift']:.1f}"]
                 for r in rules[:10]], [0.55, 0.17, 0.13, 0.15], aligns=["left", "right", "right", "right"])
        d.para("These patterns were found automatically in this child's own stages, together with the caregiver "
               "check-ins and moods. 'Seen in' is how often the pattern appeared. 'Holds' is how many times out of 10 the "
               "second part followed the first. 'Link' shows how much more often the two happen together than by "
               "chance (above x1.0 means they go together).", 8.8, SOFT)
    else:
        d.para("Not enough sessions yet (at least 5 stages are needed).", 10, SOFT)

    # ---- plan
    d.section("Personal plan and the reasons for it")
    for adv in cog.plan.get("advice", []):
        d.ensure(40)
        d.para(adv.get("text", ""), 10, INK, "bold", gap=2)
        if adv.get("why") and adv.get("why") != adv.get("text"):
            d.para(adv["why"], 9.3, SOFT, indent=10, gap=2)
        if adv.get("evidence"):
            d.para("Evidence: " + adv["evidence"], 8.6, SOFT, indent=10, gap=6)
    ses = cog.plan.get("session", {})
    d.para(f"Session settings: success target {int(100 * ses.get('target_success', 0.75))}%, break reminder every "
           f"{ses.get('break_minutes', 20)} min, stage length x{ses.get('stage_length', 1.0)}, timers "
           f"{'hidden' if ses.get('no_timers') else 'shown'}, read-aloud {'on' if ses.get('read_aloud') else 'off'}.", 9.5)

    # ---- session log
    sess = app.save.get("sessions", [])[-25:]
    d.section("Session log (most recent 25 stages)")
    if sess:
        d.table(["Date", "City", "Activities", "Score", "Pauses", "Falls", "Mood", "Min"],
                [[s.get("date", ""), s.get("city", ""), s.get("asked", 0), f"{s.get('acc', 0):.0f}%",
                  s.get("lapses", 0), s.get("falls", 0), s.get("mood", ""), round(s.get("time_s", 0) / 60, 1)]
                 for s in reversed(sess)], [0.14, 0.18, 0.11, 0.1, 0.1, 0.09, 0.15, 0.13],
                aligns=["left", "left", "right", "right", "right", "right", "left", "right"], size=8.6)
    else:
        d.para("No stages played yet.", 10, SOFT)

    surveys = app.save.get("surveys", [])[-12:]
    if surveys:
        d.section("Caregiver weekly check-ins (1 = low, 5 = high)")
        d.table(["Date", "Attention", "Worries", "Mood steadiness", "Memory"],
                [[s.get("date", ""), s.get("attention", "-"), s.get("anxiety", "-"), s.get("emotional", "-"),
                  s.get("memory", "-")] for s in reversed(surveys)], [0.28, 0.18, 0.18, 0.18, 0.18],
                aligns=["left", "right", "right", "right", "right"])

    # ---- methods
    d.section("How it works: what each activity practises")
    rows = [[f["name"], f.get("trains", ""), f.get("basis", "")] for k_, f in catalog.FAMILIES.items() if f.get("gate")]
    d.table(["Activity", "Trains", "Research basis"], rows, [0.22, 0.38, 0.4], size=8.6)
    d.para("Difficulty: every activity has 10 levels with new rules ('twists') at higher levels. The game keeps a "
           "running skill estimate for each activity and chooses the level the child should get right about as often "
           "as the plan's success target; after a very high or very low result it moves one level up or down. New "
           "activities unlock as the child travels; the child's growth areas unlock first, and one activity in every "
           "stage practises a growth area.", 9.3)
    d.section("Important notes", (150, 156, 180))
    d.bullets(["This is a practice and personalisation tool, not a medical device or a diagnostic test.",
               "Age norms are provisional and need calibration with clinical data before any clinical use.",
               "All data was collected on the family's device; cloud backup is optional and parent-controlled."], 9.5, SOFT)
    return d.pdf.output()


def _measures(d, app):
    """Key measures per activity from the most recent results (therapist view)."""
    ev = [e for e in app.cog.store.get("events", []) if e.get("kind") == "exercise"]
    if not ev:
        return
    keys = [("hit_rate", "targets caught"), ("commission_rate", "false taps"), ("rt_cv", "reaction-time spread"),
            ("vigilance_drop", "focus fade"), ("conflict_ms", "extra ms on tricky rows"),
            ("incongruent_acc", "tricky-row accuracy"), ("stop_rate", "stopped in time"),
            ("ssrt_ms", "ms needed to stop"), ("switch_cost_ms", "extra ms when rules change"),
            ("span", "items remembered"), ("perseverative", "stuck-on-old-rule errors"), ("categories", "rules found"),
            ("extra_moves", "extra moves"), ("plan_ms", "ms thinking before first move"), ("s_per_item", "seconds per item"),
            ("count_acc", "counting accuracy"), ("s_per_node", "seconds per star")]
    by = {}
    for e in ev[-200:]:
        by.setdefault(e.get("family"), []).append(e)
    rows = []
    for fam, lst in by.items():
        if fam not in catalog.FAMILIES:
            continue
        parts = []
        for k, lab in keys:
            vals = [x.get(k) for x in lst[-6:] if isinstance(x.get(k), (int, float))]
            if vals:
                v = sum(vals) / len(vals)
                parts.append(f"{lab} {v:.2f}" if v < 10 and not float(v).is_integer() else f"{lab} {int(round(v))}")
        if parts:
            rows.append([catalog.FAMILIES[fam]["name"], "; ".join(parts[:4])])
    if rows:
        d.table(["Activity", "Key measures (mean of the last 6 plays)"], rows, [0.28, 0.72], size=8.8)


# ============================================================================= export
def _stamp():
    return datetime.datetime.now().strftime("%Y%m%d_%H%M")


def _safe(name):
    return "".join(ch for ch in name if ch.isalnum()) or "explorer"


def export_parent(app):
    name = _safe(app.save.get("player_name", "explorer"))
    return host.export_bytes(f"parent_report_{name}_{_stamp()}.pdf", parent_pdf(app))


def export_therapist(app):
    name = _safe(app.save.get("player_name", "explorer"))
    return host.export_bytes(f"therapist_report_{name}_{_stamp()}.pdf", therapist_pdf(app))
