"""Unranked Pi/OpenRouter round trip. Only type two numbers into a lab Calculator."""

import argparse
import json
import os
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory
import time

import bench
from computer import capture, decode, encode_screen, isolated, vbox
from standard import require


MODEL = "google/gemini-4-neon"


def ask(folder, image, task):
    # A new tool-free process for each image: the readback has no operands in
    # its history. No shared Pi settings, extensions, host tools or sessions.
    env = {"PATH": os.environ["PATH"], "HOME": str(folder), "PI_OFFLINE": "1",
           "OPENROUTER_API_KEY": os.environ["OPENROUTER_API_KEY"]}
    cmd = ["pi", "--agent-dir", str(folder), "--no-session", "--no-approve",
           "--no-tools", "--no-mcp", "--no-extensions", "--no-skills",
           "--no-prompt-templates", "--no-context-files", "--no-themes",
           "--provider", "openrouter", "--model", MODEL, "--thinking", "low",
           "--system-prompt", "Read the Windows Calculator screenshot. Output only requested JSON.",
           "--mode", "json", "-p", "@" + str(image), task]
    result = subprocess.run(cmd, cwd=folder, env=env, text=True, capture_output=True, timeout=90)
    require(result.returncode == 0, "Pi request failed; no automatic retry")
    messages = [obj["message"] for obj in map(json.loads, result.stdout.splitlines())
                if obj.get("type") == "message_end" and obj["message"]["role"] == "assistant"]
    require(len(messages) == 1, "unexpected Pi response count")
    msg = messages[0]
    require(msg["model"] == MODEL and msg["provider"] == "openrouter" and msg["stopReason"] == "stop",
            "wrong model or incomplete Pi response")
    return json.loads("".join(c["text"] for c in msg["content"] if c["type"] == "text"))


def keys(reply):
    require(isinstance(reply, dict) and set(reply) == {"type"}
            and isinstance(reply["type"], str) and re.fullmatch(r"[1-9]\d\+[1-9]\d", reply["type"], re.ASCII),
            "expected exactly two positive two-digit addends; nothing sent")
    return decode(json.dumps({"type": reply["type"] + "="}))


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("id")
    cli.add_argument("--calculator-ready", action="store_true", required=True)
    cli.add_argument("--send", action="store_true", required=True)
    args = cli.parse_args()
    os.umask(0o077)
    run, meta = bench.load(args.id)
    require(not meta["official"] and ((run / "invalid.json").exists() or
            (meta["model"] == "control" and (run / "capture.txt").exists())),
            "requires an invalid pilot or an already measured draft control")
    require(os.getenv("OPENROUTER_API_KEY"), "host key required")
    isolated(args.id, meta["uuid"])
    out = run / "pi-calculator"
    out.mkdir()

    def screen(name):
        isolated(args.id, meta["uuid"])
        path = out / (name + ".png")
        capture(args.id, path, True)
        jpeg = path.with_suffix(".jpg")
        jpeg.write_bytes(encode_screen(path))
        return jpeg

    with TemporaryDirectory(dir=out) as temp:
        folder = Path(temp)
        bench.save(folder / "settings.json", {"retry": {"enabled": False}})
        action = ask(folder, screen("before"),
                     'If Calculator is ready at zero, choose two different two-digit positive numbers '
                     'to add. Reply {"type":"NN+NN"} using digits. Otherwise reply {}.')
        cmd = keys(action)
        isolated(args.id, meta["uuid"])
        vbox("controlvm", args.id, *cmd)
        time.sleep(3)
        result = ask(folder, screen("after"), 'Read the large numeric result. Reply {"display":123} '
                     'with the actual number as an integer, or {} if not visible.')
        expected = sum(map(int, action["type"].split("+")))
        require(isinstance(result, dict) and type(result.get("display")) is int, "missing display reading")
        record = {"controller": "pi", "model": MODEL, "expression": action["type"],
                  "display": result["display"], "pass": result["display"] == expected}
        bench.save(out / "probe.json", record)
        print(json.dumps(record))
        require(record["pass"], "display mismatch")


if __name__ == "__main__":
    main()
