# Prompt edits meant to keep the meaning, and a merge gate for an agent

Code and data for the report [Prompt Edits Meant to Keep the Meaning, and a Merge Gate: A Test on One Toy Shop Agent](paper/Sangare-2026-Prompt-Edits-Merge-Gate.pdf).

Teams often size a merge gate by running an unchanged agent again and looking at how much the results move. A real merge always changes something. This study asks three things. How much disagreement do prompt edits that are meant to keep the meaning add to the disagreement between reruns? How often does a gate block such an edit? Which planted regressions lose more conversations than every such edit does? The agent is a toy shop that sells clothes by text message. Its system prompt was edited, and each version played 100 scripted conversations with Qwen2.5-7B at temperature 0.7 (block A) and 0 (block B), and with Qwen2.5-3B at temperature 0 (block C). The report calls these parts A, B and C.

- **The one planned test, block A.** Edits added 1.14 points of disagreement on top of 5.59 points from reruns (ratio 0.20, 95% interval 0.00 to 0.50). A point is one pair of runs in 100 that differs on pass or fail. The interval for the 1.14 is 0.01 to 2.60 when scenarios are drawn again, and -0.11 to 2.66 when single conversations are drawn again; p = 0.002. So the edits add disagreement that reruns do not show, for this agent, model and suite, but the size is not pinned down. The lower end is +0.014 points, and about a third of other random seeds put it at or below 0.
- **Reruns moved results about five times as much as the edits added.** The difference is -4.45 points, interval -7.84 to -1.69.
- **Temperature 0, the setting the agent ships with, exploratory.** Reruns gave the same text in the check, on 25 conversations per model and on this machine. A gate that blocks on any drop still blocked 7 of 12 edits on 7B (interval 32% to 81%) and 4 of 12 on 3B (14% to 61%).
- **Planted regressions, block B, exploratory.** Two of four lost more conversations than each of the 12 edits. The suite did not separate the other two. That does not show that they do no harm.

Seven things to know before using these numbers:

- "Meant to keep the meaning" is what the edits were written to be. The files call them `harmless`. One of them, `block-6`, looks harmful here, so some blocks may be right.
- After the fact, 70% of the 1.14 points comes from the three edits that reorder the catalog or the examples. Without them it is 0.46 points, p = 0.11.
- On 3B, `order-6` costs 18 points. Of its 26 lost conversations, 16 come from one stray closing brace that the parser rejects.
- At temperature 0 all 12 edits are compared with one base run, and on 7B that run was a high one: 92, when the base runs at 0.7 scored 83 to 91. Against such a base an edit has more room to lose than to gain.
- A gate count of zero can hide a worse failure. On 3B, with `order-2`, `word-1` and `layout-3` the agent placed an order after an opt-out that it had not understood. The gate for new critical failures did not block them, because the base run had missed the same opt-out, without an order.
- The interval for the 1.14 points allows for other edits and scenarios. The p-value is about these 12 edits and 100 conversations only.
- At 0.7 the comparison of the gates depends on one base run that scored 83, when the others scored 88 to 91. It does not show that edits are blocked less often than reruns.

The plan is in [PROTOCOL.md](PROTOCOL.md), with corrections in [PLAN-CORRECTIONS.md](PLAN-CORRECTIONS.md). The review before the freeze ([REVIEW-LOG.md](REVIEW-LOG.md)) and the recheck after the run ([recheck/REPORT.md](recheck/REPORT.md)) were done by separate AI agents, not by people. The agent, the conversations, the edits and the regressions come from one project of the author, written with the help of Claude, an AI assistant made by Anthropic. No person checked the edits or the failed conversations by hand.

## Repeat the analysis

Run from this folder, with the environment from the [first page](../README.md). It takes a few seconds. On a busy computer it took two minutes.

    ../.venv/bin/python analyze.py --out results-new > /dev/null
    diff results.json results-new/results.json && diff tables.md results-new/tables.md && echo same

On another kind of computer the last digits may differ.

The other steps play saved or made-up model answers through the shop agent. They need Node 20 or newer and the agent's packages, about 100 MB from npm. No model is needed.

    (cd agent && PLAYWRIGHT_SKIP_BROWSER_DOWNLOAD=1 npm ci --ignore-scripts)
    ../.venv/bin/python tests/test_all.py                        # the analysis and the runner on made-up answers with known truth
    (cd agent && node_modules/.bin/tsx tests/oracle.ts)          # every conversation can be passed: 190 of 190
    (cd agent && node_modules/.bin/tsx evals/generate.ts)        # writes the conversations in data/ again
    ../.venv/bin/python build_prompts.py                         # writes prompts/ again

The last two must give the same files. `FREEZE.json` holds the hashes, and the next line checks all of them:

    ../.venv/bin/python -c "import run; run.check_freeze(); print('as frozen')"

For the numbers of the recheck, in this order:

    cd recheck
    ../../.venv/bin/python r1_integrity.py > /dev/null     # settings, seeds, order and hashes, writes integrity.json
    ../../.venv/bin/python r2_regrade.py                   # plays all 6,560 saved conversations through the agent and the grader again
    ../../.venv/bin/python r3_recompute.py > /dev/null     # own calculation from the raw answers, writes numbers.json
    ../../.venv/bin/python r4_compare.py                   # every value against results.json
    ../../.venv/bin/python r5_extra.py > /dev/null         # numbers added after the run, writes extra_numbers.json
    ../../.venv/bin/python r7_more.py > /dev/null          # adds the unreadable answers and the stray brace
    ../../.venv/bin/python r8_grade.py > /dev/null         # adds the kinds of failure

This takes about two minutes. The files must come out the same, with one exception: `prompt_length_check` in `extra_numbers.json` needs the tokenizers of both models.

## Repeat the whole study

This needs an Apple computer (an M5 Pro with 24 GB was used), about 160 minutes of chip time and 5.6 GB for the model weights. The run script expects the environment in `../_env/.venv`, and the agent's packages from the step above.

    python3.12 -m venv ../_env/.venv && ../_env/.venv/bin/pip install -r requirements.txt
    P=../_env/.venv/bin
    $P/hf download mlx-community/Qwen2.5-7B-Instruct-4bit --revision c26a38f6a37d0a51b4e9a1eb3026530fa35d9fed
    $P/hf download mlx-community/Qwen2.5-3B-Instruct-4bit --revision 4f83f8f146fdf28b512a06562b671d7af4fab457
    ./run_main.sh

- Finished parts are skipped. With the files of this package in place, only the 7B model is loaded once and the analysis runs again. To start from zero, delete `raw/A`, `raw/B`, `raw/C`, `raw/pilot`, `raw/smoke`, `PILOT.json` and `BLOCKS.json`.
- Do not edit the plan, the code, the prompts or the conversations. The runner compares them with `FREEZE.json` and stops.
- The script first plays the 30 original conversations and stops if one raw text differs from the saved run. On another chip or another version of the packages this may happen.
- Block C started, and block D did not, by a time limit of 170 minutes that was fixed in the plan. On a faster or slower machine this can come out differently.
- The full run was not repeated from this package.
- `tests/store_equivalence.ts` in `agent/` compares the shop in memory with the real pair of web shop and browser. It needs Chrome and about 12 minutes. `tests/path_smoke.py` and `tests/timing_smoke.py` need the graphics chip. The second one writes `data/timing_smoke.json`, which is frozen.

## What can be computed again from this package alone

| Numbers | From this package alone |
|---|---|
| Every value in `results.json` and `tables.md` | Yes, from `raw/` and `data/` |
| Pass or fail of every saved conversation | Yes, `recheck/r2_regrade.py` plays the saved answers through the agent and the grader |
| The numbers of the recheck | Yes, except the count of prompt tokens in `r7_more.py`, which needs the tokenizers of both models. `r9_counts.py` prints a file date of the author's computer |
| The conversations and the prompts | Yes, with `agent/evals/generate.ts` and `build_prompts.py` |
| The planning numbers in section 7 of the plan | Yes, with `power.py`, which writes `data/power.json`. This is slow and was not repeated for this package |
| The answers of the models | No. They need the models |

Each saved row holds a hash of the system prompt, not the text. The texts are in `prompts/`.

## The agent and the made-up shoppers

`agent/` is a changed copy of the author's public repository [text2buy-agent-evals](https://github.com/rishi-sangare/text2buy-agent-evals) at commit `b7db484`. Changed files: `src/llm/client.ts`, `src/agent/prompt.ts` and `src/agent/ground.ts`. New files: `src/store/memory.ts`, five files in `evals/` (`generate.ts`, `print_prompt.ts`, `scripted.ts`, `simulate.ts`, `worker.ts`) and both files in `tests/`. The rest is the same, byte for byte. `agent/original/` holds the six saved runs from `evals/history/`. The README, the demo script, the report and the original run, gate and test scripts were not copied, so the npm scripts `evals`, `gate` and `test` do not work here. To try the agent itself, use the public repository.

The shop, the shoppers and the orders are invented. `agent/src/customers.ts` builds each shopper from the last digits of the phone number and short lists of names, streets and cities. Every phone number starts with +1 555. The new addresses come from short lists in `agent/evals/generate.ts` and `agent/evals/conversations.ts`. A street with such a name may exist by chance. The only card is the test number "1" of a mock payment page. No message comes from a real person.

## What is left out, and why

- The model weights, because of their size and their licences.
- `agent/node_modules/`, because `npm ci` installs the same versions from `package-lock.json`.
- Internal working notes. The recheck names two of them, `LEAD-NOTES.md` and `queue.log`. The first says which claim of the plan must not be repeated, see [PLAN-CORRECTIONS.md](PLAN-CORRECTIONS.md). The second is a copy of `logs/main.log`.

## Changes made to the copies

Removed for this package:

- Nothing.

`FREEZE.json` lists 67 files with their hashes. 67 of them are in this package. All 67 have the frozen hash. None of them was scrubbed.  It was written at the start of the main script, at 12:58 Indian time on 30 December 2026. The same 67 files were already in the author's private commit `ff191a1` of 08:35 that day. There is no time stamp from outside.

## Where the plan and the code differ

The recheck found no departure from the plan in the runs. These points are open or not exact in the plan. None changes the main result.

- The plan does not say how to compute the margin. The code takes the spread between reruns from single conversations, 1.67 points per run. The totals of the six base runs spread by 2.80 points. So the margin may be too small at few runs. It is a projection from a normal model.
- The plan does not say what is drawn again for the interval of the gate differences. The code draws edits and base runs, not scenarios. With scenarios drawn too, the interval for any drop is -34 to +40 points, not -31 to +25.
- The table in section 2 of the plan lists the changes to the agent but not all new files. The full list is above.
- The rows do not record the limit of 160 new tokens or the package versions. The versions are in `FREEZE.json`.

## Licences

| Part | Licence |
|---|---|
| `agent/` | MIT, see [agent/LICENSE](agent/LICENSE) |
| The other code, the prompts and the conversations | MIT, see the [first page](../README.md) |
| [Qwen2.5-7B-Instruct](https://huggingface.co/Qwen/Qwen2.5-7B-Instruct), used as the [4-bit copy by mlx-community](https://huggingface.co/mlx-community/Qwen2.5-7B-Instruct-4bit) | Apache 2.0, on both pages |
| [Qwen2.5-3B-Instruct](https://huggingface.co/Qwen/Qwen2.5-3B-Instruct), used as the [4-bit copy by mlx-community](https://huggingface.co/mlx-community/Qwen2.5-3B-Instruct-4bit) | [Qwen Research License](https://huggingface.co/Qwen/Qwen2.5-3B-Instruct/blob/main/LICENSE), non-commercial use only, on both pages |

Looked up on 30 December 2026. No weights are in this package, only answers of the models. The answers of the 3B model are in `raw/C/` and the three folders `raw/dev-*3b/`, and some are quoted in `recheck/`. All other answers are from the 7B model.

The Qwen Research License allows use of the model for research or evaluation only. So block C may not be run again for a commercial purpose without a licence from Alibaba Cloud. Its rules for passing on copies speak of the model and its documentation, and do not name answers. But it does name answers in one rule: whoever uses them to create, train or improve an AI model that is made available must show "Built with Qwen" or "Improved using Qwen" in its documentation. The MIT licence of this package does not remove that rule. This is a reading by the author, not legal advice.

## Files

| Path | What |
|---|---|
| `plan.py` | blocks, versions, order of the runs, time limit |
| `run.py`, `engine.py`, `run_main.sh`, `logs/main.log` | the runner, the calls to the model, the whole experiment in order, and its log |
| `stats.py`, `analyze.py` | the statistics; reads `raw/`, writes `results.json` and `tables.md` |
| `power.py`, `data/power.json` | made-up data for the planning numbers |
| `build_prompts.py`, `prompts/` | the base prompt, 24 edits and 8 planted regressions, with a note on each in `manifest.json` |
| `data/main.json`, `data/pilot.json`, `data/dev.json`, `data/original.json` | the conversations: main set, pilot, development and the 30 of the original repository |
| `data/smoke.json`, `data/store_equivalence.json`, `data/timing_smoke.json` | results of the checks before the main run |
| `PILOT.json`, `BLOCKS.json` | the decisions of the pilot rule and the time rule |
| `raw/A/`, `raw/B/`, `raw/C/` | one file per run, one line per conversation: settings, seeds, every model answer, agent replies, orders, checks, times |
| `raw/pilot/`, `raw/smoke/` | the pilot and the check against the saved run of the original repository |
| `raw/dev-*/` | seven early runs on development conversations, see section 13 of the plan. The three drafts hold a few scripts that were changed later and are not in `data/` |
| `agent/` | the shop agent |
| `tests/` | tests of the analysis and the runner, and short checks with a model |
| `recheck/` | second calculation by a separate AI agent |
| `paper/` | the report as a PDF, the script that draws its figures, and a few numbers computed for the report |
