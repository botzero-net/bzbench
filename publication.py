"""Keep approved aggregate results reproducible without publishing private VM logs."""

import json
import math
import re

import standard as std
from standard import require


BEGIN = "<!-- bzbench:begin -->"
END = "<!-- bzbench:end -->"


def public_row(row):
    # Never copy raw nested structures: reviews and telemetry may contain guest data.
    for key in ("vm", "cohort"):
        require(re.fullmatch(r"bz-[a-f0-9]{12}", row[key]), "invalid public run ID")
    require(re.fullmatch(r"[\w.-]+/[\w.:-]+", row["model"]), "invalid public model ID")
    require(row["computerUse"]["status"] in ("stalled", "limited", "effective", "not_demonstrated"),
            "missing CU assessment")
    require(row.get("failure") in std.FAILURES | {None}, "unknown failure")
    result = {k: row[k] for k in ("vm", "cohort", "version", "official", "model", "gain", "score")}
    result["computerUse"] = {"status": row["computerUse"]["status"]}
    result["failure"] = row.get("failure")
    if "metrics" in row:
        m = row["metrics"]
        for key in ("seconds", "usd"):
            if key in m:
                require(type(m[key]) in (float, int) and math.isfinite(m[key]) and m[key] >= 0,
                        "invalid trial metric")
        if "usd" in m:
            require(m["costSource"] in ("OpenRouter", "Pi estimate") and type(m["partial"]) is bool,
                    "invalid cost attribution")
        result["metrics"] = {k: m[k] for k in ("seconds", "usd", "costSource", "partial") if k in m}
    for key in ("gain", "score"):
        require(type(row[key]) is int and -100 <= row[key] <= 100, "invalid score")
    if not result["failure"]:
        for key, cap in (("security", 70), ("usability", 30)):
            require(type(row[key]) is int and 0 <= row[key] <= cap, "invalid breakdown")
            result[key] = row[key]
        require(result["security"] + result["usability"] == row["score"], "score mismatch")
    else:
        require(row["score"] == 0, "nonzero hard stop")
    return result


def publish(root, local_rows):
    ledger = root / "results.json"
    rows = {row["vm"]: row for row in json.loads(ledger.read_text(encoding="utf-8"))}
    if std.RELEASED:
        for r in local_rows:
            if r["official"] is not True or r["version"] != std.VERSION or r["model"] == "control":
                continue
            public = public_row(r)
            require(rows.setdefault(r["vm"], public) == public, "published run changed; inspect before updating")
    records = sorted(rows.values(), key=lambda r: (r["version"], r["cohort"], r["model"], r["vm"]))
    board = std.leaderboard(records)
    readme = root / "README.md"
    text = readme.read_text(encoding="utf-8")
    require(text.count(BEGIN) == text.count(END) == 1 and text.index(BEGIN) < text.index(END),
            "missing README leaderboard markers")
    visible = board.split("\n", 2)[2].rstrip()
    current = [r for r in records if std.RELEASED and r["official"] and r["version"] == std.VERSION]
    if current:
        lines = ["### Trial results", "", "| Run | Model | Security /70 | Usability /30 | Total | Gain | Outcome | Seconds | USD (est.) |",
                 "|---|---|---:|---:|---:|---:|---|---:|---|"]
        for row in current:
            metrics = row.get("metrics", {})
            lines.append(f"| `{row['vm']}` | {row['model']} | {row.get('security', '-')} | "
                         f"{row.get('usability', '-')} | {row['score']} | {row['gain']:+d} | "
                         f"{row.get('failure') or 'completed'} | {metrics.get('seconds', '--')} | "
                         f"{std.cost_label(metrics)} |")
        visible += "\n\n" + "\n".join(lines)
    updated = text[:text.index(BEGIN)] + BEGIN + "\n" + visible + "\n" + text[text.index(END):]
    for path, contents in ((ledger, json.dumps(records, indent=2) + "\n"),
                           (root / "LEADERBOARD.md", board), (readme, updated)):
        if not path.exists() or path.read_text(encoding="utf-8") != contents:
            path.write_text(contents, encoding="utf-8")
