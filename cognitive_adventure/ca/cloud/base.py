"""Shared pieces: configuration, background jobs, save packing."""
import base64
import datetime
import json
import os
import threading
import time
import zlib

from .. import host

CONFIG_FILE = "cloud_config.json"
SESSION_KEY = "cloud_session.json"     # desktop: who is signed in (+ refresh token)
DOC_LIMIT = 900_000                     # Firestore documents are limited to 1 MiB
SCHEMA = 1


def now_iso():
    return datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0).isoformat()


def parse_iso(s):
    try:
        d = datetime.datetime.fromisoformat(str(s).replace("Z", "+00:00"))
        return d if d.tzinfo else d.replace(tzinfo=datetime.timezone.utc)
    except ValueError:
        return None


def ago(iso):
    """'just now' / '5 min ago' / '3 hours ago' / '2 days ago'."""
    d = parse_iso(iso) if iso else None
    if d is None:
        return ""
    s = (datetime.datetime.now(datetime.timezone.utc) - d).total_seconds()
    if s < 60:
        return "just now"
    if s < 3600:
        return f"{int(s // 60)} min ago"
    if s < 86400:
        h = int(s // 3600)
        return f"{h} hour{'s' if h > 1 else ''} ago"
    n = int(s // 86400)
    return f"{n} day{'s' if n > 1 else ''} ago"


# ----------------------------------------------------------------------------- configuration
def load_config():
    """cloud_config.json next to main.py. backend: "gdrive" (parent's Google Drive - default) |
    "firebase" | "mock" (local test cloud) | "off"."""
    if os.environ.get("CA_CLOUD_OFF"):
        return {"backend": "off", "firebase": {}, "desktop_oauth": {}, "google": {}, "sdk_version": "10.14.1"}
    path = os.environ.get("CA_CLOUD_CONFIG") or os.path.join(host.BASE_DIR, CONFIG_FILE)
    cfg = {}
    try:
        with open(path, "r", encoding="utf-8") as f:
            cfg = json.load(f)
    except (OSError, ValueError):
        cfg = {}
    if not isinstance(cfg, dict):
        cfg = {}
    cfg.setdefault("backend", "gdrive")
    cfg.setdefault("google", {})
    if host.IS_APP:
        # Android app: always the parent's Google Drive, through the app's own Google sign-in (the
        # Google client is built into the APK by tools/build_apk.py)
        native = host._js_eval("(typeof AndroidCloud !== 'undefined' && AndroidCloud.available()) ? 1 : 0")
        if cfg["backend"] != "off" and str(native) == "1":
            cfg["backend"] = "gdrive"
        else:
            cfg["backend"] = "off"
            cfg["off_reason"] = "Google sign-in is not set up in this version of the app"
    cfg.setdefault("firebase", {})
    cfg.setdefault("desktop_oauth", {})
    cfg.setdefault("sdk_version", "10.14.1")
    return cfg


def firebase_ready(cfg):
    fb = cfg.get("firebase") or {}
    return bool(fb.get("apiKey") and fb.get("projectId") and fb.get("authDomain"))


# ----------------------------------------------------------------------------- jobs
class CloudError(Exception):
    """code: offline | conflict | auth | denied | cancelled | config | too_large | error"""

    def __init__(self, code, message=""):
        super().__init__(message or code)
        self.code = code
        self.message = message or code


class Job:
    """Result of one background cloud call; polled from the game loop (never blocks a frame)."""

    def __init__(self, kind):
        self.kind = kind
        self.done = False
        self.ok = False
        self.result = None
        self.code = ""
        self.error = ""

    def finish(self, ok, result=None, code="", error=""):
        self.ok, self.result, self.code, self.error = bool(ok), result, code or ("" if ok else "error"), error
        self.done = True

    def __repr__(self):  # pragma: no cover - debugging aid
        return f"<Job {self.kind} done={self.done} ok={self.ok} code={self.code}>"


def run_thread(kind, fn, *args, delay=0.0):
    """Run fn(*args) in a daemon thread; exceptions become a failed job (CloudError keeps its code)."""
    job = Job(kind)

    def work():
        if delay:
            time.sleep(delay)
        try:
            job.finish(True, fn(*args))
        except CloudError as e:
            job.finish(False, None, e.code, e.message)
        except Exception as e:  # pragma: no cover - unexpected; reported, never crashes the game
            job.finish(False, None, "error", f"{type(e).__name__}: {e}")

    if delay is None:
        work()           # synchronous (tests)
    else:
        threading.Thread(target=work, daemon=True).start()
    return job


# ----------------------------------------------------------------------------- packing
def pack(data):
    raw = json.dumps(data, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    return base64.b64encode(zlib.compress(raw, 9)).decode("ascii")


def unpack(blob):
    try:
        return json.loads(zlib.decompress(base64.b64decode(blob)).decode("utf-8"))
    except (ValueError, zlib.error, TypeError) as e:
        raise CloudError("error", f"cloud save could not be read ({e})")


def make_doc(data, rev, device, app_version, summary):
    """The cloud document for one child: a small readable summary + the packed save."""
    blob = pack(data)
    if len(blob) > DOC_LIMIT:
        # extremely long histories: keep the most recent records (the device keeps everything)
        slim = dict(data)
        slim["sessions"] = list(data.get("sessions", []))[-120:]
        slim["history_log"] = list(data.get("history_log", []))[-60:]
        cog = dict(data.get("cognitive") or {})
        cog["events"] = list(cog.get("events", []))[-300:]
        slim["cognitive"] = cog
        blob = pack(slim)
        if len(blob) > DOC_LIMIT:
            raise CloudError("too_large", "This save is too large for the cloud")
    return {"schema": SCHEMA, "rev": int(rev), "updated": now_iso(), "device": device, "app": app_version,
            "summary": summary, "data": blob, "size": len(blob)}


def cloud_summary(summary):
    """Only what a profile card needs (no check-in answers or scores outside the packed save)."""
    keep = ("name", "level", "stars", "coins", "stages", "outfit", "checkin", "last_played")
    return {k: summary.get(k) for k in keep}
