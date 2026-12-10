"""Family account + cloud save test (several simulated devices).

Backends: the local test cloud (default) or, with CA_TEST_BACKEND=gdrive, the Google Drive backend
against the local mock of Google (tools/mock_google.py).

Each "device" is its own userdata folder + App instance; all devices share one test-cloud folder.
Covers: migration of the old single save, profiles (add / switch / remove, separate skill models),
sign-in, consent, upload, reinstall + restore through the real screens, two devices taking turns,
the "two different saves" question (both answers), offline back-off, delete-cloud-data and the
deletion reaching the other device, plus screenshots of every account screen.

Run:  .venv/Scripts/python.exe tools/account_test.py [screenshot_dir]
"""
import json
import os
import shutil
import sys
import tempfile
import traceback

BASE = tempfile.mkdtemp(prefix="ca_acct_")
CLOUD = os.path.join(BASE, "cloud")
CFG = os.path.join(BASE, "cloud_config.json")
# CA_TEST_BACKEND=gdrive: the same tests against the Google Drive backend (Google sign-in with PKCE
# over a loopback address + the Drive app-data folder), served by the local mock (tools/mock_google.py)
GDRIVE = os.environ.get("CA_TEST_BACKEND") == "gdrive"
if GDRIVE:
    import threading
    import urllib.request
    import webbrowser
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import mock_google
    _srv = mock_google.serve(0, host="127.0.0.1")
    MOCK = f"http://127.0.0.1:{_srv.server_address[1]}"
    cfg = {"backend": "gdrive", "google": {"desktop_client_id": "test-client", "desktop_client_secret": "test-secret",
                                          "auth_url": MOCK + "/o/oauth2/v2/auth", "token_url": MOCK + "/token",
                                          "revoke_url": MOCK + "/revoke", "api_base": MOCK, "test_sync": True}}
    # "the parent picks their account in the browser": follow Google's redirect back to the game
    webbrowser.open = lambda url, *a, **k: threading.Thread(
        target=lambda: urllib.request.urlopen(url, timeout=20).read(), daemon=True).start() or True
else:
    cfg = {"backend": "mock", "mock_dir": CLOUD, "mock_delay": None}
with open(CFG, "w", encoding="utf-8") as f:
    json.dump(cfg, f)
os.environ["CA_CLOUD_CONFIG"] = CFG
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(BASE, "shots")
os.makedirs(OUT, exist_ok=True)

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import testkit  # noqa: E402  (headless pygame, virtual clock; its own app is device "A0")
import pygame  # noqa: E402
from ca import host, state, profiles  # noqa: E402
from ca.app import App  # noqa: E402
from ca.config import W, OX  # noqa: E402
from ca.scenes import account, boot, lobby, settings, therapist  # noqa: E402

screen = testkit.screen
RESULTS = []


# ----------------------------------------------------------------------------- helpers
def use_device(name):
    d = os.path.join(BASE, name)
    os.makedirs(d, exist_ok=True)
    host.DATA_DIR = d
    host.EXPORT_DIR = os.path.join(d, "exports")
    return d


def boot_device(name):
    use_device(name)
    a = App(screen)
    a.settings["voice"] = False
    a.switch(boot.WelcomeScene(a), fade=False)
    run(a, 3)
    return a


def run(a, n=1, draw=True):
    for _ in range(n):
        a.update()
        testkit.FAKE[0] += 1000 / 60
        if draw:
            a.draw()


def press(a, x, y, settle=2):
    x += OX                  # stage -> screen coordinates (wide test screens)
    a.handle_event(pygame.event.Event(pygame.MOUSEMOTION, pos=(x, y), rel=(0, 0), buttons=(0, 0, 0), touch=False))
    a.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=(x, y), button=1, touch=False))
    a.draw()
    a.handle_event(pygame.event.Event(pygame.MOUSEBUTTONUP, pos=(x, y), button=1, touch=False))
    a.draw()
    run(a, settle)


def settle(a, n=40):
    """Let queued cloud jobs finish (the test cloud answers immediately)."""
    for _ in range(n):
        run(a, 1, draw=False)
        if not a.cloud.jobs:
            break
    run(a, 2)


def shot(a, name):
    a.draw()
    pygame.image.save(screen, os.path.join(OUT, name + ".png"))


def cloud_doc(uid, cid):
    if GDRIVE:
        import urllib.error
        from ca.cloud.drive import cfile
        try:
            with urllib.request.urlopen(MOCK + "/_test/file?name=" + cfile(cid), timeout=10) as r:
                return json.loads(r.read())["content"]
        except urllib.error.HTTPError:
            return None
    p = os.path.join(CLOUD, "users", uid, "children", cid + ".json")
    if not os.path.exists(p):
        return None
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def play_a_stage(a, coins=50, key="1-0-0"):
    """Pretend the child finished a stage (what PlayScene records)."""
    sv = a.save
    sv["coins"] += coins
    sv["stage_stars"][key] = 3
    sv["sessions"].append({"ts": f"2026-12-08T10:{len(sv['sessions']):02d}:00", "date": "2026-12-08", "asked": 3,
                           "acc": 90, "avg_rt_ms": 2000, "lapses": 0, "calm_breaks": 0, "memory_tasks": 1})
    a.mark_dirty()
    a.save_now()


def step(name, fn):
    try:
        fn()
        RESULTS.append((name, True))
        print(f"ok   {name}")
    except Exception:
        RESULTS.append((name, False))
        print(f"FAIL {name}")
        traceback.print_exc()


# ----------------------------------------------------------------------------- tests
def t_migration():
    d = use_device("legacy")
    old = state.default_save()
    old.update({"player_name": "Aarav", "coins": 321, "therapist_pin": "4321", "tutorial_done": True})
    host.save_json(state.SAVE_KEY, old)
    a = App(screen)
    assert len(a.profiles.children) == 1, a.profiles.children
    assert a.save["player_name"] == "Aarav" and a.save["coins"] == 321
    assert a.profiles.pin == "4321", "PIN not carried over"
    assert not os.path.exists(os.path.join(d, state.SAVE_KEY)), "old single save not retired"
    assert os.path.exists(os.path.join(d, profiles.save_key(a.pid)))


def t_profiles():
    a = boot_device("family")
    first = a.pid
    a.save["player_name"] = "Mira"
    a.save["tutorial_done"] = True
    play_a_stage(a, 70)
    a.cog.store["elo"]["probe"] = {"theta": 1.5}
    second = a.add_profile()
    assert a.pid == second and a.save["coins"] == 0, "new explorer should start fresh"
    assert "probe" not in a.cog.store["elo"], "skill model leaked between children"
    a.save["player_name"] = "Kabir"
    a.save_now()
    a.switch_profile(first)
    assert a.save["player_name"] == "Mira" and a.save["coins"] == 70
    assert a.cog.store["elo"].get("probe") == {"theta": 1.5}, "skill model not re-attached"
    assert a.settings is a.save["settings"], "settings object must stay shared"
    a.switch(account.WhoScene(a), fade=False)
    run(a, 20)
    shot(a, "acct_01_whos_playing")
    # tap Kabir's card (second of 3 cards incl. "new explorer")
    cw, gap = 250, 22
    x0 = W // 2 - (3 * cw + 2 * gap) // 2
    press(a, x0 + cw + gap + cw // 2, 170 + 150)
    assert a.pid == second, "who's playing card did not switch"
    a.remove_profile(second)
    assert a.pid == first and len(a.profiles.children) == 1


STATE = {}


def t_sign_in_and_backup():
    a = boot_device("A")
    a.save["player_name"] = "Diya"
    a.save["tutorial_done"] = True
    a.save["checkin_done"] = True
    play_a_stage(a, 120)
    a.switch(account.AccountScene(a), fade=False)
    run(a, 5)
    shot(a, "acct_02_signed_out")
    assert not a.cloud.signed_in
    press(a, 330, 517)                         # Sign in with Google
    settle(a)
    assert a.cloud.signed_in, a.cloud.state
    run(a, 3)
    sc = a.scene
    assert isinstance(sc.consent, account.ConsentDialog), "consent should be asked after the first sign-in"
    shot(a, "acct_03_consent")
    dlg = sc.consent
    press(a, *dlg.agree.center)                # agree is disabled until ticked
    assert sc.consent is not None, "agree must need the tick"
    press(a, *dlg.box.center)                  # tick
    assert dlg.ticked
    press(a, *dlg.agree.center)                # agree
    settle(a)
    assert a.profiles.idx["consent"] and a.profiles.idx["consent"]["v"] == 1
    doc = cloud_doc("mock-parent", a.pid)
    assert doc and doc["rev"] == 1, doc and doc.get("rev")
    assert doc["summary"]["name"] == "Diya"
    run(a, 25)
    shot(a, "acct_04_backed_up")
    kind, text = a.cloud.status()
    assert kind == "ok", (kind, text)
    # more progress -> uploads as rev 2 on the next check
    play_a_stage(a, 30, "1-0-1")
    assert a.cloud.local_changed(a.pid)
    a.cloud.sync(a.pid)
    settle(a)
    assert cloud_doc("mock-parent", a.pid)["rev"] == 2
    STATE["A_pid"] = a.pid
    STATE["A_coins"] = a.save["coins"]
    a.shutdown()


def t_reinstall_restore():
    a = boot_device("B")                        # brand-new device / reinstalled game
    sc = a.scene
    assert isinstance(sc, boot.WelcomeScene) and sc.restore, "fresh install should offer restore"
    shot(a, "acct_05_welcome_restore")
    press(a, 595, 631, 30)                     # I already play here (then the screen fades over)
    assert isinstance(a.scene, account.AccountScene) and a.scene.mode == "restore"
    shot(a, "acct_06_restore_signin")
    press(a, 640, 459)                         # Sign in with Google
    settle(a)
    run(a, 3)
    assert a.cloud.cloud_children, "cloud explorers not listed"
    shot(a, "acct_07_restore_pick")
    old = a.pid
    press(a, 640, 360)                         # the one explorer card
    settle(a)
    run(a, 30)
    assert a.pid == STATE["A_pid"], "restored explorer keeps its id"
    assert a.save["coins"] == STATE["A_coins"] and a.save["player_name"] == "Diya"
    assert a.profiles.get(old) is None, "empty first-launch explorer should be replaced"
    assert a.profiles.idx["consent"], "consent from the family record should carry over"
    assert not isinstance(a.scene, account.AccountScene), "should continue into the game"
    shot(a, "acct_08_after_restore")
    # play on this device, upload
    play_a_stage(a, 40, "1-0-2")
    a.cloud.sync(a.pid)
    settle(a)
    assert cloud_doc("mock-parent", a.pid)["rev"] == 3
    STATE["B_coins"] = a.save["coins"]
    a.shutdown()


def t_other_device_newer():
    a = boot_device("A")                        # A had no new progress: takes B's newer save
    settle(a)
    assert a.cloud.boot_done
    assert a.save["coins"] == STATE["B_coins"], (a.save["coins"], STATE["B_coins"])
    assert a.cloud.conflict is None
    assert a.profiles.cloud_meta(a.pid)["rev"] == 3
    a.shutdown()


def t_conflict():
    # both devices make progress without syncing in between
    a = boot_device("A")
    settle(a)
    a.cloud.set_auto(False)
    play_a_stage(a, 11, "2-0-0")
    a_coins = a.save["coins"]
    a.shutdown()
    b = boot_device("B")
    settle(b)
    play_a_stage(b, 500, "3-0-0")
    b.cloud.sync(b.pid)
    settle(b)
    b_coins = b.save["coins"]
    assert cloud_doc("mock-parent", b.pid)["rev"] == 4
    b.shutdown()
    a = boot_device("A")
    settle(a)
    assert a.cloud.conflict is not None, "both changed: a grown-up must be asked"
    assert isinstance(a.scene, boot.WelcomeScene)
    run(a, 5)
    shot(a, "acct_09_conflict")
    press(a, 860, 475)                         # keep the cloud one
    settle(a)
    assert a.cloud.conflict is None
    assert a.save["coins"] == b_coins, (a.save["coins"], b_coins)
    assert host.read_text(profiles.save_key(a.pid) + ".backup"), "the replaced version must be kept"
    # again, this time keep the device's version
    play_a_stage(a, 7, "4-0-0")
    a_coins = a.save["coins"]
    a.shutdown()
    b = boot_device("B")
    settle(b)
    play_a_stage(b, 1, "5-0-0")
    b.cloud.sync(b.pid)
    settle(b)
    b.shutdown()
    a = boot_device("A")
    settle(a)
    assert a.cloud.conflict is not None
    press(a, 420, 475)                         # keep this device's
    settle(a)
    doc = cloud_doc("mock-parent", a.pid)
    assert a.save["coins"] == a_coins and doc["rev"] == 6, (a.save["coins"], a_coins, doc["rev"])
    a.cloud.set_auto(True)
    a.shutdown()


def t_offline():
    a = boot_device("A")
    settle(a)
    a.cloud.backend.fail = "offline"
    play_a_stage(a, 5, "6-0-0")
    a.cloud.sync(a.pid)
    settle(a)
    assert a.cloud.state == "offline", a.cloud.state
    kind, _ = a.cloud.status()
    assert kind == "offline"
    a.cloud.backend.fail = None
    a.cloud.next_auto = 0
    a.switch(lobby.LobbyScene(a), fade=False)
    settle(a, 80)
    run(a, 4)
    settle(a, 80)
    assert a.cloud.state == "ready" and not a.cloud.local_changed(a.pid), (a.cloud.state, a.cloud.status())
    a.shutdown()


def t_screens():
    a = boot_device("A")
    settle(a)
    a.switch(account.AccountScene(a), fade=False)
    settle(a)
    run(a, 25)
    shot(a, "acct_10_manage")
    a.switch(therapist.TherapistScene(a, tab=therapist.TAB["Account"]), fade=False)
    run(a, 10)
    shot(a, "acct_11_dashboard_tab")
    fam = [c[0] for c in settings.CATS].index("family")      # Settings > Family & data
    a.switch(settings.SettingsScene(a, cat=fam), fade=False)
    run(a, 15)
    shot(a, "acct_12_settings")
    a.switch(lobby.LobbyScene(a), fade=False)
    run(a, 10)
    a.shutdown()


def t_erase():
    a = boot_device("A")
    settle(a)
    a.switch(account.AccountScene(a), fade=False)
    settle(a)
    run(a, 5)
    a.scene.ask("x", "y", "Delete", lambda: a.cloud.erase_all())
    run(a, 2)
    shot(a, "acct_13_confirm")
    a.scene.confirm = None
    a.cloud.erase_all()
    settle(a)
    assert not a.cloud.signed_in and a.profiles.idx["consent"] is None
    assert cloud_doc("mock-parent", a.pid) is None
    assert a.save["coins"] > 0, "device progress must be kept"
    a.shutdown()
    b = boot_device("B")                        # still signed in there: learns about the deletion
    settle(b)
    assert b.profiles.cloud_meta(b.pid) is None, "deleted cloud copy must unlink the other device"
    assert b.profiles.idx["consent"] is None, "consent was withdrawn"
    assert cloud_doc("mock-parent", b.pid) is None, "must not re-upload after a parent deleted it"
    b.shutdown()


def t_cloud_off():
    os.environ["CA_CLOUD_OFF"] = "1"
    try:
        a = boot_device("nocloud")
        assert not a.cloud.enabled and not a.scene.restore
        a.switch(account.AccountScene(a), fade=False)
        run(a, 5)
        shot(a, "acct_14_not_configured")
    finally:
        del os.environ["CA_CLOUD_OFF"]


def t_rest_codec():
    from ca.cloud import rest, base
    v = {"a": 1, "b": [1, 2.5, "x", None, True], "c": {"d": {"e": "f"}}}
    assert rest.dec(rest.enc(v)) == v
    data = state.default_save()
    blob = base.pack(data)
    assert base.unpack(blob) == json.loads(json.dumps(data))
    doc = base.make_doc(data, 3, "dX", "2.0.0", {"name": "N"})
    assert doc["rev"] == 3 and doc["size"] == len(doc["data"])


for name, fn in [("migration from the single save", t_migration), ("profiles", t_profiles),
                 ("sign in + consent + backup", t_sign_in_and_backup), ("reinstall + restore", t_reinstall_restore),
                 ("other device newer", t_other_device_newer), ("two saves question", t_conflict),
                 ("offline + recovery", t_offline), ("account screens", t_screens), ("delete cloud data", t_erase),
                 ("cloud not configured", t_cloud_off), ("firestore codec", t_rest_codec)]:
    step(name, fn)

print(f"\nscreenshots: {OUT}")
bad = [n for n, ok in RESULTS if not ok]
print("RESULT:", "ALL PASSED" if not bad else "FAILED " + ", ".join(bad))
shutil.rmtree(BASE, ignore_errors=True) if not bad and len(sys.argv) > 1 else None
sys.exit(1 if bad else 0)
