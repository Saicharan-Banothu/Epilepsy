"""A local stand-in for Google sign-in + the Google Drive "app data" folder, for automated tests.

The real Google services need the developer's own OAuth client (SETUP_CLOUD.md); this mock speaks
the same protocol so every part of the cloud backup can be tested without it:
  * OAuth 2.0 authorization code + PKCE (installed-app / loopback flow): /o/oauth2/v2/auth approves
    at once (one test parent) and redirects to the app's http://127.0.0.1:<port>; /token checks the
    PKCE verifier and issues access/refresh/id tokens; /revoke; /oauth2/v3/userinfo
  * Drive v3: files.list (spaces=appDataFolder, the q filters the game uses), files.get alt=media,
    multipart create (POST) and update (PATCH, appProperties merge), delete
  * CORS on everything (the web build and the Android WebView call Drive with fetch)
  * test helpers: /_test/file?name=..., /_test/reset, /_test/state, /_test/deny?on=1, /_test/expire

Run:  .venv/Scripts/python.exe tools/mock_google.py [port] [store.json]
      (the Android emulator reaches it at http://10.0.2.2:<port>)
"""
import base64
import hashlib
import json
import os
import secrets
import sys
import threading
import time
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

USER = {"sub": "mock-parent", "email": "parent.test@example.com", "name": "Test Parent"}
SCOPE_DRIVE = "https://www.googleapis.com/auth/drive.appdata"


class Store:
    def __init__(self, path=None):
        self.path = path
        self.lock = threading.RLock()
        self.files = {}          # id -> {id, name, appProperties, description, content(str), modifiedTime}
        self.codes = {}          # code -> {challenge, scope, redirect}
        self.access = {}         # token -> expiry
        self.refresh = set()
        self.deny = False
        self.calls = []
        if path and os.path.exists(path):
            try:
                with open(path, encoding="utf-8") as f:
                    d = json.load(f)
                self.files = d.get("files", {})
                self.refresh = set(d.get("refresh", []))
            except (OSError, ValueError):
                pass

    def save(self):
        if self.path:
            tmp = self.path + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump({"files": self.files, "refresh": sorted(self.refresh)}, f)
            os.replace(tmp, self.path)


STORE = Store()


def b64url(b):
    return base64.urlsafe_b64encode(b).rstrip(b"=").decode()


def id_token():
    head = b64url(json.dumps({"alg": "none", "typ": "JWT"}).encode())
    body = b64url(json.dumps(dict(USER, aud="test-client", iss="mock-google", iat=int(time.time()))).encode())
    return f"{head}.{body}.mock"


def matches(f, q):
    """The few Drive query forms the game sends."""
    for part in [p.strip() for p in q.split(" and ")]:
        if part == "trashed = false":
            continue
        if part.startswith("name = '") and part.endswith("'"):
            if f["name"] != part[8:-1]:
                return False
        elif part.startswith("name contains '") and part.endswith("'"):
            if part[15:-1] not in f["name"]:
                return False
        else:
            raise ValueError("unsupported query: " + part)
    return True


def parse_multipart(ctype, body):
    b = ctype.split("boundary=", 1)[1].strip().strip('"')
    parts = body.split(("--" + b).encode())
    out = []
    for p in parts:
        p = p.strip(b"\r\n")
        if not p or p == b"--":
            continue
        head, _, data = p.partition(b"\r\n\r\n")
        out.append(data.decode("utf-8"))
    return json.loads(out[0]), out[1]


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *a):
        pass

    # ------------------------------------------------------------------ plumbing
    def cors(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "Authorization, Content-Type")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, PATCH, DELETE, OPTIONS")
        self.send_header("Access-Control-Max-Age", "600")
        self.send_header("Access-Control-Allow-Private-Network", "true")   # pages on public origins may call it

    def reply(self, status, obj=None, raw=None, ctype="application/json"):
        data = raw if raw is not None else (b"" if obj is None else json.dumps(obj).encode())
        self.send_response(status)
        self.cors()
        if status != 204:
            self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        if data:
            self.wfile.write(data)

    def body(self):
        n = int(self.headers.get("Content-Length") or 0)
        return self.rfile.read(n) if n else b""

    def authed(self):
        tok = (self.headers.get("Authorization") or "").replace("Bearer ", "")
        exp = STORE.access.get(tok)
        if not exp or exp < time.time():
            self.reply(401, {"error": {"code": 401, "status": "UNAUTHENTICATED", "message": "Invalid Credentials"}})
            return False
        return True

    def do_OPTIONS(self):
        self.send_response(204)
        self.cors()
        self.send_header("Content-Length", "0")
        self.end_headers()

    # ------------------------------------------------------------------ routes
    def do_GET(self):
        u = urllib.parse.urlparse(self.path)
        q = dict(urllib.parse.parse_qsl(u.query))
        STORE.calls.append(("GET", u.path))
        if u.path == "/o/oauth2/v2/auth":
            redirect = q.get("redirect_uri", "")
            if STORE.deny:
                loc = redirect + "?" + urllib.parse.urlencode({"error": "access_denied", "state": q.get("state", "")})
            else:
                code = secrets.token_urlsafe(16)
                STORE.codes[code] = {"challenge": q.get("code_challenge"), "scope": q.get("scope", ""),
                                     "redirect": redirect, "client": q.get("client_id")}
                loc = redirect + "?" + urllib.parse.urlencode({"code": code, "state": q.get("state", "")})
            page = (f"<!doctype html><meta name=viewport content='width=device-width'><title>Mock Google</title>"
                    f"<body style='font-family:sans-serif'><h2>Mock Google sign-in</h2>"
                    f"<p>Signing in {USER['email']}...</p><script>location.replace({json.dumps(loc)})</script>")
            if q.get("html") == "1":            # browser flows can also be shown a page first
                return self.reply(200, raw=page.encode(), ctype="text/html")
            self.send_response(302)
            self.send_header("Location", loc)
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        if u.path == "/oauth2/v3/userinfo":
            if self.authed():
                self.reply(200, USER)
            return
        if u.path == "/drive/v3/files":
            if not self.authed():
                return
            if q.get("spaces") != "appDataFolder":
                return self.reply(403, {"error": {"code": 403, "errors": [{"reason": "insufficientScopes"}]}})
            with STORE.lock:
                try:
                    hits = [f for f in STORE.files.values() if matches(f, q.get("q", "trashed = false"))]
                except ValueError as e:
                    return self.reply(400, {"error": {"code": 400, "message": str(e)}})
                out = [{k: f[k] for k in ("id", "name", "appProperties", "description", "modifiedTime") if k in f}
                       for f in hits]
            return self.reply(200, {"files": out})
        if u.path.startswith("/drive/v3/files/"):
            if not self.authed():
                return
            fid = urllib.parse.unquote(u.path.rsplit("/", 1)[1])
            with STORE.lock:
                f = STORE.files.get(fid)
            if not f:
                return self.reply(404, {"error": {"code": 404, "message": "File not found"}})
            if q.get("alt") == "media":
                return self.reply(200, raw=f["content"].encode("utf-8"))
            return self.reply(200, {k: f[k] for k in ("id", "name", "appProperties", "description") if k in f})
        if u.path == "/_test/file":
            with STORE.lock:
                hits = [f for f in STORE.files.values() if f["name"] == q.get("name")]
            if not hits:
                return self.reply(404, {"error": "none"})
            f = max(hits, key=lambda x: int((x.get("appProperties") or {}).get("rev", 0) or 0))
            return self.reply(200, {"meta": {k: f.get(k) for k in ("id", "name", "appProperties", "description")},
                                    "content": json.loads(f["content"])})
        if u.path == "/_test/state":
            with STORE.lock:
                return self.reply(200, {"files": sorted(f["name"] for f in STORE.files.values()),
                                        "refresh_tokens": len(STORE.refresh), "calls": len(STORE.calls)})
        if u.path == "/_test/reset":
            with STORE.lock:
                STORE.files.clear(); STORE.access.clear(); STORE.refresh.clear(); STORE.codes.clear()
                STORE.deny = False
                STORE.save()
            return self.reply(200, {"ok": True})
        if u.path == "/_test/deny":
            STORE.deny = q.get("on") == "1"
            return self.reply(200, {"deny": STORE.deny})
        if u.path == "/_test/expire":           # every access token stops working (refresh still does)
            STORE.access.clear()
            return self.reply(200, {"ok": True})
        if u.path == "/_test/mint":             # a ready token (stands in for a native sign-in in browser tests)
            acc = "at_" + secrets.token_urlsafe(12)
            STORE.access[acc] = time.time() + 3600
            return self.reply(200, dict(USER, uid=USER["sub"], access_token=acc, expires_in=3599))
        self.reply(404, {"error": "unknown " + u.path})

    def do_POST(self):
        u = urllib.parse.urlparse(self.path)
        q = dict(urllib.parse.parse_qsl(u.query))
        raw = self.body()
        STORE.calls.append(("POST", u.path))
        if u.path == "/token":
            f = dict(urllib.parse.parse_qsl(raw.decode()))
            if f.get("grant_type") == "authorization_code":
                c = STORE.codes.pop(f.get("code", ""), None)
                if not c:
                    return self.reply(400, {"error": "invalid_grant", "error_description": "bad code"})
                want = b64url(hashlib.sha256(f.get("code_verifier", "").encode()).digest())
                if want != c["challenge"] or f.get("redirect_uri") != c["redirect"]:
                    return self.reply(400, {"error": "invalid_grant", "error_description": "PKCE/redirect mismatch"})
                if not f.get("client_secret"):
                    return self.reply(400, {"error": "invalid_request", "error_description": "client_secret is missing."})
                acc, ref = "at_" + secrets.token_urlsafe(12), "rt_" + secrets.token_urlsafe(12)
                with STORE.lock:
                    STORE.access[acc] = time.time() + 3600
                    STORE.refresh.add(ref)
                    STORE.save()
                return self.reply(200, {"access_token": acc, "expires_in": 3599, "refresh_token": ref,
                                        "scope": c["scope"], "token_type": "Bearer", "id_token": id_token()})
            if f.get("grant_type") == "refresh_token":
                if f.get("refresh_token") not in STORE.refresh:
                    return self.reply(400, {"error": "invalid_grant", "error_description": "Token has been expired or revoked."})
                acc = "at_" + secrets.token_urlsafe(12)
                STORE.access[acc] = time.time() + 3600
                return self.reply(200, {"access_token": acc, "expires_in": 3599, "token_type": "Bearer",
                                        "scope": "openid email profile " + SCOPE_DRIVE})
            return self.reply(400, {"error": "unsupported_grant_type"})
        if u.path == "/revoke":
            f = dict(urllib.parse.parse_qsl(raw.decode() or u.query))
            with STORE.lock:
                STORE.refresh.discard(f.get("token") or q.get("token"))
                STORE.save()
            return self.reply(200, {})
        if u.path == "/upload/drive/v3/files":
            if not self.authed():
                return
            meta, content = parse_multipart(self.headers.get("Content-Type", ""), raw)
            if meta.get("parents") != ["appDataFolder"]:
                return self.reply(403, {"error": {"code": 403, "errors": [{"reason": "insufficientScopes"}]}})
            fid = "f_" + secrets.token_hex(6)
            with STORE.lock:
                STORE.files[fid] = {"id": fid, "name": meta["name"], "appProperties": meta.get("appProperties") or {},
                                    "description": meta.get("description", ""), "content": content,
                                    "modifiedTime": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
                STORE.save()
            return self.reply(200, {"id": fid})
        self.reply(404, {"error": "unknown " + u.path})

    def do_PATCH(self):
        u = urllib.parse.urlparse(self.path)
        raw = self.body()
        STORE.calls.append(("PATCH", u.path))
        if u.path.startswith("/upload/drive/v3/files/"):
            if not self.authed():
                return
            fid = urllib.parse.unquote(u.path.rsplit("/", 1)[1])
            meta, content = parse_multipart(self.headers.get("Content-Type", ""), raw)
            with STORE.lock:
                f = STORE.files.get(fid)
                if not f:
                    return self.reply(404, {"error": {"code": 404, "message": "File not found"}})
                props = dict(f.get("appProperties") or {})
                for k, v in (meta.get("appProperties") or {}).items():
                    if v is None:
                        props.pop(k, None)
                    else:
                        props[k] = v
                f["appProperties"] = props
                if "description" in meta:
                    f["description"] = meta["description"]
                f["content"] = content
                f["modifiedTime"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
                STORE.save()
            return self.reply(200, {"id": fid})
        self.reply(404, {"error": "unknown " + u.path})

    def do_DELETE(self):
        u = urllib.parse.urlparse(self.path)
        STORE.calls.append(("DELETE", u.path))
        if u.path.startswith("/drive/v3/files/"):
            if not self.authed():
                return
            fid = urllib.parse.unquote(u.path.rsplit("/", 1)[1])
            with STORE.lock:
                if STORE.files.pop(fid, None) is None:
                    return self.reply(404, {"error": {"code": 404, "message": "File not found"}})
                STORE.save()
            return self.reply(204)
        self.reply(404, {"error": "unknown " + u.path})


def serve(port=8765, store=None, host="0.0.0.0"):
    """Start in a background thread (tests); returns the server."""
    global STORE
    STORE = Store(store)
    srv = ThreadingHTTPServer((host, port), Handler)
    srv.daemon_threads = True
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8765
    STORE = Store(sys.argv[2] if len(sys.argv) > 2 else None)
    print(f"mock Google on http://0.0.0.0:{port}  (emulator: http://10.0.2.2:{port})", flush=True)
    ThreadingHTTPServer(("0.0.0.0", port), Handler).serve_forever()
