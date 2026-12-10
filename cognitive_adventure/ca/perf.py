"""Frame-time statistics for the web / Android build (developer aid, near-zero cost).

Every second the average update / draw / present times (ms) and simulation steps per frame are
published to JavaScript as window.ca_stats ("upd draw flip steps"), so a test browser or the debug
APK can read them.
Setting window.ca_prof_req = N (frames) from the browser console profiles the next N frames with
cProfile and stores the report in window.ca_prof_out.
"""
import time

from . import host


class FrameStats:
    WINDOW = 60

    def __init__(self):
        self.on = host.IS_WEB and host._window is not None
        self.n = 0
        self.acc = [0.0, 0.0, 0.0, 0.0]
        self.prof = None
        self.prof_left = 0

    def frame(self, t0, t1, t2, t3, steps):
        if not self.on:
            return
        a = self.acc
        a[0] += t1 - t0
        a[1] += t2 - t1
        a[2] += t3 - t2
        a[3] += steps
        self.n += 1
        if self.prof is not None:
            self.prof_left -= 1
            if self.prof_left <= 0:
                self._prof_end()
        if self.n >= self.WINDOW:
            k = 1000.0 / self.n
            host._js_eval("window.ca_stats='%.2f %.2f %.2f %.2f'" % (a[0] * k, a[1] * k, a[2] * k, a[3] / self.n))
            self.n = 0
            self.acc = [0.0, 0.0, 0.0, 0.0]
            self._check_request()

    def _check_request(self):
        r = host._js_eval("(function(){var n=window.ca_prof_req||0;window.ca_prof_req=0;return n;})()")
        try:
            n = int(r or 0)
        except (TypeError, ValueError):
            n = 0
        if n > 0 and self.prof is None:
            try:
                self.prof = _Tracer()
                self.prof_left = n
                self.prof.enable()
            except Exception as e:      # never let a developer aid stop the game
                self.prof = None
                _publish(f"profiler unavailable: {type(e).__name__}: {e}")

    def _prof_end(self):
        try:
            self.prof.disable()
            _publish(self.prof.report())
        except Exception as e:
            _publish(f"profiler failed: {type(e).__name__}: {e}")
        self.prof = None


def _publish(text):
    import json
    host._js_eval("window.ca_prof_out=" + json.dumps(text))


class _Tracer:
    """cProfile when the runtime has it, otherwise a sys.setprofile tracer of C calls + our functions."""

    def __init__(self):
        try:
            import cProfile
            self.p = cProfile.Profile()
            self.kind = "cprofile"
        except ImportError:
            self.p = None
            self.kind = "setprofile"
            self.tot = {}
            self.stack = []

    def enable(self):
        if self.p is not None:
            self.p.enable()
            return
        import sys
        sys.setprofile(self._hook)

    def disable(self):
        if self.p is not None:
            self.p.disable()
            return
        import sys
        sys.setprofile(None)

    def _hook(self, frame, event, arg):
        if event in ("call", "c_call"):
            if event == "c_call":
                key = getattr(arg, "__qualname__", None) or getattr(arg, "__name__", "?")
                mod = getattr(arg, "__module__", None) or ""
                key = f"{mod}.{key}" if mod else key
                if key.endswith(("blit", "fill", "smoothscale", "scale", "rotozoom", "rotate", "flip", "copy",
                                 "polygon", "rect", "circle", "ellipse", "render")):
                    # pixel work: attribute it to the calling line
                    key = f"{key} @ {frame.f_code.co_filename.rsplit('/', 1)[-1]}:{frame.f_lineno}"
            else:
                co = frame.f_code
                key = f"{co.co_filename.rsplit('/', 1)[-1]}:{co.co_firstlineno}({co.co_name})"
            self.stack.append([key, time.perf_counter(), 0.0])
        elif event in ("return", "c_return", "c_exception"):
            if not self.stack:
                return
            key, t0, child = self.stack.pop()
            el = time.perf_counter() - t0
            rec = self.tot.setdefault(key, [0, 0.0, 0.0])
            rec[0] += 1
            rec[1] += el - child          # self time
            rec[2] += el                  # cumulative
            if self.stack:
                self.stack[-1][2] += el

    def report(self):
        if self.p is not None:
            import io
            import pstats
            s = io.StringIO()
            pstats.Stats(self.p, stream=s).sort_stats("tottime").print_stats(30)
            return s.getvalue()
        rows = sorted(self.tot.items(), key=lambda kv: -kv[1][1])[:40]
        out = ["setprofile tracer (self ms, cum ms, calls)"]
        for k, (n, s, c) in rows:
            out.append(f"{s * 1000:9.1f} {c * 1000:9.1f} {n:7d}  {k}")
        return "\n".join(out)


def now():
    return time.perf_counter()


class Pacer:
    """Web build / Android app: how often to draw.

    The browser calls the game once per screen refresh - 60, 90 or 120 times a second. Drawing is
    by far the biggest cost, so the game draws at most 60 frames a second (every other refresh on
    90/120 Hz phones), and on a phone that cannot keep up with 60 it switches to a steady 30 (every
    other refresh). Evenly spaced frames look smoother than an uneven 35-50, the game runs at the
    same speed either way (fixed 1/60 s simulation steps), and the phone stays cooler.
    Desktop: always draw (the window is vsynced by clock.tick)."""

    SLOW_MS = 13.0          # 60 -> 30 when a frame's own work takes longer than this
    FAST_MS = 6.5           # 30 -> 60 when it is comfortably below this again

    def __init__(self, web):
        self.on = web
        self.interval = 1 / 60
        self.last = -1.0
        self.cost = 0.0                     # smoothed own work per drawn frame (ms)
        self.gap = 1000 / 60                # smoothed time between drawn frames (ms)
        self.slow_t = 0.0
        self.fast_t = 0.0
        self.retries = 0
        self.fps = 60.0

    @property
    def mode(self):
        return 30 if self.interval > 1 / 45 else 60

    def due(self, t):
        """Draw now? Measured start to start, so a frame that takes longer than the interval is
        followed straight away by the next one (never an extra skipped refresh)."""
        if not self.on or self.last < 0:
            self.start = t
            return True
        if t - self.last >= self.interval - 0.004:     # vsync jitter tolerance
            self.start = t
            return True
        return False

    def drawn(self, t, work_s):
        if not self.on:
            return
        t = getattr(self, "start", t)
        if self.last >= 0:
            gap = (t - self.last) * 1000
            self.gap += (min(gap, 250) - self.gap) * 0.1
            self.fps = 1000 / max(1.0, self.gap)
            dt = min(gap, 250) / 1000
        else:
            dt = 0.0
        self.last = t
        self.cost += (work_s * 1000 - self.cost) * 0.1
        if self.mode == 60:
            # too much work for 60, or the frames arrive late anyway (phone busy elsewhere)
            slow = self.cost > self.SLOW_MS or self.gap > 21
            self.slow_t = self.slow_t + dt if slow else max(0.0, self.slow_t - dt)
            if self.slow_t > 1.5:
                self.interval, self.slow_t, self.fast_t = 1 / 30, 0.0, 0.0
        else:
            fast = self.cost < self.FAST_MS and self.gap < 36
            self.fast_t = self.fast_t + dt if fast else 0.0
            if self.fast_t > 6.0 * (1 + self.retries) and self.retries < 3:
                self.retries += 1           # each failed try waits longer before the next
                self.interval, self.fast_t, self.slow_t = 1 / 60, 0.0, 0.0
