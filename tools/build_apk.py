"""Build the Android APK of Cognitive Adventure.

The APK is a full-screen Android app that runs the same game as the web build, completely OFFLINE:
the pygbag web build (game archive + page) and the Python/pygame WebAssembly runtime are packed
inside the APK and served to a WebView from a private virtual address
(https://appassets.androidplatform.net/...). Native Android helpers are exposed to the game:
text-to-speech (questions read aloud), the back button, saving reports to Downloads, pausing sound
when the app goes to the background, landscape full screen with the screen kept on.

No Gradle needed - uses the Android SDK build tools directly (aapt2, javac, d8, zipalign, apksigner).

Run:   .venv\\Scripts\\python.exe tools\\build_apk.py            (full build)
       .venv\\Scripts\\python.exe tools\\build_apk.py --fetch   (only download the runtime)

Output: dist/CognitiveAdventure-<version>.apk  (also copied next to the web build so phones on the
same Wi-Fi can download it from serve_web.py)

Test build:  ... build_apk.py --debug --google-test http://10.0.2.2:8765
       Google sign-in and Drive go to the local mock server (tools/mock_google.py) - for automated
       tests on the emulator only; never give that APK to anyone.

Google sign-in (backup in the parent's own Google Drive): save the OAuth client file downloaded from
Google Cloud ("Desktop app" client, see SETUP_CLOUD.md) as google_oauth_client.json in the project
folder, or fill "google" in cognitive_adventure/cloud_config.json. Without it the APK works fully
offline and Parents > Account says that cloud backup is not set up.

KEEP android/keystore/ SAFE: every future update must be signed with the same key, otherwise
phones refuse the update and the game must be uninstalled first (which deletes children's progress
on that phone).
"""
import json
import os
import re
import secrets
import shutil
import stat
import subprocess
import sys
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GAME = ROOT / "cognitive_adventure"
ANDROID = ROOT / "android"
# temporary build files live outside the project: the project folder is synced by OneDrive, which
# locks freshly created folders (and would upload ~60 MB of build output)
WORK = Path(os.environ.get("LOCALAPPDATA") or os.path.expanduser("~")) / "CognitiveAdventure-build"
OUT = WORK / "build"
CACHE = WORK / "runtime_cache"
KEYDIR = ANDROID / "keystore"          # durable: the signing key must survive (backed up by OneDrive)
DIST = ROOT / "dist"
PY = sys.executable

PACKAGE = "com.cognitiveadventure.game"
HOST = "appassets.androidplatform.net"
PYGBAG = "0.9.3"
CDN = "https://pygame-web.github.io/cdn/"
MIN_SDK, TARGET_SDK = 24, 34
# every runtime file the game loads (recorded from a full play session of the web build)
RUNTIME = [f"{PYGBAG}/pythons.js", f"{PYGBAG}/empty.html", f"{PYGBAG}/empty.ogg", f"{PYGBAG}/cpythonrc.py",
           f"{PYGBAG}/cpython312/main.js", f"{PYGBAG}/cpython312/main.data", f"{PYGBAG}/cpython312/main.wasm",
           "vtx.js", "vt/xterm.css", "vt/xterm.js", "vt/xterm-addon-image.js", f"index-{PYGBAG}-cp312.json"]


def short(p):
    """8.3 short path on Windows (the Android tools break on spaces, e.g. in 'sai charan')."""
    p = str(p)
    if os.name == "nt" and " " in p:
        import ctypes
        buf = ctypes.create_unicode_buffer(1024)
        if ctypes.windll.kernel32.GetShortPathNameW(p, buf, 1024):
            return buf.value
    return p


def run(cmd, **kw):
    cmd = [str(c) for c in cmd]
    shown = []
    for i, c in enumerate(cmd):
        if i and cmd[i - 1] in ("-storepass", "-keypass"):
            c = "***"
        elif c.startswith("pass:"):
            c = "pass:***"
        shown.append(os.path.basename(c) if i == 0 else c)
    print("  $", " ".join(shown)[:220])
    r = subprocess.run(cmd, capture_output=True, text=True, **kw)
    if r.returncode != 0:
        print(r.stdout[-3000:])
        print(r.stderr[-3000:])
        raise SystemExit(f"FAILED: {cmd[0]}")
    return r.stdout


# ----------------------------------------------------------------------------- tools
def find_tools():
    sdk = Path(os.environ.get("ANDROID_HOME") or os.environ.get("ANDROID_SDK_ROOT")
               or Path(os.environ.get("LOCALAPPDATA", "")) / "Android" / "Sdk")
    if not sdk.is_dir():
        raise SystemExit("Android SDK not found (set ANDROID_HOME)")
    bts = sorted((p for p in (sdk / "build-tools").iterdir() if p.is_dir()),
                 key=lambda p: [int(x) for x in re.findall(r"\d+", p.name)])
    bt = bts[-1]
    plats = sorted((p for p in (sdk / "platforms").iterdir() if (p / "android.jar").is_file()),
                   key=lambda p: int(re.sub(r"\D", "", p.name) or 0))
    jar = plats[-1] / "android.jar"
    jdk = Path(os.environ.get("JAVA_HOME", ""))
    javac = jdk / "bin" / ("javac.exe" if os.name == "nt" else "javac")
    if not javac.is_file():
        found = shutil.which("javac")
        if not found:
            raise SystemExit("JDK not found (set JAVA_HOME)")
        javac = Path(found)
        jdk = javac.parent.parent
    ext = ".exe" if os.name == "nt" else ""
    bat = ".bat" if os.name == "nt" else ""
    t = {"sdk": sdk, "aapt2": bt / f"aapt2{ext}", "zipalign": bt / f"zipalign{ext}", "d8": bt / f"d8{bat}",
         "apksigner": bt / f"apksigner{bat}", "jar": jar, "javac": javac, "keytool": jdk / "bin" / f"keytool{ext}",
         "jdk": jdk}
    print(f"  build-tools {bt.name}, platform {plats[-1].name}, JDK {jdk.name}")
    return t


# ----------------------------------------------------------------------------- runtime (offline)
def fetch(rel):
    dst = CACHE / "cdn" / rel
    if dst.is_file() and dst.stat().st_size > 0:
        return dst
    dst.parent.mkdir(parents=True, exist_ok=True)
    url = CDN + rel
    print("  downloading", url)
    req = urllib.request.Request(url, headers={"User-Agent": "build-script"})
    with urllib.request.urlopen(req, timeout=120) as r:
        data = r.read()
    if not data:
        raise SystemExit(f"empty download: {url}")
    tmp = dst.with_suffix(dst.suffix + ".part")
    tmp.write_bytes(data)
    tmp.replace(dst)
    return dst


def fetch_runtime():
    for rel in RUNTIME:
        fetch(rel)
    # the package index tells the runtime which pygame-ce wheel to load ("<abi>"/"<api>" are filled
    # in by the runtime exactly as below): mirror exactly that one
    idx = json.loads((CACHE / "cdn" / f"index-{PYGBAG}-cp312.json").read_text(encoding="utf-8"))
    entry = idx.get("pygame")
    if not entry:
        raise SystemExit("pygame wheel not listed in the package index")
    wheel = entry.replace("<abi>", "cp312").replace("<api>", "wasm32_bi_emscripten")
    fetch(wheel)
    return wheel


# ----------------------------------------------------------------------------- icons
DENSITIES = {"mdpi": 1.0, "hdpi": 1.5, "xhdpi": 2.0, "xxhdpi": 3.0, "xxxhdpi": 4.0}


def make_icons():
    """Launcher icons from the game icon: legacy PNGs + adaptive (gradient background + character)."""
    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    import pygame
    pygame.init()
    src = pygame.image.load(str(GAME / "assets" / "icon.png"))
    top = src.get_at((src.get_width() // 2, 6))
    bot = src.get_at((src.get_width() // 2, src.get_height() - 7))
    for name, k in DENSITIES.items():
        d = ANDROID / "res" / f"mipmap-{name}"
        d.mkdir(parents=True, exist_ok=True)
        n = int(48 * k)
        pygame.image.save(pygame.transform.smoothscale(src, (n, n)), str(d / "ic_launcher.png"))
        a = int(108 * k)
        bg = pygame.Surface((a, a))
        for y in range(a):
            t = y / max(1, a - 1)
            col = [int(top[i] + (bot[i] - top[i]) * t) for i in range(3)]
            pygame.draw.line(bg, col, (0, y), (a, y))
        pygame.image.save(bg, str(d / "ic_launcher_background.png"))
        fg = pygame.Surface((a, a), pygame.SRCALPHA)
        s = int(a * 0.78)          # the character stays inside round and squircle launcher masks
        img = pygame.transform.smoothscale(src, (s, s))
        fg.blit(img, ((a - s) // 2, (a - s) // 2))
        pygame.image.save(fg, str(d / "ic_launcher_foreground.png"))
    pygame.quit()


# ----------------------------------------------------------------------------- the game, offline
def game_version():
    m = re.search(r'VERSION\s*=\s*"([^"]+)"', (GAME / "ca" / "__init__.py").read_text(encoding="utf-8"))
    return m.group(1) if m else "1.0.0"


def _writable(func, path, _exc):
    """rmtree helper: OneDrive marks folders read-only (and copies keep that flag) - clear it, retry."""
    os.chmod(path, stat.S_IWRITE | stat.S_IREAD | stat.S_IEXEC)
    func(path)


def remove_tree(path):
    if Path(path).exists():
        shutil.rmtree(path, onexc=_writable)


def restore_dir(src, dst):
    """Replace dst's contents with src's (dst itself may be in use by the running web server)."""
    dst.mkdir(parents=True, exist_ok=True)
    for p in sorted(dst.rglob("*"), key=lambda q: -len(q.parts)):
        os.chmod(p, stat.S_IWRITE | stat.S_IREAD | stat.S_IEXEC)
        if p.is_file() or p.is_symlink():
            p.unlink()
        elif p.is_dir():
            try:
                p.rmdir()
            except OSError:
                pass
    shutil.copytree(src, dst, dirs_exist_ok=True)


def build_site():
    """pygbag build pointed at the in-app address, plus the runtime mirror -> OUT/assets/site."""
    web = GAME / "build" / "web"
    backup = OUT / "web_backup"
    remove_tree(backup)
    if web.exists():
        shutil.copytree(web, backup)
    try:
        run([PY, "-m", "pygbag", "--build", "--title", "Cognitive Adventure", "--template", "web_template.tmpl",
             "--icon", "cognitive_adventure/favicon.png", "--cdn", f"https://{HOST}/cdn/{PYGBAG}/",
             "--ume_block", "0", "cognitive_adventure"], cwd=str(ROOT))
        site = OUT / "assets" / "site"
        remove_tree(site)
        site.mkdir(parents=True)
        for f in ("index.html", "cognitive_adventure.tar.gz", "favicon.png"):
            shutil.copy2(web / f, site / f)
    finally:
        # put the normal web build (served by serve_web.py) back exactly as it was; only the files
        # are replaced - the folder itself may be in use by the running web server
        if backup.exists():
            restore_dir(backup, web)
            remove_tree(backup)
    html = (site / "index.html").read_text(encoding="utf-8")
    if f"https://{HOST}/cdn/{PYGBAG}/pythons.js" not in html:
        raise SystemExit("index.html does not point at the in-app runtime")
    shutil.copytree(CACHE / "cdn", site / "cdn")
    # wheels are downloaded from the index's "-CDN-" address: keep that inside the app too
    idx_file = site / "cdn" / f"index-{PYGBAG}-cp312.json"
    idx = json.loads(idx_file.read_text(encoding="utf-8"))
    idx["-CDN-"] = f"https://{HOST}/cdn/"
    idx_file.write_text(json.dumps(idx, indent=4), encoding="utf-8")
    total = sum(f.stat().st_size for f in site.rglob("*") if f.is_file())
    print(f"  offline site: {total / 1e6:.1f} MB")
    return site


# ----------------------------------------------------------------------------- compile + package + sign
def keystore(t):
    KEYDIR.mkdir(parents=True, exist_ok=True)
    ks = KEYDIR / "cognitive-adventure.jks"
    props = KEYDIR / "keystore.properties"
    if ks.is_file() and props.is_file():
        pw = dict(line.split("=", 1) for line in props.read_text().splitlines() if "=" in line)["password"]
        return ks, pw
    pw = secrets.token_urlsafe(18)
    run([t["keytool"], "-genkeypair", "-keystore", short(ks), "-storetype", "PKCS12", "-alias", "cognitiveadventure",
         "-keyalg", "RSA", "-keysize", "2048", "-validity", "10000", "-storepass", pw, "-keypass", pw,
         "-dname", "CN=Cognitive Adventure, O=Cognitive Adventure"])
    props.write_text(f"password={pw}\nalias=cognitiveadventure\n"
                     "# KEEP THIS FOLDER SAFE AND PRIVATE: every update of the app must be signed with this key\n")
    return ks, pw


GOOGLE = {"auth": "https://accounts.google.com/o/oauth2/v2/auth", "token": "https://oauth2.googleapis.com/token",
          "revoke": "https://oauth2.googleapis.com/revoke"}


def google_client():
    """(client_id, client_secret) of the "Desktop app" OAuth client, or ("", "")."""
    f = ROOT / "google_oauth_client.json"
    if f.is_file():
        try:
            d = json.loads(f.read_text(encoding="utf-8"))
            d = d.get("installed") or d.get("web") or d
            if d.get("client_id"):
                return d["client_id"], d.get("client_secret", "")
        except (OSError, ValueError) as e:
            raise SystemExit(f"google_oauth_client.json could not be read: {e}")
    try:
        cfg = json.loads((GAME / "cloud_config.json").read_text(encoding="utf-8"))
        g = cfg.get("google") or {}
        return g.get("desktop_client_id", ""), g.get("desktop_client_secret", "")
    except (OSError, ValueError):
        return "", ""


def sync_google_config():
    """The downloaded client file also switches on Google sign-in for the desktop game (same client)."""
    f = ROOT / "google_oauth_client.json"
    if not f.is_file():
        return
    cid, secret = google_client()
    path = GAME / "cloud_config.json"
    try:
        cfg = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        cfg = {}
    g = cfg.setdefault("google", {})
    if g.get("desktop_client_id") != cid or g.get("desktop_client_secret") != secret:
        g["desktop_client_id"], g["desktop_client_secret"] = cid, secret
        if cfg.get("backend") in (None, "mock", "off"):
            cfg["backend"] = "gdrive"
        path.write_text(json.dumps(cfg, indent=2), encoding="utf-8")
        print("  cloud_config.json: Google client filled in from google_oauth_client.json")


def jstr(s):
    return json.dumps(str(s))


def build_apk(debug=False, google_test=None):
    t = find_tools()
    ver = game_version()
    major, minor, patch = (list(map(int, re.findall(r"\d+", ver))) + [0, 0, 0])[:3]
    code = major * 10000 + minor * 100 + patch
    print(f"Cognitive Adventure {ver} (versionCode {code}){' DEBUG' if debug else ''}")
    if not google_test:
        sync_google_config()
    print("1/6 runtime"), fetch_runtime()
    print("2/6 icons"), make_icons()
    print("3/6 game (pygbag build for the app)"), build_site()
    print("4/6 resources + code")
    gen, classes, dexdir = OUT / "gen", OUT / "classes", OUT / "dex"
    for d in (gen, classes, dexdir):
        remove_tree(d)
        d.mkdir(parents=True)
    flags = gen / "com" / "cognitiveadventure" / "game" / "BuildFlags.java"
    flags.parent.mkdir(parents=True, exist_ok=True)
    if google_test:
        cid, secret = "test-client.apps.googleusercontent.com", "test-secret"
        urls = {"auth": google_test + "/o/oauth2/v2/auth", "token": google_test + "/token",
                "revoke": google_test + "/revoke"}
    else:
        cid, secret = google_client()
        urls = GOOGLE
    print("  Google sign-in:", ("TEST SERVER " + google_test) if google_test else
          ("configured (" + cid.split("-")[0] + "-...)" if cid else "not configured (cloud backup off)"))
    flags.write_text("package com.cognitiveadventure.game;\n\nfinal class BuildFlags {\n"
                     f'    static final String VERSION = "{ver}";\n'
                     f"    static final boolean DEBUGGABLE = {'true' if debug else 'false'};\n"
                     f"    static final boolean TEST_MODE = {'true' if google_test else 'false'};\n"
                     f"    static final String GOOGLE_TEST_BASE = {jstr(google_test or '')};\n"
                     f"    static final String GOOGLE_CLIENT_ID = {jstr(cid)};\n"
                     f"    static final String GOOGLE_CLIENT_SECRET = {jstr(secret)};\n"
                     f"    static final String GOOGLE_AUTH_URL = {jstr(urls['auth'])};\n"
                     f"    static final String GOOGLE_TOKEN_URL = {jstr(urls['token'])};\n"
                     f"    static final String GOOGLE_REVOKE_URL = {jstr(urls['revoke'])};\n}}\n", encoding="utf-8")
    manifest = ANDROID / "AndroidManifest.xml"
    if google_test:
        if not debug:
            raise SystemExit("--google-test is only for --debug builds")
        # the mock server speaks plain http on the build computer (only in this test build)
        manifest = OUT / "AndroidManifest.test.xml"
        manifest.write_text((ANDROID / "AndroidManifest.xml").read_text(encoding="utf-8").replace(
            'android:usesCleartextTraffic="false"', 'android:usesCleartextTraffic="true"'), encoding="utf-8")
    res_zip = OUT / "res.zip"
    run([t["aapt2"], "compile", "--dir", short(ANDROID / "res"), "-o", short(OUT) + os.sep + "res.zip"])
    base = OUT / "base.apk"
    run([t["aapt2"], "link", "-o", short(OUT) + os.sep + "base.apk", "-I", short(t["jar"]),
         "--manifest", short(manifest), "-A", short(OUT / "assets"),
         "--java", short(gen), "--min-sdk-version", str(MIN_SDK), "--target-sdk-version", str(TARGET_SDK),
         "--version-code", str(code), "--version-name", ver, "--auto-add-overlay", "-R", short(res_zip)]
        + (["--debug-mode"] if debug else []))
    # javac is a real .exe (handles spaces) and needs the true ".java" names - no 8.3 short paths here
    srcs = [str(p) for p in (ANDROID / "src").rglob("*.java")] + [str(p) for p in gen.rglob("*.java")]
    run([t["javac"], "--release", "17", "-encoding", "UTF-8", "-nowarn", "-Xlint:-options",
         "-classpath", str(t["jar"]), "-d", str(classes)] + srcs)
    # d8 is a .bat (breaks on spaces) and needs ".class"/".jar" names: give it one jar via a short path
    with zipfile.ZipFile(OUT / "classes.jar", "w") as jar:
        for p in classes.rglob("*.class"):
            jar.write(p, p.relative_to(classes).as_posix())
    run([t["d8"], "--release", "--min-api", str(MIN_SDK), "--lib", short(t["jar"]), "--output", short(dexdir),
         short(OUT) + os.sep + "classes.jar"])
    print("5/6 package")
    unaligned = OUT / "unaligned.apk"
    with zipfile.ZipFile(base) as zin, zipfile.ZipFile(unaligned, "w") as zout:
        for item in zin.infolist():
            zout.writestr(item, zin.read(item.filename))
        zout.write(dexdir / "classes.dex", "classes.dex", compress_type=zipfile.ZIP_DEFLATED)
    aligned = OUT / "aligned.apk"
    run([t["zipalign"], "-p", "-f", "4", short(unaligned), short(OUT) + os.sep + "aligned.apk"])
    print("6/6 sign")
    ks, pw = keystore(t)
    DIST.mkdir(exist_ok=True)
    final = DIST / f"CognitiveAdventure-{ver}{'-debug' if debug else ''}{'-googletest' if google_test else ''}.apk"
    if final.exists():
        final.unlink()
    run([t["apksigner"], "sign", "--ks", short(ks), "--ks-key-alias", "cognitiveadventure", "--ks-pass", f"pass:{pw}",
         "--key-pass", f"pass:{pw}", "--v4-signing-enabled", "false",
         "--out", short(DIST) + os.sep + final.name, short(aligned)])
    print(run([t["apksigner"], "verify", "--verbose", short(final)]).strip().splitlines()[0:4])
    print(run([t["zipalign"], "-c", "-p", "4", short(final)]).strip()[-60:] or "  zipalign ok")
    if not debug and not google_test:
        web = GAME / "build" / "web"
        if web.is_dir():
            shutil.copy2(final, web / "CognitiveAdventure-Android.apk")   # phones can download it from serve_web.py
    print(f"\nAPK: {final}  ({final.stat().st_size / 1e6:.1f} MB)")
    return final


if __name__ == "__main__":
    if "--fetch" in sys.argv:
        print(fetch_runtime())
    else:
        gt = sys.argv[sys.argv.index("--google-test") + 1] if "--google-test" in sys.argv else None
        build_apk(debug="--debug" in sys.argv, google_test=gt)
