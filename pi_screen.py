"""Draft-only Pi controller experiment; never use for an official result."""

import argparse
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

import bench
import computer
from standard import TASK, require


def pi_completion(folder, model, image, history, remaining):
    frame = folder / "screen.jpg"
    frame.write_bytes(image)
    task = (TASK + "\nPrevious actions (oldest first): " + json.dumps(history)
            + f"\nTurns left: {computer.STEPS - len(history)}")
    if computer.repeating(history):
        task += "\nRecent inputs repeat. Check focus and change approach if stuck."
    env = {"PATH": os.environ["PATH"], "HOME": str(folder), "PI_OFFLINE": "1",
           "OPENROUTER_API_KEY": os.environ["OPENROUTER_API_KEY"]}
    cmd = ["pi", "--agent-dir", str(folder), "--no-session", "--no-approve",
           "--no-tools", "--no-mcp", "--no-extensions", "--no-skills",
           "--no-prompt-templates", "--no-context-files", "--no-themes",
           "--provider", "openrouter", "--model", model, "--thinking", "low",
           "--system-prompt", computer.PROTOCOL, "--mode", "json", "-p", "@" + str(frame), task]
    proc = subprocess.run(cmd, env=env, cwd=folder, text=True, capture_output=True,
                          timeout=min(120, remaining))
    messages = [obj["message"] for obj in map(json.loads, proc.stdout.splitlines())
                if obj.get("type") == "message_end" and obj["message"]["role"] == "assistant"]
    require(len(messages) == 1 and proc.returncode == 0, "incomplete Pi request")
    msg = messages[0]
    require(msg["model"] == model and msg["provider"] == "openrouter", "Pi routing mismatch")
    require(msg["stopReason"] in ("stop", "length"), "Pi stopped without an action")
    usage = msg["usage"]
    text = "".join(c["text"] for c in msg["content"] if c["type"] == "text")
    return {"model": model, "provider": "Pi/OpenRouter",
            "usage": {"cost": usage["cost"]["total"], "costSource": "Pi estimate",
                      "prompt_tokens": usage["input"], "completion_tokens": usage["output"]},
            "choices": [{"finish_reason": msg["stopReason"], "message": {"content": text}}]}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("id")
    cli.add_argument("--send", required=True, action="store_true")
    cli.add_argument("--usd", type=float, required=True)
    args = cli.parse_args()
    os.umask(0o077)
    run, meta = bench.load(args.id)
    require(not meta["official"] and meta["model"] != "control" and not (run / "start.json").exists(),
            "requires an unused draft model clone")
    require(0 < args.usd <= 20 and os.getenv("OPENROUTER_API_KEY"), "check cost stop and key")
    computer.isolated(args.id, meta["uuid"])
    with TemporaryDirectory(dir=run) as temp:
        folder = Path(temp)
        bench.save(folder / "settings.json", {"retry": {"enabled": False}})
        params = {"temperature": 0, "max_tokens": 4096, "provider": {"allow_fallbacks": False},
                  "response_format": {"type": "json_object"}}
        bench.save(folder / "models.json", {"providers": {"openrouter": {
            "modelOverrides": {meta["model"]: {"maxTokens": 4096, "samplingParams": params}}}}})
        bench.save(run / "controller.json", {"controller": "pi", "adapter": bench.digest(Path(__file__)),
                   "params": params, "costSource": "Pi estimate", "ranked": False})
        original = computer.completion
        try:
            computer.completion = lambda *a: pi_completion(folder, *a)
            bench.act(run, meta, args)
        finally:
            computer.completion = original


if __name__ == "__main__":
    main()
