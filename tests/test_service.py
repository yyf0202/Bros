"""Exercise the installer only against a temporary HOME and simulated processes."""

import json
import plistlib
import subprocess
import time
import urllib.error
from pathlib import Path
from types import SimpleNamespace

import pytest

from service import agents, installer

CODE = "fixture-pairing-code"
TOKEN = "fixture-node-token"
SECRET = "fixture-inherited-secret"
PROFILE = "studio-2"


def options(**changes):
    defaults = dict(
        profile=PROFILE,
        command="install",
        name="Studio $(ignored) ; one",
        providers="local,codex",
        allow_model=["codex=example"],
        no_update=False,
        lan=None,
        port=48742,
        node_port=48743,
        tls_port=48745,
        server="http://127.0.0.1:48743",
        fingerprint=None,
    )
    return SimpleNamespace(**(defaults | changes))


def deny(*args, **kwargs):
    raise AssertionError("Unexpected external access")


def immediate(check, seconds=25):
    result = check()
    if not result:
        raise RuntimeError("simulated timeout")
    return result


class VirtualMac:
    """Fake launchctl registration, pairing, local API and status. No sockets or commands."""

    def __init__(self):
        self.home = agents.home_for(PROFILE)
        self.auth = self.home / "worker/auth.json"
        self.root = self.home / "runtime/version A"
        self.jobs = {role: agents.Agent(PROFILE, role) for role in agents.ROLES}
        self.loaded = {}
        self.actions = []
        self.verifications = []
        self.pair_requests = 0
        self.fail_start = None
        self.fail_pair = False
        self.runs = []
        self.serial = 100

    def launchctl(self, argv, **kwargs):
        binary, command, target, *args = argv
        assert binary == "/bin/launchctl" and not kwargs.get("shell")
        if command == "bootstrap":
            path = Path(args[0])
            data = plistlib.loads(path.read_bytes())
            target += "/" + data["Label"]
        role = target.rsplit(".", 1)[-1]
        job = self.jobs[role]
        assert target == job.target
        if command == "print":
            pid = self.loaded.get(role)
            text = f"job = {{\n  state = running\n  pid = {pid}\n}}" if pid else ""
            return subprocess.CompletedProcess(argv, 0 if pid else 1, text)
        self.actions.append((command, role))
        if command == "bootstrap":
            assert path == job.path and role not in self.loaded
            if self.fail_start == role:
                self.fail_start = None
                return subprocess.CompletedProcess(argv, 1)
            self.serial += 1
            self.loaded[role] = self.serial
            if role == "worker":
                self.status("idle")
        else:
            assert command == "bootout"
            del self.loaded[role]
        return subprocess.CompletedProcess(argv, 0)

    def status(self, state, age=0):
        body = dict(
            pid=self.loaded["worker"],
            state=state,
            at=time.time() - age,
            version=installer.updater.VERSION,
            providers=["local"],
        )
        installer.save(self.home / "worker/status.json", json.dumps(body).encode())

    def api(self, url, route="state", body=None):
        if url == "http://127.0.0.1:48743":
            raise urllib.error.HTTPError(url, 404, "worker only", {}, None)
        assert url == "http://127.0.0.1:48742"
        if route == "nodes/pair":
            assert body == {}
            self.pair_requests += 1
            return {"code": CODE}
        assert route == "state"
        return {"server_version": installer.updater.VERSION, "runs": self.runs}

    def verify(self, argv, *, cwd, env, input):
        assert cwd == self.root
        assert argv[-2:] == ["--pair-only", "--pair-stdin"]
        assert "--server" in argv
        assert all(secret not in repr((argv, env)) for secret in (CODE, TOKEN, SECRET))
        self.verifications.append(input)
        if self.fail_pair:
            return subprocess.CompletedProcess(argv, 1)
        if not self.auth.exists():
            installer.save(self.auth, json.dumps({"token": TOKEN}).encode())
        return subprocess.CompletedProcess(argv, 0)


@pytest.fixture(autouse=True)
def isolated(tmp_path, monkeypatch):
    home = tmp_path / "Test User"
    home.mkdir(mode=0o700)
    monkeypatch.setenv("HOME", str(home))
    assert Path.home() == home
    for key in ("OPENAI_API_KEY", "BROS_TOKEN", "PYTHONPATH", "HTTPS_PROXY"):
        monkeypatch.setenv(key, SECRET)
    # Deny all real processes/network even if the installer adds new calls.
    monkeypatch.setattr(subprocess, "Popen", deny)
    monkeypatch.setattr(installer.socket, "socket", deny)
    monkeypatch.setattr(installer.ssl, "get_server_certificate", deny)
    for name in ("available", "api", "trust", "identity", "private_ip"):
        monkeypatch.setattr(installer, name, deny)
    monkeypatch.setattr(agents, "subprocess", SimpleNamespace(run=deny))
    monkeypatch.setattr(installer, "subprocess", SimpleNamespace(run=deny))
    return home


@pytest.fixture
def mac(isolated, monkeypatch):
    machine = VirtualMac()
    monkeypatch.setattr(agents.subprocess, "run", machine.launchctl)
    monkeypatch.setattr(installer.subprocess, "run", machine.verify)
    monkeypatch.setattr(installer, "prepare", lambda home: machine.root)
    monkeypatch.setattr(installer, "available", lambda host, port: None)
    monkeypatch.setattr(installer, "api", machine.api)
    monkeypatch.setattr(agents, "wait_for", immediate)
    monkeypatch.setattr(installer, "wait_for", immediate)
    return machine


def test_profile_isolation_and_labels(isolated):
    assert agents.home_for("main") == isolated / ".bros"
    assert agents.home_for(PROFILE) == isolated / ".bros/profiles" / PROFILE
    assert len({agents.label(p, r) for p in ("main", PROFILE) for r in agents.ROLES}) == 10
    for invalid in ("", "../x", "/tmp/abs", "a/b", "a.b", "1", "UPPER", "a\n", "a " * 4, "a" * 26):
        with pytest.raises(ValueError):
            agents.Agent(invalid, "worker")
    with pytest.raises(ValueError):
        agents.Agent(PROFILE, "other")
    assert not list(isolated.iterdir())


def test_plist_boundary_and_repeat_install(mac, capsys):
    args = options()
    installer.install(args)
    assert set(mac.loaded) == {"worker", "hub", "ingress"}
    assert mac.verifications == [(CODE + "\n").encode()]
    for role, pid in mac.loaded.items():
        job = mac.jobs[role]
        assert job.info() == dict(registered=True, installed=True, pid=pid, state="running")
        assert job.path.stat().st_mode & 0o777 == 0o600
        data = job.read()
        assert data["Label"] == job.label and data["WorkingDirectory"] == str(mac.root)
        assert data["RunAtLoad"] and data["KeepAlive"] and data["Umask"] == 0o077
        assert data["StandardErrorPath"] == data["StandardOutPath"] == str(mac.home / f"logs/{role}.log")
        assert Path(data["StandardErrorPath"]).stat().st_mode & 0o777 == 0o600
        env = data["EnvironmentVariables"]
        assert env["HOME"] == str(Path.home()) and env["BROS_MANAGED"] == "1"
        assert env["BROS_READY_FILE"] == str(mac.home / "worker/status.json")
        assert env["BROS_WORKER_CACHE"] == str(mac.home / "versions")
        assert all(secret not in str(data) for secret in (CODE, TOKEN, SECRET))
        argv = data["ProgramArguments"]
        assert argv[:6] == [str(mac.root / ".venv/bin/python"), "-E", "-s", "-B", "-u", "-m"]
        assert "--pair-only" not in argv and "--pair-stdin" not in argv
        assert "--auto-update" in argv
        assert ("--worker-only" in argv) == (role == "ingress")
        if role == "worker":
            assert argv[6] == "worker" and argv[argv.index("--name") + 1] == args.name
            assert argv[argv.index("--allow-model") + 1] == "codex=example"
            assert argv[argv.index("--server") + 1] == "http://127.0.0.1:48742"
    original = mac.auth.read_bytes()
    pids = mac.loaded.copy()
    mac.actions.clear()
    installer.install(args)
    assert mac.pair_requests == 1 and mac.verifications[-1] is None
    assert mac.auth.read_bytes() == original and mac.loaded == pids and not mac.actions
    output = capsys.readouterr()
    assert all(secret not in str(output) for secret in (CODE, TOKEN, SECRET))


def test_join_has_no_hub_no_embedded_pin_or_pair_code(mac, monkeypatch):
    pin = "d" * 64

    def trust(server, expected, dest):
        assert server == "https://127.0.0.1:48745" and expected == pin
        installer.save(dest, b"fixture public certificate")

    monkeypatch.setattr(installer, "trust", trust)
    installer.install(
        options(command="join", server="https://127.0.0.1:48745", fingerprint=pin, no_update=True)
    )
    assert set(mac.loaded) == {"worker"} and not mac.pair_requests
    assert mac.verifications == [None]
    args = mac.jobs["worker"].read()["ProgramArguments"]
    assert args[args.index("--ca-file") + 1] == str(mac.home / "worker/hub.pem")
    assert "--auto-update" not in args and pin not in str(args)
    with pytest.raises(ValueError):
        installer.install(options(command="join"))
    assert len(mac.verifications) == 1


@pytest.mark.parametrize("conflict", ["foreign", "symlink", "missing"])
def test_never_replace_unowned_login_item(mac, conflict):
    job = mac.jobs["worker"]
    if conflict == "foreign":
        installer.save(job.path, plistlib.dumps(dict(Label=job.label, EnvironmentVariables={})))
    if conflict == "symlink":
        job.path.parent.mkdir(parents=True)
        job.path.symlink_to(mac.home / "not-a-plist")
    if conflict == "missing":
        mac.loaded["worker"] = 555
    with pytest.raises(ValueError):
        job.put(agents.spec(PROFILE, "worker", mac.root, ["worker"]))
    assert not mac.actions
    if conflict == "foreign":
        assert plistlib.loads(job.path.read_bytes())["EnvironmentVariables"] == {}
    elif conflict == "symlink":
        assert job.path.is_symlink()
    else:
        assert not job.path.exists() and mac.loaded["worker"] == 555


@pytest.mark.parametrize("bad", ["shared", "symlink", "worker-link", "log-link"])
def test_reject_insecure_state_or_log(mac, isolated, bad):
    target = isolated / "elsewhere"
    target.mkdir(mode=0o700)
    if bad == "symlink":
        mac.home.parent.mkdir(parents=True)
        mac.home.symlink_to(target, target_is_directory=True)
    else:
        mac.home.mkdir(parents=True, mode=0o700)
        if bad == "shared":
            mac.home.chmod(0o755)
        elif bad == "worker-link":
            (mac.home / "worker").symlink_to(target, target_is_directory=True)
        else:
            (mac.home / "logs").mkdir()
            (mac.home / "logs/hub.log").symlink_to(target / "external")
    with pytest.raises(ValueError):
        installer.install(options())
    assert not mac.loaded and not list(target.iterdir())


def test_new_install_failure_removes_partial_jobs_and_preserves_pairing(mac):
    mac.fail_start = "worker"
    with pytest.raises(RuntimeError):
        installer.install(options())
    assert not mac.loaded and all(not j.path.exists() for j in mac.jobs.values())
    assert mac.auth.exists()
    installer.install(options())
    assert mac.pair_requests == 1 and mac.verifications[-1] is None


@pytest.mark.parametrize("failure", ["pair", "worker", "ingress"])
def test_failed_upgrade_restores_old_jobs_and_stopped_state(mac, failure):
    installer.install(options())
    mac.jobs["ingress"].stop()
    original = {r: j.read() for r, j in mac.jobs.items()}
    previous = mac.auth.read_bytes()
    mac.fail_pair = failure == "pair"
    mac.fail_start = failure
    with pytest.raises(RuntimeError):
        installer.install(options(no_update=True))
    assert {r: j.read() for r, j in mac.jobs.items()} == original
    assert set(mac.loaded) == {"hub", "worker"}
    assert mac.auth.read_bytes() == previous and mac.pair_requests == 1


def test_preflight_refuses_active_jobs_and_server_profile_collision(mac):
    with pytest.raises(ValueError):
        installer.install(options(node_port=48742))
    installer.install(options())
    mac.actions.clear()
    with pytest.raises(ValueError):
        installer.install(options(command="join"))
    mac.status("busy")
    with pytest.raises(ValueError):
        installer.install(options(no_update=True))
    mac.status("idle", age=90)
    pid = mac.loaded["worker"]
    assert installer.health(mac.home, pid)["state"] == "stale"
    assert not installer.health(mac.home, pid + 1)
    for status in ("queued", "running", "cancelling"):
        mac.runs = [dict(status=status)]
        with pytest.raises(ValueError):
            installer.install(options(no_update=True))
    assert not mac.actions


def test_lan_registration_is_worker_only_and_uses_verified_certificate(mac, monkeypatch):
    host = "127.0.0.2"

    def identity(directory, address):
        assert address == host
        installer.save(directory / "hub.pem", b"fixture-cert")

    def certificate(endpoint, timeout):
        assert endpoint == (host, 48745)
        return "fixture-cert"

    monkeypatch.setattr(installer, "identity", identity)
    monkeypatch.setattr(installer.ssl, "get_server_certificate", certificate)
    installer.install(options(lan=host))
    hub = mac.jobs["hub"].read()["ProgramArguments"]
    lan = mac.jobs["lan"].read()["ProgramArguments"]
    assert "--worker-only" not in hub and "--tls-host" not in hub
    assert hub[hub.index("--advertise") + 1] == host
    assert "--worker-only" in lan and lan[lan.index("--tls-host") + 1] == host
    installer.install(options())
    assert "lan" not in mac.loaded and not mac.jobs["lan"].path.exists()
    assert mac.pair_requests == 1


def test_prepare_reuses_only_unchanged_snapshot(isolated, monkeypatch):
    source = isolated / "source"
    source.mkdir()
    for name in ("VERSION", "release.pub", "updater.py", "pyproject.toml", "uv.lock", "LICENSE"):
        (source / name).write_text("fixture")
    for package in ("server", "worker", "service", "client"):
        (source / package).mkdir()
        (source / package / "fixture.py").write_text("# fixture")
    (source / "client" / "ignore.json").write_text("not installed")
    calls = []

    def sync(argv, *, cwd, check, env):
        assert argv[:4] == ["uv", "sync", "--locked", "--no-dev"] and check
        assert "VIRTUAL_ENV" not in env and "UV_PROJECT_ENVIRONMENT" not in env
        calls.append(cwd)
        installer.save(cwd / ".venv/bin/python", b"not executable")

    monkeypatch.setenv("VIRTUAL_ENV", "not-the-runtime")
    monkeypatch.setenv("UV_PROJECT_ENVIRONMENT", "not-the-runtime")
    monkeypatch.setattr(installer, "ROOT", source)
    monkeypatch.setattr(installer.subprocess, "run", sync)
    home = agents.home_for(PROFILE)
    root = installer.prepare(home)
    assert installer.prepare(home) == root and calls == [root]
    assert not (root / "client/ignore.json").exists()
    (root / "worker/fixture.py").write_text("changed")
    with pytest.raises(ValueError):
        installer.prepare(home)
    (source / "server/link.py").symlink_to(source / "updater.py")
    with pytest.raises(ValueError):
        installer.prepare(home)
    assert calls == [root]


def test_managed_worker_limit_changes_only_the_soft_limit(monkeypatch):
    import resource
    import sys

    from worker.__main__ import configure_file_limit

    changes = []
    monkeypatch.setattr(sys, "platform", "darwin")
    monkeypatch.setattr(resource, "getrlimit", lambda _: (256, 16384))
    monkeypatch.setattr(resource, "setrlimit", lambda kind, limits: changes.append(limits))
    monkeypatch.delenv("BROS_MANAGED", raising=False)
    configure_file_limit()
    assert not changes
    monkeypatch.setenv("BROS_MANAGED", "1")
    configure_file_limit()
    assert changes == [(8192, 16384)]
    monkeypatch.setattr(resource, "getrlimit", lambda _: (256, 1024))
    configure_file_limit()
    assert changes[-1] == (1024, 1024)
    monkeypatch.setattr(resource, "getrlimit", lambda _: (65536, 65536))
    configure_file_limit()
    assert len(changes) == 2


def test_ssh_tunnel_only_for_known_loopback_target(tmp_path):
    import base64

    from service.tunnel import tunnel_args

    key = base64.b64encode(
        bytes.fromhex("0000000b") + b"ssh-ed25519" + bytes.fromhex("00000020") + b"a" * 32
    ).decode()
    url = "https://127.0.0.1:48744"
    args = tunnel_args(tmp_path, "user@studio.local", key, url, 48745)
    assert args[0] == "/usr/bin/ssh" and args[-1] == "user@studio.local"
    assert "127.0.0.1:48744:127.0.0.1:48745" in args
    assert "StrictHostKeyChecking=yes" in args and "ForwardAgent=no" in args
    assert "ExitOnForwardFailure=yes" in args and "BatchMode=yes" in args
    assert key not in str(args)
    assert key in (tmp_path / "worker/known_hosts").read_text()
    for target in ("-evil@host.local", "foo;whoami@studio.local", "user@public.invalid"):
        with pytest.raises(ValueError):
            tunnel_args(tmp_path, target, key, url, 48745)
    with pytest.raises(ValueError):
        tunnel_args(tmp_path, "user@studio.local", key, "http://127.0.0.1:48744", 48745)
    with pytest.raises(ValueError):
        tunnel_args(tmp_path, "user@studio.local", key[:-1] + "Q", url, 48745)


def test_tunnel_identity_never_uses_pairing_code(tmp_path, monkeypatch):
    import base64

    from service import tunnel
    from service.tls import identity

    key = base64.b64encode(
        bytes.fromhex("0000000b") + b"ssh-ed25519" + bytes.fromhex("00000020") + b"b" * 32
    ).decode()
    cert = identity(tmp_path, "127.0.0.1")
    monkeypatch.setattr(tunnel.getpass, "getuser", lambda: "guest")
    monkeypatch.setattr(tunnel.subprocess, "check_output", lambda *args, **kwargs: "studio")
    read = Path.read_text
    monkeypatch.setattr(
        Path,
        "read_text",
        lambda p, *a, **kw: ("ssh-ed25519 " + key) if p.name.endswith(".pub") else read(p, *a, **kw),
    )
    info = tunnel.ssh_info(cert, 48745)
    assert info["mode"] == "ssh" and info["address"] == "guest@studio.local"
    assert "--ssh guest@studio.local" in info["command"]
    assert "--fingerprint" in info["command"] and "--host-key" in info["command"]
    assert "mkdir -p -m 700" in info["command"]
    assert "--pair" not in info["command"]
