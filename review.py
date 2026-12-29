"""Operator-only keystrokes and screenshots for a headless workflow review."""

import argparse
import json
import os
import time

from bench import load, measurement
from computer import decode, isolated, vbox
from standard import require


def main():
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("id")
    cli.add_argument("steps", nargs="*", help="key chord, :literal text, +seconds or @ for screenshot")
    args = cli.parse_args()
    run, meta = load(args.id)
    require(not (run / "result.json").exists(), "review is closed")
    measurement(run, meta)
    for step in [*args.steps, "@"]:
        isolated(args.id, meta["uuid"])
        if step == "@":
            shot = run / f"review-{time.time_ns()}.png"
            vbox("controlvm", args.id, "screenshotpng", shot)
            print(shot, flush=True)
        elif step.startswith("+"):
            time.sleep(float(step[1:]))
        else:
            action = {"type": step[1:]} if step.startswith(":") else {"key": step}
            vbox("controlvm", args.id, *decode(json.dumps(action)))
            time.sleep(0.5)


if __name__ == "__main__":
    main()
