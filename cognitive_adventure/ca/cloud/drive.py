"""Desktop (Windows / macOS / Linux): cloud backup in the parent's own Google Drive.

Sign-in: Google's recommended flow for installed apps - the system browser opens Google's own
sign-in page (the game never sees the password); Google redirects to a one-time local address
(http://127.0.0.1:<random port>) with a code protected by PKCE, which is exchanged for tokens.

Storage: the hidden "app data" folder of the parent's Google Drive (scope drive.appdata). Only this
game can see that folder, and the game cannot see any other file in the Drive. The layout is the
same as the Android app and the web version use (see web.py), so a child's journey continues on
any device signed in with the same Google account:
    ca_user.json            the family record {consent, erased_at, removed}
    ca_child_<id>.json      one child's save; rev/updated/device as file properties, summary as the
                            file description (the profile list needs no downloads)
"""
import base64
import hashlib
import http.server as httpserver
import json
import secrets
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

from .. import host
from .backends import Backend
from .base import CloudError, SESSION_KEY, now_iso, run_thread

AUTH = "https://accounts.google.com/o/oauth2/v2/auth"
TOKEN = "https://oauth2.googleapis.com/token"
REVOKE = "https://oauth2.googleapis.com/revoke"
API = "https://www.googleapis.com"
SCOPE_DRIVE = "https://www.googleapis.com/auth/drive.appdata"
SCOPES = "openid email profile " + SCOPE_DRIVE
UFILE = "ca_user.json"

DONE_PAGE = """<!doctype html><meta charset="utf-8"><title>Cognitive Adventure</title>
<body style="font-family:sans-serif;background:#14162e;color:#fff;text-align:center;padding-top:15vh">
<h1>%s</h1><p style="font-size:20px">%s</p></body>"""


def cfile(cid):
    safe = "".join(c if c.isalnum() or c in "_-" else "_" for c in str(cid))
    return f"ca_child_{safe}.json"


def _rev(f):
    try:
        return int(((f or {}).get("appProperties") or {}).get("rev") or 0)
    except ValueError:
        return 0


def http(method, url, body=None, headers=None, timeout=25):
    """(status, bytes). Network problems raise CloudError('offline')."""
    req = urllib.request.Request(url, data=body, headers=dict(headers or {}), method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read() or b""
    except (urllib.error.URLError, TimeoutError, OSError) as e:
        raise CloudError("offline", f"no connection ({e})")


def _json(raw):
    try:
        return json.loads(raw) if raw else None
    except ValueError:
        return None


def _drive_error(status, raw):
    d = _json(raw) or {}
    err = d.get("error") if isinstance(d, dict) else None
    reason = ""
    if isinstance(err, dict):
        errs = err.get("errors") or []
        reason = (errs[0].get("reason") if errs and isinstance(errs[0], dict) else "") or err.get("status", "")
    if status == 401:
        return CloudError("auth", "Please sign in to Google again")
    message = err.get("message", "") if isinstance(err, dict) else ""
    if "accessNotConfigured" in reason or "SERVICE_DISABLED" in str(raw) or "has not been used in project" in message:
        return CloudError("config", "Google Drive is not switched on for this app yet "
                                    "(developer: enable the Google Drive API in Google Cloud)")
    if "quotaExceeded" in reason or "storageQuota" in reason:
        return CloudError("too_large", "The Google Drive is full")
    if status == 429 or "rateLimit" in reason or status >= 500:
        return CloudError("offline", "Google Drive is busy - will try again")
    if status == 403:
        return CloudError("denied", f"Google Drive refused access ({reason or status})")
    return CloudError("error", f"Google Drive error {status} {reason}".strip())


class DriveBackend(Backend):
    label = "Google"
    sign_in_hint = "A browser window opened. Choose the parent's Google account there, then come back to the game."

    def __init__(self, cfg):
        g = cfg.get("google") or {}
        self.client_id = g.get("desktop_client_id", "")
        self.client_secret = g.get("desktop_client_secret", "")
        self.auth_url = g.get("auth_url") or AUTH          # *_url / api_base: only for tests (mock server)
        self.token_url = g.get("token_url") or TOKEN
        self.revoke_url = g.get("revoke_url") or REVOKE
        self.api = (g.get("api_base") or API).rstrip("/")
        self.tok = None             # {"uid", "email", "name", "refresh", "access", "exp"}
        self.lock = threading.Lock()
        self._cancel = False
        self.fail = None            # tests: force the next calls to fail ("offline")
        self._delay = None if g.get("test_sync") else 0.0      # tests: finish jobs immediately

    # ------------------------------------------------------------------ session
    def _user(self):
        t = self.tok
        return {"uid": t["uid"], "email": t.get("email", ""), "name": t.get("name", "")}

    def _remember(self):
        t = self.tok
        host.save_json(SESSION_KEY, {"kind": "gdrive", "uid": t["uid"], "email": t.get("email", ""),
                                     "name": t.get("name", ""), "refresh": t["refresh"]})

    def _form(self, url, fields):
        if self.fail:
            raise CloudError(self.fail, "test failure")
        st, raw = http("POST", url, urllib.parse.urlencode(fields).encode(),
                       {"Content-Type": "application/x-www-form-urlencoded", "Accept": "application/json"})
        return st, (_json(raw) or {})

    def _access(self, force=False):
        with self.lock:
            t = self.tok
            if not t:
                raise CloudError("auth", "not signed in")
            if not force and t.get("access") and time.time() < t.get("exp", 0) - 120:
                return t["access"]
            st, p = self._form(self.token_url, {"client_id": self.client_id, "client_secret": self.client_secret,
                                                "refresh_token": t["refresh"], "grant_type": "refresh_token"})
            if st != 200 or "access_token" not in p:
                if p.get("error") == "invalid_grant":       # access removed in the Google account
                    self.tok = None
                    host.delete_key(SESSION_KEY)
                    raise CloudError("auth", "Please sign in to Google again")
                raise CloudError("error", f"Google: {p.get('error_description') or p.get('error') or st}")
            t["access"] = p["access_token"]
            t["exp"] = time.time() + int(p.get("expires_in", 3600))
            return t["access"]

    def restore(self):
        def fn():
            sess = host.load_json(SESSION_KEY)
            if not isinstance(sess, dict) or sess.get("kind") != "gdrive" or not sess.get("refresh"):
                return None
            self.tok = {"uid": sess["uid"], "email": sess.get("email", ""), "name": sess.get("name", ""),
                        "refresh": sess["refresh"], "access": "", "exp": 0}
            try:
                self._access()
            except CloudError as e:
                if e.code == "offline":
                    return dict(self._user(), offline=True)   # still signed in; sync when back online
                self.tok = None
                host.delete_key(SESSION_KEY)
                return None
            return self._user()
        return run_thread("restore", fn, delay=self._delay)

    def cancel_sign_in(self):
        self._cancel = True

    def sign_in(self):
        self._cancel = False
        return run_thread("sign_in", self._sign_in_flow, delay=self._delay)

    def _sign_in_flow(self):
        import webbrowser
        box = {}

        class Handler(httpserver.BaseHTTPRequestHandler):
            def do_GET(self):
                q = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
                if "code" in q or "error" in q:
                    box.update({k: v[0] for k, v in q.items()})
                    ok = "code" in q
                    page = DONE_PAGE % (("Signed in!", "You can close this tab and go back to Cognitive Adventure.")
                                        if ok else ("Sign-in was cancelled", "You can close this tab."))
                    self.send_response(200)
                    self.send_header("Content-Type", "text/html; charset=utf-8")
                    self.end_headers()
                    self.wfile.write(page.encode("utf-8"))
                else:
                    self.send_response(404)
                    self.end_headers()

            def log_message(self, *a):
                pass

        srv = httpserver.HTTPServer(("127.0.0.1", 0), Handler)
        srv.timeout = 0.5
        redirect = f"http://127.0.0.1:{srv.server_address[1]}"
        verifier = secrets.token_urlsafe(48)
        challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
        state = secrets.token_urlsafe(16)
        url = self.auth_url + "?" + urllib.parse.urlencode({
            "client_id": self.client_id, "redirect_uri": redirect, "response_type": "code", "scope": SCOPES,
            "code_challenge": challenge, "code_challenge_method": "S256", "state": state,
            "access_type": "offline", "prompt": "select_account consent"})
        try:
            webbrowser.open(url)
            t0 = time.time()
            while not box and not self._cancel and time.time() - t0 < 300:
                srv.handle_request()
        finally:
            srv.server_close()
        if self._cancel:
            raise CloudError("cancelled", "sign-in cancelled")
        if not box:
            raise CloudError("cancelled", "sign-in timed out")
        if box.get("error") or box.get("state") != state:
            raise CloudError("cancelled", box.get("error", "sign-in failed"))
        st, p = self._form(self.token_url, {"code": box["code"], "client_id": self.client_id,
                                            "client_secret": self.client_secret, "redirect_uri": redirect,
                                            "grant_type": "authorization_code", "code_verifier": verifier})
        if st != 200 or "access_token" not in p:
            raise CloudError("auth", f"Google sign-in failed ({p.get('error_description') or p.get('error') or st})")
        if SCOPE_DRIVE not in p.get("scope", ""):
            raise CloudError("denied", "Please allow Cognitive Adventure to keep its save file in your Google Drive")
        who = {}
        try:
            seg = p.get("id_token", "").split(".")[1]
            who = json.loads(base64.urlsafe_b64decode(seg + "=" * (-len(seg) % 4)))
        except (IndexError, ValueError):
            who = {}
        if not p.get("refresh_token") or not who.get("sub"):
            raise CloudError("auth", "Google did not complete the sign-in - please try again")
        self.tok = {"uid": str(who["sub"]), "email": who.get("email", ""),
                    "name": who.get("name") or who.get("given_name", ""), "refresh": p["refresh_token"],
                    "access": p["access_token"], "exp": time.time() + int(p.get("expires_in", 3600))}
        self._remember()
        return self._user()

    def sign_out(self):
        def fn():
            t, self.tok = self.tok, None
            host.delete_key(SESSION_KEY)
            if t and t.get("refresh"):
                try:
                    self._form(self.revoke_url, {"token": t["refresh"]})   # cancel the app's access
                except CloudError:
                    pass
        return run_thread("sign_out", fn, delay=None)

    # ------------------------------------------------------------------ Drive
    def _call(self, method, path, body=None, headers=None):
        if self.fail:
            raise CloudError(self.fail, "test failure")
        hdrs = dict(headers or {})
        for attempt in (0, 1):
            hdrs["Authorization"] = "Bearer " + self._access(force=attempt == 1)
            st, raw = http(method, self.api + path, body, hdrs)
            if st != 401:
                break
        if st == 204 or (200 <= st < 300 and not raw):
            return None
        if 200 <= st < 300:
            return _json(raw)
        raise _drive_error(st, raw)

    def _find(self, query):
        q = urllib.parse.urlencode({"spaces": "appDataFolder", "pageSize": 500, "q": query,
                                    "fields": "files(id,name,appProperties,description,modifiedTime)"})
        d = self._call("GET", "/drive/v3/files?" + q) or {}
        return d.get("files") or []

    def _find_one(self, name):
        files = self._find(f"name = '{name}' and trashed = false")
        return max(files, key=_rev) if files else None     # a twin from two devices: the newest

    def _download(self, fid):
        return self._call("GET", f"/drive/v3/files/{urllib.parse.quote(fid)}?alt=media")

    def _write(self, existing, name, obj, props=None, description=None):
        meta = {"appProperties": props or {}}
        if description is not None:
            meta["description"] = description
        if existing is None:
            meta.update({"name": name, "parents": ["appDataFolder"], "mimeType": "application/json"})
        b = "ca_" + secrets.token_hex(12)
        body = (f"--{b}\r\nContent-Type: application/json; charset=UTF-8\r\n\r\n{json.dumps(meta)}\r\n"
                f"--{b}\r\nContent-Type: application/json\r\n\r\n{json.dumps(obj, ensure_ascii=False)}\r\n--{b}--"
                ).encode("utf-8")
        hdrs = {"Content-Type": f"multipart/related; boundary={b}"}
        if existing is None:
            return self._call("POST", "/upload/drive/v3/files?uploadType=multipart&fields=id", body, hdrs)
        return self._call("PATCH", f"/upload/drive/v3/files/{urllib.parse.quote(existing['id'])}"
                                   "?uploadType=multipart&fields=id", body, hdrs)

    def _remove(self, f):
        if f:
            self._call("DELETE", f"/drive/v3/files/{urllib.parse.quote(f['id'])}")

    def get_user(self):
        def fn():
            f = self._find_one(UFILE)
            return self._download(f["id"]) if f else None
        return run_thread("get_user", fn, delay=self._delay)

    def _merge_user(self, fields):
        f = self._find_one(UFILE)
        cur = (self._download(f["id"]) if f else None) or {}
        for k, v in fields.items():
            if isinstance(v, dict) and isinstance(cur.get(k), dict):
                cur[k].update(v)
            else:
                cur[k] = v
        self._write(f, UFILE, cur, {})

    def merge_user(self, fields):
        return run_thread("merge_user", lambda: self._merge_user(fields), delay=self._delay)

    def list_children(self):
        def fn():
            best = {}
            for f in self._find("name contains 'ca_child_' and trashed = false"):
                cid = f["name"][len("ca_child_"):]
                cid = cid[:-5] if cid.endswith(".json") else cid
                if cid not in best or _rev(f) > _rev(best[cid]):
                    best[cid] = f
            out = []
            for cid in sorted(best):
                f = best[cid]
                p = f.get("appProperties") or {}
                try:
                    summary = json.loads(f["description"]) if f.get("description") else None
                except ValueError:
                    summary = None
                if summary is None:
                    d = self._download(f["id"]) or {}
                    out.append({"id": cid, "rev": int(d.get("rev", 0) or 0), "updated": d.get("updated", ""),
                                "device": d.get("device", ""), "summary": d.get("summary") or {}})
                else:
                    out.append({"id": cid, "rev": _rev(f), "updated": p.get("updated", ""),
                                "device": p.get("device", ""), "summary": summary})
            return out
        return run_thread("list_children", fn, delay=self._delay)

    def get_child(self, cid):
        def fn():
            f = self._find_one(cfile(cid))
            return self._download(f["id"]) if f else None
        return run_thread("get_child", fn, delay=self._delay)

    def put_child(self, cid, doc, expect_rev):
        def fn():
            f = self._find_one(cfile(cid))
            cur = _rev(f) if f else 0
            if cur != int(expect_rev):
                raise CloudError("conflict", f"cloud has rev {cur}")
            props = {"rev": str(doc["rev"]), "updated": str(doc.get("updated", "")),
                     "device": str(doc.get("device", ""))[:60]}
            self._write(f, cfile(cid), doc, props, json.dumps(doc.get("summary") or {}, ensure_ascii=False))
            return {"rev": doc["rev"]}
        return run_thread("put_child", fn, delay=self._delay)

    def delete_child(self, cid):
        def fn():
            for f in self._find(f"name = '{cfile(cid)}' and trashed = false"):
                self._remove(f)
            self._merge_user({"removed": {cid: now_iso()}})
        return run_thread("delete_child", fn, delay=self._delay)

    def erase_all(self):
        def fn():
            for f in self._find("trashed = false"):
                self._remove(f)
            self._write(None, UFILE, {"erased_at": now_iso(), "consent": None}, {})
        return run_thread("erase_all", fn, delay=self._delay)
