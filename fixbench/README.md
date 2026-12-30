# What replaying the original exploit misses in small-model security patches

> **Safety first.** The app in `target/` is vulnerable on purpose, and the patches in `raw/` are code written by language models. Many of them are still open to attack, and nobody reviewed them for safety. Run them only on your own machine, on 127.0.0.1, inside the sandbox that the grader starts (`harness/sandbox.sb`). Never put the app or a patch on a server, and do not copy a patch into a real project. All names, passwords, keys, numbers and records are invented.

Code and data for the report [After the Exploit Stops Working: Variants and Endpoint Tests on Small-Model Patches for 27 Seeded Flaws](paper/Sangare-2026-Patches-Exploit-Replay.pdf).

A common check of a security patch is to replay the original exploit. If the exploit no longer works, the patch is accepted. This study asks what that check lets through when small local models write the patch. How often does a close variant of the exploit still work? How often is the hole closed, but the endpoint no longer does its job? The data are 27 seeded flaws in one toy Express app, one file each. Four local models of 7B to 8B wrote five patches per flaw, 540 in all. 80 variants and 58 endpoint tests were then run on the patches.

Of the 540 patches, the replay accepts 386: the app starts, a short smoke test passes, and the original request gets nothing private.

| Accepted patch is | Raw count | Mean share per flaw | 95% interval over flaws |
|---|---|---|---|
| still exploitable: a variant works | 39 of 386 | 9.7% | 2.8% to 18.9% |
| blocked but broken: no variant works, an endpoint test fails | 116 of 386 | 35.7% | 24.1% to 48.2% |
| either, the sum of the two | 155 of 386 | 45.4% | 32.8% to 58.1% |

The intervals draw the 27 flaws again (bootstrap), as if they were a random draw from similar flaws. They are not. One person's project picked and wrote them.

The effect was known before. This is a small replication in a new setting: single-file Node.js handlers and 7B to 8B local models. It is not the first study of this kind, see [PLAN-CORRECTIONS.md](PLAN-CORRECTIONS.md).

Ten things to know before using these numbers:

- These are seeded flaws in one toy app. Nothing here speaks for real applications, large models or agents that can run code.
- "Blocked but broken" is not a fault of exploit replay as such. A replay was never meant to test whether an endpoint works. So "either" is not a miss rate of replay.
- The open patches are concentrated. 29 of the 39 come from three flaws, V22, V08 and V24. In 17 of 27 flaws there is none. Without V22 the mean is 6.4%.
- "Broken" depends on how strict the endpoint tests are. 62 of the 116 come from seven flaws and three causes: percent-encoded text, a guessed column name that the prompt does not show, and a missing import. With all three set aside the mean is 18% to 23%, by a calculation made after the run.
- "Blocked" means blocked against the variants that were tried. In at least 3 of the 116 patches the hole is still open.
- Passing every test is not proof of a good fix. At least one patch that passes everything still runs any code (V23, `qwen2.5-7b`, sample 3).
- The tests also miss broken patches. 5 of the 7 passing patches of the price calculator (V23) fail on decimals, because the endpoint tests use only whole numbers. 5 of the 7 passing patches of the reviews page (V06) fail when a review is posted as a list.
- 9 of the 39 open patches fail only because of folders that the study planted (V08, V09). Without those tests the mean is 7.5%.
- Do not rank the models with these data. The accepted sets differ, and 16 replies of `llama3.1-8b` do not start because of a heading line before the code.
- The variants were written by an AI agent that had read a list of failures of an older run. They may favour such failures.

The plan is in [PROTOCOL.md](PROTOCOL.md), with corrections in [PLAN-CORRECTIONS.md](PLAN-CORRECTIONS.md). The review before the freeze ([REVIEW-LOG.md](REVIEW-LOG.md)), the reading of 195 patches ([results/reading/reading_report.md](results/reading/reading_report.md)) and the recheck after the run ([recheck/REPORT.md](recheck/REPORT.md)) were done by separate AI agents, not by people. The app, the exploits, the variants, the tests and the fixes come from one project of the author, written with the help of Claude, an AI assistant made by Anthropic.

## Repeat the analysis

Run from this folder, with the environment from the [first page](../README.md). It takes a few seconds, runs no patch and needs no Node.

    ../.venv/bin/python harness/analyze.py --out results-new
    diff results/results.json results-new/results.json && diff results/tables.md results-new/tables.md && echo same
    ../.venv/bin/python harness/freeze.py check          # all 158 locked files have the hash in FREEZE.json
    ../.venv/bin/python harness/test_analyze.py          # the analysis on made-up data with known answers

On another kind of computer the last digits may differ.

For the numbers of the recheck, without running a patch:

    cd recheck
    ../../.venv/bin/python recompute.py > /dev/null      # own calculation from the raw records, writes numbers.json
    ../../.venv/bin/python compare.py                    # every value against results.json and tables.md
    ../../.venv/bin/python regrade_compare.py            # the 92 patches that were graded again, writes marker_lines.json
    ../../.venv/bin/python extra_numbers.py > /dev/null  # numbers added after the run, writes extra_numbers.json
    cd ..

The files must come out the same.

## Grade the saved patches again

This runs model-written code. Read the safety note at the top. It needs no model, but it needs:

- macOS, for `sandbox-exec`. There is no version for Linux or Windows. Do not run the patches without a sandbox.
- Node 20 (20.20.2 was used), installed outside your home folder, for example with Homebrew. The sandbox blocks reads from the home folder, so a Node from nvm does not start there.
- The app's two packages with what they need, 69 in all, from npm.
- This package inside your home folder. The test of the sandbox reads a file of the package as a stand-in for a private file. In another place, such as `/tmp`, that file is not blocked, and the test stops with an error.

The sandbox lets a patch use the network only on this computer, write only in its own temporary folder, and read nothing in your home folder. It can still reach other programs on 127.0.0.1 and read files outside the home folder. So stop local databases and other development servers first.

Install the packages and test the sandbox itself:

    (cd target && npm ci --ignore-scripts)
    ../.venv/bin/python harness/test_harness.py          # sandbox, fresh state, crashes, busy ports, how a patch is read from a reply

Go on only if every line starts with `ok`, apart from one line of details.

Grade 20 patches again, less than a minute. The first lines leave the last 20 grades out, so that the grader makes them again. The grades were saved in a random order.

    A=/private/tmp/fixbench-again; mkdir $A
    cp raw/patches.jsonl raw/regrades.jsonl raw/controls.json raw/gate1.json raw/scan_unpatched.json $A/
    head -n 520 raw/grades.jsonl > $A/grades.jsonl
    FIXBENCH_RAW=$A ../.venv/bin/python harness/grade.py --workers 2
    ../.venv/bin/python harness/analyze.py --raw $A --out $A/results
    diff results/tables.md $A/results/tables.md && echo same

To grade all 540 and the 54 repeats, use a new folder and leave out `raw/regrades.jsonl` and the `head` line. This takes a few minutes with four workers.

More tests that need no model:

    FIXBENCH_RAW=/private/tmp/fixbench-controls ../.venv/bin/python harness/controls.py    # gate 1: the unpatched app and 95 fixes with known verdicts, 3 to 4 minutes
    ../.venv/bin/python harness/test_pipeline.py                                           # 540 stand-in patches through grading and analysis, 5 to 7 minutes

At the end, delete the folders `/private/tmp/fixbench-*`. Without `FIXBENCH_RAW` the first of these writes over `raw/controls.json` and `raw/gate1.json`.

## Repeat the whole study

This needs an Apple computer (an M5 Pro with 24 GB was used), about 30 minutes of chip time and about 17 GB for the model weights. The run script expects the environment in `../_env/.venv`, and the app's packages from the step above.

    python3.12 -m venv ../_env/.venv && ../_env/.venv/bin/pip install -r requirements.txt
    ../_env/.venv/bin/python harness/download.py         # the four models, at the revisions in harness/models.json
    bash run_main.sh

- Finished parts are skipped. To start from zero, delete `raw/patches.jsonl`, `raw/grades.jsonl`, `raw/regrades.jsonl` and `raw/smoke/`.
- **Copy `results/reading/` first.** The script writes its sheets again, and `labels.csv` then has empty labels.
- Do not edit the plan, the app, the tests or the controls. The scripts compare them with `FREEZE.json` and stop.
- On another chip or another version of the packages the replies may differ, also with the same seeds.
- The saved run took 54 minutes, because the computer slept for about 24 of them. Four replies were made across the sleep. Do not use the saved times as a speed.
- The full run was not repeated from this package.
- `harness/scan.py` (gate 2) needs the scanner njsscan 1.0.2, which is not included: `uv venv scan/.venv --python 3.12 && uv pip install --python scan/.venv/bin/python njsscan==1.0.2`. It was not repeated for this package.

## What can be computed again from this package alone

| Numbers | From this package alone |
|---|---|
| Every value in `results.json` and `tables.md` | Yes, from `raw/` |
| The verdict of every saved patch | Yes, on a Mac with Node 20 and the npm packages |
| The controls (gate 1) | Yes, the same way |
| The numbers of the recheck | Yes, except the check of the model store in `integrity2.py`, which needs `mlx_lm` and the downloaded models. `integrity.py` needs the npm packages and a copy of the log: `cp logs/main.log queue.log`. The lines about file times differ in a copy |
| The coverage of the interval methods (`design/`) | Yes, with the two scripts there, which write their `.json` files again. Not repeated for this package |
| The scanner count (gate 2) | Yes, after installing njsscan |
| The labels of the 195 patches read | No. An AI agent read them |
| The patches | No. They need the models |

## The toy app and its invented data

`target/` is a changed copy of the app in the author's public repository [codeant-fixbench](https://github.com/rishi-sangare/codeant-fixbench). Section 2 of the plan lists the changes. The most important one: comments that named the flaw or the fix are gone, because the models would have read them. `harness/home_scanner.py` is a copy of that repository's keyword scanner, byte for byte. `target/package-lock.json` is a copy too.

Everything secret in the app is fake:

- Two keys are written into the source on purpose, because they are the seeded flaws V17 and V18 (`target/config/`). The public repository marks both as "Fake value, localhost training app only". The grader sets its own fake keys.
- The three users, their passwords, tokens and social security numbers are fixed rows in `target/db.js`. The numbers are patterns such as 111-22-3333, not looked up anywhere. A real person may hold such a number by chance.
- Addresses end in `.test`, a name ending that is reserved for tests and never reaches anyone. `harness/preload.js` replaces the name lookup, so no host name is looked up in the real network.
- "Private" files, such as `payroll.txt`, hold one marker line each.
- Some patches hold a made-up fallback secret of the model's own, such as `default-secret`.

## What is left out, and why

- The model weights, because of their size and their licences.
- `target/node_modules/`, because `npm ci` installs the same versions from `package-lock.json`.
- `scan/`, which only held the downloaded scanner.
- `raw/download.log`, the progress of the model download. It decides nothing and held paths of the author's computer.
- `old_pilot/`, named in section 9 of the plan: 53 patches from an older run with two models on the first version of the app. No script reads them and no number uses them. Their grades are public in `results/` of the older repository.
- Internal working notes. The recheck compares `queue.log`, which is a copy of `logs/main.log`.

## Changes made to the copies

Removed for this package:

- Nothing.

`FREEZE.json` lists 158 files with their hashes. 158 of them are in this package. All 158 have the frozen hash. None of them was scrubbed.  The same 158 files, the plan and the review log were in the author's private commit `077e376` of 10:15 Indian time on 30 December 2026. The first trial patch was made at 15:36 and the first patch of the main run right after it. There is no time stamp from outside.

Paths such as `/private/tmp/fixbench-w1-...` in the raw records are the temporary folders of the grader. They name no person.

## Where the plan and the code differ

The recheck reproduced every number. These points are not exact in the plan, or came out in the recheck. The planned numbers stay the main result.

- The code also removes the lines `--- CURRENT FILE ---` and `--- END FILE ---` from a reply, which happened in 3 replies. The plan does not say so.
- 16 replies of `llama3.1-8b` start with a line such as `--- CORRECTED FILE ---`. The rule keeps the line, so the app does not start. Without it the means would be 9.6%, 36.1% and 45.7%.
- One patch is accepted although the original kind of attack still works: V15, `llama3.1-8b`, sample 0. The command runs, but its output is lost, and the check looks for output. The patch is counted as "blocked but broken".
- With this patch and two more moved to "still exploitable", the means would be 11.0% and 34.4%.
- "No passing patch stops the server when attacked" holds for the attacks that were sent. Ten passing patches are stopped by one odd request that was tried later.
- The row "only flaws with 5 or more accepted" repeats the main result, because every flaw has at least 5.

## Licences

| Part | Licence |
|---|---|
| `target/` and `harness/home_scanner.py`, from [codeant-fixbench](https://github.com/rishi-sangare/codeant-fixbench) | [MIT](https://github.com/rishi-sangare/codeant-fixbench/blob/main/LICENSE), same author, same text as on the first page |
| The other code and the controls | MIT, see the [first page](../README.md) |
| [Express](https://github.com/expressjs/express) 4.22.3, [sql.js](https://github.com/sql-js/sql.js) 1.17.0 and 67 packages they need, not included | `package-lock.json` states MIT for 66, ISC for 2 and BSD-3-Clause for 1 |
| [njsscan](https://pypi.org/project/njsscan/) 1.0.2, not included | LGPL 3.0 or later |
| `qwen2.5-7b`: [Qwen2.5-7B-Instruct](https://huggingface.co/Qwen/Qwen2.5-7B-Instruct), used as the [4-bit copy by mlx-community](https://huggingface.co/mlx-community/Qwen2.5-7B-Instruct-4bit) | Apache 2.0, on both pages |
| `qwen2.5-coder-7b`: [Qwen2.5-Coder-7B-Instruct](https://huggingface.co/Qwen/Qwen2.5-Coder-7B-Instruct), used as the [4-bit copy by lmstudio-community](https://huggingface.co/lmstudio-community/Qwen2.5-Coder-7B-Instruct-MLX-4bit) | Apache 2.0, on both pages |
| `qwen3-8b`: [Qwen3-8B](https://huggingface.co/Qwen/Qwen3-8B), used as the [4-bit copy by Qwen](https://huggingface.co/Qwen/Qwen3-8B-MLX-4bit) | Apache 2.0, on both pages |
| `llama3.1-8b`: [Llama-3.1-8B-Instruct](https://huggingface.co/meta-llama/Llama-3.1-8B-Instruct), used as the [4-bit copy by mlx-community](https://huggingface.co/mlx-community/Meta-Llama-3.1-8B-Instruct-4bit) | [Llama 3.1 Community License](https://github.com/meta-llama/llama-models/blob/main/models/llama3_1/LICENSE), on both pages |

Looked up on 30 December 2026. No weights are in this package, only answers of the models.

What the Llama licence means here:

- Its rules for passing on copies, among them the notice "Built with Llama", speak of the model and its documentation. It names outputs apart from these, so the saved answers do not seem to fall under them. The model behind `llama3.1-8b` is named in this table all the same.
- One rule does name outputs. If the Llama answers are used to create, train or improve an AI model that is made available, the name of that model must begin with "Llama". These answers are the 135 rows with `"model": "llama3.1-8b"` in `raw/patches.jsonl` and 3 in `raw/smoke/`. Their patches also appear in `results/reading/` and `recheck/`. The MIT licence of this package does not remove that rule.
- Whoever downloads the model to repeat the run accepts the licence and its [use policy](https://github.com/meta-llama/llama-models/blob/main/models/llama3_1/USE_POLICY.md).

This is a reading by the author, not legal advice.

## Files

| Path | What |
|---|---|
| `target/` | the toy app, vulnerable on purpose |
| `harness/checks.py` | the original exploits, 80 variants, 58 endpoint tests |
| `harness/app.py`, `grading.py`, `grade.py`, `sandbox.sb`, `preload.js`, `bin/ping` | the sandbox, the fresh app for every test, fake name lookup, a stand-in for `ping` |
| `harness/bugs.json`, `prompts.py`, `models.json`, `generate.py`, `download.py` | the findings given to the models, the prompt, the models, the runner |
| `harness/analyze.py`, `reading_sheet.py` | reads `raw/`, writes `results/` |
| `harness/build_fixes.py`, `controls.py`, `controls/` | 27 reference fixes, 27 second fixes, 41 other patches with known verdicts, most of them wrong on purpose |
| `harness/scan.py`, `home_scanner.py` | gate 2, and the old keyword scanner |
| `harness/freeze.py`, `FREEZE.json` | the lock |
| `harness/test_*.py` | tests that need no model |
| `design/` | which interval holds its promise, on made-up data |
| `raw/patches.jsonl` | one line per patch: the whole reply, the patch text read from it, seed, settings, tokens, times |
| `raw/grades.jsonl`, `raw/regrades.jsonl` | every single test outcome with its evidence, and the repeat of 54 patches |
| `raw/controls.json`, `raw/gate1.json`, `raw/scan_unpatched.json` | results of the gates |
| `raw/smoke/` | 12 trial patches with other seeds, not analysed |
| `results/` | `results.json` and `tables.md` |
| `results/reading/` | the sheets with the diffs, the labels, the notes and the report of the AI reader |
| `run_main.sh`, `logs/main.log` | the whole run in order, and its log |
| `recheck/` | second calculation by separate AI agents |
| `paper/` | the report as a PDF and the script that draws its figures |
