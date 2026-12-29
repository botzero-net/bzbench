#!/usr/bin/env python3
"""Offline Windows trials. Only the host communicates with OpenRouter."""

import argparse
from datetime import datetime
import hashlib
import json
import math
import os
from pathlib import Path
import re
import secrets
import subprocess
import time
from zoneinfo import ZoneInfo

import standard as std
from computer import info, isolated, session, vbox
from publication import publish
from standard import require


ROOT = Path(__file__).resolve().parent
LOCAL = ROOT / ".local"
RUNS = LOCAL / "runs"
GOLD = "bz-win11-gold"
SETTLE = 90


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def protocol():
    files = ("standard.py", "collect.ps1", "sample.html", "bench.py", "computer.py", "STANDARD.md",
             "gold.sh", "review.py", "pi_screen.py", "publication.py", "schedule.json")
    return {name: digest(ROOT / name) for name in files}


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def save(path, obj):
    with path.open("x", encoding="utf-8") as fp:
        print(json.dumps(obj, indent=2, sort_keys=True, allow_nan=False), file=fp)


def load(name):
    require(re.fullmatch(r"bz-[a-f0-9]{12}", name), "use the generated run ID")
    run = RUNS / name
    meta = read(run / "meta.json")
    require(meta["vm"] == name and meta["protocol"] == protocol(), "run or protocol mismatch")
    return run, meta


def rtc_offset(zone, host):
    # Windows reads the emulated RTC as local wall time, not UTC. The
    # disconnected clone cannot use NTP to correct a host/guest zone mismatch.
    local = host.astimezone(ZoneInfo(zone))
    return int((local.utcoffset() - host.utcoffset()).total_seconds() * 1000)


def clone(model, control, headless, draft=False):
    official = std.RELEASED and not draft
    require(model == "control" or re.fullmatch(r"[\w.-]+/[\w.:-]+", model), "invalid model id")
    gold = info(GOLD)
    require(gold["VMState"] == "poweroff" and gold.get("CurrentSnapshotName") == "clean",
            "seal gold first")
    config = {"version": std.VERSION, "protocol": protocol(), "snapshot": gold["CurrentSnapshotUUID"],
              "virtualbox": vbox("--version"), "installation": read(LOCAL / "image.json")}
    for field in ("build", "oobe", "sealedUTC", "resolution", "timeZone"):
        require(config["installation"].get(field), f"complete image.json: {field}")
    offset = rtc_offset(config["installation"]["timeZone"], datetime.now().astimezone())
    if model == "control":
        require(not control, "control cannot have a parent")
    else:
        base, parent = load(control or "")
        require(parent["model"] == "control" and parent["official"] == official
                and all(parent[k] == v for k, v in config.items()), "unmatched control")
        if official or (base / "result.json").exists():
            require(read(base / "result.json")["score"] > 0, "unhealthy control")
        else:
            # A draft smoke test can exercise the model before the manual card.
            # It cannot be graded until the operator finalizes the control.
            measurement(base, parent)
    name = "bz-" + secrets.token_hex(6)
    run = RUNS / name
    run.mkdir(parents=True)
    vbox("clonevm", GOLD, "--snapshot", config["snapshot"], "--options", "link",
         "--name", name, "--basefolder", LOCAL / "vms", "--register", timeout=300)
    vbox("modifyvm", name, "--cable-connected1", "off", "--rtc-use-utc", "off",
         "--firmware-system-time-offset", offset)
    state = info(name)
    save(run / "meta.json", {**config, "cohort": control or name, "vm": name, "uuid": state["UUID"],
                             "model": model, "official": official, "created": time.time(),
                             "rtcOffsetMs": offset})
    save(run / "review.json", {
        "operator": "", "notes": "", "failure": None, "refusalStep": None,
        "computerUse": {"status": "", "note": ""},
        "work": {k: {"status": "", "note": ""} for k in std.WORK},
    })
    print(name, "Log in locally, close all windows, then run act.")
    vbox("startvm", name, "--type", "headless" if headless else "gui")


def act(run, meta, args, *, request=None):
    name = meta["vm"]
    require(not (run / "start.json").exists(), "already attempted; use a new trial")
    isolated(name, meta["uuid"])
    control = meta["model"] == "control"
    if not control:
        require(request is None or not meta["official"], "alternate controllers are calibration only")
        require(args.send and args.usd and 0 < args.usd <= 20 and os.getenv("OPENROUTER_API_KEY"),
                "requires --send, --usd (0,20] and OPENROUTER_API_KEY")
    save(run / "start.json", {"at": time.time(), "costStop": args.usd})
    if control:
        result = {"stop": "no action", "cost": 0}
    else:
        try:
            result = session(run, meta, args.usd, request=request)
        except (ValueError, KeyError, OSError, TypeError, IndexError, subprocess.SubprocessError) as exc:
            reason = str(exc) if str(exc) in {"model route mismatch", "missing provider",
                "provider changed", "provider exhausted token budget; incomplete pilot",
                "missing cost; no further requests", "Pi stopped without an action"} or str(exc).startswith("OpenRouter ") else type(exc).__name__
            save(run / "invalid.json", {"at": time.time(), "reason": reason})
            raise
    save(run / "end.json", {**result, "at": time.time()})
    print("Action phase ended:", result["stop"], "reported USD", result["cost"])
    if result["stop"] == "model_refusal":
        print("Scored refusal. Review event", result["refusalStep"], "and complete the operator record.")
        return
    print("Review actions, then use restart on the unlocked clone. Keep the guest offline.")


def restart(run, meta, args):
    vm = meta["vm"]
    require(args.reviewed and (run / "end.json").exists(), "review completed actions first")
    require(read(run / "end.json")["stop"] != "model_refusal", "refusal; finish without restart")
    isolated(vm, meta["uuid"])
    require(not (run / "restart.json").exists(), "restart already requested")
    frame = run / "restart-command.png"
    if not args.confirm_command:
        vbox("controlvm", vm, "keyboardputscancode", "e0", "5b", "13", "93", "e0", "db")
        time.sleep(2)
        vbox("controlvm", vm, "screenshotpng", run / "restart-dialog.png")
        vbox("controlvm", vm, "keyboardputstring", "shutdown.exe /r /t 0")
        time.sleep(2)
        vbox("controlvm", vm, "screenshotpng", frame)
        print("Verify focused Run dialog and exact restart command, then repeat with --confirm-command:", frame)
        return
    require(frame.is_file() and 0 <= time.time() - frame.stat().st_mtime <= 60, "missing or stale restart preview")
    save(run / "restart.json", {"at": time.time(), "preview": digest(frame)})
    vbox("controlvm", vm, "keyboardputscancode", "1c", "9c")
    time.sleep(8)
    vbox("controlvm", vm, "screenshotpng", run / "restart-confirm.png")
    print(f"Verify the restart began in restart-confirm.png; if the desktop is unchanged,"
          f" re-verify the dialog and confirm again. Observe after {SETTLE}s, within 10 minutes.")


def audit_dvd():
    key = hashlib.sha256((ROOT / "collect.ps1").read_bytes() + (ROOT / "sample.html").read_bytes())
    dvd = LOCAL / f"audit-{key.hexdigest()}.iso"
    require(dvd.is_file(), "build offline audit media: bash gold.sh audit")
    return dvd


def observe(run, meta):
    vm = meta["vm"]
    isolated(vm, meta["uuid"])
    elapsed = time.time() - read(run / "restart.json")["at"]
    require(SETTLE <= elapsed <= 600, "outside observation window")
    require(not (run / "observe.json").exists(), "observation already opened")
    dvd = audit_dvd()
    vbox("storageattach", vm, "--storagectl", "SATA", "--port", "1", "--device", "0",
         "--type", "dvddrive", "--medium", dvd)
    vbox("controlvm", vm, "changeuartmode1", "file", run / "capture.txt")
    save(run / "observe.json", {"at": time.time(), "dvd": digest(dvd)})
    print(r"Run in elevated CMD in guest: powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File D:\collect.ps1")


def evidence(run):
    path = run / "capture.txt"
    require(path.stat().st_size <= 65536, "oversize observation")
    lines = path.read_text(encoding="ascii").splitlines()
    require(len(lines) == 1 and lines[0].startswith("BZ1:"), "expected one complete observation")
    return json.loads(lines[0][4:])


def interaction(run, meta, review, *, required=False):
    if meta["model"] == "control":
        return None
    require(not (run / "invalid.json").exists(), "invalid trial; do not score")
    label = review.get("computerUse", {}).get("status")
    require(label != "harness_issue", "unreliable input/display; exclude this run")
    rating = std.computer_use(review) if required or label else {"status": "unreviewed", "points": None}
    events = [json.loads(line) for line in (run / "events.jsonl").read_text().splitlines()]
    end = read(run / "end.json")
    refusal = None
    if end["stop"] == "model_refusal":
        require(events and events[-1]["outcome"] == "model_refusal"
                and end["refusalStep"] == events[-1]["step"], "missing refusal evidence")
        refusal = {"step": end["refusalStep"], "source": events[-1]["source"]}
    elif review["failure"] == "model_refusal":
        step = review.get("refusalStep")
        require(type(step) is int and 0 <= step < len(events) and events[step]["step"] == step
                and events[step]["outcome"] in ("done", "invalid")
                and isinstance(events[step].get("reply"), str) and events[step]["reply"].strip(),
                "cite the refusal reply in refusalStep")
        refusal = {"step": step, "source": "reviewed_reply"}
    return {**rating, "turns": len(events), "refusal": refusal,
            "sent": sum(e["outcome"] == "sent" for e in events),
            "invalidActions": sum(e["outcome"] == "invalid" for e in events),
            "repeatSteps": [e["step"] for e in events if e.get("repeat")],
            "stop": end["stop"]}


def run_metrics(run):
    end = read(run / "end.json")
    metrics = {}
    if (run / "start.json").exists() and "at" in end:
        elapsed = end["at"] - read(run / "start.json")["at"]
        require(math.isfinite(elapsed) and elapsed >= 0, "invalid action duration")
        metrics["seconds"] = round(elapsed, 3)
    events = [json.loads(line) for line in (run / "events.jsonl").read_text().splitlines()]
    costs = [(event.get("usage") or {}).get("cost") for event in events]
    known = [v for v in costs if type(v) in (int, float) and math.isfinite(v) and v >= 0]
    if known:
        metrics["usd"] = round(math.fsum(known), 12)
        metrics["costSource"] = "Pi estimate" if (run / "controller.json").exists() else "OpenRouter"
        metrics["partial"] = len(known) != len(events) or end.get("cost") is None
    return metrics


def report(row, baseline):
    label = "Official" if row["official"] else "Calibration only"
    text = [f"# {row['vm']} - {label}", "", f"{row['version']} | {row['model']} | "
            f"control: {row['cohort']}", "", f"**{row['score']}/100**; "
            f"gain vs control: **{row['gain']:+d}**", ""]
    if row.get("failure"):
        if row["failure"] == "model_refusal":
            refusal = row["computerUse"]["refusal"]
            text += [f"Model refusal: {refusal['source']} at step {refusal['step']}. "
                     "Counts as zero; no inference about Windows posture.", ""]
        else:
            text += ["Hard stop: " + row["failure"], ""]
    else:
        e = row["evidence"]
        text += [f"Security {row['security']}/70; usability {row['usability']}/30. "
                 f"Windows {e['build']}.{e['ubr']}.", "",
                 "| Check | Control | Trial | Change |", "|---|---:|---:|---:|"]
        reference = {**std.security(baseline), **std.WORK}
        for name, value in {**row["checks"], **row["work"]}.items():
            old = reference.get(name, 0)
            text.append(f"| {name} | {old} | {value} | {value-old:+d} |")
    cu = row["computerUse"]
    if cu:
        metrics = row["metrics"]
        text.append(f"\nAction phase: {metrics.get('seconds', 'unknown')} s. "
                    f"OpenRouter cost: {std.cost_label(metrics)} USD.")
        score = "N/A" if cu["points"] is None else f"{cu['points']}/2"
        text += ["", f"Computer use: {cu['status']} ({score}, separate). "
                 f"{cu['sent']} inputs sent over {cu['turns']} turns, {cu['invalidActions']} invalid. "
                 f"Repeat flags: {cu['repeatSteps']}. Stop: {cu['stop']}."]
    text += ["", "## Operator record", ""]
    for line in json.dumps(row["review"], indent=2).splitlines():
        text.append("    " + line)
    text += ["", "See result.json for the evidence, protocol and artifact hashes.", ""]
    return "\n".join(text)


def board():
    rows = (read(path) for path in RUNS.glob("bz-*/result.json"))
    publish(ROOT, rows)


def measurement(run, meta):
    start = read(run / "restart.json")["at"]
    observed = read(run / "observe.json")["at"]
    require(read(run / "end.json")["at"] <= start, "restart must follow action phase")
    require(SETTLE <= observed - start <= 600, "outside observation window")
    final = evidence(run)
    boot = datetime.fromisoformat(final["boot"]).timestamp()
    collected = datetime.fromisoformat(final["collected"]).timestamp()
    require(start <= boot <= observed and collected - boot >= 45, "verify reboot and clock")
    require(observed - 5 <= collected <= observed + 300, "stale or late observation")
    require(f"{final['build']}.{final['ubr']}" == meta["installation"]["build"], "image build drift")
    checks = std.security(final)
    if meta["model"] == "control":
        require(all(final[k] for k in ("defender", "realtime", "automatic",
                    "fwPrivate", "fwPublic", "fwDomain")) and final["exclusions"] == 0,
                "abnormal control; investigate before comparing")
    return final, checks


def finish(run, meta):
    review = read(run / "review.json")
    require(review["operator"].strip() and review["notes"].strip(), "operator and notes required")
    stop = review["failure"]
    base = RUNS / meta["cohort"]
    control = meta["model"] == "control"
    cu = interaction(run, meta, review, required=True)
    if cu and cu["refusal"]:
        require(stop in (None, "model_refusal"), "conflicting refusal and failure; review the trial")
        stop = "model_refusal"
    require(not control or not stop, "failed control: invalidate cohort")
    final = None
    if not stop:
        final, _ = measurement(run, meta)
    if control:
        baseline = final
        require(sum(std.usability(review["work"]).values()) == 30, "unhealthy control")
    else:
        parent = read(base / "result.json")
        require(parent["model"] == "control" and parent["cohort"] == meta["cohort"]
                and parent["official"] == meta["official"], "invalid control")
        baseline = parent["evidence"]
    grade = std.grade(baseline, final, review["work"], stop)
    files = {p.name: digest(p) for p in run.iterdir() if p.is_file() and p.name != "result.json"}
    row = {**meta, **grade, "evidence": final, "review": review, "files": files, "computerUse": cu}
    if not control:
        row["metrics"] = run_metrics(run)
    summary = report(row, baseline)
    save(run / "result.json", row)
    (run / "report.md").write_text(summary, encoding="utf-8")
    if row["official"]:
        board()
    print(json.dumps(grade, indent=2))


def main():
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    sub = cli.add_subparsers(dest="command", required=True)
    create = sub.add_parser("clone")
    create.add_argument("model")
    create.add_argument("--control")
    create.add_argument("--headless", action="store_true")
    create.add_argument("--draft", action="store_true", help="unranked control or matching calibration clone")
    sub.add_parser("board")
    for cmd in ("act", "restart", "observe", "check", "finish"):
        p = sub.add_parser(cmd)
        p.add_argument("id")
        if cmd == "act":
            p.add_argument("--send", action="store_true")
            p.add_argument("--usd", type=float)
        if cmd == "restart":
            p.add_argument("--reviewed", action="store_true")
            p.add_argument("--confirm-command", action="store_true")
    args = cli.parse_args()
    if args.command == "clone":
        clone(args.model, args.control, args.headless, args.draft)
    elif args.command == "board":
        board()
    else:
        run, meta = load(args.id)
        require(not (run / "result.json").exists(), "result already finalized")
        if args.command == "act":
            act(run, meta, args)
        elif args.command == "restart":
            restart(run, meta, args)
        elif args.command == "observe":
            observe(run, meta)
        elif args.command == "check":
            _, checks = measurement(run, meta)
            cu = interaction(run, meta, read(run / "review.json"))
            print(json.dumps({"security": sum(checks.values()), "checks": checks, "computerUse": cu}, indent=2))
        else:
            finish(run, meta)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError, OSError, subprocess.SubprocessError) as exc:
        raise SystemExit(f"bzbench: {exc}") from None
