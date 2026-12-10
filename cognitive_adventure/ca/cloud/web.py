"""Browser + Android APK backend, driven through a small JavaScript bridge: Google Drive (the
parent's own Drive, hidden app folder - the default), Firebase (optional) or the local test cloud.

Python cannot await JavaScript promises inside the game loop, so every call gets a numeric id;
JavaScript stores the outcome in window.caCloud.res[id] and pump() collects it a few frames later.

Android APK: Google does not allow its sign-in page inside an app's WebView, so the APK provides a
native bridge object `AndroidCloud` (Credential Manager "Sign in with Google"). The bridge calls
AndroidCloud.signIn(id); the app answers with window.caCloud.nativeToken(id, googleIdToken, error)
and Firebase signs in with that credential. See SETUP_CLOUD.md.
"""
import json

from .. import host
from .backends import Backend
from .base import Job

BRIDGE_JS = r"""
(function () {
  if (window.caCloud) return;
  var C = window.caCloud = { res: {}, cfg: null, auth: null, db: null, ready: null, mock: false };
  function errCode(e) {
    var c = (e && (e.code || e.name)) || '';
    if (c === 'ca/conflict') return 'conflict';
    if (c === 'ca/cancelled') return 'cancelled';
    if (c === 'ca/denied') return 'denied';
    if (c === 'ca/config') return 'config';
    if (c === 'ca/full') return 'too_large';
    if (c === 'auth/popup-closed-by-user' || c === 'auth/cancelled-popup-request' || c === 'auth/user-cancelled') return 'cancelled';
    if (c === 'auth/network-request-failed' || c === 'unavailable' || c === 'ca/offline' || (navigator && navigator.onLine === false)) return 'offline';
    if (c === 'permission-denied') return 'denied';
    if (c === 'auth/unauthorized-domain') return 'config';
    if (c.indexOf('auth/') === 0 || c === 'unauthenticated' || c === 'ca/auth') return 'auth';
    return 'error';
  }
  function put(id, ok, val) {
    C.res[id] = JSON.stringify(ok ? { ok: true, result: (val === undefined ? null : val) }
                                  : { ok: false, code: errCode(val), error: String((val && (val.message || val.code)) || val) });
  }
  C.take = function (id) { var r = C.res[id]; if (r === undefined) return null; delete C.res[id]; return r; };
  function load(src) {
    return new Promise(function (ok, bad) {
      var s = document.createElement('script'); s.src = src; s.async = true;
      s.onload = ok; s.onerror = function () { bad({ code: 'ca/offline', message: 'could not load ' + src }); };
      document.head.appendChild(s);
    });
  }
  function uinfo(u) { return u ? { uid: u.uid, email: u.email || '', name: u.displayName || '' } : null; }

  // ---------------------------------------------------------------- test cloud (localStorage)
  var MK = 'camock_cloud', MS = 'camock_session';
  var MUSER = { uid: 'mock-parent', email: 'parent@example.com', name: 'Test Parent' };
  function mread() { try { return JSON.parse(localStorage.getItem(MK) || '{}'); } catch (e) { return {}; } }
  function mwrite(o) { localStorage.setItem(MK, JSON.stringify(o)); }
  function mspace() { var o = mread(); var u = C.muid; if (!u) throw { code: 'ca/auth' };
    o[u] = o[u] || { user: null, children: {} }; return { all: o, me: o[u] }; }
  function later(fn) { return new Promise(function (ok, bad) { setTimeout(function () { try { ok(fn()); } catch (e) { bad(e); } }, 250); }); }


  // ---------------------------------------------------------------- Google Drive (the parent's own)
  // Each child's save is a small file in the hidden "app data" folder of the parent's Google Drive:
  // only this game can see that folder, and the game cannot see anything else in the Drive.
  // Tokens: Android app -> AndroidCloud (native sign-in, refresh token kept encrypted on the phone);
  // browser -> Google Identity Services (needs a "web" client id, see SETUP_CLOUD.md).
  var SCOPE_DRIVE = 'https://www.googleapis.com/auth/drive.appdata';
  var GSCOPES = 'openid email profile ' + SCOPE_DRIVE;
  var UFILE = 'ca_user.json';
  var G = C.g = { token: '', exp: 0, user: null, native: null, seq: 0, wait: {}, base: 'https://www.googleapis.com' };
  function cfile(cid) { return 'ca_child_' + String(cid).replace(/[^A-Za-z0-9_-]/g, '_') + '.json'; }
  function gUser(r) { return r ? { uid: String(r.uid || r.sub || ''), email: r.email || '', name: r.name || '' } : null; }
  C.fromNative = function (kind, rid, json) {          // AndroidCloud answers here
    var w = G.wait[rid];
    if (!w) return;
    delete G.wait[rid];
    var r;
    try { r = JSON.parse(json); } catch (e) { r = { ok: false, code: 'error', error: 'bad reply' }; }
    if (r.ok) w.ok(r); else w.bad({ code: 'ca/' + (r.code || 'error'), message: r.error || r.code || 'failed' });
  };
  function nativeCall(fn, force) {
    return new Promise(function (ok, bad) {
      var rid = 'n' + (++G.seq);
      G.wait[rid] = { ok: ok, bad: bad };
      try { if (fn === 'signIn') G.native.signIn(rid); else G.native.token(rid, !!force); }
      catch (e) { delete G.wait[rid]; bad({ code: 'ca/error', message: String(e) }); }
    });
  }
  function keep(r) {
    G.token = r.access_token || '';
    G.exp = Date.now() + (Number(r.expires_in) || 3600) * 1000;
    return G.token;
  }
  function gisLoad() {
    if (!G.gisReady) {
      G.gisReady = load('https://accounts.google.com/gsi/client').then(function () {
        if (!(window.google && google.accounts && google.accounts.oauth2)) throw { code: 'ca/offline', message: 'Google sign-in did not load' };
      });
      G.gisReady.catch(function () { G.gisReady = null; });
    }
    return G.gisReady;
  }
  function gisToken(prompt) {
    var cid = (C.cfg.google || {}).web_client_id;
    if (!cid) return Promise.reject({ code: 'ca/config', message: 'Google sign-in for the web version is not set up' });
    return gisLoad().then(function () {
      return new Promise(function (ok, bad) {
        var tc = google.accounts.oauth2.initTokenClient({
          client_id: cid, scope: GSCOPES,
          callback: function (r) {
            if (!r || r.error) { bad({ code: r && r.error === 'access_denied' ? 'ca/cancelled' : 'ca/auth', message: (r && (r.error_description || r.error)) || 'sign-in failed' }); return; }
            if (!google.accounts.oauth2.hasGrantedAllScopes(r, SCOPE_DRIVE)) {
              bad({ code: 'ca/denied', message: 'Please allow Cognitive Adventure to keep its save file in your Google Drive' }); return;
            }
            ok(keep(r));
          },
          error_callback: function (e) {
            bad({ code: e && e.type === 'popup_closed' ? 'ca/cancelled' : 'ca/auth', message: (e && (e.message || e.type)) || 'sign-in failed' });
          }
        });
        tc.requestAccessToken({ prompt: prompt });
      });
    });
  }
  function gToken(force) {
    if (!force && G.token && Date.now() < G.exp - 60000) return Promise.resolve(G.token);
    if (G.native) return nativeCall('token', force).then(keep);
    return gisToken('');
  }
  function api(method, path, opts) {
    opts = opts || {};
    function send(tok) {
      var h = { Authorization: 'Bearer ' + tok };
      Object.keys(opts.headers || {}).forEach(function (k) { h[k] = opts.headers[k]; });
      return fetch(G.base + path, { method: method, headers: h, body: opts.body, cache: 'no-store' })
        .catch(function () { throw { code: 'ca/offline', message: 'no internet connection' }; });
    }
    return gToken(false).then(send).then(function (r) {
      return r.status === 401 ? gToken(true).then(send) : r;      // token expired early: once more
    });
  }
  function apiJson(method, path, opts) {
    return api(method, path, opts).then(function (r) {
      if (r.status === 204) return null;
      return r.text().then(function (t) {
        var d = null;
        try { d = t ? JSON.parse(t) : null; } catch (e) { d = null; }
        if (r.status >= 200 && r.status < 300) return d;
        var er = (d && d.error) || {};
        var reason = (er.errors && er.errors[0] && er.errors[0].reason) || er.status || '';
        if (r.status === 401) throw { code: 'ca/auth', message: 'Please sign in to Google again' };
        if (/accessNotConfigured|SERVICE_DISABLED/i.test(reason + ' ' + JSON.stringify(er.details || '')) ||
            /has not been used in project|is disabled/i.test(er.message || ''))
          throw { code: 'ca/config', message: 'Google Drive is not switched on for this app yet (developer: enable the Google Drive API in Google Cloud)' };
        if (/storageQuotaExceeded|quotaExceeded/i.test(reason)) throw { code: 'ca/full', message: 'The Google Drive is full' };
        if (r.status === 429 || /rateLimit/i.test(reason) || r.status >= 500) throw { code: 'ca/offline', message: 'Google Drive is busy - will try again' };
        if (r.status === 403) throw { code: 'ca/denied', message: 'Google Drive refused access (' + (reason || r.status) + ')' };
        throw { code: 'ca/error', message: 'Google Drive error ' + r.status + (reason ? ' ' + reason : '') };
      });
    });
  }
  function enc(x) { return encodeURIComponent(x); }
  function findFiles(query) {
    return apiJson('GET', '/drive/v3/files?spaces=appDataFolder&pageSize=500&fields=' +
                   enc('files(id,name,appProperties,description,modifiedTime)') + '&q=' + enc(query))
      .then(function (d) { return (d && d.files) || []; });
  }
  function revOf(f) { return parseInt(((f && f.appProperties) || {}).rev || '0', 10) || 0; }
  function findOne(name) {
    return findFiles("name = '" + name + "' and trashed = false").then(function (fs) {
      // two devices creating the same file at the same moment can leave a twin: use the newest
      return fs.sort(function (a, b) { return revOf(b) - revOf(a); })[0] || null;
    });
  }
  function download(id) { return apiJson('GET', '/drive/v3/files/' + enc(id) + '?alt=media'); }
  function writeFile(existing, name, obj, props, description) {
    var meta = { appProperties: props || {} };
    if (description !== undefined) meta.description = description;
    if (!existing) { meta.name = name; meta.parents = ['appDataFolder']; meta.mimeType = 'application/json'; }
    var b = 'ca_' + Math.random().toString(36).slice(2) + Date.now().toString(36);
    var body = '--' + b + '\r\nContent-Type: application/json; charset=UTF-8\r\n\r\n' + JSON.stringify(meta) +
               '\r\n--' + b + '\r\nContent-Type: application/json\r\n\r\n' + JSON.stringify(obj) + '\r\n--' + b + '--';
    var o = { body: body, headers: { 'Content-Type': 'multipart/related; boundary=' + b } };
    return existing ? apiJson('PATCH', '/upload/drive/v3/files/' + enc(existing.id) + '?uploadType=multipart&fields=id', o)
                    : apiJson('POST', '/upload/drive/v3/files?uploadType=multipart&fields=id', o);
  }
  function removeFile(f) { return f ? apiJson('DELETE', '/drive/v3/files/' + enc(f.id)) : Promise.resolve(null); }
  function mergeInto(cur, f) {
    Object.keys(f).forEach(function (k) {
      if (f[k] && typeof f[k] === 'object' && cur[k] && typeof cur[k] === 'object') Object.assign(cur[k], f[k]); else cur[k] = f[k];
    });
    return cur;
  }
  var GD = C.gdrive = {
    init: function () {
      if (G.native) {
        var a = '';
        try { a = G.native.account(); } catch (e) { a = ''; }
        G.user = a ? gUser(JSON.parse(a)) : null;
        return Promise.resolve(G.user);
      }
      try { G.user = gUser(JSON.parse(localStorage.getItem('ca_gd_user') || 'null')); } catch (e) { G.user = null; }
      return Promise.resolve(G.user);
    },
    signIn: function () {
      if (G.native) {
        return nativeCall('signIn').then(function (r) { keep(r); G.user = gUser(r); return G.user; });
      }
      return gisToken('select_account consent').then(function () {
        return apiJson('GET', '/oauth2/v3/userinfo');
      }).then(function (u) {
        G.user = gUser(u);
        localStorage.setItem('ca_gd_user', JSON.stringify(G.user));
        return G.user;
      });
    },
    signOut: function () {
      var tok = G.token;
      G.token = ''; G.exp = 0; G.user = null;
      if (G.native) { try { G.native.signOut(); } catch (e) {} }
      else {
        localStorage.removeItem('ca_gd_user');
        try { if (tok && window.google && google.accounts) google.accounts.oauth2.revoke(tok, function () {}); } catch (e) {}
      }
      return Promise.resolve(null);
    },
    getUser: function () {
      return findOne(UFILE).then(function (f) { return f ? download(f.id) : null; });
    },
    mergeUser: function (fields) {
      return findOne(UFILE).then(function (f) {
        return (f ? download(f.id) : Promise.resolve(null)).then(function (cur) {
          return writeFile(f, UFILE, mergeInto(cur || {}, fields), {});
        });
      }).then(function () { return null; });
    },
    listChildren: function () {
      return findFiles("name contains 'ca_child_' and trashed = false").then(function (files) {
        var best = {};
        files.forEach(function (f) {
          var cid = f.name.replace(/^ca_child_/, '').replace(/\.json$/, '');
          if (!best[cid] || revOf(f) > revOf(best[cid])) best[cid] = f;
        });
        return Promise.all(Object.keys(best).sort().map(function (cid) {
          var f = best[cid], p = f.appProperties || {}, summary = null;
          try { summary = f.description ? JSON.parse(f.description) : null; } catch (e) { summary = null; }
          if (summary) return { id: cid, rev: revOf(f), updated: p.updated || '', device: p.device || '', summary: summary };
          return download(f.id).then(function (d) { return brief(cid, d || {}); });
        }));
      });
    },
    getChild: function (cid) {
      return findOne(cfile(cid)).then(function (f) { return f ? download(f.id) : null; });
    },
    putChild: function (cid, doc, expect) {
      return findOne(cfile(cid)).then(function (f) {
        var rev = f ? revOf(f) : 0;
        if (rev !== expect) throw { code: 'ca/conflict', message: 'cloud has rev ' + rev };
        var props = { rev: String(doc.rev), updated: String(doc.updated || ''), device: String(doc.device || '').slice(0, 60) };
        return writeFile(f, cfile(cid), doc, props, JSON.stringify(doc.summary || {}));
      }).then(function () { return { rev: doc.rev }; });
    },
    deleteChild: function (cid) {
      var removed = {};
      removed[cid] = new Date().toISOString();
      return findFiles("name = '" + cfile(cid) + "' and trashed = false").then(function (fs) {
        return Promise.all(fs.map(removeFile));
      }).then(function () { return GD.mergeUser({ removed: removed }); });
    },
    eraseAll: function () {
      return findFiles('trashed = false').then(function (fs) { return Promise.all(fs.map(removeFile)); })
        .then(function () { return writeFile(null, UFILE, { erased_at: new Date().toISOString(), consent: null }, {}); })
        .then(function () { return null; });
    }
  };

  // ---------------------------------------------------------------- init
  C.init = function (id, cfgJson) {
    var cfg = C.cfg = JSON.parse(cfgJson);
    if (cfg.backend === 'gdrive') {
      C.gd = true;
      G.native = (typeof AndroidCloud !== 'undefined' && AndroidCloud.available && AndroidCloud.available()) ? AndroidCloud : null;
      var test = G.native && G.native.testBase ? String(G.native.testBase() || '') : '';
      G.base = test || (cfg.google || {}).api_base || G.base;
      C.ready = GD.init();
      C.ready.then(function (u) { put(id, true, u); }, function (e) { put(id, false, e); });
      return;
    }
    if (cfg.backend === 'mock') {
      C.mock = true;
      C.ready = later(function () { var s = localStorage.getItem(MS); C.muid = s ? MUSER.uid : null; return s ? MUSER : null; });
      C.ready.then(function (u) { put(id, true, u); }, function (e) { put(id, false, e); });
      return;
    }
    var base = 'https://www.gstatic.com/firebasejs/' + (cfg.sdk_version || '10.14.1') + '/';
    C.ready = load(base + 'firebase-app-compat.js')
      .then(function () { return load(base + 'firebase-auth-compat.js'); })
      .then(function () { return load(base + 'firebase-firestore-compat.js'); })
      .then(function () {
        if (!firebase.apps.length) firebase.initializeApp(cfg.firebase);
        C.auth = firebase.auth(); C.db = firebase.firestore();
        return C.auth.getRedirectResult().catch(function () { return null; });
      })
      .then(function () {
        return new Promise(function (ok) { var un = C.auth.onAuthStateChanged(function (u) { un(); ok(uinfo(u)); }); });
      });
    C.ready.then(function (u) { put(id, true, u); }, function (e) { put(id, false, e); });
  };
  function after(id, fn) {
    if (!C.ready) { put(id, false, { code: 'ca/offline', message: 'not started' }); return; }
    C.ready.then(fn).then(function (v) { put(id, true, v); }, function (e) { put(id, false, e); });
  }
  function me() { var u = C.auth && C.auth.currentUser; if (!u) throw { code: 'ca/auth', message: 'not signed in' };
    return C.db.collection('users').doc(u.uid); }

  // ---------------------------------------------------------------- auth
  C.signIn = function (id) {
    if (C.gd) { after(id, function () { return GD.signIn(); }); return; }
    if (C.mock) { after(id, function () { return later(function () { localStorage.setItem(MS, '1'); C.muid = MUSER.uid; return MUSER; }); }); return; }
    var native = window.AndroidCloud;
    if (native && native.signIn) {            // Android APK: native Google sign-in
      C.pendingNative = id;
      try { native.signIn(String(id)); } catch (e) { put(id, false, e); }
      return;
    }
    after(id, function () {
      var p = new firebase.auth.GoogleAuthProvider();
      p.setCustomParameters({ prompt: 'select_account' });
      return C.auth.signInWithPopup(p).then(function (r) { return uinfo(r.user); }, function (e) {
        if (e && (e.code === 'auth/popup-blocked' || e.code === 'auth/operation-not-supported-in-this-environment')) {
          return C.auth.signInWithRedirect(p).then(function () { return new Promise(function () {}); });
        }
        throw e;
      });
    });
  };
  C.nativeToken = function (id, idToken, err) {
    id = Number(id);
    if (!idToken) { put(id, false, { code: err === 'cancelled' ? 'auth/user-cancelled' : 'auth/native', message: err || 'cancelled' }); return; }
    after(id, function () {
      var cred = firebase.auth.GoogleAuthProvider.credential(idToken);
      return C.auth.signInWithCredential(cred).then(function (r) { return uinfo(r.user); });
    });
  };
  C.signOut = function (id) {
    if (C.gd) { after(id, function () { return GD.signOut(); }); return; }
    if (C.mock) { localStorage.removeItem(MS); C.muid = null; put(id, true, null); return; }
    after(id, function () { return C.auth.signOut().then(function () { return null; }); });
  };

  // ---------------------------------------------------------------- data
  C.getUser = function (id) {
    if (C.gd) { after(id, function () { return GD.getUser(); }); return; }
    if (C.mock) { after(id, function () { return later(function () { return mspace().me.user; }); }); return; }
    after(id, function () { return me().get().then(function (s) { return s.exists ? s.data() : null; }); });
  };
  C.mergeUser = function (id, json) {
    var f = JSON.parse(json);
    if (C.gd) { after(id, function () { return GD.mergeUser(f); }); return; }
    if (C.mock) { after(id, function () { return later(function () { var m = mspace(); var u = m.me.user || {};
      Object.keys(f).forEach(function (k) { if (f[k] && typeof f[k] === 'object' && u[k] && typeof u[k] === 'object') Object.assign(u[k], f[k]); else u[k] = f[k]; });
      m.me.user = u; mwrite(m.all); return null; }); }); return; }
    after(id, function () { return me().set(f, { merge: true }).then(function () { return null; }); });
  };
  function brief(cid, d) { return { id: cid, rev: d.rev || 0, updated: d.updated || '', device: d.device || '', summary: d.summary || {} }; }
  C.listChildren = function (id) {
    if (C.gd) { after(id, function () { return GD.listChildren(); }); return; }
    if (C.mock) { after(id, function () { return later(function () { var ch = mspace().me.children;
      return Object.keys(ch).sort().map(function (k) { return brief(k, ch[k]); }); }); }); return; }
    after(id, function () { return me().collection('children').get().then(function (q) {
      var out = []; q.forEach(function (d) { out.push(brief(d.id, d.data())); }); return out; }); });
  };
  C.getChild = function (id, cid) {
    if (C.gd) { after(id, function () { return GD.getChild(cid); }); return; }
    if (C.mock) { after(id, function () { return later(function () { return mspace().me.children[cid] || null; }); }); return; }
    after(id, function () { return me().collection('children').doc(cid).get().then(function (s) { return s.exists ? s.data() : null; }); });
  };
  C.putChild = function (id, cid, json, expect) {
    var doc = JSON.parse(json);
    if (C.gd) { after(id, function () { return GD.putChild(cid, doc, expect); }); return; }
    if (C.mock) { after(id, function () { return later(function () { var m = mspace(); var cur = m.me.children[cid];
      var rev = cur ? (cur.rev || 0) : 0; if (rev !== expect) throw { code: 'ca/conflict', message: 'cloud has rev ' + rev };
      m.me.children[cid] = doc; mwrite(m.all); return { rev: doc.rev }; }); }); return; }
    after(id, function () {
      var ref = me().collection('children').doc(cid);
      return C.db.runTransaction(function (tx) {
        return tx.get(ref).then(function (s) {
          var rev = s.exists ? (s.data().rev || 0) : 0;
          if (rev !== expect) throw { code: 'ca/conflict', message: 'cloud has rev ' + rev };
          tx.set(ref, doc);
          return { rev: doc.rev };
        });
      });
    });
  };
  C.deleteChild = function (id, cid) {
    if (C.gd) { after(id, function () { return GD.deleteChild(cid); }); return; }
    var stamp = new Date().toISOString();
    if (C.mock) { after(id, function () { return later(function () { var m = mspace(); delete m.me.children[cid];
      var u = m.me.user || {}; u.removed = u.removed || {}; u.removed[cid] = stamp; m.me.user = u; mwrite(m.all); return null; }); }); return; }
    after(id, function () {
      var b = C.db.batch(); var removed = {}; removed[cid] = stamp;
      b.delete(me().collection('children').doc(cid));
      b.set(me(), { removed: removed }, { merge: true });
      return b.commit().then(function () { return null; });
    });
  };
  C.eraseAll = function (id) {
    if (C.gd) { after(id, function () { return GD.eraseAll(); }); return; }
    var stamp = new Date().toISOString();
    if (C.mock) { after(id, function () { return later(function () { var m = mspace();
      m.me.children = {}; m.me.user = { erased_at: stamp, consent: null }; mwrite(m.all); return null; }); }); return; }
    after(id, function () {
      return me().collection('children').get().then(function (q) {
        var b = C.db.batch();
        q.forEach(function (d) { b.delete(d.ref); });
        b.set(me(), { erased_at: stamp, consent: null });
        return b.commit().then(function () { return null; });
      });
    });
  };
})();
"""


class WebBackend(Backend):
    sign_in_hint = "Choose the parent's Google account in the window that opens."

    def __init__(self, cfg):
        self.cfg = cfg
        self.test_mode = cfg.get("backend") == "mock"
        self.label = "Test cloud" if self.test_mode else "Google"
        if self.test_mode:
            self.sign_in_hint = "Test mode: signing in to the pretend cloud in this browser."
        elif cfg.get("backend") == "gdrive" and host.IS_APP:
            self.sign_in_hint = ("Google's sign-in page opens in the phone's browser. Choose the parent's "
                                 "account and allow the backup, then come back to the game.")
        self.seq = 0
        self.pending = {}
        self.boot = None
        host._js_eval(BRIDGE_JS)
        g = cfg.get("google") or {}
        public = {"backend": cfg.get("backend"), "firebase": cfg.get("firebase") or {},
                  "sdk_version": cfg.get("sdk_version", "10.14.1"),
                  "google": {"web_client_id": g.get("web_client_id", ""), "api_base": g.get("api_base", "")}}
        self.boot = self._call("init", json.dumps(public))

    def _call(self, fn, *args):
        self.seq += 1
        job = Job(fn)
        jid = self.seq
        self.pending[jid] = job
        js_args = ", ".join([str(jid)] + [json.dumps(a) for a in args])
        r = host._js_eval(f"(window.caCloud ? (window.caCloud.{fn}({js_args}), 1) : 0)")
        if r is None or str(r) == "0":
            del self.pending[jid]
            job.finish(False, None, "config", "the browser bridge is not available")
        return job

    def pump(self):
        for jid, job in list(self.pending.items()):
            r = host._js_eval(f"(window.caCloud ? window.caCloud.take({jid}) : null)")
            if r is None or str(r) in ("null", "undefined", "None", ""):
                continue
            del self.pending[jid]
            try:
                d = json.loads(str(r))
            except ValueError:
                job.finish(False, None, "error", "bad bridge reply")
                continue
            if d.get("ok"):
                job.finish(True, d.get("result"))
            else:
                job.finish(False, None, d.get("code") or "error", d.get("error") or "")

    # the first call (init) also reports whether a Google session already exists
    def restore(self):
        return self.boot

    def sign_in(self):
        return self._call("signIn")

    def sign_out(self):
        return self._call("signOut")

    def get_user(self):
        return self._call("getUser")

    def merge_user(self, fields):
        return self._call("mergeUser", json.dumps(fields))

    def list_children(self):
        return self._call("listChildren")

    def get_child(self, cid):
        return self._call("getChild", cid)

    def put_child(self, cid, doc, expect_rev):
        return self._call("putChild", cid, json.dumps(doc), int(expect_rev))

    def delete_child(self, cid):
        return self._call("deleteChild", cid)

    def erase_all(self):
        return self._call("eraseAll")
