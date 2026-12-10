"""Cloud transports. All calls return a base.Job immediately; the game loop polls it.

    DriveBackend  desktop: Google sign-in in the system browser (OAuth loopback + PKCE), saves in the
                  hidden app folder of the parent's own Google Drive  (drive.py)
    WebBackend    browser and Android APK: the same Google Drive layout through a JS bridge (web.py)
    MockBackend   local "test cloud" folder (development and automated tests, desktop)
    RestBackend   optional Firebase variant, desktop (rest.py); the web bridge also speaks Firebase

Cloud layout (identical for every backend):
    the family's record    {consent, erased_at, removed: {childId: time}}
                           Google Drive: ca_user.json   Firebase: users/{uid}
    one record per child   {schema, rev, updated, device, app, summary, data, size}
                           Google Drive: ca_child_<id>.json (+ rev/updated/device as file properties,
                           the summary as the file description)   Firebase: users/{uid}/children/{id}
"""
import json
import os
import threading

from .. import host
from .base import CloudError, Job, SESSION_KEY, firebase_ready, now_iso, run_thread


def make(cfg):
    """Returns (backend or None, reason when None)."""
    kind = cfg.get("backend", "off")
    if kind == "gdrive":
        g = cfg.get("google") or {}
        if host.IS_WEB:
            if not host.IS_APP and not g.get("web_client_id"):
                return None, "Google sign-in for the web version is not set up (see SETUP_CLOUD.md)"
            from .web import WebBackend
            return WebBackend(cfg), ""
        if not g.get("desktop_client_id"):
            return None, "Google sign-in is not set up yet (see SETUP_CLOUD.md)"
        from .drive import DriveBackend
        return DriveBackend(cfg), ""
    if kind == "mock":
        if host.IS_WEB:
            from .web import WebBackend
            return WebBackend(cfg), ""
        return MockBackend(cfg), ""
    if kind == "firebase":
        if not firebase_ready(cfg):
            return None, "cloud_config.json is missing the Firebase settings"
        if host.IS_WEB:
            from .web import WebBackend
            return WebBackend(cfg), ""
        oa = cfg.get("desktop_oauth") or {}
        if not oa.get("client_id"):
            return None, "Google sign-in for the desktop version is not configured"
        from .rest import RestBackend
        return RestBackend(cfg), ""
    return None, cfg.get("off_reason") or "Cloud save is not set up in this version"


class Backend:
    label = "Google"
    test_mode = False
    sign_in_hint = ""

    def pump(self):
        """Called every few frames (the web bridge polls JavaScript here)."""

    def cancel_sign_in(self):
        pass


# ============================================================================= local test cloud
_LOCK = threading.Lock()


class MockBackend(Backend):
    """A pretend cloud in a folder (default: cognitive_adventure/mock_cloud). Deleting userdata/
    while keeping mock_cloud/ behaves exactly like reinstalling the game on a new device."""
    label = "Test cloud"
    test_mode = True
    sign_in_hint = "Test mode: signing in to the pretend cloud on this computer."

    def __init__(self, cfg):
        self.dir = cfg.get("mock_dir") or os.path.join(host.BASE_DIR, "mock_cloud")
        self.delay = cfg.get("mock_delay", 0.35)       # None = finish immediately (tests)
        self.account = cfg.get("mock_user") or {"uid": "mock-parent", "email": "parent@example.com",
                                                "name": "Test Parent"}
        self.uid = None
        self.fail = None                                # tests: force the next calls to fail ("offline")

    # ------------------------------------------------------------------ helpers
    def _job(self, kind, fn, *args):
        def guarded(*a):
            if self.fail:
                raise CloudError(self.fail, "test failure")
            return fn(*a)
        return run_thread(kind, guarded, *args, delay=self.delay)

    def _udir(self):
        if not self.uid:
            raise CloudError("auth", "not signed in")
        return os.path.join(self.dir, "users", self.uid)

    @staticmethod
    def _read(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except (OSError, ValueError):
            return None

    @staticmethod
    def _write(path, obj):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(obj, f)
        os.replace(tmp, path)

    def _child_path(self, cid):
        return os.path.join(self._udir(), "children", cid + ".json")

    # ------------------------------------------------------------------ auth
    def restore(self):
        def fn():
            sess = host.load_json(SESSION_KEY)
            if isinstance(sess, dict) and sess.get("uid") == self.account["uid"]:
                self.uid = sess["uid"]
                return dict(self.account)
            return None
        return self._job("restore", fn)

    def sign_in(self):
        def fn():
            self.uid = self.account["uid"]
            host.save_json(SESSION_KEY, {"uid": self.uid, "email": self.account["email"], "name": self.account["name"]})
            return dict(self.account)
        return self._job("sign_in", fn)

    def sign_out(self):
        def fn():
            self.uid = None
            host.delete_key(SESSION_KEY)
        return run_thread("sign_out", fn, delay=None)

    # ------------------------------------------------------------------ data
    def get_user(self):
        return self._job("get_user", lambda: self._read(os.path.join(self._udir(), "user.json")))

    def merge_user(self, fields):
        def fn():
            with _LOCK:
                p = os.path.join(self._udir(), "user.json")
                cur = self._read(p) or {}
                for k, v in fields.items():
                    if isinstance(v, dict) and isinstance(cur.get(k), dict):
                        cur[k].update(v)
                    else:
                        cur[k] = v
                self._write(p, cur)
        return self._job("merge_user", fn)

    def list_children(self):
        def fn():
            d = os.path.join(self._udir(), "children")
            out = []
            if os.path.isdir(d):
                for name in sorted(os.listdir(d)):
                    if name.endswith(".json"):
                        doc = self._read(os.path.join(d, name))
                        if doc:
                            out.append({"id": name[:-5], "rev": doc.get("rev", 0), "updated": doc.get("updated", ""),
                                        "device": doc.get("device", ""), "summary": doc.get("summary") or {}})
            return out
        return self._job("list_children", fn)

    def get_child(self, cid):
        return self._job("get_child", lambda: self._read(self._child_path(cid)))

    def put_child(self, cid, doc, expect_rev):
        def fn():
            with _LOCK:
                p = self._child_path(cid)
                cur = self._read(p)
                cur_rev = int(cur.get("rev", 0)) if cur else 0
                if cur_rev != int(expect_rev):
                    raise CloudError("conflict", f"cloud has rev {cur_rev}")
                self._write(p, doc)
                return {"rev": doc["rev"]}
        return self._job("put_child", fn)

    def delete_child(self, cid):
        def fn():
            with _LOCK:
                p = self._child_path(cid)
                if os.path.exists(p):
                    os.remove(p)
                up = os.path.join(self._udir(), "user.json")
                u = self._read(up) or {}
                u.setdefault("removed", {})[cid] = now_iso()
                self._write(up, u)
        return self._job("delete_child", fn)

    def erase_all(self):
        def fn():
            with _LOCK:
                d = os.path.join(self._udir(), "children")
                if os.path.isdir(d):
                    for name in os.listdir(d):
                        os.remove(os.path.join(d, name))
                self._write(os.path.join(self._udir(), "user.json"), {"erased_at": now_iso(), "consent": None})
        return self._job("erase_all", fn)


__all__ = ["make", "Backend", "MockBackend", "Job", "CloudError"]
