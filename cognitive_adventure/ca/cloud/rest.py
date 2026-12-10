"""Desktop (Windows / macOS / Linux) cloud backend: no extra packages, only HTTPS.

Sign-in: Google's recommended flow for installed apps - the system browser opens Google's own
sign-in page (the game never sees the password), Google redirects to a one-time local address
(http://127.0.0.1:<random port>) with a code protected by PKCE, the code is exchanged for a Google
ID token, and Firebase Auth turns that into the family's Firebase session.
Data: Firestore REST API with the signed-in user's token (security rules apply exactly as on the web).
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

GOOGLE_AUTH = "https://accounts.google.com/o/oauth2/v2/auth"
GOOGLE_TOKEN = "https://oauth2.googleapis.com/token"
IDP_SIGNIN = "https://identitytoolkit.googleapis.com/v1/accounts:signInWithIdp?key={key}"
REFRESH = "https://securetoken.googleapis.com/v1/token?key={key}"
FIRESTORE = "https://firestore.googleapis.com/v1/projects/{project}/databases/(default)/documents"

DONE_PAGE = """<!doctype html><meta charset="utf-8"><title>Cognitive Adventure</title>
<body style="font-family:sans-serif;background:#2c2f6e;color:#fff;text-align:center;padding-top:15vh">
<h1>%s</h1><p style="font-size:20px">%s</p></body>"""


# ----------------------------------------------------------------------------- Firestore values
def enc(v):
    if v is None:
        return {"nullValue": None}
    if isinstance(v, bool):
        return {"booleanValue": v}
    if isinstance(v, int):
        return {"integerValue": str(v)}
    if isinstance(v, float):
        return {"doubleValue": v}
    if isinstance(v, str):
        return {"stringValue": v}
    if isinstance(v, dict):
        return {"mapValue": {"fields": {str(k): enc(x) for k, x in v.items()}}}
    if isinstance(v, (list, tuple)):
        return {"arrayValue": {"values": [enc(x) for x in v]}}
    return {"stringValue": str(v)}


def dec(v):
    if "nullValue" in v:
        return None
    if "booleanValue" in v:
        return bool(v["booleanValue"])
    if "integerValue" in v:
        return int(v["integerValue"])
    if "doubleValue" in v:
        return float(v["doubleValue"])
    if "stringValue" in v:
        return v["stringValue"]
    if "timestampValue" in v:
        return v["timestampValue"]
    if "mapValue" in v:
        return {k: dec(x) for k, x in (v["mapValue"].get("fields") or {}).items()}
    if "arrayValue" in v:
        return [dec(x) for x in (v["arrayValue"].get("values") or [])]
    return None


def fields_of(doc):
    return {k: dec(x) for k, x in (doc.get("fields") or {}).items()}


# ----------------------------------------------------------------------------- HTTP
def request(method, url, body=None, headers=None, form=False, timeout=25):
    """Returns (status, parsed JSON or {}). Network problems raise CloudError('offline')."""
    data = None
    hdrs = dict(headers or {})
    if body is not None:
        if form:
            data = urllib.parse.urlencode(body).encode("utf-8")
            hdrs["Content-Type"] = "application/x-www-form-urlencoded"
        else:
            data = json.dumps(body).encode("utf-8")
            hdrs["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=hdrs, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            raw = r.read()
            return r.status, (json.loads(raw) if raw else {})
    except urllib.error.HTTPError as e:
        try:
            payload = json.loads(e.read() or b"{}")
        except ValueError:
            payload = {}
        return e.code, payload
    except (urllib.error.URLError, TimeoutError, OSError) as e:
        raise CloudError("offline", f"no connection ({e})")


def _err(status, payload, what):
    err = payload.get("error") if isinstance(payload, dict) else None
    st = (err or {}).get("status", "") if isinstance(err, dict) else str(err or "")
    msg = (err or {}).get("message", "") if isinstance(err, dict) else str(err or "")
    if status in (401,) or st in ("UNAUTHENTICATED",) or "TOKEN" in str(msg).upper():
        return CloudError("auth", f"{what}: please sign in again")
    if status == 403 or st == "PERMISSION_DENIED":
        return CloudError("denied", f"{what}: permission denied (check firestore.rules)")
    if st in ("FAILED_PRECONDITION", "ALREADY_EXISTS", "ABORTED") or status == 409:
        return CloudError("conflict", f"{what}: changed on another device")
    return CloudError("error", f"{what} failed ({status} {st or msg})")


# ----------------------------------------------------------------------------- backend
class RestBackend(Backend):
    label = "Google"
    sign_in_hint = "A browser window opened. Choose the parent's Google account there, then come back to the game."

    def __init__(self, cfg):
        fb = cfg["firebase"]
        self.key = fb["apiKey"]
        self.project = fb["projectId"]
        oa = cfg.get("desktop_oauth") or {}
        self.client_id = oa.get("client_id", "")
        self.client_secret = oa.get("client_secret", "")
        self.base = FIRESTORE.format(project=self.project)
        self.doc_root = f"projects/{self.project}/databases/(default)/documents"
        self.tok = None                  # {"id_token", "refresh", "exp", "uid", "email", "name"}
        self.lock = threading.Lock()
        self._cancel = False

    # ------------------------------------------------------------------ tokens
    def _remember(self):
        t = self.tok
        host.save_json(SESSION_KEY, {"uid": t["uid"], "email": t.get("email", ""), "name": t.get("name", ""),
                                     "refresh": t["refresh"]})

    def _user(self):
        t = self.tok
        return {"uid": t["uid"], "email": t.get("email", ""), "name": t.get("name", "")}

    def _refresh(self, refresh_token):
        st, p = request("POST", REFRESH.format(key=self.key), {"grant_type": "refresh_token",
                                                             "refresh_token": refresh_token}, form=True)
        if st != 200:
            raise _err(st, p, "session refresh")
        return p

    def _bearer(self):
        with self.lock:
            t = self.tok
            if not t:
                raise CloudError("auth", "not signed in")
            if time.time() > t["exp"] - 300:
                p = self._refresh(t["refresh"])
                t["id_token"] = p["id_token"]
                t["refresh"] = p.get("refresh_token", t["refresh"])
                t["exp"] = time.time() + int(p.get("expires_in", 3600))
                self._remember()
            return {"Authorization": "Bearer " + t["id_token"]}

    def restore(self):
        def fn():
            sess = host.load_json(SESSION_KEY)
            if not isinstance(sess, dict) or not sess.get("refresh"):
                return None
            self.tok = {"uid": sess["uid"], "email": sess.get("email", ""), "name": sess.get("name", ""),
                        "refresh": sess["refresh"], "id_token": "", "exp": 0}
            try:
                self._bearer()
            except CloudError as e:
                if e.code == "offline":
                    return dict(self._user(), offline=True)   # still signed in; sync when back online
                self.tok = None
                host.delete_key(SESSION_KEY)
                return None
            return self._user()
        return run_thread("restore", fn)

    def cancel_sign_in(self):
        self._cancel = True

    def sign_in(self):
        self._cancel = False
        return run_thread("sign_in", self._sign_in_flow)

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
        url = GOOGLE_AUTH + "?" + urllib.parse.urlencode({
            "client_id": self.client_id, "redirect_uri": redirect, "response_type": "code",
            "scope": "openid email profile", "code_challenge": challenge, "code_challenge_method": "S256",
            "state": state, "prompt": "select_account"})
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
        st, p = request("POST", GOOGLE_TOKEN, {"code": box["code"], "client_id": self.client_id,
                                            "client_secret": self.client_secret, "redirect_uri": redirect,
                                            "grant_type": "authorization_code", "code_verifier": verifier}, form=True)
        if st != 200 or "id_token" not in p:
            raise CloudError("auth", f"Google sign-in failed ({p.get('error_description') or p.get('error') or st})")
        st, f = request("POST", IDP_SIGNIN.format(key=self.key), {
            "postBody": urllib.parse.urlencode({"id_token": p["id_token"], "providerId": "google.com"}),
            "requestUri": redirect, "returnSecureToken": True, "returnIdpCredential": True})
        if st != 200:
            raise _err(st, f, "Firebase sign-in")
        self.tok = {"uid": f["localId"], "email": f.get("email", ""), "name": f.get("displayName", ""),
                    "id_token": f["idToken"], "refresh": f["refreshToken"],
                    "exp": time.time() + int(f.get("expiresIn", 3600))}
        self._remember()
        return self._user()

    def sign_out(self):
        def fn():
            self.tok = None
            host.delete_key(SESSION_KEY)
        return run_thread("sign_out", fn, delay=None)

    # ------------------------------------------------------------------ documents
    def _uid(self):
        if not self.tok:
            raise CloudError("auth", "not signed in")
        return self.tok["uid"]

    def _get(self, path, params=""):
        st, p = request("GET", f"{self.base}/{path}{params}", headers=self._bearer())
        if st == 404:
            return None
        if st != 200:
            raise _err(st, p, "download")
        return p

    def _commit(self, writes):
        st, p = request("POST", f"{self.base}:commit", {"writes": writes}, headers=self._bearer())
        if st != 200:
            raise _err(st, p, "upload")
        return p

    def get_user(self):
        def fn():
            d = self._get(f"users/{self._uid()}")
            return fields_of(d) if d else None
        return run_thread("get_user", fn)

    def _user_write(self, fields):
        name = f"{self.doc_root}/users/{self._uid()}"
        paths = []
        for k, v in fields.items():
            if isinstance(v, dict) and k == "removed":
                paths += [f"removed.{cid}" for cid in v]
            else:
                paths.append(k)
        return {"update": {"name": name, "fields": {k: enc(v) for k, v in fields.items()}},
                "updateMask": {"fieldPaths": paths}}

    def merge_user(self, fields):
        return run_thread("merge_user", lambda: self._commit([self._user_write(fields)]) and None)

    def list_children(self):
        def fn():
            out, token = [], ""
            mask = "".join(f"&mask.fieldPaths={f}" for f in ("rev", "updated", "device", "summary"))
            while True:
                p = self._get(f"users/{self._uid()}/children", f"?pageSize=50{mask}" + (f"&pageToken={token}" if token else ""))
                for d in (p or {}).get("documents", []):
                    f = fields_of(d)
                    out.append({"id": d["name"].rsplit("/", 1)[-1], "rev": int(f.get("rev") or 0),
                                "updated": f.get("updated", ""), "device": f.get("device", ""),
                                "summary": f.get("summary") or {}})
                token = (p or {}).get("nextPageToken")
                if not token:
                    return out
        return run_thread("list_children", fn)

    def get_child(self, cid):
        def fn():
            d = self._get(f"users/{self._uid()}/children/{cid}")
            return fields_of(d) if d else None
        return run_thread("get_child", fn)

    def put_child(self, cid, doc, expect_rev):
        def fn():
            path = f"users/{self._uid()}/children/{cid}"
            cur = self._get(path)
            cur_rev = int(fields_of(cur).get("rev") or 0) if cur else 0
            if cur_rev != int(expect_rev):
                raise CloudError("conflict", f"cloud has rev {cur_rev}")
            pre = {"updateTime": cur["updateTime"]} if cur else {"exists": False}
            self._commit([{"update": {"name": f"{self.doc_root}/{path}", "fields": {k: enc(v) for k, v in doc.items()}},
                           "currentDocument": pre}])
            return {"rev": doc["rev"]}
        return run_thread("put_child", fn)

    def delete_child(self, cid):
        def fn():
            self._commit([{"delete": f"{self.doc_root}/users/{self._uid()}/children/{cid}"},
                          self._user_write({"removed": {cid: now_iso()}})])
        return run_thread("delete_child", fn)

    def erase_all(self):
        def fn():
            uid = self._uid()
            p = self._get(f"users/{uid}/children", "?pageSize=300&mask.fieldPaths=rev")
            writes = [{"delete": d["name"]} for d in (p or {}).get("documents", [])]
            writes.append({"update": {"name": f"{self.doc_root}/users/{uid}",
                                      "fields": {"erased_at": enc(now_iso()), "consent": enc(None)}}})
            self._commit(writes)
        return run_thread("erase_all", fn)
