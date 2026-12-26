"""Node-local credentials, single-instance lock and crash-safe result outbox."""

import fcntl
import json
import os
import re
import sqlite3
import stat
import tempfile
from contextlib import closing, contextmanager
from pathlib import Path


def _check(st, kind):
    if (
        not kind(st.st_mode)
        or st.st_uid != os.getuid()
        or st.st_mode & 0o077
        or (stat.S_ISREG(st.st_mode) and st.st_nlink != 1)
    ):
        raise ValueError("unsafe_permissions")


def private_json(path):
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), "rb") as f:
        _check(os.fstat(f.fileno()), stat.S_ISREG)
        raw = f.read(65537)
        if len(raw) > 65536:
            raise ValueError("config_too_large")
        data = json.loads(raw.decode("utf-8"))
        if not isinstance(data, dict):
            raise ValueError("invalid_config")
        return data


def write_auth(path, data):
    fd, tmp = tempfile.mkstemp(dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            os.fchmod(handle.fileno(), 0o600)
            json.dump(data, handle)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp, path)
        directory = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
        try:
            os.fsync(directory)
        finally:
            os.close(directory)
    finally:
        Path(tmp).unlink(missing_ok=True)


def validate_auth(data, server):
    if data.get("server") != server:
        raise ValueError("wrong_server")
    for key in ("token", "node_id"):
        value = data.get(key)
        if not isinstance(value, str) or not re.fullmatch(r"[!-~]{1,4096}", value):
            raise ValueError("invalid_credentials")
    return data


def existing_auth(folder, server):
    """Read a complete, atomically published credential without claiming the daemon lock."""
    folder = Path(folder).expanduser().absolute()
    try:
        _check(folder.lstat(), stat.S_ISDIR)
        return validate_auth(private_json(folder / "auth.json"), server)
    except FileNotFoundError:
        return None


class Journal:
    """Keep the run id once confirmed, drop all other data from a delivered report."""

    def __init__(self, connection):
        self.db = connection
        self.db.execute("PRAGMA synchronous=FULL")
        self.db.execute("PRAGMA secure_delete=ON")
        self.db.execute("CREATE TABLE IF NOT EXISTS runs(id TEXT PRIMARY KEY, report TEXT)")

    def reserve(self, fallback):
        # The fallback is committed *before* calling the provider. On restart a
        # previously started job can only be reported interrupted, never executed again.
        with self.db:
            return bool(
                self.db.execute(
                    "INSERT OR IGNORE INTO runs VALUES (?,?)",
                    (fallback["run_id"], json.dumps(fallback)),
                ).rowcount
            )

    def stage(self, report):
        with self.db:
            self.db.execute(
                "UPDATE runs SET report=? WHERE id=?",
                (json.dumps(report, ensure_ascii=False), report["run_id"]),
            )

    def pending(self):
        row = self.db.execute("SELECT report FROM runs WHERE report IS NOT NULL LIMIT 1").fetchone()
        return json.loads(row[0]) if row else None

    def clear(self, run_id):
        with self.db:
            self.db.execute("UPDATE runs SET report=NULL WHERE id=?", (run_id,))


@contextmanager
def open_state(folder):
    folder = Path(folder).expanduser().absolute()
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    _check(folder.lstat(), stat.S_ISDIR)
    fd = os.open(folder / "lock", os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, "r+b"):
        _check(os.fstat(fd), stat.S_ISREG)
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        path = folder / "outbox.sqlite3"
        fd = os.open(path, os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
        with os.fdopen(fd, "r+b"):
            _check(os.fstat(fd), stat.S_ISREG)
        with closing(sqlite3.connect(path)) as connection:
            yield folder / "auth.json", Journal(connection)
