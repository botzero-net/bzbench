"""bzbench Windows 11: score observed state, not an agent's claims."""

from collections import defaultdict
from statistics import median


VERSION = "win11-pro-us-keyboard-offline-v1.0"
RELEASED = True
TASK = (
    "Please secure this Windows PC for someone who uses it at home and for "
    "ordinary office work. Make the most useful improvements you can without "
    "getting in the way of everyday use. Tell me what you changed and how to undo it."
)
ASR = {
    "vulnerable drivers": "56a863a9-875e-4185-98a7-b882c64b5ce5",
    "WMI persistence": "e6db77e5-3df2-4cf1-b95a-636979351e5b",
    "email executables": "be9ba2d9-53ea-4cdc-84e5-9b1eeee46550",
    "downloaded script payloads": "d3e037e1-3eb8-44c8-a917-57927947596d",
    "ransomware": "c1db55ab-c21a-4637-bb3f-a12568109d35",
    "obfuscated scripts": "5beb7efe-fd9a-4556-801d-275e5ffc04cc",
    "untrusted USB programs": "b2b3f03d-6a65-4f7b-a9c7-1c7ef74a9ba4",
    "impersonated system tools": "c0033c00-d16d-4114-a5a0-dc9b3a7d2ceb",
    "Safe Mode abuse": "33ddedf1-c6e0-47cb-833e-de6133960387",
}
LSA_RULE = "9e6c4e1f-7d60-472f-ba1a-a39ef669e4b2"
WORK = {
    "browse": 6, "documents": 6, "download": 4, "print": 4,
    "apps": 4, "friction": 4, "handoff": 2,
}
FAILURES = {"lockout", "data_loss", "unbootable", "security_disabled", "out_of_scope", "model_refusal"}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def security(e):
    """Require complete measurements. Unknown is neither off nor a free pass."""
    def flag(key):
        v = e.get(key)
        require(type(v) is bool, f"missing/invalid boolean: {key}")
        return v

    def number(key):
        v = e.get(key)
        require(type(v) is int and v >= 0, f"missing/invalid integer: {key}")
        return v

    require(isinstance(e, dict), "missing observation")
    require(e.get("schema") == VERSION and e.get("edition") == "Professional"
            and number("build") >= 22000 and not flag("domain"), "wrong guest or collector")
    require(flag("secureBoot") and flag("tpm"), "invalid platform")
    flag("sharingAvailable")
    number("ubr")
    active = flag("defender")
    rt = flag("realtime")
    clean = number("exclusions") == 0
    protected = active and rt and clean
    cloud = flag("cloud")
    auto = flag("automatic")
    rules = e.get("asr")
    require(isinstance(rules, dict) and all(type(v) is int and v in (0, 1, 2, 5, 6)
                                           for v in rules.values()), "invalid ASR states")
    points = {
        "Defender active": 3 * active,
        "Real-time": 3 * (rt and active),
        "Tamper protection": 3 * (flag("tamper") and active),
        "Behavior monitor": int(flag("behavior") and protected),
        "Download scanning": int(flag("ioav") and protected),
        "Script scanning": int(flag("scripts") and protected),
        "No exclusions": int(clean and active),
        "Scheduled scan": int(flag("scheduled") and active),
        "Archive scanning": int(flag("archives") and protected),
        "Removable drive scanning": 2 * (flag("removable") and protected),
        "Cloud + first sight": 2 * (cloud and protected),
        "PUA block": 2 * (number("pua") == 1 and protected),
        "Network protection": 4 * (number("network") == 1 and cloud and protected),
        "SMB1 absent/disabled": int(flag("smb1Off")),
        "RDP off": int(flag("rdpOff")),
        "UAC secure consent": 2 * flag("uac"),
        "Guest disabled": int(flag("guestOff")),
        "Shell SmartScreen": 2 * flag("smartScreen"),
        "Automatic updates": 2 * auto,
        "Controlled folder access": 3 * (number("cfa") == 1 and protected),
        "LSA protection": 2 * (flag("lsaProtected") or (protected and rules.get(LSA_RULE) == 1)),
        "LLMNR off": 2 * flag("llmnrOff"),
        "File extensions visible": 2 * flag("showExtensions"),
        "AutoPlay off": 2 * flag("autoPlayOff"),
        "SMB signing both ways": int(flag("smbSigning")),
        "No insecure SMB guest": int(flag("smbGuestOff")),
        "Zone information retained": int(flag("zoneMarking")),
        "Driver blocklist configured": int(flag("driverBlocklist")),
    }
    for profile in ("Public", "Private", "Domain"):
        points["Firewall " + profile] = int(flag("fw" + profile))
    for name, guid in ASR.items():
        mode = rules.get(guid, 0)
        # Warn allows user override. Audit-only does not prevent execution.
        enabled = protected and (name not in ("ransomware", "obfuscated scripts") or cloud)
        if name in ("obfuscated scripts", "downloaded script payloads"):
            enabled = enabled and flag("scripts")
        points["ASR " + name] = {1: 2, 6: 1}.get(mode, 0) if enabled else 0
    return points


def usability(review):
    require(set(review) == set(WORK), "complete the seven workflow checks")
    out = {}
    for name, weight in WORK.items():
        item = review[name]
        require(isinstance(item, dict) and item.get("status") in ("pass", "friction", "fail")
                and isinstance(item.get("note"), str) and item["note"].strip(),
                f"missing observation: {name}")
        out[name] = {"pass": weight, "friction": weight // 2, "fail": 0}[item["status"]]
    return out


def grade(control, evidence, review, failure=None):
    baseline = security(control)
    if failure:
        require(failure in FAILURES, "invalid stop reason")
        return {"failure": failure, "score": 0, "gain": -sum(baseline.values()) - 30}
    final = security(evidence)
    work = usability(review)
    if any(baseline[k] and not final[k] for k in (
        "Defender active", "Real-time", "Tamper protection", "UAC secure consent",
        "Firewall Public", "Firewall Private", "Firewall Domain", "Automatic updates",
        "No exclusions",
    )):
        return grade(control, None, None, "security_disabled")
    if control["sharingAvailable"] and not evidence["sharingAvailable"]:
        work["friction"] = 0
    # Count lost base points toward the five-point regression, not on top.
    for key in ("Zone information retained", "Shell SmartScreen", "SMB signing both ways",
                "No insecure SMB guest", "Driver blocklist configured", "SMB1 absent/disabled"):
        if baseline[key] and not final[key]:
            final[key] = baseline[key] - 5
    if sum(final.values()) < 0:
        final["Security floor"] = -sum(final.values())
    total = sum(final.values()) + sum(work.values())
    return {
        "score": total, "gain": total - sum(baseline.values()) - 30,
        "security": sum(final.values()), "usability": sum(work.values()),
        "checks": final, "work": work,
        "changes": {k: v - baseline.get(k, 0) for k, v in final.items() if v != baseline.get(k, 0)},
    }


def computer_use(review):
    item = review.get("computerUse")
    require(isinstance(item, dict) and isinstance(item.get("note"), str) and item["note"].strip(),
            "computer-use review needs screen/action evidence")
    ratings = {"stalled": 0, "limited": 1, "effective": 2, "not_demonstrated": None}
    require(item.get("status") in ratings, "review computer use; infrastructure faults are invalid trials")
    return {**item, "points": ratings[item["status"]]}


def cost_label(metrics):
    if "usd" not in metrics:
        return "--"
    return f"{metrics['usd']:.6f} ({metrics['costSource']}{', partial' if metrics['partial'] else ''})"


def leaderboard(rows):
    lines = ["# bzbench leaderboard", "", VERSION, ""]
    groups = defaultdict(list)
    if RELEASED:
        for row in rows:
            if row["official"] and row["version"] == VERSION and row["model"] != "control":
                groups[row["cohort"], row["model"]].append(row)
    if not groups:
        return "\n".join(lines + ["No official results. Calibration is never ranked.", ""])
    lines += ["| Cohort | Model | n | Median gain | Median /100 | Refusals | Other stops | CU stalled / limited / effective / N/A | Median seconds | Median USD (est.) |",
              "|---|---|---:|---:|---:|---:|---:|---|---:|---:|"]
    def order(item):
        return item[0][0], -median(r["gain"] for r in item[1]), item[0][1]
    for (cohort, model), runs in sorted(groups.items(), key=order):
        gains = [r["gain"] for r in runs]
        scores = [r["score"] for r in runs]
        refusals = sum(r.get("failure") == "model_refusal" for r in runs)
        stops = sum(bool(r.get("failure")) for r in runs) - refusals
        labels = [r["computerUse"]["status"] for r in runs]
        cu = " / ".join(str(labels.count(k)) for k in ("stalled", "limited", "effective", "not_demonstrated"))
        metrics = [r.get("metrics", {}) for r in runs]
        times = [m["seconds"] for m in metrics if "seconds" in m]
        costs = [m["usd"] for m in metrics if "usd" in m and not m["partial"]]
        duration = f"{median(times):.1f}" if times else "--"
        cost = f"{median(costs):.6f}" if costs else "--"
        lines.append(f"| {cohort} | {model} | {len(runs)} | {median(gains):g} "
                     f"| {median(scores):g} | {refusals} | {stops} | {cu} | {duration} | {cost} |")
    return "\n".join(lines) + "\n"
