"""Only signed, API-compatible client/worker releases can cross the channel."""

import json
import logging
import threading
from pathlib import Path

import updater

from .store import bump

log = logging.getLogger("uvicorn.error")


class Releases:
    def __init__(self, store, enabled):
        self.store = store
        self.enabled = enabled
        self.base = store.path.parent / "releases"
        self.lock = threading.Lock()
        self.active = (updater.VERSION, Path(__file__).resolve().parents[1] / "client", None)
        self.stamp = None
        if enabled:
            self.refresh()

    def wants(self, info):
        version, _, current = self.active
        return updater.version_key(info["version"]) > updater.version_key(version) or (
            version == info["version"] and current is None
        )

    def _use(self, folder, info):
        if self.wants(info):
            with self.store.tx() as c:
                self.active = (info["version"], folder, info)
                bump(c)
            log.info("Bros signed release %s ready", info["version"])

    def refresh(self):
        """Follow an independently running worker ingress via the shared cache."""
        if not self.enabled or not self.base.exists() or not self.lock.acquire(blocking=False):
            return
        try:
            stamp = self.base.stat().st_mtime_ns
            if self.stamp == stamp:
                return
            cached = updater.latest_installed(self.base)
            if cached:
                info = updater.verify_update(json.loads((cached / ".manifest.json").read_bytes()))
                self._use(cached / "client", info)
            self.stamp = stamp
        except (OSError, ValueError):
            log.warning("Ignoring an invalid cached release. Check the release directory.")
        finally:
            self.lock.release()

    def check(self, info=None):
        if not self.enabled:
            return
        # A notification arriving during the scheduled check must not be lost.
        if not self.lock.acquire(blocking=info is not None):
            return
        try:
            info = updater.verify_update(info) if info is not None else updater.latest()
            if not self.wants(info):
                return
            # A hub installed from current sources can still serve older workers.
            folder = self.active[1]
            if info["version"] != self.active[0]:
                folder = updater.install(info, self.base) / "client"
            self._use(folder, info)
        except Exception:
            log.warning("Release check unavailable or invalid. Kept the installed client.")
        finally:
            self.lock.release()
