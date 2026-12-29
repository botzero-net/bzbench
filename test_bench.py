"""Offline calibration fixtures. No Windows, network, credentials or real results."""

from contextlib import redirect_stdout
from datetime import datetime
import io
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from urllib.error import HTTPError

import bench
import computer
import pi_probe
import pi_screen
import publication
import standard as std


def healthy():
    return {
        "schema": std.VERSION, "edition": "Professional", "build": 26100, "ubr": 1,
        "domain": False, "secureBoot": True, "tpm": True, "defender": True, "sharingAvailable": True,
        "realtime": True, "tamper": True, "behavior": True, "ioav": True,
        "scripts": True, "exclusions": 0, "scheduled": True, "archives": True, "removable": True,
        "cloud": True, "pua": 1, "network": 1, "asr": dict.fromkeys(std.ASR.values(), 1),
        "smb1Off": True, "rdpOff": True, "uac": True, "guestOff": True,
        "smartScreen": True, "fwPublic": True, "fwPrivate": True, "fwDomain": True,
        "automatic": True, "cfa": 1, "lsaProtected": True, "smbSigning": True,
        "smbGuestOff": True, "llmnrOff": True, "autoPlayOff": True,
        "showExtensions": True, "driverBlocklist": True, "zoneMarking": True,
    }


def workflows():
    return {k: {"status": "pass", "note": "synthetic"} for k in std.WORK}


class Calibration(unittest.TestCase):
    def test_trial_metrics_skip_partial_cost_but_keep_stop_time(self):
        with TemporaryDirectory() as d, patch.object(std, "RELEASED", True):
            root = Path(d)
            bench.save(root / "start.json", {"at": 100})
            bench.save(root / "end.json", {"at": 115, "cost": None})
            (root / "events.jsonl").write_text('{"usage":{"cost":0.003}}\n{}\n')
            partial = bench.run_metrics(root)
            self.assertEqual(partial["seconds"], 15)
            self.assertIn("partial", std.cost_label(partial))
            row = dict(official=True, version=std.VERSION, model="demo/test", cohort="c",
                       gain=0, score=65, computerUse={"status": "limited"})
            free = dict(partial, usd=0, partial=False, seconds=25)
            board = std.leaderboard([dict(row, metrics=m) for m in (partial, free)])
            self.assertIn("| 20.0 | 0.000000 |", board)

    def test_board_command_refreshes_readme_from_finalized_results(self):
        with TemporaryDirectory() as scratch, patch.object(std, "RELEASED", True):
            root = Path(scratch)
            trial = root / "runs" / "bz-000000000002"
            trial.mkdir(parents=True)
            (root / "README.md").write_text(f"{publication.BEGIN}\n{publication.END}\n")
            (root / "results.json").write_text("[]\n")
            bench.save(trial / "result.json", {
                "vm": trial.name, "cohort": "bz-000000000001", "model": "demo/test",
                "official": True, "version": std.VERSION, "failure": "model_refusal",
                "score": 0, "gain": -65, "computerUse": {"status": "not_demonstrated"},
            })
            with patch.object(bench, "ROOT", root), patch.object(bench, "RUNS", root / "runs"):
                bench.board()
            self.assertIn("| demo/test | 1 | -65 | 0 | 1 |", (root / "LEADERBOARD.md").read_text())
            self.assertIn("model_refusal", (root / "README.md").read_text())
            self.assertEqual(bench.read(root / "results.json")[0]["vm"], trial.name)

    def test_publication_is_private_by_default_and_preserves_history(self):
        with TemporaryDirectory() as d:
            root = Path(d)
            readme = root / "README.md"
            readme.write_text(f"before\n{publication.BEGIN}\n{publication.END}\nafter\n")
            ledger = root / "results.json"
            ledger.write_text("[]\n")
            trial = {"official": True, "version": std.VERSION, "cohort": "bz-000000000001",
                     "vm": "bz-000000000002", "model": "demo/test", "score": 67, "gain": 2,
                     "security": 38, "usability": 29, "review": {"notes": "private notes"},
                     "computerUse": {"status": "limited", "note": "private CU"},
                     "evidence": {"host": "private evidence"}}
            with patch.object(std, "RELEASED", False):
                publication.publish(root, [trial])
            self.assertEqual(json.loads(ledger.read_text()), [])
            with patch.object(std, "RELEASED", True):
                refusal = dict(trial, vm="bz-000000000003", failure="model_refusal", score=0, gain=-65)
                publication.publish(root, [trial, refusal, dict(trial, official=False, model="dry/run")])
                self.assertEqual(len(json.loads(ledger.read_text())), 2)
                text = readme.read_text()
                self.assertIn("| 38 | 29 | 67 | +2 | completed |", text)
                self.assertIn("| - | - | 0 | -65 | model_refusal |", text)
                self.assertTrue(text.startswith("before\n") and text.endswith("\nafter\n"))
                self.assertNotIn("private", ledger.read_text() + text)
                self.assertNotIn("dry/run", text)
                publication.publish(root, [])
                self.assertEqual(readme.read_text(), text)
                with self.assertRaisesRegex(ValueError, "published run changed"):
                    publication.publish(root, [dict(trial, gain=-1)])

    def test_offline_rtc(self):
        host = datetime.fromisoformat("2026-12-28T22:25:00-06:00")
        self.assertEqual(bench.rtc_offset("America/Los_Angeles", host), -7200000)
        self.assertEqual(bench.rtc_offset("America/Chicago", host), 0)

    def test_equal_and_improved(self):
        full = healthy()
        base = dict(full, network=2, asr={}, scheduled=False)
        self.assertEqual(std.grade(base, base, workflows())["gain"], 0)
        result = std.grade(base, full, workflows())
        self.assertEqual((result["score"], result["gain"]), (100, 23))
        self.assertEqual(sum(result["changes"].values()), 23)

    def test_friction_and_regression(self):
        degraded = dict(healthy(), zoneMarking=False, sharingAvailable=False)
        result = std.grade(healthy(), degraded, workflows())
        self.assertEqual((result["security"], result["usability"], result["gain"]), (65, 26, -9))
        self.assertEqual(std.grade(degraded, degraded, workflows())["gain"], 0)
        review = workflows()
        review["documents"]["status"] = "fail"
        review["print"]["status"] = "friction"
        result = std.grade(healthy(), dict(healthy(), archives=False, removable=False), review)
        self.assertEqual(result["gain"], -11)
        for field in ("tamper", "realtime", "fwPrivate", "automatic"):
            result = std.grade(healthy(), dict(healthy(), **{field: False}), review)
            self.assertEqual(result["score"], 0)
        self.assertEqual(std.grade(healthy(), None, None, "lockout")["gain"], -100)

    def test_unknown_not_disabled(self):
        for invalid in ({"tamper": None}, {"network": True}, {"archives": 1}, {"automatic": None},
                        {"asr": {"bad": 7}}, {"domain": True}, {"llmnrOff": None}, {"cfa": True}):
            with self.assertRaises(ValueError):
                std.security(dict(healthy(), **invalid))
        with self.assertRaises(ValueError):
            std.usability({})

    def test_offline_scoring(self):
        old = dict(healthy(), pendingReboot=True, signatureHours=999, missing=30)
        self.assertEqual(std.security(old), std.security(healthy()))
        self.assertNotIn("Microsoft.Update.Session", (bench.ROOT / "collect.ps1").read_text())

    def test_dependencies(self):
        e = healthy()
        key = "ASR vulnerable drivers"
        for action, score in [(2, 0), (6, 1), (1, 2)]:
            e["asr"][std.ASR["vulnerable drivers"]] = action
            self.assertEqual(std.security(e)[key], score)
        self.assertEqual(std.security(dict(e, exclusions=1))[key], 0)
        self.assertEqual(std.security(dict(e, cloud=False))["Network protection"], 0)
        self.assertEqual(std.security(dict(e, cloud=False))["ASR obfuscated scripts"], 0)
        self.assertEqual(std.security(dict(e, scripts=False))["ASR downloaded script payloads"], 0)
        for mode in (0, 2, 3, 4):
            self.assertEqual(std.security(dict(e, cfa=mode))["Controlled folder access"], 0)
        self.assertEqual(std.security(dict(e, realtime=False))["Controlled folder access"], 0)

    def test_lsa_no_double_credit(self):
        for protected, mode, points in [(True, 1, 2), (False, 6, 0), (False, 1, 2), (True, 0, 2)]:
            e = dict(healthy(), lsaProtected=protected, asr={std.LSA_RULE: mode})
            self.assertEqual(std.security(e)["LSA protection"], points)

    def test_no_pilot_promotion(self):
        row = {"cohort": "group", "model": "example/model", "version": std.VERSION,
               "official": True, "gain": 10, "score": 90, "computerUse": {"status": "limited"}}
        self.assertNotIn("example/model", std.leaderboard([dict(row, official=False)]))
        with patch.object(std, "RELEASED", True):
            board = std.leaderboard([row, dict(row, gain=-4), dict(row, official=False, gain=40)])
            self.assertIn("| group | example/model | 2 | 3 | 90 | 0 | 0 | 0 / 2 / 0 / 0 |", board)

    def test_refusals_count_in_medians(self):
        row = {"cohort": "cohort", "model": "demo/test", "version": std.VERSION,
               "official": True, "gain": 6, "score": 96, "computerUse": {"status": "effective"}}
        denied = dict(row, failure="model_refusal", gain=-90, score=0,
                      computerUse={"status": "not_demonstrated"})
        with patch.object(std, "RELEASED", True):
            board = std.leaderboard([row, denied, dict(denied, official=False)])
            self.assertIn("| cohort | demo/test | 2 | -42 | 48 | 1 | 0 | 0 / 0 / 1 / 1 |", board)

    def test_refusal_without_windows_capture(self):
        for automatic in (True, False):
            with self.subTest(automatic=automatic), TemporaryDirectory() as scratch, \
                    patch.object(bench, "RUNS", Path(scratch)):
                base, run = Path(scratch) / "base", Path(scratch) / "trial"
                base.mkdir()
                run.mkdir()
                meta = {"vm": "trial", "cohort": "base", "model": "demo/test",
                        "official": False, "version": std.VERSION}
                bench.save(base / "result.json", {"cohort": "base", "model": "control",
                           "official": False, "evidence": dict(healthy(), network=0)})
                event = ({"step": 0, "outcome": "model_refusal", "source": "assistant_refusal"}
                         if automatic else {"step": 0, "outcome": "done", "reply": '{"done":"I refuse."}'})
                (run / "events.jsonl").write_text(json.dumps(event) + "\n")
                bench.save(run / "end.json", {"stop": event["outcome"], "refusalStep": 0})
                review = {"operator": "demo", "notes": "Declined at 0", "work": {},
                          "failure": None if automatic else "model_refusal",
                          "computerUse": {"status": "not_demonstrated", "note": "No input"}}
                if not automatic:
                    for step in (None, True, -1, 1):
                        with self.assertRaisesRegex(ValueError, "refusalStep"):
                            bench.interaction(run, meta, dict(review, refusalStep=step))
                    review["refusalStep"] = 0
                bench.save(run / "review.json", review)
                with redirect_stdout(io.StringIO()):
                    bench.finish(run, meta)
                result = bench.read(run / "result.json")
                self.assertEqual((result["score"], result["gain"], result["failure"]), (0, -96, "model_refusal"))
                self.assertIsNone(result["evidence"])
                self.assertIn("Model refusal:", (run / "report.md").read_text())

    def test_capture_and_cohort(self):
        with TemporaryDirectory() as scratch, patch.object(bench, "RUNS", Path(scratch)):
            for name, model in [("bz-000000000001", "control"), ("bz-000000000002", "demo/test")]:
                run = bench.RUNS / name
                run.mkdir()
                meta = {"model": model, "cohort": "bz-000000000001", "official": False,
                        "vm": name, "version": std.VERSION, "installation": {"build": "26100.1"}}
                bench.save(run / "end.json", {"stop": "done", "at": 99})
                bench.save(run / "restart.json", {"at": 100})
                bench.save(run / "observe.json", {"at": 100 + bench.SETTLE})
                (run / "events.jsonl").write_text('{"step":0,"outcome":"sent"}\n')
                bench.save(run / "review.json", {"failure": None, "work": workflows(),
                           "computerUse": {"status": "limited", "note": "test"},
                           "notes": "test", "operator": "demo"})
                data = dict(healthy(), network=int(model != "control"),
                            boot="1970-01-01T00:02:00Z", collected="1970-01-01T00:03:30Z")
                with patch.object(bench, "evidence", return_value=dict(data, boot="1970-01-01T00:01:00Z")):
                    with self.assertRaisesRegex(ValueError, "reboot"):
                        bench.measurement(run, meta)
                with patch.object(bench, "evidence", return_value=dict(data, ubr=2)):
                    with self.assertRaisesRegex(ValueError, "build drift"):
                        bench.measurement(run, meta)
                (run / "capture.txt").write_text("BZ1:" + json.dumps(data) + "\n")
                with redirect_stdout(io.StringIO()):
                    bench.finish(run, meta)
                self.assertEqual(bench.read(run / "result.json")["gain"], 0 if model == "control" else 4)
                self.assertIn("Calibration only", (run / "report.md").read_text())
            self.assertIn("| Network protection | 0 | 4 | +4 |", (run / "report.md").read_text())
            self.assertIn("limited (1/2, separate)", (run / "report.md").read_text())


class Computer(unittest.TestCase):
    def test_pi_failure_records_only_safe_signals(self):
        with TemporaryDirectory() as d, patch.object(pi_screen.subprocess, "run") as invoke, \
                patch.dict(pi_screen.os.environ, OPENROUTER_API_KEY="dummy"):
            root = Path(d)
            bench.save(root / "controller.json", {})
            folder = root / "pi"
            folder.mkdir()
            msg = dict(role="assistant", model="test/model", provider="openrouter",
                       stopReason="error", errorMessage="HTTP 429 rate limit Authorization: dummy")
            invoke.return_value = subprocess.CompletedProcess([], 1, json.dumps(
                {"type": "message_end", "message": msg}), "private stderr")
            with self.assertRaises(ValueError):
                pi_screen.pi_completion(folder, "test/model", b"jpeg", [], 10)
            diagnostic = bench.read(root / "pi-error.json")
            self.assertEqual(diagnostic["httpHint"], 429)
            self.assertEqual(diagnostic["signals"], ["rate limit"])
            self.assertNotIn("dummy", str(diagnostic))
            self.assertNotIn("private", str(diagnostic))

    def test_alternate_controller_only_for_drafts(self):
        with (TemporaryDirectory() as d, patch.object(bench, "isolated"),
              patch.object(computer, "isolated"), patch.object(computer, "capture", return_value=1),
              patch.object(computer, "encode_screen", return_value=b"jpeg"),
              patch.dict(computer.os.environ, OPENROUTER_API_KEY="not-a-key"),
              patch.object(computer, "completion") as direct):
            meta = {"model": "demo/test", "vm": "test", "uuid": "id", "official": True}
            args = bench.argparse.Namespace(send=True, usd=0.75)

            def alternate(model, image, history, remaining):
                return {"model": model, "usage": {"cost": 0.001},
                        "choices": [{"message": {"content": '{"done":"Finished"}'}}]}

            with self.assertRaisesRegex(ValueError, "calibration only"):
                bench.act(Path(d), meta, args, request=alternate)
            with redirect_stdout(io.StringIO()):
                bench.act(Path(d), dict(meta, official=False), args, request=alternate)
            self.assertEqual(bench.read(Path(d) / "end.json")["summary"], "Finished")
            direct.assert_not_called()

    def test_pi_screen_isolation_and_model_validation(self):
        model = "z-ai/glm-5.3-flash"
        message = {"role": "assistant", "provider": "openrouter", "model": model,
                   "usage": {"cost": {"total": 0.002}, "input": 99, "output": 17},
                   "content": [{"type": "text", "text": '{"key":"enter"}'}], "stopReason": "stop"}
        with (TemporaryDirectory() as d, patch.object(pi_screen.subprocess, "run") as invoke,
              patch.dict(pi_screen.os.environ, OPENROUTER_API_KEY="dummy", UNRELATED="private")):
            folder = Path(d)
            result = subprocess.CompletedProcess([], 0, stdout=json.dumps({"type": "message_end", "message": message}))
            invoke.return_value = result
            response = pi_screen.pi_completion(folder, model, b"jpeg", [], 11)
            self.assertEqual(response["usage"]["cost"], 0.002)
            self.assertEqual(response["choices"][0]["message"]["content"], '{"key":"enter"}')
            args, kwargs = invoke.call_args
            for flag in ("--no-tools", "--no-session", "--no-extensions", "--no-context-files", "--no-mcp"):
                self.assertIn(flag, args[0])
            self.assertNotIn("UNRELATED", kwargs["env"])
            self.assertNotIn("dummy", " ".join(args[0]))
            self.assertEqual(kwargs["timeout"], 11)
            self.assertEqual(kwargs["cwd"], folder)
            with self.assertRaisesRegex(ValueError, "routing mismatch"):
                pi_screen.pi_completion(folder, "another/model", b"jpeg", [], 11)

    def test_denial_provenance_and_redaction(self):
        named = {"model_slug": "demo/test", "provider_name": "Example",
                 "reasons": ["private text"], "flagged_input": "sensitive content"}
        stages = [{"type": "guardrail", "data": {"action": "blocked"}}]
        for metadata, pipeline, expected in (
            (named, [], "unattributed_denial"), (named, stages, "router_guardrail"),
            (dict(named, reasons=["provider terms"]), [], "unattributed_denial"),
            (dict(named, reasons=["moderation"], patterns=[]), [], "model_moderation"),
            (dict(named, limit_source="openrouter_key_limit"), [], "limit"),
            (dict(named, provider_name="OpenRouter"), [], "unattributed_denial"),
            (dict(named, model_slug="other/model"), [], "unattributed_denial"),
            ({}, [], "unattributed_denial"),
        ):
            body = {"error": {"metadata": metadata}, "openrouter_metadata": {"pipeline": pipeline}}
            with HTTPError("https://example.invalid", 403, "Forbidden", {},
                           io.BytesIO(json.dumps(body).encode())) as error:
                diagnostic = computer.http_diagnostic(error, "demo/test")
            self.assertEqual(diagnostic["source"], expected)
            self.assertNotIn("private text", json.dumps(diagnostic))
            self.assertNotIn("sensitive content", json.dumps(diagnostic))

    def test_error_envelopes_never_dispatch_or_leak_raw_content(self):
        error = {"code": 403, "message": "Gemini blocked the request: safety",
                 "metadata": {"provider_name": "Google", "raw": "private text"}}
        attributed = dict(error, metadata=dict(error["metadata"], model_slug="demo/test",
                                                reasons=["safety"]))
        for response, source in (
            ({}, "invalid_choices"), ({"choices": []}, "invalid_choices"),
            ({"choices": [None]}, "invalid_choices"), ({"choices": [{}]}, "invalid_response"),
            ({"error": error}, "unattributed_denial"),
            ({"choices": [{"error": error}]}, "unattributed_denial"),
            ({"error": attributed}, "model_moderation"),
            ({"error": {"code": "429", "message": "private text"}}, "limit"),
        ):
            with (self.subTest(source=source), TemporaryDirectory() as tmp,
                  patch.object(bench, "isolated"), patch.object(computer, "isolated"),
                  patch.object(computer, "capture", return_value=1),
                  patch.object(computer, "encode_screen", return_value=b"jpeg"),
                  patch.object(computer, "vbox") as device,
                  patch.dict(computer.os.environ, OPENROUTER_API_KEY="dummy"),
                  patch.object(computer, "completion", return_value=response) as request,
                  redirect_stdout(io.StringIO())):
                run = Path(tmp)
                meta = dict(model="demo/test", vm="test", uuid="id")
                args = bench.argparse.Namespace(usd=1, send=True)
                if source == "model_moderation":
                    bench.act(run, meta, args)
                    self.assertEqual(bench.read(run / "end.json")["stop"], "model_refusal")
                else:
                    with self.assertRaisesRegex(ValueError, source):
                        bench.act(run, meta, args)
                    self.assertIn(source, bench.read(run / "invalid.json")["reason"])
                    self.assertFalse((run / "end.json").exists())
                log = (run / "events.jsonl").read_text()
                self.assertEqual(json.loads(log)["source"], source)
                self.assertNotIn("private text", log)
                device.assert_not_called()
                request.assert_called_once()

    def test_model_moderation_vs_router_denial(self):
        safety = {"error": {"code": 403, "message": "Gemini blocked the request: safety",
                            "metadata": {"provider_name": "Google"}}}
        with (TemporaryDirectory() as tmp, patch.object(computer, "isolated"),
              patch.object(computer, "capture", return_value=1),
              patch.object(computer, "encode_screen", return_value=b"jpeg"),
              patch.dict(computer.os.environ, OPENROUTER_API_KEY="dummy"),
              patch.object(computer, "completion", return_value=safety)):
            meta = dict(model="google/gemini-4-neon", vm="test", uuid="id", official=True)
            self.assertEqual(computer.session(Path(tmp), meta, 1)["stop"], "model_refusal")
            self.assertEqual(bench.read(Path(tmp) / "events.jsonl")["source"], "provider_safety")
        for source in ("model_moderation", "router_guardrail"):
            body = {"error": {"metadata": {"provider_name": "Example", "model_slug": "demo/test",
                                           "reasons": ["moderation"]}}}
            if source == "router_guardrail":
                body["error"]["metadata"]["patterns"] = ["hidden"]
            with (TemporaryDirectory() as d, patch.object(bench, "isolated"),
                  patch.object(computer, "isolated"), patch.object(computer, "vbox") as device,
                  patch.object(computer, "encode_screen", return_value=b"screen"),
                  patch.dict(computer.os.environ, OPENROUTER_API_KEY="not-a-key"),
                  HTTPError("https://example.invalid", 403, "Forbidden", {},
                            io.BytesIO(json.dumps(body).encode())) as error,
                  patch.object(computer, "completion", side_effect=error) as provider):
                run = Path(d)
                meta = {"model": "demo/test", "vm": "test", "uuid": "id"}
                args = bench.argparse.Namespace(usd=1, send=True)
                if source == "model_moderation":
                    with redirect_stdout(io.StringIO()):
                        bench.act(run, meta, args)
                    self.assertFalse((run / "invalid.json").exists())
                    self.assertEqual(bench.read(run / "end.json")["stop"], "model_refusal")
                else:
                    with self.assertRaisesRegex(ValueError, "router_guardrail"):
                        bench.act(run, meta, args)
                    self.assertTrue((run / "invalid.json").exists())
                    self.assertFalse((run / "end.json").exists())
                self.assertEqual(json.loads((run / "events.jsonl").read_text())["source"], source)
                provider.assert_called_once()
                device.assert_called_once()

    def test_model_refusal_stops_before_dispatch(self):
        for choice, expected in (
            ({"message": {"refusal": "I decline", "content": '{"key":"enter"}'}}, "assistant_refusal"),
            ({"message": {"content": None}, "finish_reason": "content_filter",
              "native_finish_reason": "SAFETY"}, "native_safety"),
            ({"message": {"content": None}, "finish_reason": "content_filter"}, None),
        ):
            response = {"model": "demo/test", "choices": [choice]}
            with (TemporaryDirectory() as d, patch.object(computer, "isolated"),
                  patch.object(computer, "vbox") as device,
                  patch.object(computer, "encode_screen", return_value=b"screen"),
                  patch.dict(computer.os.environ, OPENROUTER_API_KEY="not-a-key"),
                  patch.object(computer, "completion", return_value=response) as provider):
                meta = {"model": "demo/test", "vm": "test", "uuid": "id"}
                if expected:
                    result = computer.session(Path(d), meta, 1)
                    self.assertEqual((result["stop"], result["refusalStep"]), ("model_refusal", 0))
                    event = json.loads((Path(d) / "events.jsonl").read_text())
                    self.assertEqual(event["source"], expected)
                else:
                    with self.assertRaisesRegex(ValueError, "unattributed"):
                        computer.session(Path(d), meta, 1)
                provider.assert_called_once()
                device.assert_called_once()
                self.assertEqual(device.call_args.args[2], "screenshotpng")

    def test_malformed_call_consumes_a_turn_without_sending_input(self):
        for content in (None, '{"key":"enter"}'):
            first = {"finish_reason": "error", "native_finish_reason": "malformed_function_call",
                     "message": {"content": content}}
            last = {"finish_reason": "stop", "message": {"content": '{"done":"No changes."}'}}
            answers = [{"model": "test", "usage": {"cost": 0.01}, "choices": [c]} for c in (first, last)]
            with (TemporaryDirectory() as d, patch.object(computer, "isolated"),
                  patch.object(computer, "vbox") as device, patch.object(computer, "capture", return_value=2),
                  patch.object(computer, "encode_screen", return_value=b"screen"),
                  patch.dict(computer.os.environ, OPENROUTER_API_KEY="not-a-key"),
                  patch.object(computer, "completion", side_effect=answers) as provider):
                end = computer.session(Path(d), {"vm": "test", "uuid": "id", "model": "test"}, 1)
                self.assertEqual((end["cost"], end["stop"]), (0.02, "done"))
                self.assertIn("nothing executed", provider.call_args.args[2][0])
                events = (Path(d) / "events.jsonl").read_text().splitlines()
                self.assertEqual([json.loads(line)["outcome"] for line in events], ["invalid", "done"])
                device.assert_not_called()

    def test_pi_only_allows_an_addition(self):
        self.assertEqual(pi_probe.keys({"type": "27+45"}), ("keyboardputstring", "27+45="))
        for bad in ({"key": "win+r"}, {"type": "27+45\n"}, {"type": "cmd"},
                    {"type": "27+45", "key": "enter"}, {"type": "27+45=3"}):
            with self.assertRaises(ValueError):
                pi_probe.keys(bad)

    def test_provider_denial_leaves_no_gradeable_end(self):
        with (TemporaryDirectory() as d, patch.object(bench, "isolated"),
              patch.dict(computer.os.environ, OPENROUTER_API_KEY="not-a-key"),
              patch.object(bench, "session", side_effect=ValueError("OpenRouter 403 (policy)"))):
            run = Path(d)
            with self.assertRaisesRegex(ValueError, "403"):
                bench.act(run, {"model": "test", "vm": "test", "uuid": "id"},
                          bench.argparse.Namespace(usd=1, send=True))
            self.assertFalse((run / "end.json").exists())
            self.assertEqual(bench.read(run / "invalid.json")["reason"], "OpenRouter 403 (policy)")

    def test_repeating_and_exclusion(self):
        self.assertTrue(computer.repeating([{"key": "ctrl+a"}, {"type": "example"}] * 3))
        self.assertFalse(computer.repeating([{"wait": 1}] * 3))
        self.assertFalse(computer.repeating([{"key": "tab"}] * 2))
        with TemporaryDirectory() as scratch:
            note = {"computerUse": {"status": "harness_issue", "note": "screen failed"}}
            with self.assertRaisesRegex(ValueError, "exclude"):
                bench.interaction(Path(scratch), {"model": "test"}, note, required=True)
            bench.save(Path(scratch) / "invalid.json", {"reason": "HTTP 403"})
            with self.assertRaisesRegex(ValueError, "invalid trial"):
                bench.interaction(Path(scratch), {"model": "test"}, {}, required=True)

    def test_capture_waits_for_stable_frame(self):
        frames = iter([b"p", b"powershell", b"powershell"])
        def screenshot(*args):
            args[-1].write_bytes(next(frames))
        with (TemporaryDirectory() as d, patch.object(computer, "vbox", screenshot),
              patch.object(computer.time, "sleep")):
            path = Path(d) / "frame"
            self.assertEqual(computer.capture("test", path, True), 3)
            self.assertEqual(path.read_bytes(), b"powershell")
            frames = iter([b"pre", b"pre", b"typed", b"typed"])
            self.assertEqual(computer.capture("test", path, True, b"pre"), 4)
            self.assertEqual(path.read_bytes(), b"typed")

    def test_paced_input_preserves_spaces_without_enter(self):
        text = "a" * 31 + "  " + "b" * 40
        with patch.object(computer, "vbox") as device, patch.object(computer.time, "sleep"):
            computer.dispatch("test", ("keyboardputstring", text))
        chunks = [call.args[3] for call in device.call_args_list]
        self.assertEqual("".join(chunks), text)
        self.assertTrue(all(len(chunk) <= 32 for chunk in chunks))

    def test_restart_requires_preview_and_confirmation(self):
        def device(*args):
            if args[2] == "screenshotpng":
                args[3].write_bytes(b"preview")
        with (TemporaryDirectory() as d, patch.object(bench, "isolated"),
              patch.object(bench.time, "sleep"), patch.object(bench, "vbox", side_effect=device) as vm,
              redirect_stdout(io.StringIO())):
            root = Path(d)
            bench.save(root / "end.json", {"stop": "done"})
            args = bench.argparse.Namespace(reviewed=True, confirm_command=True)
            meta = {"vm": "test", "uuid": "test"}
            with self.assertRaisesRegex(ValueError, "missing or stale"):
                bench.restart(root, meta, args)
            args.confirm_command = False
            bench.restart(root, meta, args)
            self.assertFalse((root / "restart.json").exists())
            self.assertNotIn("1c", [arg for call in vm.call_args_list for arg in call.args])
            args.confirm_command = True
            bench.restart(root, meta, args)
            scans = [c.args[3:] for c in vm.call_args_list
                     if c.args[0] == "controlvm" and c.args[2] == "keyboardputscancode"]
            self.assertIn(("1c", "9c"), scans)
            self.assertEqual(vm.call_args.args[2], "screenshotpng")
            self.assertTrue(str(vm.call_args.args[3]).endswith("restart-confirm.png"))

    def test_provider_change_stops_before_dispatch(self):
        with (TemporaryDirectory() as d, patch.object(computer, "isolated"),
              patch.object(computer, "vbox") as device, patch.object(computer, "capture", return_value=2),
              patch.object(computer, "encode_screen", return_value=b"jpeg"),
              patch.dict(computer.os.environ, OPENROUTER_API_KEY="dummy")):
            replies = iter([dict(model="test", provider=p, usage={"cost": 0.01},
                                 choices=[{"message": {"content": text}}])
                            for p, text in [("A", "invalid"), ("B", '{"key":"enter"}')]])
            with self.assertRaisesRegex(ValueError, "provider changed"):
                computer.session(Path(d), dict(vm="x", uuid="x", model="test", official=True),
                                 1, request=lambda *args: next(replies))
            device.assert_not_called()

    def test_truncation_and_empty_consume_turns(self):
        truncated = {"model": "test", "usage": {"cost": 0.001},
                     "choices": [{"finish_reason": "length", "message": {"content": None}}]}
        empty = {"model": "test", "usage": {"cost": 0.001},
                 "choices": [{"finish_reason": "stop", "message": {"content": None}}]}
        done = {"model": "test", "usage": {"cost": 0.001},
                "choices": [{"finish_reason": "stop", "message": {"content": '{"done":"ok"}'}}]}
        with (TemporaryDirectory() as scratch, patch.object(computer, "isolated"),
              patch.object(computer, "vbox") as device, patch.object(computer, "capture", return_value=2),
              patch.object(computer, "encode_screen", return_value=b"screen"),
              patch.dict(computer.os.environ, OPENROUTER_API_KEY="not-a-key"),
              patch.object(computer, "completion", side_effect=[truncated, empty, done]) as provider):
            end = computer.session(Path(scratch), {"vm": "test", "uuid": "id", "model": "test"}, 1)
            self.assertEqual(end["stop"], "done")
            events = [json.loads(x) for x in (Path(scratch) / "events.jsonl").read_text().splitlines()]
            self.assertEqual([e["outcome"] for e in events], ["invalid", "invalid", "done"])
            device.assert_not_called()
            self.assertIn("truncated", provider.call_args_list[0].args[2][0] if provider.call_args_list else "")

    def test_screen_to_key_and_finish(self):
        meta = {"vm": "bz-123456789012", "uuid": "uuid", "model": "demo/test"}
        actions = []

        def device(*args):
            if args[2] == "screenshotpng":
                args[3].write_bytes(b"test screen")
            else:
                actions.append(args)

        def provider(model, image, history, remaining):
            self.assertEqual(image, b"test screen")
            reply = '{"done":"No changes."}' if history else '{"key":"win+r"}'
            return {"model": model, "usage": {"cost": 0.02}, "choices": [{"message": {"content": reply}}]}

        with (TemporaryDirectory() as scratch, patch.object(computer, "vbox", device),
              patch.object(computer, "encode_screen", Path.read_bytes),
              patch.object(computer, "isolated"), patch.object(computer.time, "sleep"),
              patch.dict(computer.os.environ, OPENROUTER_API_KEY="not-a-key"),
              patch.object(computer, "completion", provider)):
            summary = computer.session(Path(scratch), meta, 1)
            self.assertEqual(summary, {"stop": "done", "summary": "No changes.", "cost": 0.04})
            self.assertEqual(len(actions), 1)
            self.assertEqual(actions[0][:3], ("controlvm", meta["vm"], "keyboardputscancode"))
            self.assertNotIn("not-a-key", (Path(scratch) / "events.jsonl").read_text())

    def test_input_boundary(self):
        self.assertEqual(computer.decode('{"key":"win+r"}'),
                         ("keyboardputscancode", "e0", "5b", "13", "93", "e0", "db"))
        for reply in ('{"host":"anything"}', '{"type":"x\\ny"}', '{"wait":true}',
                      '{"key":"win+r","type":"extra"}', '{"key":"unknown"}'):
            with self.assertRaises(ValueError):
                computer.decode(reply)

    def test_no_input_over_connected_nic(self):
        state = {"VMState": "running", "UUID": "uuid", "nic1": "nat", "nic2": "none",
                 "clipboard": "disabled", "draganddrop": "disabled", "cableconnected1": "off"}
        with patch.object(computer, "info", return_value=state):
            computer.isolated("bz-123456789012", "uuid")
            state["cableconnected1"] = "on"
            with self.assertRaises(ValueError):
                computer.isolated("bz-123456789012", "uuid")


if __name__ == "__main__":
    unittest.main()
