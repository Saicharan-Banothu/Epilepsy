"""Family account + cloud save (Google sign-in, Firebase).

The game is offline-first: every child's journey is always saved on the device. When a parent signs
in with Google and agrees to the backup, each explorer's save is also kept in the family's private
cloud space, so a deleted game, a new phone or a second device continues exactly where the child
stopped.

    sync.CloudSync      decides what to upload / download / ask (one per App)
    backends            transport: Firebase JS SDK (browser + Android APK), Firebase REST (desktop),
                        or a local test cloud for development
"""
from .sync import CloudSync  # noqa: F401
