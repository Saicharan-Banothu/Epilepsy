"""CloudSync: keeps each explorer's journey identical on every device of the family.

Rules (offline-first, never lose progress):
* the device save is always written first; the cloud is a copy
* every child has a revision number in the cloud; each device remembers the revision it last
  saw and a fingerprint of the progress it last synced (state.progress_fingerprint)
* cloud == last seen, device has new progress  -> upload (guarded: fails if another device uploaded first)
* cloud is newer, device has no new progress    -> download
* cloud is newer AND device has new progress    -> ask a grown-up which one to keep
  (the version not chosen stays on the device as save_<id>.json.backup)
* nothing is uploaded before the parent/guardian has agreed (consent record kept locally and in the cloud)
* syncing only starts on menu screens, never in the middle of a stage
"""
import json

from .. import VERSION, host, state
from . import backends
from .base import CloudError, ago, cloud_summary, load_config, make_doc, now_iso, parse_iso, unpack

CONSENT_VERSION = 1
AUTO_EVERY = 45.0                         # seconds between checks for new progress to upload (menu screens)
PULL_EVERY = 180.0                        # seconds between checks for progress made on another device
RETRY = (20.0, 45.0, 90.0, 180.0, 300.0)  # back-off after failures


class CloudSync:
    def __init__(self, app, cfg=None):
        self.app = app
        self.cfg = cfg if cfg is not None else load_config()
        self.backend, self.reason = backends.make(self.cfg)
        self.user = None
        self.user_doc = None
        self.state = "off" if self.backend is None else "starting"
        self.message = "" if self.backend else self.reason
        self.jobs = []
        self.conflict = None
        self.cloud_children = None           # brief info of every child in the cloud (None = unknown)
        self.syncing = set()
        self.last_sync = None
        self.fails = 0
        self.t = 0.0
        self.next_auto = 4.0
        self.last_check = 0.0
        self.boot_done = self.backend is None
        self.notice = None                   # one-off message for the account screen
        self._retries = {}
        if self.backend is not None:
            self._run(self.backend.restore(), self._on_restore)

    # ------------------------------------------------------------------ state
    @property
    def enabled(self):
        return self.backend is not None

    @property
    def signed_in(self):
        return self.user is not None

    @property
    def test_mode(self):
        return bool(self.backend is not None and self.backend.test_mode)

    @property
    def label(self):
        return self.backend.label if self.backend else "Google"

    @property
    def consent(self):
        return self.app.profiles.idx.get("consent")

    @property
    def can_upload(self):
        return self.signed_in and bool(self.consent) and self.state not in ("signing_in", "starting")

    @property
    def boot_busy(self):
        return self.enabled and not self.boot_done

    @property
    def auto(self):
        return bool(self.app.profiles.idx.get("auto_sync", True))

    def set_auto(self, on):
        self.app.profiles.idx["auto_sync"] = bool(on)
        self.app.profiles.flush()

    def status(self):
        """(kind, text) for the account screen. kind: off/out/work/ok/offline/error/consent."""
        if not self.enabled:
            return "off", self.message or "Cloud save is not set up in this version"
        if self.state == "starting":
            return "work", "Connecting..."
        if self.state == "signing_in":
            return "work", "Waiting for sign-in..."
        if not self.signed_in:
            return "out", self.message or "Not signed in"
        if self.state == "offline":
            return "offline", "No internet right now - progress is safe on this device and uploads later"
        if self.state == "error":
            return "error", self.message or "Something went wrong - will try again"
        if not self.consent:
            return "consent", "Backup is off until a parent or guardian agrees"
        if self.syncing or self.state == "working":
            return "work", "Saving to the cloud..."
        if self.local_changed(self.app.pid):
            return "work", "New progress waiting to upload"
        if self.last_sync:
            return "ok", f"All progress is backed up ({ago(self.last_sync)})"
        return "ok", "All progress is backed up"

    # ------------------------------------------------------------------ loop
    def update(self, menu=True):
        if self.backend is None:
            return
        self.t += 1 / 60
        if self.jobs:
            self.backend.pump()
            self._collect()
        if (menu and self.auto and self.signed_in and not self.conflict and not self.jobs
                and self.state in ("ready", "offline", "error") and self.t >= self.next_auto):
            self.next_auto = self.t + AUTO_EVERY
            if self.user_doc is None or self.state != "ready":
                self.refresh(then_sync=True)            # back online / after an error: start over
            elif self.consent and (self.local_changed(self.app.pid) or self.t - self.last_check >= PULL_EVERY):
                self.last_check = self.t
                self.sync(self.app.pid)

    def request_sync(self):
        """A natural save point (stage finished, profile switched): check soon."""
        self.next_auto = min(self.next_auto, self.t + 1.0)

    def _run(self, job, cb):
        self.jobs.append((job, cb))

    def _collect(self):
        for item in list(self.jobs):
            job, cb = item
            if job.done:
                self.jobs.remove(item)
                cb(job)

    def wait(self, timeout=6.0):
        """Desktop shutdown / tests: finish in-flight work (blocking, with a time limit)."""
        import time
        t0 = time.time()
        while self.jobs and time.time() - t0 < timeout:
            self.backend.pump()
            self._collect()
            if self.jobs:
                time.sleep(0.03)

    def flush(self):
        """Called when the game closes: upload unsaved progress if we can (desktop only; a browser
        tab cannot wait, it relies on the background uploads)."""
        if host.IS_WEB or not self.can_upload or self.conflict or not self.auto:
            return
        if self.local_changed(self.app.pid):
            self.sync(self.app.pid)
            self.wait(6.0)

    # ------------------------------------------------------------------ sign in / out
    def _on_restore(self, job):
        if job.ok and job.result:
            self._signed_in(job.result, boot=True)
            return
        self.state = "signed_out"
        if not job.ok and job.code not in ("auth", "cancelled"):
            self.message = job.error if job.code == "config" else ""
        self.boot_done = True

    def sign_in(self):
        if not self.enabled or self.state == "signing_in":
            return
        self.state = "signing_in"
        self.message = self.backend.sign_in_hint
        self._run(self.backend.sign_in(), self._on_sign_in)

    def _on_sign_in(self, job):
        if job.ok and job.result:
            self.message = ""
            self._signed_in(job.result, boot=False)
            return
        self.state = "signed_out"
        self.message = {
            "cancelled": "Sign-in was cancelled.",
            "offline": "No internet connection - please try again when you are online.",
            "config": job.error or "Google sign-in is not allowed for this web address yet (see SETUP_CLOUD.md).",
            "denied": job.error or "Please allow the game to keep its save file in your Google Drive.",
        }.get(job.code, f"Sign-in did not work ({job.error or job.code}).")

    def cancel_sign_in(self):
        if self.backend is not None:
            self.backend.cancel_sign_in()

    def _signed_in(self, u, boot):
        self.user = {"uid": u["uid"], "email": u.get("email", ""), "name": u.get("name", "")}
        self.app.profiles.set_account(self.user)
        if u.get("offline"):
            self.state = "offline"
            self.boot_done = True
            self._backoff()
            return
        self.state = "ready"
        self.refresh(then_sync=True, boot=boot)

    def sign_out(self):
        if self.backend is None:
            return
        self._run(self.backend.sign_out(), lambda j: None)
        self.user = self.user_doc = self.cloud_children = self.conflict = None
        self.syncing.clear()
        self.state = "signed_out"
        self.message = ""
        self.app.profiles.set_account(None)

    # ------------------------------------------------------------------ account data
    def refresh(self, then_sync=False, boot=False):
        """Reload the family's cloud info (consent, deletions, list of explorers)."""
        if not self.signed_in:
            return
        self.state = "working"

        def got_list(job):
            if not job.ok:
                return self._failed(job, boot)
            self.cloud_children = job.result or []
            self._ok(False, synced=False)
            self._apply_tombstones()
            if then_sync and self.consent:
                self.sync_all(boot=boot)
            elif boot:
                self.boot_done = True

        def got_user(job):
            if not job.ok:
                return self._failed(job, boot)
            self.user_doc = job.result or {}
            self._adopt_consent()
            self._run(self.backend.list_children(), got_list)

        self._run(self.backend.get_user(), got_user)

    def _adopt_consent(self):
        """Consent given on another device covers this one (same parent account), and a deletion
        done on another device withdraws it here too."""
        ud = self.user_doc or {}
        local = self.consent
        erased = parse_iso(ud.get("erased_at"))
        if local and erased and (parse_iso(local.get("date")) or erased) <= erased:
            self.app.profiles.set_consent(None)
            local = None
        cloud = ud.get("consent")
        if not local and isinstance(cloud, dict) and cloud.get("v") == CONSENT_VERSION:
            self.app.profiles.set_consent(dict(cloud))

    def _apply_tombstones(self):
        """Children whose cloud copy a parent deleted (on any device) stop syncing here."""
        ud = self.user_doc or {}
        erased = parse_iso(ud.get("erased_at"))
        removed = ud.get("removed") or {}
        pf = self.app.profiles
        for e in pf.children:
            meta = self._meta(e["id"])
            if not meta:
                continue
            linked = parse_iso(meta.get("linked")) or erased
            gone = parse_iso(removed.get(e["id"])) if removed.get(e["id"]) else None
            if (erased and linked and linked <= erased) or (gone and linked and linked <= gone):
                pf.set_cloud_meta(e["id"], None)
                e["cloud_off"] = True
                pf.flush()
                self.notice = ("Cloud copy deleted", f"A parent deleted {e.get('name', 'this explorer')}'s cloud "
                               "backup. The progress on this device is kept.")

    def give_consent(self):
        if not self.signed_in:
            return
        rec = {"v": CONSENT_VERSION, "date": now_iso(), "by": self.user.get("email", ""),
               "scope": "progress, check-in answers, skill estimates and play history of the children on this account"}
        self.app.profiles.set_consent(rec)
        for e in self.app.profiles.children:
            e.pop("cloud_off", None)
        self.app.profiles.flush()
        self._run(self.backend.merge_user({"consent": rec}), lambda j: None if j.ok else self._failed(j))
        self.sync_all()

    # ------------------------------------------------------------------ sync decisions
    def _meta(self, pid):
        meta = self.app.profiles.cloud_meta(pid)
        if meta and self.user and meta.get("uid") == self.user["uid"]:
            return meta
        return None

    def _local(self, pid):
        if pid == self.app.pid:
            return self.app.save
        return self.app.profiles.load_save(pid)

    def local_changed(self, pid):
        meta = self._meta(pid)
        if meta is None:
            return True
        if pid == self.app.pid:
            return meta.get("fp") != state.progress_fingerprint(self.app.save)
        e = self.app.profiles.get(pid) or {}
        return meta.get("fp") != e.get("fp")

    def sync_all(self, boot=False):
        pids = [e["id"] for e in self.app.profiles.children if not e.get("cloud_off")]
        if self.app.pid in pids:            # the child who is playing goes first
            pids.remove(self.app.pid)
            pids.insert(0, self.app.pid)
        if not pids and boot:
            self.boot_done = True
        for i, pid in enumerate(pids):
            self.sync(pid, boot=boot and i == 0)

    def sync(self, pid, boot=False):
        e = self.app.profiles.get(pid)
        if not self.can_upload or e is None or e.get("cloud_off") or pid in self.syncing:
            if boot:
                self.boot_done = True
            return
        self.syncing.add(pid)
        self.state = "working"
        self._run(self.backend.get_child(pid), lambda job: self._decide(pid, job, boot))

    def _decide(self, pid, job, boot):
        if not job.ok:
            return self._failed(job, boot, pid)
        if self.app.profiles.get(pid) is None:      # removed from the device meanwhile
            self.syncing.discard(pid)
            return self._ok(boot)
        remote = job.result
        local = self._local(pid)
        fp = state.progress_fingerprint(local)
        meta = self._meta(pid)
        changed = meta is None or meta.get("fp") != fp
        if remote is None:
            if meta is None and self.app.profiles.is_pristine(pid, local):
                # an explorer nobody has played yet (e.g. the empty one made on first launch while the
                # family is restoring): nothing worth keeping - it is backed up after the first adventure
                self.syncing.discard(pid)
                return self._ok(boot, synced=False)
            return self._push(pid, local, 0, boot)
        rrev = int(remote.get("rev") or 0)
        if meta is not None and rrev == int(meta.get("rev") or 0):
            if changed:
                return self._push(pid, local, rrev, boot)
            self.syncing.discard(pid)
            self._touch_meta(pid, meta)
            return self._ok(boot)
        # the cloud holds a version this device has not seen yet
        if meta is None:
            if self.app.profiles.is_pristine(pid, local):
                return self._adopt(pid, remote, boot)
            try:
                same = state.progress_fingerprint(state.normalize(unpack(remote.get("data", "")))) == fp
            except CloudError:
                same = False
            if same:
                self._set_meta(pid, rrev, fp)
                self.syncing.discard(pid)
                return self._ok(boot)
            return self._ask(pid, local, remote, boot)
        if not changed:
            return self._adopt(pid, remote, boot)
        return self._ask(pid, local, remote, boot)

    def _set_meta(self, pid, rev, fp):
        old = self.app.profiles.cloud_meta(pid) or {}
        linked = old.get("linked") if old.get("uid") == self.user["uid"] else None
        self.app.profiles.set_cloud_meta(pid, {"uid": self.user["uid"], "rev": int(rev), "fp": fp,
                                               "linked": linked or now_iso(), "synced": now_iso()})

    def _touch_meta(self, pid, meta):
        meta = dict(meta)
        meta["synced"] = now_iso()
        self.app.profiles.set_cloud_meta(pid, meta)

    def _push(self, pid, local, expect, boot):
        pf = self.app.profiles
        try:
            doc = make_doc(local, expect + 1, pf.device, VERSION, cloud_summary(state.summary(local)))
        except CloudError as e:
            self.syncing.discard(pid)
            self.state, self.message = "error", e.message
            if boot:
                self.boot_done = True
            return
        fp = state.progress_fingerprint(local)

        def done(job):
            self.syncing.discard(pid)
            if not job.ok:
                if job.code == "conflict" and self._retries.get(pid, 0) < 2:
                    self._retries[pid] = self._retries.get(pid, 0) + 1
                    return self.sync(pid, boot)      # another device uploaded first: look again
                return self._failed(job, boot, pid)
            self._retries.pop(pid, None)
            self._set_meta(pid, expect + 1, fp)
            self._brief(pid, doc)
            self._ok(boot)

        self._run(self.backend.put_child(pid, doc, expect), done)

    def _adopt(self, pid, remote, boot):
        try:
            data = state.normalize(unpack(remote.get("data", "")))
        except CloudError as e:
            self.syncing.discard(pid)
            self.state, self.message = "error", e.message
            if boot:
                self.boot_done = True
            return
        name = data.get("player_name", "Explorer")
        if pid == self.app.pid:
            self.app.adopt_save(data, new_session=boot)
            fp = state.progress_fingerprint(self.app.save)
        else:
            pf = self.app.profiles
            if pf.has_save(pid):
                data["settings"] = pf.load_save(pid).get("settings", data["settings"])
            pf.replace_save(pid, data)
            fp = state.progress_fingerprint(data)
        self._set_meta(pid, int(remote.get("rev") or 0), fp)
        self._brief(pid, remote)
        self.syncing.discard(pid)
        self._ok(boot)
        if not boot:
            self.app.toasts.push(f"{name}'s adventure updated", "Loaded the newest progress from the cloud", "cloud",
                                 (120, 200, 255))

    def _ask(self, pid, local, remote, boot):
        self.syncing.discard(pid)
        self.conflict = {"pid": pid, "remote": remote, "local": state.summary(local),
                         "remote_summary": remote.get("summary") or {}, "remote_updated": remote.get("updated", ""),
                         "local_updated": (self.app.profiles.get(pid) or {}).get("updated", "")}
        self.state = "ready"
        if boot:
            self.boot_done = True

    def resolve(self, keep):
        """keep = "device" (upload this device's version) or "cloud" (use the cloud version)."""
        c = self.conflict
        if not c:
            return
        self.conflict = None
        pid = c["pid"]
        if self.app.profiles.get(pid) is None:
            return
        self.syncing.add(pid)
        if keep == "device":
            local = self._local(pid)
            # keep the cloud version too, in case this was the wrong choice
            try:
                host.write_text(f"save_{pid}.json.cloud_backup", json.dumps(unpack(c["remote"].get("data", ""))))
            except CloudError:
                pass
            self._push(pid, local, int(c["remote"].get("rev") or 0), False)
        else:
            self._adopt(pid, c["remote"], False)

    def _brief(self, pid, doc):
        if self.cloud_children is None:
            return
        b = {"id": pid, "rev": int(doc.get("rev") or 0), "updated": doc.get("updated", ""),
             "device": doc.get("device", ""), "summary": doc.get("summary") or {}}
        self.cloud_children = [c for c in self.cloud_children if c["id"] != pid] + [b]

    def _ok(self, boot, synced=True):
        self.state = "ready"
        self.fails = 0
        self.message = ""
        if synced:
            self.last_sync = now_iso()
        if boot:
            self.boot_done = True

    def _backoff(self):
        self.fails += 1
        self.next_auto = self.t + RETRY[min(len(RETRY), self.fails) - 1]

    def _failed(self, job, boot=False, pid=None):
        if pid is not None:
            self.syncing.discard(pid)
        if job.code == "offline":
            self.state, self.message = "offline", ""
        elif job.code == "auth":
            self.user = self.user_doc = self.cloud_children = None
            self.app.profiles.set_account(None)
            self.state, self.message = "signed_out", "Please sign in again to keep backing up."
        else:
            self.state = "error"
            self.message = job.error or {"denied": "The cloud refused access.",
                                         "too_large": "This save is too large for the cloud."}.get(job.code, job.code)
        self._backoff()
        if boot:
            self.boot_done = True

    # ------------------------------------------------------------------ family management
    def explorers(self):
        """Profiles on this device + children only in the cloud, with a backup status each.
        status: playing-state independent - local / off / syncing / backed_up / pending / not_backed_up / cloud_only"""
        out = []
        briefs = {c["id"]: c for c in (self.cloud_children or [])}
        for e in self.app.profiles.children:
            pid = e["id"]
            meta = self._meta(pid)
            b = briefs.get(pid)
            if not self.signed_in:
                st = "local"
            elif e.get("cloud_off") or not self.consent:
                st = "off"
            elif pid in self.syncing:
                st = "syncing"
            elif meta and b and int(meta.get("rev") or 0) == int(b.get("rev") or 0) and not self.local_changed(pid):
                st = "backed_up"
            elif meta:
                st = "pending"
            else:
                st = "not_backed_up"
            out.append({"id": pid, "local": True, "info": e, "status": st, "brief": b})
        if self.signed_in:
            for cid, b in briefs.items():
                if self.app.profiles.get(cid) is None:
                    info = dict(b.get("summary") or {})
                    out.append({"id": cid, "local": False, "info": info, "status": "cloud_only", "brief": b})
        return out

    def download(self, cid, activate=False, on_done=None):
        """Bring a child from the cloud onto this device (new phone / reinstalled game)."""
        if not self.signed_in or cid in self.syncing:
            return
        self.syncing.add(cid)
        self.state = "working"

        def got(job):
            self.syncing.discard(cid)
            if not job.ok or not job.result:
                if job.ok:
                    self.message = "That explorer is no longer in the cloud."
                    self.state = "ready"
                    self.refresh()
                else:
                    self._failed(job)
                if on_done:
                    on_done(False)
                return
            remote = job.result
            try:
                data = state.normalize(unpack(remote.get("data", "")))
            except CloudError as e:
                self.state, self.message = "error", e.message
                if on_done:
                    on_done(False)
                return
            data["settings"]["fullscreen"] = False
            self.app.profiles.create(data, pid=cid)
            self._set_meta(cid, int(remote.get("rev") or 0), state.progress_fingerprint(data))
            self._ok(False)
            if activate:
                self.app.switch_profile(cid, sync=False)
            if on_done:
                on_done(True)

        self._run(self.backend.get_child(cid), got)

    def enable_backup(self, pid):
        e = self.app.profiles.get(pid)
        if e is not None:
            e.pop("cloud_off", None)
            self.app.profiles.flush()
            self.sync(pid)

    def remove_from_cloud(self, pid, on_done=None):
        def done(job):
            if not job.ok:
                self._failed(job)
            else:
                pf = self.app.profiles
                if pf.get(pid) is not None:
                    pf.set_cloud_meta(pid, None)
                    pf.get(pid)["cloud_off"] = True
                    pf.flush()
                if self.cloud_children is not None:
                    self.cloud_children = [c for c in self.cloud_children if c["id"] != pid]
                (self.user_doc or {}).setdefault("removed", {})[pid] = now_iso()
                self._ok(False)
            if on_done:
                on_done(job.ok)

        self._run(self.backend.delete_child(pid), done)

    def erase_all(self, on_done=None):
        """Delete every cloud copy of this family (right to erasure), withdraw consent, sign out."""
        def done(job):
            if job.ok:
                pf = self.app.profiles
                pf.unlink_all()
                for e in pf.children:
                    e.pop("cloud_off", None)
                pf.set_consent(None)
                self.cloud_children = []
                self.sign_out()
                self.message = "All cloud copies were deleted. Progress on this device is kept."
            else:
                self._failed(job)
            if on_done:
                on_done(job.ok)

        self._run(self.backend.erase_all(), done)

    def on_profile_switch(self, old_pid):
        if self.can_upload and self.auto:
            if old_pid and self.app.profiles.get(old_pid) and self.local_changed(old_pid):
                self.sync(old_pid)
            self.sync(self.app.pid)
