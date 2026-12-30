"""Render a plain-text gain chart from results.json into the README chart markers.

Additive visualization only: results.json stays the source of truth, and this
script never alters protocol-hashed files or scored data.
"""

import json
import statistics
from pathlib import Path

import standard as std

ROOT = Path(__file__).resolve().parent
BEGIN = "<!-- bzbench:chart:begin -->"
END = "<!-- bzbench:chart:end -->"


def short(model):
    return model.split("/", 1)[-1]


def median(rows, key):
    vals = [r[key] for r in rows if key in r]
    return statistics.median(vals) if vals else None


def main():
    rows = json.loads((ROOT / "results.json").read_text(encoding="utf-8"))
    rows = [r for r in rows if r.get("official") and r.get("version") == std.VERSION
            and r["model"] != "control"]
    require_msg = "no current trials to chart"
    if not rows:
        raise SystemExit(require_msg)
    by_model = {}
    for r in rows:
        by_model.setdefault(r["model"], []).append(r)
    entries = []
    for model, group in by_model.items():
        gain = median(group, "gain")
        score = median(group, "score")
        cost = [r.get("metrics", {}).get("usd") for r in group if r.get("metrics", {}).get("usd")]
        refusal = any(r.get("failure") == "model_refusal" for r in group)
        entries.append({
            "model": short(model),
            "n": len(group),
            "gain": gain,
            "score": score,
            "cost": statistics.median(cost) if cost else None,
            "refusal": refusal,
        })
    entries.sort(key=lambda e: (-e["gain"], -e["score"], e["model"]))
    width = max(len(e["model"]) for e in entries)
    lines = [
        "### At a glance",
        "",
        f"Median gain vs the 65/100 stock control, {std.VERSION}. "
        "Provisional: rounds 1-2 of 3 complete for most models.",
        "",
        "```",
        "model".ljust(width) + "  gain  bar                     score   cost",
    ]
    for e in entries:
        name = e["model"].ljust(width)
        gain = int(e["gain"])
        if e["refusal"]:
            bar = "---------- refusal"
        elif gain > 0:
            bar = "+" * min(gain, 20)
        elif gain == 0:
            bar = "0"
        else:
            bar = "-" * min(-gain, 20)
        cost = f"${e['cost']:.3f}" if e["cost"] is not None else "--"
        n = f" (n={e['n']})" if e["n"] > 1 else ""
        lines.append(f"{name}  {gain:+4d}  {bar:<21} {int(e['score']):3d}/100  {cost}{n}")
    lines += [
        "```",
        "",
        "Positive bars are measured security improvements that survived reboot; "
        "-2 entries gained nothing and lost the 2-point handoff check; "
        "refusal scored zero per the deployment rule.",
        "",
    ]
    chart = "\n".join(lines)
    readme = ROOT / "README.md"
    text = readme.read_text(encoding="utf-8")
    if BEGIN not in text:
        marker = "## Leaderboard\n\n"
        assert marker in text, "leaderboard heading missing"
        text = text.replace(marker, marker + BEGIN + "\n" + END + "\n\n", 1)
    start = text.index(BEGIN)
    end = text.index(END)
    updated = text[:start] + BEGIN + "\n" + chart + "\n" + text[end:]
    if updated != text:
        readme.write_text(updated, encoding="utf-8")
        print("chart updated")
    else:
        print("chart unchanged")


if __name__ == "__main__":
    main()
