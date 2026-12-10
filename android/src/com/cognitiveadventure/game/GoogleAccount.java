package com.cognitiveadventure.game;

import android.app.Activity;
import android.content.ActivityNotFoundException;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.graphics.Color;
import android.net.Uri;
import android.os.Bundle;
import android.security.keystore.KeyGenParameterSpec;
import android.security.keystore.KeyProperties;
import android.util.Base64;
import android.util.Log;

import org.json.JSONException;
import org.json.JSONObject;

import java.io.BufferedReader;
import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.InputStreamReader;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.InetAddress;
import java.net.ServerSocket;
import java.net.Socket;
import java.net.SocketTimeoutException;
import java.net.URL;
import java.net.URLDecoder;
import java.net.URLEncoder;
import java.nio.charset.StandardCharsets;
import java.security.KeyStore;
import java.security.MessageDigest;
import java.security.SecureRandom;
import java.util.HashMap;
import java.util.Map;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

import javax.crypto.Cipher;
import javax.crypto.KeyGenerator;
import javax.crypto.SecretKey;
import javax.crypto.spec.GCMParameterSpec;

/**
 * The parent's Google account, for the cloud backup in the parent's own Google Drive.
 *
 * Sign-in follows Google's flow for installed apps (OAuth 2.0 with PKCE): Google's own sign-in page
 * opens in the phone's browser (Google does not allow its sign-in inside an app's WebView, and the
 * app never sees the password); after the parent agrees, Google sends a one-time code to a private
 * address inside this app (http://127.0.0.1:random-port), which is exchanged for tokens.
 *
 * Permissions asked: the parent's name and e-mail (to show who is signed in) and "drive.appdata":
 * a hidden folder in the parent's Drive that only this app can see - it cannot read any of the
 * parent's own files. The long-lived refresh token is kept encrypted with a key from the Android
 * Keystore; the game (JavaScript) only ever gets short-lived access tokens.
 */
final class GoogleAccount {
    interface Callback {
        void done(JSONObject result);
    }

    static final String TAG = "CognitiveAdventure";
    static final String SCOPE_DRIVE = "https://www.googleapis.com/auth/drive.appdata";
    static final String SCOPES = "openid email profile " + SCOPE_DRIVE;
    // the "back to the game" link on the page shown after sign-in (opens this app again)
    static final String RETURN_URI = "intent://signin#Intent;scheme=cognitiveadventure;package="
            + "com.cognitiveadventure.game;end";
    private static final String PREFS = "google_account";
    private static final String KEY_ALIAS = "ca_google_refresh";

    private final Activity act;
    private final SharedPreferences prefs;
    private final ExecutorService io = Executors.newSingleThreadExecutor();
    private final SecureRandom rng = new SecureRandom();
    private String access;          // short-lived access token (memory only)
    private long accessExp;         // epoch ms
    private volatile Flow flow;     // a sign-in in progress

    GoogleAccount(Activity act) {
        this.act = act;
        this.prefs = act.getSharedPreferences(PREFS, Context.MODE_PRIVATE);
    }

    boolean configured() {
        return BuildFlags.GOOGLE_CLIENT_ID.length() > 0;
    }

    /** The signed-in parent ({uid, email, name}) or null. */
    JSONObject account() {
        if (!configured() || prefs.getString("refresh", null) == null) {
            return null;
        }
        try {
            return new JSONObject()
                    .put("uid", prefs.getString("uid", ""))
                    .put("email", prefs.getString("email", ""))
                    .put("name", prefs.getString("name", ""));
        } catch (JSONException e) {
            return null;
        }
    }

    // ------------------------------------------------------------------ sign-in
    /** Opens Google's sign-in page in the browser; cb gets {ok, uid, email, name, access_token, expires_in}
     *  or {ok:false, code: cancelled|offline|denied|config|error, error}. Call on the UI thread. */
    void signIn(Callback cb) {
        if (!configured()) {
            cb.done(fail("config", "Google sign-in is not set up in this version"));
            return;
        }
        Flow old = flow;
        if (old != null) {
            old.cancel("cancelled", "a new sign-in was started");
        }
        try {
            Flow f = new Flow(cb);
            flow = f;
            new Thread(f, "google-signin").start();
            openBrowser(f.authUrl());
        } catch (IOException e) {
            flow = null;
            cb.done(fail("error", "could not start sign-in: " + e.getMessage()));
        } catch (ActivityNotFoundException e) {
            Flow f = flow;
            if (f != null) {
                f.cancel("error", "no web browser on this phone");
            }
        }
    }

    /** The app came back to the front. If the parent simply closed the sign-in page, report that. */
    void onResumed() {
        final Flow f = flow;
        if (f == null) {
            return;
        }
        f.resumedAt = System.currentTimeMillis();
        act.getWindow().getDecorView().postDelayed(() -> {
            // Google's redirect normally arrives before the app is back; still nothing after a few
            // seconds means the page was closed without signing in
            if (flow == f && !f.gotCode && System.currentTimeMillis() - f.resumedAt >= 4000) {
                f.cancel("cancelled", "sign-in was closed");
            }
        }, 4500);
    }

    private void openBrowser(String url) {
        Intent i = new Intent(Intent.ACTION_VIEW, Uri.parse(url));
        // a Chrome Custom Tab when available (opens over the game, in the game's task): extras only,
        // no library needed; any other browser simply ignores them
        Bundle extras = new Bundle();
        extras.putBinder("android.support.customtabs.extra.SESSION", null);
        i.putExtras(extras);
        i.putExtra("android.support.customtabs.extra.TOOLBAR_COLOR", Color.rgb(20, 22, 46));
        i.putExtra("android.support.customtabs.extra.TITLE_VISIBILITY", 1);
        act.startActivity(i);
    }

    private void bringGameToFront() {
        act.runOnUiThread(() -> {
            try {
                Intent i = new Intent(act, MainActivity.class);
                i.addFlags(Intent.FLAG_ACTIVITY_CLEAR_TOP | Intent.FLAG_ACTIVITY_SINGLE_TOP);
                act.startActivity(i);
            } catch (Exception e) {
                Log.w(TAG, "could not return to the game: " + e);
            }
        });
    }

    /** One sign-in: a tiny one-shot web server on 127.0.0.1 waits for Google's redirect. */
    private final class Flow implements Runnable {
        final Callback cb;
        final ServerSocket server;
        final String verifier;
        final String state;
        final String redirect;
        volatile boolean finished = false;
        volatile boolean gotCode = false;
        volatile long resumedAt = 0;

        Flow(Callback cb) throws IOException {
            this.cb = cb;
            this.server = new ServerSocket(0, 4, InetAddress.getByName("127.0.0.1"));
            this.verifier = random(48);
            this.state = random(16);
            this.redirect = "http://127.0.0.1:" + server.getLocalPort();
        }

        String authUrl() {
            String challenge = b64url(sha256(verifier.getBytes(StandardCharsets.US_ASCII)));
            return BuildFlags.GOOGLE_AUTH_URL
                    + "?client_id=" + enc(BuildFlags.GOOGLE_CLIENT_ID)
                    + "&redirect_uri=" + enc(redirect)
                    + "&response_type=code"
                    + "&scope=" + enc(SCOPES)
                    + "&code_challenge=" + enc(challenge)
                    + "&code_challenge_method=S256"
                    + "&state=" + enc(state)
                    + "&access_type=offline"
                    + "&prompt=" + enc("select_account consent");
        }

        void cancel(String code, String msg) {
            finish(fail(code, msg));
            try {
                server.close();
            } catch (IOException ignored) {
            }
        }

        synchronized void finish(JSONObject result) {
            if (finished) {
                return;
            }
            finished = true;
            if (flow == this) {
                flow = null;
            }
            act.runOnUiThread(() -> cb.done(result));
        }

        @Override
        public void run() {
            long deadline = System.currentTimeMillis() + 10 * 60_000L;
            try {
                server.setSoTimeout(1000);
                while (!finished && System.currentTimeMillis() < deadline) {
                    Socket s;
                    try {
                        s = server.accept();
                    } catch (SocketTimeoutException e) {
                        continue;
                    }
                    try {
                        handle(s);
                    } finally {
                        try {
                            s.close();
                        } catch (IOException ignored) {
                        }
                    }
                }
                if (!finished) {
                    finish(fail("cancelled", "sign-in took too long"));
                }
            } catch (IOException e) {
                if (!finished) {
                    finish(fail("error", "sign-in stopped: " + e.getMessage()));
                }
            } finally {
                try {
                    server.close();
                } catch (IOException ignored) {
                }
            }
        }

        private void handle(Socket s) throws IOException {
            s.setSoTimeout(5000);
            BufferedReader in = new BufferedReader(new InputStreamReader(s.getInputStream(), StandardCharsets.ISO_8859_1));
            String line = in.readLine();
            if (line == null) {
                return;
            }
            String h;
            while ((h = in.readLine()) != null && !h.isEmpty()) {
                // headers are not needed
            }
            String[] parts = line.split(" ");
            String target = parts.length > 1 ? parts[1] : "/";
            int q = target.indexOf('?');
            String path = q >= 0 ? target.substring(0, q) : target;
            Map<String, String> query = parseQuery(q >= 0 ? target.substring(q + 1) : "");
            OutputStream out = s.getOutputStream();
            if (!"/".equals(path) || (!query.containsKey("code") && !query.containsKey("error"))) {
                respond(out, 404, "text/plain", "Not found");
                return;
            }
            boolean ok = query.containsKey("code") && state.equals(query.get("state"));
            if (ok) {
                gotCode = true;
            }
            respond(out, 200, "text/html; charset=utf-8", donePage(ok));
            out.flush();
            if (!ok) {
                String err = query.containsKey("error") ? query.get("error") : "bad state";
                finish(fail("access_denied".equals(err) ? "cancelled" : "error", "Google sign-in: " + err));
                return;
            }
            bringGameToFront();
            finish(exchange(query.get("code"), verifier, redirect));
        }
    }

    private static String donePage(boolean ok) {
        String title = ok ? "Signed in" : "Sign-in was cancelled";
        String body = ok ? "Going back to Cognitive Adventure..." : "You can go back to Cognitive Adventure.";
        return "<!doctype html><html><head><meta charset=utf-8>"
                + "<meta name=viewport content='width=device-width,initial-scale=1'><title>Cognitive Adventure</title></head>"
                + "<body style='font-family:sans-serif;background:#14162e;color:#fff;text-align:center;padding:14vh 24px'>"
                + "<h1 style='font-size:30px'>" + title + "</h1><p style='font-size:19px'>" + body + "</p>"
                + "<p><a href='" + RETURN_URI + "' style='display:inline-block;margin-top:18px;padding:16px 34px;"
                + "background:#4cc978;color:#fff;border-radius:14px;font-size:22px;font-weight:bold;text-decoration:none'>"
                + "Back to the game</a></p>"
                + "<script>setTimeout(function(){location.href=\"" + RETURN_URI + "\"},400)</script>"
                + "</body></html>";
    }

    private static void respond(OutputStream out, int status, String type, String body) throws IOException {
        byte[] b = body.getBytes(StandardCharsets.UTF_8);
        String head = "HTTP/1.1 " + status + (status == 200 ? " OK" : " Not Found") + "\r\n"
                + "Content-Type: " + type + "\r\nContent-Length: " + b.length + "\r\n"
                + "Cache-Control: no-store\r\nConnection: close\r\n\r\n";
        out.write(head.getBytes(StandardCharsets.ISO_8859_1));
        out.write(b);
    }

    // ------------------------------------------------------------------ tokens
    private JSONObject exchange(String code, String verifier, String redirect) {
        try {
            JSONObject r = postForm(BuildFlags.GOOGLE_TOKEN_URL,
                    "code=" + enc(code)
                            + "&client_id=" + enc(BuildFlags.GOOGLE_CLIENT_ID)
                            + "&client_secret=" + enc(BuildFlags.GOOGLE_CLIENT_SECRET)
                            + "&redirect_uri=" + enc(redirect)
                            + "&grant_type=authorization_code"
                            + "&code_verifier=" + enc(verifier));
            if (r.has("error")) {
                return fail("error", "Google sign-in failed: " + r.optString("error_description", r.optString("error")));
            }
            String scope = r.optString("scope", "");
            if (!scope.contains(SCOPE_DRIVE)) {
                // Google lets people untick permissions: without Drive there is nowhere to save
                return fail("denied", "Please allow Cognitive Adventure to keep its save file in your Google Drive");
            }
            String refresh = r.optString("refresh_token", "");
            JSONObject who = idToken(r.optString("id_token", ""));
            if (refresh.isEmpty() || who == null) {
                return fail("error", "Google did not complete the sign-in - please try again");
            }
            synchronized (this) {
                access = r.optString("access_token");
                accessExp = System.currentTimeMillis() + r.optLong("expires_in", 3600) * 1000L;
            }
            String uid = who.optString("sub", "");
            String email = who.optString("email", "");
            String name = who.optString("name", who.optString("given_name", ""));
            prefs.edit().putString("refresh", seal(refresh)).putString("uid", uid)
                    .putString("email", email).putString("name", name).apply();
            return new JSONObject().put("ok", true).put("uid", uid).put("email", email).put("name", name)
                    .put("access_token", access).put("expires_in", r.optLong("expires_in", 3600));
        } catch (IOException e) {
            return fail("offline", "No internet connection");
        } catch (JSONException e) {
            return fail("error", "unexpected answer from Google");
        }
    }

    /** A valid access token for the game (refreshed when needed) - cb on the UI thread. */
    void token(boolean force, Callback cb) {
        io.execute(() -> {
            JSONObject res = tokenNow(force);
            act.runOnUiThread(() -> cb.done(res));
        });
    }

    private JSONObject tokenNow(boolean force) {
        try {
            synchronized (this) {
                if (!force && access != null && System.currentTimeMillis() < accessExp - 120_000L) {
                    return new JSONObject().put("ok", true).put("access_token", access)
                            .put("expires_in", (accessExp - System.currentTimeMillis()) / 1000);
                }
            }
            String sealed = prefs.getString("refresh", null);
            String refresh = sealed == null ? null : open(sealed);
            if (refresh == null) {
                return fail("auth", "not signed in");
            }
            JSONObject r;
            try {
                r = postForm(BuildFlags.GOOGLE_TOKEN_URL,
                        "client_id=" + enc(BuildFlags.GOOGLE_CLIENT_ID)
                                + "&client_secret=" + enc(BuildFlags.GOOGLE_CLIENT_SECRET)
                                + "&refresh_token=" + enc(refresh)
                                + "&grant_type=refresh_token");
            } catch (IOException e) {
                return fail("offline", "No internet connection");
            }
            if (r.has("error")) {
                if ("invalid_grant".equals(r.optString("error"))) {
                    // access was removed in the Google account (or expired): sign in again
                    forget();
                    return fail("auth", "Please sign in to Google again");
                }
                return fail("error", "Google: " + r.optString("error_description", r.optString("error")));
            }
            synchronized (this) {
                access = r.optString("access_token");
                accessExp = System.currentTimeMillis() + r.optLong("expires_in", 3600) * 1000L;
            }
            return new JSONObject().put("ok", true).put("access_token", access)
                    .put("expires_in", r.optLong("expires_in", 3600));
        } catch (JSONException e) {
            return fail("error", "unexpected answer from Google");
        }
    }

    /** Signs out on this phone and tells Google to cancel the app's access (best effort). */
    void signOut() {
        final String sealed = prefs.getString("refresh", null);
        forget();
        if (sealed == null) {
            return;
        }
        io.execute(() -> {
            String refresh = open(sealed);
            if (refresh == null) {
                return;
            }
            try {
                postForm(BuildFlags.GOOGLE_REVOKE_URL, "token=" + enc(refresh));
            } catch (Exception e) {
                Log.w(TAG, "revoke failed (already signed out on this phone): " + e);
            }
        });
    }

    private synchronized void forget() {
        access = null;
        accessExp = 0;
        prefs.edit().clear().apply();
    }

    // ------------------------------------------------------------------ helpers
    private static JSONObject postForm(String url, String body) throws IOException, JSONException {
        HttpURLConnection c = (HttpURLConnection) new URL(url).openConnection();
        try {
            c.setConnectTimeout(15000);
            c.setReadTimeout(20000);
            c.setRequestMethod("POST");
            c.setDoOutput(true);
            c.setRequestProperty("Content-Type", "application/x-www-form-urlencoded");
            c.setRequestProperty("Accept", "application/json");
            byte[] b = body.getBytes(StandardCharsets.UTF_8);
            c.setFixedLengthStreamingMode(b.length);
            try (OutputStream o = c.getOutputStream()) {
                o.write(b);
            }
            int code = c.getResponseCode();
            InputStream in = code >= 400 ? c.getErrorStream() : c.getInputStream();
            String text = in == null ? "" : read(in);
            if (text.isEmpty()) {
                return code >= 400 ? new JSONObject().put("error", "http_" + code) : new JSONObject();
            }
            try {
                return new JSONObject(text);
            } catch (JSONException e) {
                return new JSONObject().put("error", "http_" + code);
            }
        } finally {
            c.disconnect();
        }
    }

    private static String read(InputStream in) throws IOException {
        try (InputStream i = in) {
            ByteArrayOutputStream bo = new ByteArrayOutputStream();
            byte[] buf = new byte[8192];
            int n;
            while ((n = i.read(buf)) > 0) {
                bo.write(buf, 0, n);
            }
            return new String(bo.toByteArray(), StandardCharsets.UTF_8);
        }
    }

    /** The account details inside the ID token (it came straight from Google over HTTPS). */
    private static JSONObject idToken(String jwt) {
        String[] p = jwt.split("\\.");
        if (p.length < 2) {
            return null;
        }
        try {
            byte[] raw = Base64.decode(p[1], Base64.URL_SAFE | Base64.NO_PADDING | Base64.NO_WRAP);
            return new JSONObject(new String(raw, StandardCharsets.UTF_8));
        } catch (Exception e) {
            return null;
        }
    }

    private static Map<String, String> parseQuery(String q) {
        Map<String, String> m = new HashMap<>();
        for (String kv : q.split("&")) {
            if (kv.isEmpty()) {
                continue;
            }
            int i = kv.indexOf('=');
            try {
                String k = URLDecoder.decode(i >= 0 ? kv.substring(0, i) : kv, "UTF-8");
                String v = i >= 0 ? URLDecoder.decode(kv.substring(i + 1), "UTF-8") : "";
                m.put(k, v);
            } catch (Exception ignored) {
            }
        }
        return m;
    }

    static JSONObject fail(String code, String msg) {
        try {
            return new JSONObject().put("ok", false).put("code", code).put("error", msg);
        } catch (JSONException e) {
            return new JSONObject();
        }
    }

    private String random(int bytes) {
        byte[] b = new byte[bytes];
        rng.nextBytes(b);
        return b64url(b);
    }

    private static String b64url(byte[] b) {
        return Base64.encodeToString(b, Base64.URL_SAFE | Base64.NO_PADDING | Base64.NO_WRAP);
    }

    private static byte[] sha256(byte[] b) {
        try {
            return MessageDigest.getInstance("SHA-256").digest(b);
        } catch (Exception e) {
            throw new IllegalStateException(e);
        }
    }

    private static String enc(String s) {
        try {
            return URLEncoder.encode(s, "UTF-8");
        } catch (Exception e) {
            return s;
        }
    }

    // refresh token at rest: AES-GCM with a key that never leaves the Android Keystore
    private static String seal(String plain) {
        try {
            Cipher c = Cipher.getInstance("AES/GCM/NoPadding");
            c.init(Cipher.ENCRYPT_MODE, key());
            byte[] ct = c.doFinal(plain.getBytes(StandardCharsets.UTF_8));
            return "k1:" + b64url(c.getIV()) + ":" + b64url(ct);
        } catch (Exception e) {
            Log.w(TAG, "keystore unavailable, keeping the token in app-private storage: " + e);
            return "p1:" + plain;
        }
    }

    private static String open(String sealed) {
        try {
            if (sealed.startsWith("p1:")) {
                return sealed.substring(3);
            }
            String[] p = sealed.split(":");
            if (p.length != 3 || !"k1".equals(p[0])) {
                return null;
            }
            Cipher c = Cipher.getInstance("AES/GCM/NoPadding");
            byte[] iv = Base64.decode(p[1], Base64.URL_SAFE | Base64.NO_PADDING | Base64.NO_WRAP);
            c.init(Cipher.DECRYPT_MODE, key(), new GCMParameterSpec(128, iv));
            byte[] pt = c.doFinal(Base64.decode(p[2], Base64.URL_SAFE | Base64.NO_PADDING | Base64.NO_WRAP));
            return new String(pt, StandardCharsets.UTF_8);
        } catch (Exception e) {
            Log.w(TAG, "stored Google sign-in could not be read: " + e);
            return null;
        }
    }

    private static SecretKey key() throws Exception {
        KeyStore ks = KeyStore.getInstance("AndroidKeyStore");
        ks.load(null);
        if (ks.containsAlias(KEY_ALIAS)) {
            return ((KeyStore.SecretKeyEntry) ks.getEntry(KEY_ALIAS, null)).getSecretKey();
        }
        KeyGenerator kg = KeyGenerator.getInstance(KeyProperties.KEY_ALGORITHM_AES, "AndroidKeyStore");
        kg.init(new KeyGenParameterSpec.Builder(KEY_ALIAS, KeyProperties.PURPOSE_ENCRYPT | KeyProperties.PURPOSE_DECRYPT)
                .setBlockModes(KeyProperties.BLOCK_MODE_GCM)
                .setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_NONE)
                .setKeySize(256)
                .build());
        return kg.generateKey();
    }
}
