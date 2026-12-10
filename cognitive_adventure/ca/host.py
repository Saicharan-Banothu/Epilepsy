"""Host-platform abstraction: desktop (Windows/macOS/Linux) vs. browser (pygbag/WASM,
which is also how the game runs on Android phones and inside the Android APK).

Everything platform-specific lives here: persistence, file export, speech, touch detection.
"""
import json
import os
import sys
import threading

IS_WEB = sys.platform == "emscripten"

_window = None
if IS_WEB:
    try:
        import platform as _pf  # pygbag replaces this module with its JS bridge
        _window = _pf.window
    except Exception:  # pragma: no cover
        _window = None

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "userdata")
EXPORT_DIR = os.path.join(DATA_DIR, "exports")


def _js_eval(code):
    if _window is None:
        return None
    try:
        return _window.eval(code)
    except Exception as e:  # pragma: no cover
        print("JS eval failed:", e)
        return None


def _detect_app():
    """True inside the Android app (the APK injects window.AndroidApp into the page)."""
    if not IS_WEB:
        return False
    try:
        return bool(int(_js_eval("(typeof AndroidApp !== 'undefined') ? 1 : 0") or 0))
    except (TypeError, ValueError):
        return False


IS_APP = _detect_app()


def poll_back():
    """Android Back button presses since the last call (the app counts them in window.ca_back)."""
    if not IS_APP:
        return 0
    try:
        return int(_js_eval("(function(){var n=window.ca_back||0;window.ca_back=0;return n;})()") or 0)
    except (TypeError, ValueError):
        return 0


def exit_app():
    """Close the Android app (progress is saved first by the caller)."""
    if IS_APP:
        _js_eval("try{AndroidApp.exit()}catch(e){}")


# ----------------------------------------------------------------------------- device info
def is_touch_device():
    if IS_WEB:
        r = _js_eval("(('ontouchstart' in window) || navigator.maxTouchPoints > 0) ? 1 : 0")
        try:
            return bool(int(r))
        except Exception:
            return False
    return False


def is_mobile():
    if IS_WEB:
        r = _js_eval("/Android|iPhone|iPad|iPod|Mobile/i.test(navigator.userAgent) ? 1 : 0")
        try:
            return bool(int(r))
        except Exception:
            return False
    return False


# ----------------------------------------------------------------------------- key/value storage
def _desktop_path(key):
    os.makedirs(DATA_DIR, exist_ok=True)
    return os.path.join(DATA_DIR, key)


def read_text(key, default=None):
    if IS_WEB:
        try:
            v = _window.localStorage.getItem("ca_" + key)
            if v is None or str(v) in ("null", "undefined"):
                return default
            return str(v)
        except Exception:
            return default
    p = _desktop_path(key)
    if not os.path.exists(p):
        return default
    try:
        with open(p, "r", encoding="utf-8") as f:
            return f.read()
    except OSError:
        return default


def write_text(key, text):
    if IS_WEB:
        try:
            _window.localStorage.setItem("ca_" + key, text)
            return True
        except Exception as e:
            print("localStorage write failed:", e)
            return False
    p = _desktop_path(key)
    tmp = p + ".tmp"
    try:
        with open(tmp, "w", encoding="utf-8") as f:
            f.write(text)
        os.replace(tmp, p)  # atomic: a crash never leaves a half-written save
        return True
    except OSError as e:
        print("save failed:", e)
        return False


def load_json(key, default=None):
    raw = read_text(key)
    if raw is None:
        return default
    try:
        return json.loads(raw)
    except ValueError:
        # keep the corrupt file for inspection rather than silently losing progress
        write_text(key + ".corrupt", raw)
        return default


def save_json(key, obj):
    return write_text(key, json.dumps(obj, separators=(",", ":")))


def delete_key(key):
    if IS_WEB:
        try:
            _window.localStorage.removeItem("ca_" + key)
        except Exception:
            pass
        return
    p = _desktop_path(key)
    if os.path.exists(p):
        os.remove(p)


# ----------------------------------------------------------------------------- export (reports / csv)
def export_file(filename, text, mime="text/plain"):
    """Desktop: write into userdata/exports and return the path.
    Web: trigger a browser download. Android app: saved into Downloads/CognitiveAdventure."""
    if IS_APP:
        r = _js_eval("AndroidFiles.save(%s,%s,%s)" % (json.dumps(filename), json.dumps(text), json.dumps(mime)))
        r = str(r) if r is not None else "ERROR: the phone did not answer"
        if r.startswith("ERROR"):
            raise OSError(r[6:].strip() or "could not save the file")
        return r
    if IS_WEB:
        js = (
            "(function(n,t,m){var b=new Blob([t],{type:m});var a=document.createElement('a');"
            "a.href=URL.createObjectURL(b);a.download=n;document.body.appendChild(a);a.click();"
            "setTimeout(function(){a.remove();URL.revokeObjectURL(a.href);},500);})(%s,%s,%s)"
            % (json.dumps(filename), json.dumps(text), json.dumps(mime))
        )
        _js_eval(js)
        return "Downloads/" + filename
    os.makedirs(EXPORT_DIR, exist_ok=True)
    path = os.path.join(EXPORT_DIR, filename)
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(text)
    return path


def export_bytes(filename, data, mime="application/pdf", open_after=True):
    """Save a binary file (PDF reports). Desktop: userdata/exports (+ open it). Web: browser download.
    Android app: Downloads/CognitiveAdventure, then the phone's PDF viewer opens it."""
    import base64
    if IS_APP:
        b64 = base64.b64encode(data).decode("ascii")
        r = _js_eval("AndroidFiles.saveBase64(%s,%s,%s,%s)" % (json.dumps(filename), json.dumps(b64), json.dumps(mime),
                                                                "true" if open_after else "false"))
        r = str(r) if r is not None else "ERROR: the phone did not answer"
        if r.startswith("ERROR"):
            raise OSError(r[6:].strip() or "could not save the file")
        return r
    if IS_WEB:
        b64 = base64.b64encode(data).decode("ascii")
        js = (
            "(function(n,b,m){var s=atob(b);var u=new Uint8Array(s.length);for(var i=0;i<s.length;i++)u[i]=s.charCodeAt(i);"
            "var bl=new Blob([u],{type:m});var a=document.createElement('a');a.href=URL.createObjectURL(bl);a.download=n;"
            "document.body.appendChild(a);a.click();setTimeout(function(){a.remove();URL.revokeObjectURL(a.href);},1500);})"
            "(%s,%s,%s)" % (json.dumps(filename), json.dumps(b64), json.dumps(mime))
        )
        _js_eval(js)
        return "Downloads/" + filename
    os.makedirs(EXPORT_DIR, exist_ok=True)
    path = os.path.join(EXPORT_DIR, filename)
    with open(path, "wb") as f:
        f.write(data)
    if open_after and sys.platform == "win32" and not os.environ.get("SDL_VIDEODRIVER") == "dummy":
        try:
            os.startfile(path)        # noqa: S606 - open the report in the PDF viewer
        except OSError:
            pass
    return path


# ----------------------------------------------------------------------------- text to speech
_tts_enabled = True
_tts_rate = 0


def set_tts(enabled, rate=0):
    global _tts_enabled, _tts_rate
    _tts_enabled = enabled
    _tts_rate = rate


_tts_queue = None


def _sapi_worker(q):
    """One persistent SAPI voice; each new line interrupts the previous one."""
    try:
        import pythoncom
        import win32com.client
        pythoncom.CoInitialize()
        voice = win32com.client.Dispatch("SAPI.SpVoice")
    except Exception:
        return
    while True:
        text = q.get()
        if text is None:
            return
        try:
            voice.Rate = _tts_rate
            voice.Speak(text, 1 | 2)  # SVSFlagsAsync | SVSFPurgeBeforeSpeak
        except Exception:
            pass


def speak(text):
    """Read text aloud (helps children who are still learning to read)."""
    global _tts_queue
    if not _tts_enabled or not text:
        return
    if IS_APP:      # the phone's own text-to-speech voice (browsers inside apps have none)
        _js_eval("try{AndroidTTS.speak(%s)}catch(e){}" % json.dumps(text))
        return
    if IS_WEB:
        _js_eval(
            "(function(t){try{var s=window.speechSynthesis;s.cancel();var u=new SpeechSynthesisUtterance(t);"
            "u.rate=0.95;u.pitch=1.1;s.speak(u);}catch(e){}})(%s)" % json.dumps(text)
        )
        return
    if sys.platform == "win32":
        if _tts_queue is None:
            import queue
            _tts_queue = queue.Queue()
            threading.Thread(target=_sapi_worker, args=(_tts_queue,), daemon=True).start()
        _tts_queue.put(text)


def stop_speech():
    if IS_APP:
        _js_eval("try{AndroidTTS.stop()}catch(e){}")
    elif IS_WEB:
        _js_eval("try{window.speechSynthesis.cancel()}catch(e){}")
    elif _tts_queue is not None:
        _tts_queue.put(" ")  # purge-before-speak with a blank line silences the voice


def dbg(*args):
    """Debug log that also reaches the browser console on the web build."""
    msg = " ".join(str(a) for a in args)
    print(msg)
    if IS_WEB:
        _js_eval("console.log(%s)" % json.dumps(msg))
