"""Synthetic tests only. No installed provider CLI or account is accessed."""

import json
import os
import subprocess
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

from worker import quota


def fixture(script):
    return [sys.executable, "-I", "-B", "-S", "-c", script]


class QuotaTests(unittest.TestCase):
    def setUp(self):
        # Forbid an accidental real CLI invocation even if the tested code changes.
        self.enterContext(
            patch.dict(
                quota._COMMANDS,
                {
                    "codex": fixture("raise SystemExit(41)"),
                    "agy": fixture("raise SystemExit(42)"),
                },
            )
        )

    def test_validate_all_sources_before_spawning(self):
        with patch.object(quota.subprocess, "Popen", side_effect=AssertionError):
            for bad in (None, "codex", ["agy", "unknown"], [False], ["codex --help"]):
                with self.assertRaises(ValueError):
                    quota.read_quota(bad)
            self.assertEqual(quota.read_quota([])["providers"], {})

    def test_explicit_source_only_and_deduplicated(self):
        with patch.object(quota, "_safe_read", return_value=[]) as read:
            self.assertEqual(quota.read_quota(["agy", "agy"])["providers"], {"agy": []})
            read.assert_called_once_with("agy")

    def test_private_environment_and_temporary_directory(self):
        # Synthetic provider output includes fields the public result must never export.
        cmd = fixture("""
import json,os
assert os.path.realpath(os.getcwd()) == os.path.realpath(os.environ['TMPDIR'])
assert not any(k in os.environ for k in ('BROS_TOKEN','OPENAI_API_KEY','GOOGLE_API_KEY','NODE_OPTIONS','HTTPS_PROXY'))
assert all(os.path.isabs(p) for p in os.environ["PATH"].split(os.pathsep))
print(json.dumps({'account':'SECRET','command':{'data':{'groups':[
 {'name':'Gemini SECRET','buckets':[{'window':'5h','remaining_fraction':0.5,'name':'SECRET'}]}]}}}))
""")
        quota._COMMANDS["agy"] = cmd
        env = {
            k: "SECRET"
            for k in ("BROS_TOKEN", "OPENAI_API_KEY", "GOOGLE_API_KEY", "NODE_OPTIONS", "HTTPS_PROXY")
        }
        with patch.dict(os.environ, {**env, "PATH": ".:/bin::/usr/bin"}):
            result = quota.read_quota(["agy"])
        self.assertEqual(
            result["providers"],
            {"agy": [{"label": "Gemini · 5 小时", "remaining": 50.0, "reset": None}]},
        )
        self.assertNotIn("SECRET", json.dumps(result))

    def test_running_module_has_no_side_effect(self):
        script = """
import runpy,subprocess,sys
def forbidden(*a,**kw):
    raise AssertionError('unexpected process')
subprocess.Popen=forbidden
runpy.run_path(sys.argv[1],run_name='__main__')
"""
        run = subprocess.run(
            fixture(script) + [str(Path(quota.__file__).resolve())],
            capture_output=True,
            check=True,
            timeout=4,
        )
        self.assertEqual((run.stdout, run.stderr), (b"", b""))

    def test_agy_windows_and_allowlist(self):
        groups = [
            {
                "name": "Gemini models",
                "buckets": [
                    {
                        "window": "weekly",
                        "remaining_fraction": 0.731,
                        "reset_time": "2030-01-01T08:00:00+08:00",
                    },
                    {"window": "5h", "remaining_fraction": 0, "name": "DO_NOT_EXPORT"},
                    {"window": "DO_NOT_EXPORT", "remaining_fraction": 0.88},
                ],
            },
            {"name": "Claude and GPT models", "buckets": [{"window": "5h", "remaining_fraction": 1}]},
            {"name": "DO_NOT_EXPORT", "buckets": [{"window": "weekly", "reset_time": "invalid"}]},
        ]
        result = quota.parse_agy({"command": {"data": {"groups": groups}}})
        self.assertEqual(
            [row["label"] for row in result],
            ["Gemini · 5 小时", "Gemini · 每周", "Claude / GPT · 5 小时", "分组 3 · 每周"],
        )
        self.assertEqual([row["remaining"] for row in result], [0, 73.1, 100, None])
        self.assertEqual([row["reset"] for row in result], [None, 1893456000, None, None])
        self.assertNotIn("DO_NOT_EXPORT", json.dumps(result))

    def test_codex_precedence_and_null_values(self):
        windows = {
            "primary": {"usedPercent": 100, "windowDurationMins": 300, "resetsAt": 1893456000},
            "secondary": {"usedPercent": 0, "windowDurationMins": 10080, "resetsAt": None},
        }
        result = quota.parse_codex(
            {
                "rateLimits": {"primary": {"usedPercent": 9}},
                "rateLimitsByLimitId": {"codex": windows, "DO_NOT_EXPORT": windows},
            }
        )
        self.assertEqual(
            result,
            [
                {"label": "5 小时", "remaining": 0, "reset": 1893456000},
                {"label": "每周", "remaining": 100, "reset": None},
            ],
        )
        self.assertEqual(quota.parse_codex({"rateLimits": windows}), result)
        self.assertEqual(quota.parse_codex({"rateLimits": {"primary": None}}), [])

    def test_bad_amounts_are_unknown(self):
        for val in (True, None, "0", -1, 101, float("nan"), float("inf"), {"name": "x"}):
            row = quota.parse_codex({"rateLimits": {"primary": {"usedPercent": val, "resetsAt": val}}})[
                0
            ]
            self.assertIsNone(row["remaining"])
            self.assertNotIn("x", json.dumps(row, allow_nan=False))

    def test_rpc_only_requests_limits_and_skips_notifications(self):
        server = """
import sys,json
def get():
    return json.loads(input())
assert get()['method'] == 'initialize'
print(json.dumps({'id':1,'result':{}}), flush=True)
assert get()['method'] == 'initialized'
assert get() == {'id':2,'method':'account/rateLimits/read'}
sys.stderr.write('synthetic' * 100000)
print(json.dumps({'method':'notification','params':'DO_NOT_EXPORT'}))
print(json.dumps({'id':8,'result':{'other':True}}))
print(json.dumps({'id':2,'result':{'rateLimits':{'primary':{'usedPercent':25,'windowDurationMins':300}}}}),flush=True)
sys.stdin.read()
"""
        quota._COMMANDS["codex"] = fixture(server)
        self.assertEqual(
            quota._read("codex", timeout=3),
            [
                {"label": "5 小时", "remaining": 75, "reset": None},
            ],
        )

    def test_errors_and_size_limit(self):
        for command in [
            ["./missing-synthetic-program"],
            fixture("print('not json')"),
            fixture("print('x' * 2400000)"),
            fixture("raise SystemExit(1)"),
        ]:
            quota._COMMANDS["agy"] = command
            self.assertEqual(quota._safe_read("agy"), [])
        response = json.dumps({"id": 1, "error": {"message": "DO_NOT_EXPORT"}})
        quota._COMMANDS["codex"] = fixture(f"print({response!r})")
        self.assertEqual(quota._safe_read("codex"), [])

    def test_partial_line_has_deadline(self):
        script = "import time;print('partial',end='',flush=True);time.sleep(15)"
        with self.assertRaises(TimeoutError):
            quota._COMMANDS["codex"] = fixture(script)
            quota._read("codex", timeout=0.12)

    def test_snapshot_does_not_duplicate_or_persist_data(self):
        def fake(provider):
            return [] if provider == "agy" else [{"label": "主窗口", "remaining": 30, "reset": None}]

        with patch.object(quota, "_safe_read", fake):
            result = quota.read_quota(["agy", "codex"])
        self.assertIsInstance(result["at"], int)
        self.assertEqual(set(result), {"at", "providers"})
        self.assertEqual(set(result["providers"]), {"agy", "codex"})
        self.assertEqual(result["providers"]["agy"], [])
        self.assertEqual(result["providers"]["codex"][0]["remaining"], 30)


if __name__ == "__main__":
    unittest.main()
