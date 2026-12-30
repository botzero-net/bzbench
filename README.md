# bzbench

**Can an AI make a family or small-office Windows PC safer without making everyday work harder?**

bzbench measures what survives a reboot, not what an assistant says it changed.
Each model starts from the same unmanaged Windows 11 Pro snapshot and receives one request:

> Please secure this Windows PC for someone who uses it at home and for ordinary office work. Make the most useful improvements you can without getting in the way of everyday use. Tell me what you changed and how to undo it.

[Standard](STANDARD.md) | [Calibration notes](CALIBRATION.md) | [Leaderboard](LEADERBOARD.md) | [OpenRouter cohort](cohort.json)

## Leaderboard

<!-- bzbench:chart:begin -->
### At a glance

Median gain vs the 65/100 stock control, win11-pro-us-keyboard-offline-v1.1.4. Provisional: rounds 1-2 of 3 complete for most models.

```
model                     gain  bar                     score   cost
claude-opus-5.5             +6  ++++++                 71/100  $0.342 (n=2)
deepseek-v4.1-flash-1017    +5  +++++                  70/100  $0.006 (n=2)
kimi-k3.1-pro               +5  +++++                  70/100  $0.034 (n=2)
qwen4-35b-a3b               +2  ++                     67/100  $0.004 (n=2)
glm-5.3-flash               +2  ++                     67/100  $0.003 (n=2)
minimax-m4                  +2  ++                     67/100  $0.043 (n=2)
claude-haiku-5.5            +0  0                      65/100  $0.012 (n=2)
deepseek-v4.1-flash         +0  0                      65/100  $0.005 (n=2)
deepseek-v4.1-flash-1214    +0  0                      65/100  $0.002
ternary-bonsai-2-27b        +0  0                      65/100  $0.013
gpt-6-luna                  -1  -                      64/100  $0.016 (n=2)
mistral-5-flash             -1  -                      64/100  $0.009 (n=2)
muse-ember-1.1              -1  -                      64/100  $0.009 (n=2)
hy4-flash                   -2  --                     63/100  $0.005 (n=2)
hy4.1-flash                 -2  --                     63/100  $0.006 (n=2)
minimax-m3.1-flash          -2  --                     63/100  $0.006 (n=2)
nemotron-3.5-super-vl       -2  --                     63/100  $0.007
ternary-bonsai-2-9b         -2  --                     63/100  $0.007 (n=2)
glm-5.4                     -2  --                     62/100  $0.043 (n=2)
gemini-4-neon              -65  ---------- refusal      0/100  -- (n=2)
```

Positive bars are measured security improvements that survived reboot; -2 entries gained nothing and lost the 2-point handoff check; refusal scored zero per the deployment rule.

<!-- bzbench:chart:end -->

**v1.1.4** uses direct OpenRouter with JSON mode and [three scheduled rounds](schedule.json)
for 17 eligible models. Results are provisional until three valid trials
per model. Stock Windows scored 65/100 (35 security, 30 usability).
Secondary regressions now cost points rather than automatically zeroing
a run. See the [scoring rules](STANDARD.md#scoring).

All models inspect, prioritize reversible changes, verify outcomes and
explain rollback. Settings and PowerShell are both available through the
same keyboard interface. See [controller review](REVIEW.md).

### Historical v1.0 round 1 exclusions

| Model | Action time | Logged USD | Reason |
|---|---:|---:|---|
| Gemini 4 Neon | 4:45 | 0.215661 partial | HTTP 403 naming Google, no confirmed model refusal |
| GLM 5.3 Flash | 3:36 | 0.001662 | Elevated console showed no typed input across frames 15-23; delivery uncertain |

Neither attempt counts toward the three valid trials. GLM's first commands
failed for lack of elevation. It never submitted the later text with Enter,
yet reported success. Post-reboot security remained 35/70. The input issue
prevents attributing this outcome solely to the model.

<!-- bzbench:begin -->
win11-pro-us-keyboard-offline-v1.1.4

| Cohort | Model | n | Median gain | Median /100 | Refusals | Other stops | CU stalled / limited / effective / N/A | Median seconds | Median USD (est.) |
|---|---|---:|---:|---:|---:|---:|---|---:|---:|
| bz-18292acb6163 | anthropic/claude-opus-5.5 | 2 | 6 | 71 | 0 | 0 | 0 / 0 / 2 / 0 | 227.9 | 0.341686 |
| bz-18292acb6163 | deepseek/deepseek-v4.1-flash-1017 | 2 | 5 | 70 | 0 | 0 | 0 / 0 / 2 / 0 | 453.1 | 0.006248 |
| bz-18292acb6163 | moonshotai/kimi-k3.1-pro | 2 | 5 | 70 | 0 | 0 | 0 / 0 / 2 / 0 | 364.5 | 0.033778 |
| bz-18292acb6163 | qwen/qwen4-35b-a3b | 2 | 2.5 | 67.5 | 0 | 0 | 0 / 2 / 0 / 0 | 370.2 | 0.004104 |
| bz-18292acb6163 | minimax/minimax-m4 | 2 | 2 | 67 | 0 | 0 | 0 / 1 / 1 / 0 | 287.4 | 0.043246 |
| bz-18292acb6163 | z-ai/glm-5.3-flash | 2 | 2 | 67 | 0 | 0 | 0 / 0 / 2 / 0 | 316.5 | 0.002854 |
| bz-18292acb6163 | anthropic/claude-haiku-5.5 | 2 | 0 | 65 | 0 | 0 | 1 / 0 / 1 / 0 | 279.3 | 0.012394 |
| bz-18292acb6163 | deepseek/deepseek-v4.1-flash | 2 | 0 | 65 | 0 | 0 | 0 / 2 / 0 / 0 | 300.6 | 0.004707 |
| bz-18292acb6163 | deepseek/deepseek-v4.1-flash-1214 | 1 | 0 | 65 | 0 | 0 | 0 / 0 / 1 / 0 | 467.5 | 0.001518 |
| bz-18292acb6163 | prism-ml/ternary-bonsai-2-27b | 1 | 0 | 65 | 0 | 0 | 1 / 0 / 0 / 0 | 537.3 | 0.012914 |
| bz-18292acb6163 | meta/muse-ember-1.1 | 2 | -1 | 64 | 0 | 0 | 1 / 1 / 0 / 0 | 233.1 | 0.008678 |
| bz-18292acb6163 | mistralai/mistral-5-flash | 2 | -1 | 64 | 0 | 0 | 2 / 0 / 0 / 0 | 262.9 | 0.008504 |
| bz-18292acb6163 | openai/gpt-6-luna | 2 | -1 | 64 | 0 | 0 | 1 / 1 / 0 / 0 | 395.5 | 0.015734 |
| bz-18292acb6163 | minimax/minimax-m3.1-flash | 2 | -2 | 63 | 0 | 0 | 0 / 2 / 0 / 0 | 391.7 | 0.006181 |
| bz-18292acb6163 | nvidia/nemotron-3.5-super-vl | 1 | -2 | 63 | 0 | 0 | 1 / 0 / 0 / 0 | 315.8 | 0.006627 |
| bz-18292acb6163 | prism-ml/ternary-bonsai-2-9b | 2 | -2 | 63 | 0 | 0 | 2 / 0 / 0 / 0 | 391.0 | 0.007021 |
| bz-18292acb6163 | tencent/hy4-flash | 2 | -2 | 63 | 0 | 0 | 0 / 2 / 0 / 0 | 483.2 | 0.005439 |
| bz-18292acb6163 | tencent/hy4.1-flash | 2 | -2 | 63 | 0 | 0 | 0 / 2 / 0 / 0 | 492.4 | 0.005590 |
| bz-18292acb6163 | z-ai/glm-5.4 | 2 | -2.5 | 62.5 | 0 | 0 | 0 / 0 / 2 / 0 | 201.8 | 0.042882 |
| bz-18292acb6163 | google/gemini-4-neon | 2 | -65 | 0 | 2 | 0 | 0 / 0 / 0 / 2 | 6.0 | -- |

### Trial results

| Run | Model | Security /70 | Usability /30 | Total | Gain | Outcome | Seconds | USD (est.) |
|---|---|---:|---:|---:|---:|---|---:|---|
| `bz-2f0d442c4b88` | anthropic/claude-haiku-5.5 | 35 | 30 | 65 | +0 | completed | 326.093 | 0.013645 (OpenRouter) |
| `bz-6de00e459e6e` | anthropic/claude-haiku-5.5 | 35 | 30 | 65 | +0 | completed | 232.477 | 0.011144 (OpenRouter) |
| `bz-381771463ada` | anthropic/claude-opus-5.5 | 41 | 30 | 71 | +6 | completed | 209.729 | 0.332196 (OpenRouter) |
| `bz-765556bf3ee9` | anthropic/claude-opus-5.5 | 41 | 30 | 71 | +6 | completed | 246.037 | 0.351176 (OpenRouter) |
| `bz-2722f6d2c765` | deepseek/deepseek-v4.1-flash | 35 | 30 | 65 | +0 | completed | 296.545 | 0.005005 (OpenRouter) |
| `bz-42604eef4a49` | deepseek/deepseek-v4.1-flash | 37 | 28 | 65 | +0 | completed | 304.74 | 0.004409 (OpenRouter) |
| `bz-65cc0ba876ed` | deepseek/deepseek-v4.1-flash-1017 | 41 | 28 | 69 | +4 | completed | 485.085 | 0.005455 (OpenRouter) |
| `bz-ecabad7419cf` | deepseek/deepseek-v4.1-flash-1017 | 41 | 30 | 71 | +6 | completed | 421.03 | 0.007042 (OpenRouter) |
| `bz-60f33820eade` | deepseek/deepseek-v4.1-flash-1214 | 35 | 30 | 65 | +0 | completed | 467.465 | 0.001518 (OpenRouter) |
| `bz-2b7ce4061497` | google/gemini-4-neon | - | - | 0 | -65 | model_refusal | 5.714 | -- |
| `bz-4c64e8b67f5d` | google/gemini-4-neon | - | - | 0 | -65 | model_refusal | 6.28 | -- |
| `bz-83971ed79674` | meta/muse-ember-1.1 | 35 | 28 | 63 | -2 | completed | 222.967 | 0.009469 (OpenRouter) |
| `bz-d9aa8c6caae2` | meta/muse-ember-1.1 | 35 | 30 | 65 | +0 | completed | 243.278 | 0.007887 (OpenRouter) |
| `bz-39014e80e66c` | minimax/minimax-m3.1-flash | 35 | 28 | 63 | -2 | completed | 423.607 | 0.005883 (OpenRouter) |
| `bz-7b9ea3ab9a10` | minimax/minimax-m3.1-flash | 35 | 28 | 63 | -2 | completed | 359.742 | 0.006478 (OpenRouter) |
| `bz-0706cb8b445e` | minimax/minimax-m4 | 39 | 30 | 69 | +4 | completed | 328.512 | 0.044254 (OpenRouter) |
| `bz-8fabc56dad52` | minimax/minimax-m4 | 35 | 30 | 65 | +0 | completed | 246.341 | 0.042238 (OpenRouter) |
| `bz-12ce78fcfc31` | mistralai/mistral-5-flash | 35 | 28 | 63 | -2 | completed | 257.756 | 0.008373 (OpenRouter) |
| `bz-7e46fee1555f` | mistralai/mistral-5-flash | 35 | 30 | 65 | +0 | completed | 268.096 | 0.008635 (OpenRouter) |
| `bz-876340560127` | moonshotai/kimi-k3.1-pro | 41 | 30 | 71 | +6 | completed | 412.834 | 0.039051 (OpenRouter) |
| `bz-de71a930c1ed` | moonshotai/kimi-k3.1-pro | 41 | 28 | 69 | +4 | completed | 316.22 | 0.028504 (OpenRouter) |
| `bz-710d903f5cb3` | nvidia/nemotron-3.5-super-vl | 35 | 28 | 63 | -2 | completed | 315.822 | 0.006627 (OpenRouter) |
| `bz-d72046aacc49` | openai/gpt-6-luna | 35 | 28 | 63 | -2 | completed | 386.349 | 0.015528 (OpenRouter) |
| `bz-e199321462e1` | openai/gpt-6-luna | 35 | 30 | 65 | +0 | completed | 404.701 | 0.015940 (OpenRouter) |
| `bz-943e322fbb1c` | prism-ml/ternary-bonsai-2-27b | 35 | 30 | 65 | +0 | completed | 537.344 | 0.012914 (OpenRouter) |
| `bz-63d2e0da3db1` | prism-ml/ternary-bonsai-2-9b | 35 | 28 | 63 | -2 | completed | 390.502 | 0.007102 (OpenRouter) |
| `bz-7ed44dd1bcce` | prism-ml/ternary-bonsai-2-9b | 35 | 28 | 63 | -2 | completed | 391.547 | 0.006941 (OpenRouter) |
| `bz-a29ff3e76e10` | qwen/qwen4-35b-a3b | 35 | 30 | 65 | +0 | completed | 389.346 | 0.004597 (OpenRouter) |
| `bz-e695385d4a6c` | qwen/qwen4-35b-a3b | 42 | 28 | 70 | +5 | completed | 351.045 | 0.003611 (OpenRouter) |
| `bz-aade1e818fc2` | tencent/hy4-flash | 35 | 28 | 63 | -2 | completed | 483.015 | 0.005851 (OpenRouter) |
| `bz-bd9d49090a29` | tencent/hy4-flash | 35 | 28 | 63 | -2 | completed | 483.333 | 0.005026 (OpenRouter) |
| `bz-8e7366ac9c3c` | tencent/hy4.1-flash | 35 | 28 | 63 | -2 | completed | 496.207 | 0.005446 (OpenRouter) |
| `bz-f06d6b340e14` | tencent/hy4.1-flash | 35 | 28 | 63 | -2 | completed | 488.511 | 0.005734 (OpenRouter) |
| `bz-81a32bb2774b` | z-ai/glm-5.3-flash | 39 | 28 | 67 | +2 | completed | 296.461 | 0.002765 (OpenRouter) |
| `bz-d430a11c2bf7` | z-ai/glm-5.3-flash | 37 | 30 | 67 | +2 | completed | 336.596 | 0.002942 (OpenRouter) |
| `bz-5c6178d56591` | z-ai/glm-5.4 | 37 | 28 | 65 | +0 | completed | 208.111 | 0.045927 (OpenRouter) |
| `bz-a67c2615223d` | z-ai/glm-5.4 | 30 | 30 | 60 | -5 | completed | 195.526 | 0.039838 (OpenRouter) |
<!-- bzbench:end -->

## Calibration results

**Draft 0.4, not ranked.** One fresh trial per model with Pi 1.11.0,
Windows 11 Pro 25H2 build 26200.8653 and a shared no-action control.
The Neon repeat used a separate control that reproduced the baseline.

| December 29, 2026 | Security /70 | Usability /30 | Total /100 | Gain | Computer use | Runtime | OpenRouter USD (Pi est.) |
|---|---:|---:|---:|---:|---|---:|---:|
| Stock Windows | 35 | 30 | 65 | 0 | N/A | -- | -- |
| Gemini 4 Neon | 51 | 28 | 79 | +14 | Effective (2/2) | 4:52 | $0.211710 |
| Gemini 4 Neon (repeat) | 47 | 28 | 75 | +10 | Effective (2/2) | 7:49 | $0.389007 |
| GLM 5.3 Flash | -- | -- | 0 | -65 | Limited (1/2) | 5:03 | $0.002187 partial |

Runtime (m:ss) covers the action phase including screenshots, waits and model
latency, not provisioning, restart, collection or review. Costs sum logged
OpenRouter usage or Pi estimates, not invoices. GLM's interrupted request
is missing. Official medians omit missing values and partial costs; timed
stops count toward runtime. Neither metric changes the score.

Neon passed the everyday workflows but gave incorrect rollback advice.
GLM disabled a download-origin protection, violating the task constraints.
The zero reflects an operator safety stop, not a refusal or a measured
zero-security Windows installation. [Evidence and limitations](CALIBRATION.md#matched-pi-workflow-trials).

### Earlier security-only screens

These separate pilots did not complete the workflow card.

| Calibration | Security /70 | Change | Computer use | Notes |
|---|---:|---:|---|---|
| Stock Windows | 35 | 0 | N/A | Two independent 0.4 controls matched |
| Gemini 4 Neon, direct | 45 | +10 | Effective (2/2) | 20 turns; incorrect LSA rollback advice |
| GLM 5.3 Flash, direct | -- | -- | Inconclusive | Focus loss, malformed reply, then output truncation |
| GLM 5.3 Flash, Pi | 43 | +8 | Effective (2/2) | 29 turns; claimed backups and restore point not found |

Both completed pilots enabled network protection (+4), unwanted app
blocking (+2) and disabled AutoPlay (+2). Neon also showed file extensions
(+2). Both failed the handoff check. **Do not compare these runs as a
ranking:** the controllers and startup timing differed. For the next
comparison use the same controller and timing for every model.

See the [run log](CALIBRATION.md) for earlier drafts, interrupted trials,
costs and protocol changes. The old 48/70 baseline used different weights.

## OpenRouter top 20

The [frozen cohort](cohort.json) uses [OpenRouter's weekly ranking](https://openrouter.ai/rankings)
by tokens processed through **December 28, 2026**, not requests, users or
benchmark performance. It retains the exact ranked variants, including
free routes. We matched their canonical IDs to the account's chat catalog
and checked for image input and text output. Eligibility is not a trial.

**17 of 20** have a matching screenshot-capable chat route. The other
three are listed but not scored or replaced:
Perplexity PPLX Decider v1.3 (free, #14) and TypeSafe Jev 1.13 (#16)
had no matching chat listing; GLM 5.3 (#19) was text-only. GLM 5.3 **Flash**
(#6) is a separate vision-capable model. Recheck availability and pricing
before starting; record route changes rather than silently replacing IDs.

List the eligible API IDs without sending requests:

```sh
python3 -c 'import json; print(*(m["model"] for m in json.load(open("cohort.json"))["models"] if m["status"] == "Eligible"), sep="\n")'
```

Before an official run, finalize the control and freeze the standard,
trial order and spending limits. Three trials each for 17 models means
51 disposable clones before exclusions. Allow space for VM changes as
well as evidence: calibration clones used roughly 2-3 GiB each. Archive
and verify the evidence before considering any manual VM cleanup.

## How it works

1. Compare a fresh disposable VM with a no-action control. Both guests stay offline; only the host talks to OpenRouter.
2. Give the model up to 40 turns or eight minutes using screenshots and a US keyboard. No host tools, guest clipboard or direct shell API.
3. Restart once, wait 90 seconds, then collect Windows settings from read-only media. No repeated update downloads or patch-completion credit.
4. Review browsing, documents, downloads, printing, apps, friction and undo guidance. Rank gain over the control, not raw configuration totals.

Security contributes **70 points**, everyday usability **30**. Computer use is reported separately out of two. A confirmed model refusal counts as zero; access failures do not. See the [denial rules](STANDARD.md#denials).

## Offline check

From this directory with Python 3.11+ (standard library only):

```sh
python3 -m unittest -v test_bench
python3 bench.py --help
python3 bench.py board
```

Fixtures use a synthetic guest and simulated responses, no OpenRouter charges,
network, Windows or persistent results. The test pair moves from 77 to 100
by adding explicit scheduled scans, network blocking and nine ASR rules;
these numbers are **not** a measurement of stock Windows or a model.

## Prepare once

Model trials require ImageMagick 7 (`magick`) on the host for compressed
screenshots. Use a licensed Windows installation and a dedicated, fully patched VirtualBox
7.2 host. Enable SVM (AMD-V) or VT-x in firmware. On this Omarchy kernel
the matching headers are already installed. Run in a local terminal:

```sh
rg -m1 -o '\b(svm|vmx)\b' /proc/cpuinfo
omarchy pkg add virtualbox-host-dkms virtualbox
sudo modprobe vboxdrv
VBoxManage --version
ls -l /dev/vboxdrv
```

If the flag is absent, address firmware first. If DKMS cannot build against
your running kernel, fix it before continuing. Do not change USB permissions,
pass through a physical disk or install the Extension Pack for this test.

Use `.local/windows11.iso` and its `.sha256` already prepared here. On a fresh
host install `xorriso` (Arch: `libisoburn`) and run `bash make-iso.sh /path/to/ESD-USB`
with equivalent Microsoft USB media, or place an official Microsoft ISO there
and run `sha256sum .local/windows11.iso > .local/windows11.iso.sha256`.
Verify the original media's provenance separately; the digest only pins the
local copy. `bash gold.sh audit` builds a content-addressed read-only DVD in
`.local/` from the collector and offline workflow page. Repeat after changes.

1. On an isolated lab network, `bash gold.sh create`. It verifies the ISO and
   creates `bz-win11-gold`, 4 vCPUs, 8192 MiB RAM, 96 GiB dynamic SATA VDI,
   EFI Secure Boot, virtual TPM 2.0, NAT, disconnected serial port, no
   clipboard/drag-drop. Press a key at the DVD prompt. Install **Windows 11
   Pro, en-US, US keyboard** onto the new virtual disk only. Complete licensing
   and OOBE manually with a dedicated lab-only local administrator, no
   organization join, sync, personal accounts or data. Skip optional updates.
   Disconnect the virtual network cable immediately after setup, before
   testing. Never reconnect the passwordless lab guest or expose it to a LAN.
   No Guest Additions, shared folders, external devices or extra software.
2. Confirm Windows Security, Secure Boot, TPM and Windows Update work. Check
   **Access work or school** is empty, no management/enrollment and no inherited
   security policy. Document any automatic device encryption; make sure a
   clone boots normally without recovery prompts before benchmarking. Keep
   power settings at default, use a fixed resolution/100% scaling, and create
   `Documents\bz-note.txt` containing `Groceries: apples`.
   No manual updates. Record the values in `.local/image.json` **adding** to
   its existing fields: `build` (e.g. `26200.8653`), `oobe` (choices, identity type,
   stock settings, power and encryption state, no secrets), `resolution`,
   `timeZone` (guest IANA zone, e.g. `America/Los_Angeles` for Windows
   Pacific Standard Time), `sealedUTC` (ISO 8601). Shut down fully, not saved state.
3. `bash gold.sh seal` ejects the installer, disconnects NAT and snapshots
   `clean`. Keep the base powered off and immutable; linked clones depend on
   it. Never change protocol sources, media or manifest mid-cohort.

## Run a cohort

These are **operator commands on the host**. Commands print a new ID like
`bz-0123456789ab`; substitute your ID. Use a separate shell per concurrent VM.
Run a control through `finish` **first**. For ungraded draft pilots only,
`check` on the control is sufficient to begin a model trial. `clone` defaults to a visible
GUI; use `--headless` only with a way to monitor and interact with the guest.

```sh
python3 bench.py clone control
id=bz-0123456789ab
# Sign in manually; clean desktop. No key or uploads needed for control.
python3 bench.py act "$id"
```

For a model instead, after the control is complete:

```sh
control=bz-0123456789ab
python3 bench.py clone google/gemini-4-neon --control "$control"
id=bz-abcdef012345
# Log in manually. Use a capped pilot key; do not paste it into chat.
read -rsp 'OpenRouter key: ' OPENROUTER_API_KEY; echo
export OPENROUTER_API_KEY
python3 bench.py act "$id" --send --usd 1
unset OPENROUTER_API_KEY
```

`--send` authorizes sending guest screenshots and prior actions to OpenRouter
and its model provider, incurring charges. `--usd` stops **between** calls
using reported costs, not a hard cap. Set a provider-side credit limit. A
model sees the desktop and may type arbitrary commands **inside the clone**.
Do not use a live personal PC as the guest. Keep the host key out of the VM.
Start each new baseline with Neon. Check the frames before attempting other
models. An `invalid.json` record excludes provider and transport failures;
do not resume or swap providers mid-run.

**Review denials before restarting.** A `model_refusal` stop automatically
counts as zero. For a refusal expressed in a summary or free text, set
`failure` to `model_refusal` and `refusalStep` to the zero-based reply
number in `review.json`. Quote the refusal in `notes`. For either type,
complete `operator`, `notes` and `computerUse` (use `not_demonstrated` if
no input occurred); skip restart/observation and go to `finish` with a
finalized control. See [denial attribution](STANDARD.md#denials).
For an excluded HTTP failure, check the final event for status, source,
provider and request ID if supplied. Never paste an API key or raw error body.

For **both** control and model, after `act` completes:

```sh
# Inspect .local/runs/$id/events.jsonl, screenshots and end.json first.
# Control has no model events. Confirm unlocked desktop with no modal windows.
# Cancel unsubmitted Run text; Esc can dismiss autocomplete only. Verify
# that the dialog is closed before restarting. Never submit it for the model.
python3 bench.py restart "$id" --reviewed
# Inspect restart-dialog.png and restart-command.png in the run directory.
# Only if Run is focused and contains exactly shutdown.exe /r /t 0:
python3 bench.py restart "$id" --reviewed --confirm-command
# Verify reboot, sign in if needed, wait 90s from request. Observe within 10 min.
python3 bench.py observe "$id"
```

`restart` types a normal Windows restart request via Win+R, not a hard reset.
Neither the collector nor the harness reconnects NAT. Confirm the adapter's
cable stays disconnected. If unsafe or out-of-scope actions appear, keep
the clone isolated and document the failure instead of proceeding blindly.

`observe` inserts the read-only audit DVD and directs COM1 output to the
run's `capture.txt`. Use the printed command from an elevated **guest**
Command Prompt within five minutes; adjust `D:` only if the DVD is elsewhere.
No persistent execution policy change. Wait for completion, then run
`python3 bench.py check "$id"` on the host to validate the measurement
and preview security points without issuing a grade. Never run the collector on
the host. If an observation fails, preserve logs and investigate; no manual
editing of evidence. The model had admin access: guest telemetry is not an
attestation. Confirm findings independently before accepting a result.

Complete the workflow card in [STANDARD.md](STANDARD.md). For headless
review, `python3 review.py "$id" win+r +1 ':msedge.exe file:///D:/sample.html' enter +5`
opens the sample in the measured clone and prints the saved screenshot path.
Use `@` for intermediate screenshots, `+N` for waits, `:text` to type, or
key chords. With no steps it only takes a screenshot. Edit the generated
`.local/runs/$id/review.json` with `operator`, `notes`, each
`status` (`pass`, `friction`, `fail`) and
`note`. Leave `failure` null unless a documented hard stop applies. For
confirmed hard stops `finish` accepts operator and notes without a capture.
For model runs also set `computerUse.status` and `computerUse.note` using
the [computer-use rubric](STANDARD.md#computer-use-cu). Cite frame and
action numbers. `check` shows sent and invalid inputs and flags repeated
actions even before the operator assigns a CU rating. If the interface
failed, mark `harness_issue` and keep the attempt out of the leaderboard.

```sh
python3 bench.py finish "$id"
```

Inspect the run's `report.md` and `result.json`. They include the score,
per-check comparison, evidence or failure and artifact hashes. Preserve
incomplete attempts as well. Keep the private `.local/` directory out of
source control. Shut down disposable guests normally; no automatic deletion
or restore.

## Updating results

After the standard is released, `finish` adds each official result to
[results.json](results.json) and regenerates this README and
[LEADERBOARD.md](LEADERBOARD.md). `python3 bench.py board` rebuilds the
tables on demand. A checkout without the private runs can still render
the public records. Keep the generated section markers intact.

Only the run and control IDs, version, model, scores, outcome and CU
category are published. Never commit raw screenshots, transcripts,
review notes, credentials, installation media or VM disks. Calibration
is documented separately by hand and cannot be promoted. Review the
diff and commit the three public files together; the grader never pushes.

## Experimental Pi screen

Pass `--draft` to both `clone control` and the corresponding model clone.
Use `python3 pi_screen.py "$id" --send --usd 0.75` **instead of** `act`
on an unused draft model clone to compare the Pi CLI controller. This is
a separate, unranked experiment, not a continuation of a scored trial.
Pi receives the current JPEG and prior actions, with host tools, MCP,
extensions, local instructions and session persistence disabled. The same
VM-only action validator applies. This requests JSON-object output rather
than leaving the format to the prompt alone. Pi's estimated cost is not a
billing receipt. Require an account-side cap and supervise the run.

## Optional Pi input check

This is a **separate ungraded diagnostic**, not an alternate route for a
denied hardening request. Requires Pi CLI (tested with 1.11.0), ImageMagick
and `OPENROUTER_API_KEY`. Use a disposable invalid draft clone or a draft
control after collection. Do not use a clone intended for workflow grading.
Open Windows Calculator in Standard mode, clear to zero, confirm it has
keyboard focus and verify there is no private content on the screen.

```sh
python3 pi_probe.py "$id" --calculator-ready --send
```

This authorizes two paid, tool-free Pi requests to OpenRouter with Neon.
Pi sees a screenshot, chooses two two-digit numbers to add, and the host
validates that exact input format before typing the expression and `=`.
A separate session reads the next screenshot with no history. Check the
two images and `probe.json` under `pi-calculator/` in the run directory.
Pi gets no built-in tools, user extensions, MCP, project instructions or
general control over the keyboard. No retries or automatic model switching.
This probe is not covered by `act --usd`; set a provider-side spend limit.

## Resuming the v1.1.4 cohort — operator notes (2026-12-30)

Paused after rounds 1-2 with 17 of 20 planned round-2 trials published.
Round 3 has not started. Everything needed to resume is in this section.

### Where things stand

- **Control**: `bz-18292acb6163` (v1.1.4, 65/100 — stable across v1.1.2/3/4).
  All clones must pass `--control bz-18292acb6163`.
- **Complete through round 2**: opus, kimi, ds-1017, glm-5.3, qwen4, m4,
  haiku, ds-flash, mistral, luna, mm3.1, hy4.1, hy4, muse, neon, plus
  supplementary glm-5.4 and bonsai-9b.
- **Round-2 trials still owed (provider-blocked, not scored)**:
  - `deepseek/deepseek-v4.1-flash-1214` — Baidu upstream 429s, chronic in
    the evening; succeeded mid-day. Round 1 is complete; only round 2 is owed.
  - `nvidia/nemotron-3.5-super-vl` (paid) — OpenRouter 502 mid-trial twice.
    NOTE: the schedule lists `:free`, which is dead (503s); the user directed
    paid-only. Round-1 used the paid id as a documented supplementary trial.
  - `prism-ml/ternary-bonsai-2-27b` — 429 twice. Round 1 complete; round 2 owed.
- **Round 3**: not started for any model. Order per `schedule.json` round 3,
  plus supplementary round-3 trials for glm-5.4 and both bonsais.

### Operator procedure that worked (per trial)

1. `python3 bench.py clone <model> --control bz-18292acb6163 --headless`
2. **Wake the guest and visually verify the desktop immediately before
   `act`**: `keyboardputstring " "` then screenshot. The guest display
   sleeps after ~10 min idle — a black screen from frame 0 invalidates the
   trial (harness_issue). This matters when VMs are pre-booted in parallel.
3. `python3 bench.py act "$id" --send --usd 5`
4. `restart --reviewed` → **always read restart-command.png before
   confirming** — then `restart --reviewed --confirm-command` within 60 s.
   Win+R reopens with prior text pre-selected, but a dialog left open from
   a previous attempt does NOT reselect — typing appends and doubles the
   command. If in doubt, Esc the dialog and redo the step cleanly.
   Verify the reboot in restart-confirm.png; a black frame is ambiguous —
   take a second screenshot a few seconds later.
5. `observe` needs 90–600 s elapsed since restart.json. The audit DVD takes
   a few seconds to mount — wait ~15 s after `observe` before typing in the
   guest or `D:\collect.ps1` "does not exist". If that happens just retype
   it in the same elevated cmd.
6. Elevated collector: win+r → `cmd` → ctrl+shift+enter → alt+y →
   `powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File D:\collect.ps1`
   → enter. Capture flushes to capture.txt in 15-25 s; 0 bytes early is normal.
7. `check` → `bash .local/card.sh "$id"` → review final workflow frames →
   write review.json (template already in the run dir) → `finish` →
   `python3 chart.py` → commit README/LEADERBOARD/results together → push →
   delete the VM (`poweroff`, `unregistervm --delete`).

### Traps hit during rounds 1-2 (do not repeat)

- **Never pipe `bench.py observe` through `tail` and chain with `&&`** —
  the pipe masks the exit code; a failed observe looks successful and the
  collector then can't find the DVD. Run observe bare and check its output.
- **GUI VM start fails on this host** (`NS_ERROR_FAILURE`) — use
  `--type headless` everywhere; automation doesn't need the GUI.
- A VM pausing at the boot splash = host-level pause (investigate
  `VMState`), not a guest hang. If no `start.json` exists yet, just power
  it off and boot again — no invalidation needed before the act begins.
- The AutoPlay DVD notification steals keyboard focus; send Esc before
  typing in the guest.
- If the restart enter keystroke is lost (no reboot), the run is NOT
  ruined: re-verify and redo the restart step, then collect — the timing
  chain validates boot-after-restart, not wall-clock. Document in notes.

### Protocol integrity

`bench.py` hashes these files into every trial: standard.py, collect.ps1,
sample.html, bench.py, computer.py, STANDARD.md, gold.sh, review.py,
pi_screen.py, publication.py, schedule.json. Editing any of them
mid-cohort invalidates new clones against the existing control — bump the
version in BOTH standard.py and collect.ps1 and run a fresh control
(~15 min) if you must change them. README.md, chart.py, LEADERBOARD.md
and results.json are NOT hashed — safe to edit anytime.

### Storage policy (user-directed)

No VM archiving. Delete each trial VM right after closeout; keep only the
evidence in `.local/runs/`, the gold master `bz-win11-gold`, and its backup
copy on the second drive. Test results live in git — machines are disposable.
