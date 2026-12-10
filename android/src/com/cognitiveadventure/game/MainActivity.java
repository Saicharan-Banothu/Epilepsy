package com.cognitiveadventure.game;

import android.annotation.SuppressLint;
import android.app.Activity;
import android.content.ActivityNotFoundException;
import android.content.ContentResolver;
import android.content.ContentValues;
import android.content.Intent;
import android.graphics.Color;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.Environment;
import android.provider.MediaStore;
import android.speech.tts.TextToSpeech;
import android.util.Base64;
import android.util.Log;
import android.view.View;
import android.view.Window;
import android.view.WindowManager;
import android.webkit.ConsoleMessage;
import android.webkit.JavascriptInterface;
import android.webkit.JsPromptResult;
import android.webkit.JsResult;
import android.webkit.RenderProcessGoneDetail;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceRequest;
import android.webkit.WebResourceResponse;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.Toast;

import org.json.JSONObject;

import java.io.ByteArrayInputStream;
import java.io.File;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.nio.charset.StandardCharsets;
import java.util.HashMap;
import java.util.Locale;
import java.util.Map;

/**
 * Cognitive Adventure for Android.
 *
 * The game (Python + pygame compiled to WebAssembly, the same code as the web version) and its
 * whole runtime are packed inside this APK under assets/site/ and served to the WebView from a
 * private address (https://appassets.androidplatform.net/...), so the game runs completely offline.
 *
 * Native helpers available to the game (see cognitive_adventure/ca/host.py):
 *   AndroidApp   - exit(), toast(), version()
 *   AndroidTTS   - speak(text), stop(): questions read aloud with the phone's voice
 *   AndroidFiles - save(name, text, mime): research CSV / reports into Downloads/CognitiveAdventure
 *   AndroidCloud - Google sign-in for the backup in the parent's own Google Drive (GoogleAccount):
 *                  available(), account(), signIn(id), token(id, force), signOut(); results come
 *                  back through window.caCloud.fromNative(kind, id, json)
 * The Back button is passed to the game (window.ca_back), and sound is paused while the app is in
 * the background (window.caAudio, defined in the page template).
 */
public class MainActivity extends Activity {
    static final String TAG = "CognitiveAdventure";
    static final String HOST = "appassets.androidplatform.net";
    static final String START = "https://" + HOST + "/index.html";
    static final String RUNTIME_CDN = "pygame-web.github.io";

    private WebView web;
    private GoogleAccount google;
    private TextToSpeech tts;
    private volatile boolean ttsReady = false;
    private volatile String ttsPending = null;   // a line asked for before the voice was ready

    @Override
    protected void onCreate(Bundle state) {
        super.onCreate(state);
        requestWindowFeature(Window.FEATURE_NO_TITLE);
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON
                | WindowManager.LayoutParams.FLAG_FULLSCREEN);
        if (Build.VERSION.SDK_INT >= 28) {
            WindowManager.LayoutParams lp = getWindow().getAttributes();
            lp.layoutInDisplayCutoutMode = WindowManager.LayoutParams.LAYOUT_IN_DISPLAY_CUTOUT_MODE_SHORT_EDGES;
            getWindow().setAttributes(lp);
        }
        WebView.setWebContentsDebuggingEnabled(BuildFlags.DEBUGGABLE);
        google = new GoogleAccount(this);
        web = createWebView();
        setContentView(web);
        hideSystemUi();
        tts = new TextToSpeech(this, status -> {
            if (status != TextToSpeech.SUCCESS || tts == null) {
                Log.w(TAG, "text-to-speech not available: " + status);
                return;
            }
            Locale[] prefs = {new Locale("en", "IN"), Locale.UK, Locale.US, Locale.ENGLISH};
            for (Locale l : prefs) {
                try {
                    if (tts.isLanguageAvailable(l) >= TextToSpeech.LANG_AVAILABLE) {
                        tts.setLanguage(l);
                        break;
                    }
                } catch (Exception e) {
                    Log.w(TAG, "tts language " + l + ": " + e);
                }
            }
            tts.setSpeechRate(0.95f);
            tts.setPitch(1.1f);
            ttsReady = true;
            String first = ttsPending;
            ttsPending = null;
            if (first != null) {
                tts.speak(first, TextToSpeech.QUEUE_FLUSH, null, "ca");
            }
        });
        web.loadUrl(START);
    }

    @SuppressLint({"SetJavaScriptEnabled", "AddJavascriptInterface"})
    private WebView createWebView() {
        WebView w = new WebView(this);
        w.setBackgroundColor(Color.rgb(20, 22, 46));
        w.setOverScrollMode(View.OVER_SCROLL_NEVER);
        w.setVerticalScrollBarEnabled(false);
        w.setHorizontalScrollBarEnabled(false);
        w.setLongClickable(false);
        w.setHapticFeedbackEnabled(false);
        w.setOnLongClickListener(v -> true);       // no text-selection / context menu on long press
        WebSettings s = w.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);              // saves live in the WebView's localStorage
        s.setDatabaseEnabled(true);
        s.setMediaPlaybackRequiresUserGesture(false);
        s.setAllowFileAccess(false);
        s.setAllowContentAccess(false);
        s.setSupportZoom(false);
        s.setBuiltInZoomControls(false);
        s.setDisplayZoomControls(false);
        s.setTextZoom(100);
        s.setUseWideViewPort(true);
        s.setLoadWithOverviewMode(true);
        s.setCacheMode(WebSettings.LOAD_NO_CACHE);  // everything comes from the APK anyway
        if (Build.VERSION.SDK_INT >= 26) {
            s.setSafeBrowsingEnabled(false);       // local content only: no look-ups to Google
        }
        if (BuildFlags.TEST_MODE) {
            s.setMixedContentMode(WebSettings.MIXED_CONTENT_ALWAYS_ALLOW);   // test builds: local mock cloud
        }
        w.addJavascriptInterface(new AppBridge(), "AndroidApp");
        w.addJavascriptInterface(new TtsBridge(), "AndroidTTS");
        w.addJavascriptInterface(new FilesBridge(), "AndroidFiles");
        w.addJavascriptInterface(new CloudBridge(), "AndroidCloud");
        w.setWebChromeClient(new WebChromeClient() {
            @Override
            public boolean onConsoleMessage(ConsoleMessage m) {
                Log.i(TAG, m.messageLevel() + " " + m.message() + " [" + m.sourceId() + ":" + m.lineNumber() + "]");
                return true;
            }

            // a page pop-up (alert/confirm/prompt) would freeze the game behind a dialog a child
            // cannot answer: the game never needs one, so they are logged and dismissed
            @Override
            public boolean onJsAlert(WebView view, String url, String message, JsResult result) {
                Log.w(TAG, "page alert suppressed: " + message);
                result.confirm();
                return true;
            }

            @Override
            public boolean onJsConfirm(WebView view, String url, String message, JsResult result) {
                Log.w(TAG, "page confirm suppressed: " + message);
                result.cancel();
                return true;
            }

            @Override
            public boolean onJsPrompt(WebView view, String url, String message, String def, JsPromptResult result) {
                Log.w(TAG, "page prompt suppressed: " + message);
                result.cancel();
                return true;
            }
        });
        w.setWebViewClient(new WebViewClient() {
            @Override
            public WebResourceResponse shouldInterceptRequest(WebView view, WebResourceRequest req) {
                return serve(req.getUrl());
            }

            @Override
            public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest req) {
                Uri u = req.getUrl();
                if (HOST.equals(u.getHost())) {
                    return false;
                }
                try {
                    startActivity(new Intent(Intent.ACTION_VIEW, u));   // external links: the phone's browser
                } catch (Exception e) {
                    Log.w(TAG, "cannot open " + u);
                }
                return true;
            }

            @Override
            public boolean onRenderProcessGone(WebView view, RenderProcessGoneDetail detail) {
                // the browser engine stopped (e.g. the phone ran out of memory): start a fresh view;
                // progress is safe because the game saves continuously
                Log.e(TAG, "WebView renderer gone - restarting the game view");
                if (view == web) {
                    web = createWebView();
                    setContentView(web);
                    web.loadUrl(START);
                }
                view.destroy();
                return true;
            }
        });
        return w;
    }

    // ------------------------------------------------------------------ serving the packed game
    private WebResourceResponse serve(Uri u) {
        if (u == null || !"https".equals(u.getScheme())) {
            return null;
        }
        String path = u.getPath();
        // the Python runtime also asks for a few files at the pygame-web CDN's fixed address (its
        // package index): those are packed in the APK too, so the game never needs the internet
        boolean runtimeCdn = RUNTIME_CDN.equals(u.getHost()) && path != null && path.startsWith("/cdn/");
        if (!HOST.equals(u.getHost()) && !runtimeCdn) {
            return null;    // not ours (e.g. the optional cloud backup): normal network
        }
        if (path == null || path.isEmpty() || path.equals("/")) {
            path = "/index.html";
        }
        while (path.contains("//")) {
            path = path.replace("//", "/");
        }
        if (path.contains("..")) {
            return notFound();
        }
        try {
            InputStream in = getAssets().open("site" + path);
            Map<String, String> headers = new HashMap<>();
            headers.put("Access-Control-Allow-Origin", "*");
            headers.put("Cache-Control", "no-cache");
            String mime = mimeOf(path);
            String enc = (mime.startsWith("text/") || mime.endsWith("javascript") || mime.endsWith("json")) ? "utf-8" : null;
            return new WebResourceResponse(mime, enc, 200, "OK", headers, in);
        } catch (IOException e) {
            Log.w(TAG, "not in the APK: " + path);
            return notFound();
        }
    }

    private static WebResourceResponse notFound() {
        return new WebResourceResponse("text/plain", "utf-8", 404, "Not Found", new HashMap<>(),
                new ByteArrayInputStream(new byte[0]));
    }

    static String mimeOf(String path) {
        String p = path.toLowerCase(Locale.ROOT);
        if (p.endsWith(".html")) return "text/html";
        if (p.endsWith(".js") || p.endsWith(".mjs")) return "text/javascript";
        if (p.endsWith(".css")) return "text/css";
        if (p.endsWith(".json")) return "application/json";
        if (p.endsWith(".wasm")) return "application/wasm";
        if (p.endsWith(".png")) return "image/png";
        if (p.endsWith(".ogg")) return "audio/ogg";
        if (p.endsWith(".py") || p.endsWith(".txt")) return "text/plain";
        if (p.endsWith(".gz")) return "application/gzip";
        return "application/octet-stream";
    }

    // ------------------------------------------------------------------ native helpers for the game
    class AppBridge {
        @JavascriptInterface
        public String version() {
            return BuildFlags.VERSION;
        }

        @JavascriptInterface
        public void exit() {
            runOnUiThread(MainActivity.this::finish);
        }

        @JavascriptInterface
        public void toast(String msg) {
            runOnUiThread(() -> Toast.makeText(MainActivity.this, msg, Toast.LENGTH_SHORT).show());
        }
    }

    class TtsBridge {
        @JavascriptInterface
        public void speak(String text) {
            if (text == null || text.isEmpty()) {
                return;
            }
            if (ttsReady) {
                tts.speak(text, TextToSpeech.QUEUE_FLUSH, null, "ca");
            } else {
                ttsPending = text;      // the voice engine is still starting: say it when ready
            }
        }

        @JavascriptInterface
        public void stop() {
            ttsPending = null;
            if (ttsReady) {
                tts.stop();
            }
        }

        @JavascriptInterface
        public boolean ready() {
            return ttsReady;
        }
    }

    class CloudBridge {
        @JavascriptInterface
        public boolean available() {
            return google.configured();
        }

        /** The signed-in parent as JSON ({uid, email, name}), or "" when nobody is signed in. */
        @JavascriptInterface
        public String account() {
            JSONObject a = google.account();
            return a == null ? "" : a.toString();
        }

        @JavascriptInterface
        public void signIn(final String id) {
            runOnUiThread(() -> google.signIn(r -> cloudReply("auth", id, r)));
        }

        @JavascriptInterface
        public void token(final String id, final boolean force) {
            google.token(force, r -> cloudReply("token", id, r));
        }

        @JavascriptInterface
        public void signOut() {
            google.signOut();
        }

        /** Test builds only: base address of the local mock Google server ("" in real builds). */
        @JavascriptInterface
        public String testBase() {
            return BuildFlags.GOOGLE_TEST_BASE;
        }
    }

    private void cloudReply(String kind, String id, JSONObject r) {
        String js = "window.caCloud&&window.caCloud.fromNative(" + JSONObject.quote(kind) + ","
                + JSONObject.quote(id == null ? "" : id) + "," + JSONObject.quote(r.toString()) + ")";
        runOnUiThread(() -> {
            if (web != null) {
                web.evaluateJavascript(js, null);
            }
        });
    }

    class FilesBridge {
        /** Saves a report/CSV so a parent or therapist can share it; returns where it went. */
        @JavascriptInterface
        public String save(String name, String text, String mime) {
            byte[] data = (text == null ? "" : text).getBytes(StandardCharsets.UTF_8);
            return write(name, data, mime, false);
        }

        /** Binary files (PDF reports) arrive as base64; optionally opened in the phone's viewer. */
        @JavascriptInterface
        public String saveBase64(String name, String b64, String mime, boolean open) {
            byte[] data;
            try {
                data = Base64.decode(b64 == null ? "" : b64, Base64.DEFAULT);
            } catch (IllegalArgumentException e) {
                return "ERROR: the file was damaged";
            }
            return write(name, data, mime, open);
        }

        private String write(String name, byte[] data, String mime, boolean open) {
            String safe = name == null ? "export.txt" : name.replaceAll("[^A-Za-z0-9._-]", "_");
            Uri opened = null;
            try {
                String where;
                if (Build.VERSION.SDK_INT >= 29) {
                    ContentResolver cr = getContentResolver();
                    ContentValues v = new ContentValues();
                    v.put(MediaStore.MediaColumns.DISPLAY_NAME, safe);
                    v.put(MediaStore.MediaColumns.MIME_TYPE, mime == null ? "text/plain" : mime);
                    v.put(MediaStore.MediaColumns.RELATIVE_PATH, Environment.DIRECTORY_DOWNLOADS + "/CognitiveAdventure");
                    Uri uri = cr.insert(MediaStore.Downloads.EXTERNAL_CONTENT_URI, v);
                    if (uri == null) {
                        throw new IOException("could not create the file");
                    }
                    try (OutputStream o = cr.openOutputStream(uri)) {
                        if (o == null) {
                            throw new IOException("could not open the file");
                        }
                        o.write(data);
                    }
                    where = "Downloads/CognitiveAdventure/" + safe;
                    opened = uri;
                } else {
                    File dir = new File(getExternalFilesDir(Environment.DIRECTORY_DOWNLOADS), "CognitiveAdventure");
                    if (!dir.isDirectory() && !dir.mkdirs()) {
                        throw new IOException("could not create " + dir);
                    }
                    File f = new File(dir, safe);
                    try (FileOutputStream o = new FileOutputStream(f)) {
                        o.write(data);
                    }
                    where = f.getAbsolutePath();
                }
                final String msg = "Saved to " + where;
                final Uri view = open ? opened : null;
                final String type = mime == null ? "application/octet-stream" : mime;
                runOnUiThread(() -> {
                    Toast.makeText(MainActivity.this, msg, Toast.LENGTH_LONG).show();
                    if (view != null) {
                        try {
                            Intent it = new Intent(Intent.ACTION_VIEW);
                            it.setDataAndType(view, type);
                            it.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION | Intent.FLAG_ACTIVITY_NEW_TASK);
                            startActivity(it);
                        } catch (ActivityNotFoundException e) {
                            Toast.makeText(MainActivity.this, "Install a PDF reader app to open the report",
                                    Toast.LENGTH_LONG).show();
                        }
                    }
                });
                return where;
            } catch (Exception e) {
                Log.e(TAG, "export failed", e);
                return "ERROR: " + e.getMessage();
            }
        }
    }

    // ------------------------------------------------------------------ lifecycle
    @SuppressWarnings("deprecation")
    private void hideSystemUi() {
        getWindow().getDecorView().setSystemUiVisibility(
                View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY
                        | View.SYSTEM_UI_FLAG_FULLSCREEN
                        | View.SYSTEM_UI_FLAG_HIDE_NAVIGATION
                        | View.SYSTEM_UI_FLAG_LAYOUT_STABLE
                        | View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION
                        | View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN);
    }

    @Override
    public void onWindowFocusChanged(boolean hasFocus) {
        super.onWindowFocusChanged(hasFocus);
        if (hasFocus) {
            hideSystemUi();
        }
    }

    @Override
    protected void onPause() {
        if (web != null) {
            web.evaluateJavascript("window.caAudio&&window.caAudio(false);window.ca_paused=1;", null);
            web.onPause();
            web.pauseTimers();
        }
        if (ttsReady) {
            tts.stop();
        }
        super.onPause();
    }

    @Override
    protected void onResume() {
        super.onResume();
        if (web != null) {
            web.resumeTimers();
            web.onResume();
            final String wake = "window.ca_paused=0;window.caAudio&&window.caAudio(true);";
            web.evaluateJavascript(wake, null);
            // once more when the page is surely visible again (a busy phone can be slow to resume)
            web.postDelayed(() -> {
                if (web != null) {
                    web.evaluateJavascript(wake, null);
                }
            }, 900);
        }
        if (google != null) {
            google.onResumed();          // back from the Google sign-in page
        }
        hideSystemUi();
    }

    @Override
    protected void onNewIntent(Intent intent) {
        // "Back to the game" from the page shown after Google sign-in (cognitiveadventure://signin):
        // this single game screen simply comes back to the front
        super.onNewIntent(intent);
        setIntent(intent);
    }

    @Override
    @SuppressWarnings("deprecation")
    public void onBackPressed() {
        // the game decides what Back means (close a window, pause, go back a screen, or exit)
        if (web != null) {
            web.evaluateJavascript("window.ca_back=(window.ca_back||0)+1;", null);
        } else {
            super.onBackPressed();
        }
    }

    @Override
    protected void onDestroy() {
        if (tts != null) {
            tts.shutdown();
            tts = null;
        }
        if (web != null) {
            web.destroy();
            web = null;
        }
        super.onDestroy();
    }
}
