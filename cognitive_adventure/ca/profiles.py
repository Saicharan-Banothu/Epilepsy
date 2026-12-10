"""Explorer profiles on this device: one family, one or more children.

    profiles.json      index: active child, parent PIN, consent record, cloud sync state per child
    save_<id>.json     one child's whole journey (progress, check-in, skill model, sessions, moods)

The first time this version runs, the single save of the earlier version becomes the first child.
A child's id is also their id in the family's cloud space, so the same child can be restored on
another phone, tablet or computer.
"""
import datetime
import uuid

from . import host, state

INDEX_KEY = "profiles.json"
LEGACY_KEY = state.SAVE_KEY      # single-child save used before profiles existed
DEFAULT_PIN = "1234"
MAX_PROFILES = 6


def new_id():
    # starts with a letter so it is also a plain Firestore field name / document id
    return "c" + uuid.uuid4().hex[:11]


def save_key(pid):
    return f"save_{pid}.json"


def now_iso():
    return datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0).isoformat()


class ProfileStore:
    def __init__(self):
        idx = host.load_json(INDEX_KEY)
        if not isinstance(idx, dict) or not idx.get("children"):
            idx = self._first_index(idx if isinstance(idx, dict) else {})
        idx.setdefault("version", 1)
        idx.setdefault("device", "d" + uuid.uuid4().hex[:10])
        idx.setdefault("pin", DEFAULT_PIN)
        idx.setdefault("consent", None)
        idx.setdefault("account", None)
        idx.setdefault("auto_sync", True)
        for ch in idx["children"]:
            ch.setdefault("cloud", None)
        if not self._find(idx, idx.get("active")):
            idx["active"] = idx["children"][0]["id"]
        self.idx = idx
        self.flush()

    # ------------------------------------------------------------------ creation / migration
    def _first_index(self, old):
        pid = new_id()
        # the earlier version's single save becomes the first explorer; a brand-new device starts fresh
        # (the original prototype's save_data.json is not imported any more: a reinstalled game must
        # start empty so the family can restore from the cloud instead)
        data = state.load(LEGACY_KEY, legacy_import=False)
        pin = str(data.get("therapist_pin") or DEFAULT_PIN)
        state.save(data, save_key(pid))
        idx = dict(old)
        idx.update({"active": pid, "pin": pin,
                    "children": [self._entry(pid, data)]})
        host.save_json(INDEX_KEY, idx)
        if host.load_json(save_key(pid)) is not None:
            host.delete_key(LEGACY_KEY)           # migrated: the per-child save is now the only copy
        return idx

    @staticmethod
    def _entry(pid, data):
        e = {"id": pid, "created": now_iso(), "updated": now_iso(), "cloud": None,
             "fp": state.progress_fingerprint(data)}
        e.update(state.summary(data))
        return e

    @staticmethod
    def _find(idx, pid):
        for ch in idx.get("children", []):
            if ch["id"] == pid:
                return ch
        return None

    def flush(self):
        host.save_json(INDEX_KEY, self.idx)

    # ------------------------------------------------------------------ queries
    @property
    def children(self):
        return self.idx["children"]

    @property
    def active(self):
        return self.idx["active"]

    @property
    def device(self):
        return self.idx["device"]

    @property
    def pin(self):
        return str(self.idx.get("pin") or DEFAULT_PIN)

    @property
    def pin_is_default(self):
        return self.pin == DEFAULT_PIN

    def get(self, pid):
        return self._find(self.idx, pid)

    def load_save(self, pid):
        return state.load(save_key(pid), legacy_import=False)

    def has_save(self, pid):
        return host.read_text(save_key(pid)) is not None

    def is_pristine(self, pid, data=None):
        """A profile nobody has really played yet (safe to replace with a restored one).
        Pass `data` for the active child (its newest state is in memory)."""
        e = self.get(pid)
        if e is None:
            return True
        if e.get("cloud"):
            return False
        d = data if data is not None else self.load_save(pid)
        return (not d.get("checkin_done") and not d.get("sessions") and not d.get("history_log")
                and len([v for v in (d.get("stage_stars") or {}).values() if v]) == 0)

    # ------------------------------------------------------------------ changes
    def set_pin(self, pin):
        self.idx["pin"] = str(pin)
        self.flush()

    def set_active(self, pid):
        if self.get(pid):
            self.idx["active"] = pid
            self.flush()

    def note_saved(self, pid, data):
        """Refresh the profile card info after a save (index written only when something changed)."""
        e = self.get(pid)
        if e is None:
            return
        info = state.summary(data)
        info["fp"] = state.progress_fingerprint(data)
        if any(e.get(k) != v for k, v in info.items()):
            e.update(info)
            e["updated"] = now_iso()
            self.flush()

    def create(self, data=None, pid=None):
        """Add a child. data=None starts a brand-new explorer (name + check-in come next)."""
        pid = pid or new_id()
        if data is None:
            data = state.default_save()
        data = state.normalize(data)
        state.save(data, save_key(pid))
        old = self.get(pid)
        if old is not None:
            self.children.remove(old)
        self.children.append(self._entry(pid, data))
        self.flush()
        return pid

    def replace_save(self, pid, data):
        """Overwrite one child's save (restore from the cloud). A copy of the replaced version is
        kept as save_<id>.backup.json so a wrong choice can be undone by support."""
        old = host.read_text(save_key(pid))
        if old is not None:
            host.write_text(save_key(pid) + ".backup", old)
        data = state.normalize(data)
        state.save(data, save_key(pid))
        self.note_saved(pid, data)
        return data

    def remove(self, pid):
        e = self.get(pid)
        if e is None:
            return
        self.children.remove(e)
        host.delete_key(save_key(pid))
        host.delete_key(save_key(pid) + ".backup")
        if not self.children:
            self.create()
        if self.idx["active"] == pid:
            self.idx["active"] = self.children[0]["id"]
        self.flush()

    # ------------------------------------------------------------------ cloud bookkeeping
    def cloud_meta(self, pid):
        e = self.get(pid)
        return (e or {}).get("cloud") or None

    def set_cloud_meta(self, pid, meta):
        e = self.get(pid)
        if e is not None:
            e["cloud"] = meta
            self.flush()

    def set_consent(self, record):
        self.idx["consent"] = record
        self.flush()

    def set_account(self, user):
        self.idx["account"] = user
        self.flush()

    def unlink_all(self):
        for ch in self.children:
            ch["cloud"] = None
        self.flush()
