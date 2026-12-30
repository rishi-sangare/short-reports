# One query frame or four when a small model is taught a new search operator

Code and data for the report [Forty Examples of a New Query Operator, in One Frame or in Four: A Small Test with a 1.5B Model](paper/Sangare-2026-New-Query-Operator.pdf).

A small model was tuned to turn a plain-English request into one query for Zoekt, a code search engine. Three operators never appear in its first training rows: `or`, `-file:_test\.go$` (leave out Go test files) and `lang:`. Then a fixed number of repair examples per operator is mixed in. This study asks whether it helps to spread these examples over four query frames instead of placing them all in one frame, when the model is tested on frames that neither arm has seen. A frame is a query template, such as `(A or B) file:^dir/ repo:^name$`. The model is Qwen2.5-Coder-1.5B-Instruct with a LoRA adapter, trained 28 times. The score is the whole query right.

- **The one planned comparison: 40 examples per operator, 8 runs per arm, 270 test items.** Four frames: 23.7% right. One frame: 12.4%. The difference is 11.3 points, 95% t interval 2.4 to 20.2, 4 degrees of freedom. By the fixed rule, spreading helped here. The interval includes gains below 10 points, so the gain may be small. It is not firm: two of the eight seeds go the other way, the sign-flip test on the seeds gives p = 0.0625, and without the frame combination of seeds 3 and 7 the difference is 5.7 (−7.3 to 18.7).
- **Each operator alone, `or` first.** `or`: 3.9% against 1.2%, difference 2.6 (−1.5 to 6.8), both arms at the floor. `-file`: 60.7% against 35.8%, difference 24.9 (−4.4 to 54.2). `lang:`: 6.4% against 0.0%, difference 6.4 (1.3 to 11.5).
- **The operator clause alone, secondary.** 47.5% against 17.2%, difference 30.3 (19.6 to 40.9). For `or` alone the difference is 0.0 (−4.8 to 4.8).
- **The checks set in advance.** All passed. The first run without repair was right on 86 of 90 old shapes. Without repair, no run wrote any of the three operator clauses right on an unseen frame. No repair cell lost more than 5.0 points on the old shapes.
- **Exploratory: 0, 12, 40 and 160 examples, file sets, and the two untuned models.** With 0, 12, 40 and 160 examples: 0.0, 0.6, 23.7 and 30.6% for four frames; 0.0, 0.6, 12.4 and 30.9% for one frame. The untuned 7B model with 8 examples in its prompt was right on 37.8% of the same items, more than either arm at 40 examples, and the untuned 1.5B model on 15.9%. The list of files cannot show a dropped `lang:` in 90 of 90 items, or a dropped `-file` in 81 of 90.

Things to know before using these numbers:

- That varied training examples help was known before. See section "What is already known" of the plan, and [PLAN-CORRECTIONS.md](PLAN-CORRECTIONS.md). The narrow question here is how large the difference is for a new operator, at one small budget, with the same examples in both arms over the seeds.
- Variety itself cannot be named as the cause of a difference. The spread arm always holds the repair frame closest to the unseen ones. The one-frame arm holds it in 2 of 8 runs for each operator.
- At 12 and 160 examples there are two runs per arm, and the one-frame arm has other frames there than at 40. So the curve mixes dose and frame. More examples also take a larger share of the fixed 250 training steps.
- "New" means that the operator is not in the first training rows. The system prompt describes all three operators in every run, and the base model may have met them before.
- There are three operators, and only `or` has inner structure. `-file:_test\.go$` is one fixed string, and `lang:` has two values.
- The noise between runs is estimated from four pairs of runs. The result is about the average over the four frame combinations that were chosen.
- The requests were written by Qwen2.5-7B-Instruct from a list of facts, and a script removed unclear ones. They are cleaner than requests of real users.
- Two of the nine unseen frames, both with `-file`, give about 85% of the gain. The interval treats the nine frames as fixed. If they are treated as drawn at random, a rough interval is −3.5 to 26.1.
- With 8 examples in its prompt, the untuned 1.5B model already wrote `-file` right on 94.4% and `lang:` on 55.6% of the unseen items. So for these two, repair may bring back something that the first tuning had pushed out.
- The untuned 7B model also wrote the requests, which may help its score.
- By files found, the arms are close: 53.1% against 46.2%, and 41.5% without any repair.

The plan is in [PROTOCOL.md](PROTOCOL.md), with corrections in [PLAN-CORRECTIONS.md](PLAN-CORRECTIONS.md). The review before the freeze ([REVIEW-LOG.md](REVIEW-LOG.md)) and the second calculation ([recheck/REPORT.md](recheck/REPORT.md)) were done by separate AI agents, not by people. The code was written with the help of Claude, an AI assistant made by Anthropic.

## Repeat the analysis

Run from this folder, with the environment from the [first page](../README.md). It takes a few seconds and needs no model, no graphics chip and no search tool. The analysis writes beside its input, so it gets a folder of its own:

    mkdir again && ln -s ../data ../raw again/
    ../.venv/bin/python analyze.py --root again > /dev/null
    diff results.json again/results.json && diff tables.md again/tables.md && echo same

On another kind of computer the last digits may differ.

Tests that need no model and no index, under a minute:

    ../.venv/bin/python tests/test_analyze.py                          # the analysis on made-up answers with known truth
    ../.venv/bin/python tests/test_describe.py                         # the work list of the request writer
    ../.venv/bin/python -m pytest -q tests/test_canon.py -k "not zoekt"   # when two queries count as equal

To make the training pool and the test set again from the saved answers of the request writer:

    mkdir rebuild && cp -R *.py run_main.sh PROTOCOL.md data rebuild/
    (cd rebuild && ../../.venv/bin/python build.py freeze)
    diff -r data rebuild/data && echo same

`../.venv/bin/python tests/sim_interval.py` gives the planning numbers of the plan, the same as `raw/sim_interval.txt`. It takes about a minute.

## Run the second calculation

A separate AI agent wrote it from the plan, with its own reader of queries, its own scoring and its own interval. It was fixed by hash at 18:20 Indian time on 30 December 2026, when 4 of the 30 runs had finished and none of them had been scored by it. It is blind to the comparison of the arms. Its writer had seen the gate lines of the first run, see [recheck/README.txt](recheck/README.txt).

    cd recheck
    shasum -a 256 -c BLIND_HASHES.txt                              # the files are still the blind ones; two comment lines give a warning
    ../../.venv/bin/python test_recompute.py                       # made-up answers with known truth, about a minute
    ../../.venv/bin/python integrity.py                            # data, schedule, settings, gates
    ../../.venv/bin/python recompute.py --out ../again/recheck     # every planned number
    ../../.venv/bin/python extra.py --out ../again/recheck         # numbers that were not planned
    ../../.venv/bin/python compare.py                              # main results against the second calculation
    diff -r -x after.txt out ../again/recheck && echo same
    cd ..

`integrity.py` ends with two failed checks if the two models are not in the local cache of Hugging Face. All other lines must start with `ok` or `note`. It also says that the git copy of the pause was not found, because that is in the author's private repository. In the author's own run no check failed ([recheck/integrity-out.txt](recheck/integrity-out.txt)), and 179 of 179 compared values were equal. `compare.py`, `label_50.py` and `after.py` were written after the results were known.

## Repeat the whole study

This needs an Apple computer (an M5 Pro with 24 GB was used), about 110 minutes of chip time by the plan, 7.4 GB for the model weights, 1.2 GB for the adapters and 1 GB for the code index. The saved run took about 10 minutes for the requests and 99 minutes for the 28 training runs, the two untuned models and the analysis. The run script expects the environment in `../_env/.venv`.

    python3.12 -m venv ../_env/.venv && ../_env/.venv/bin/pip install -r requirements.txt
    P=../_env/.venv/bin
    $P/hf download mlx-community/Qwen2.5-Coder-1.5B-Instruct-bf16 --revision 7bbfcac4ac726229801bc0fa6eac1abaf1918f93
    $P/hf download mlx-community/Qwen2.5-7B-Instruct-4bit --revision c26a38f6a37d0a51b4e9a1eb3026530fa35d9fed

The code loads the main branch from the local cache, without a revision. On 30 December 2026 the main branch was at the revisions above, for both. If it has moved since, download without `--revision` and expect small differences.

The file sets need [Zoekt](https://github.com/sourcegraph/zoekt) in `~/go/bin`, and an index of twelve public repositories at the releases in `saved/lock.json`. The older project [sleuth](https://github.com/rishi-sangare/sleuth) builds it from the same list. It needs Go and universal-ctags.

    go install github.com/sourcegraph/zoekt/cmd/zoekt@c639b2fafda5
    go install github.com/sourcegraph/zoekt/cmd/zoekt-git-index@c639b2fafda5
    git clone https://github.com/rishi-sangare/sleuth ../../sleuth
    (cd ../../sleuth && git checkout b83bec3 && go build -o sleuth ./cmd/sleuth && ./sleuth corpus sync && ./sleuth index)
    mkdir index && cp -R ../../sleuth/data/index index/zoekt
    bash run_main.sh

| Step | Chip time by the plan |
|---|---|
| requests for the queries | 12 minutes |
| 28 training runs with their answers | about 3.4 minutes each |
| the two untuned models | 5 minutes |

- Finished parts are skipped. With the files of this package in place, no model is loaded and only the analysis runs again.
- To train again on the same data, delete `raw/preds/`, `raw/meta/`, `raw/gate.json` and `raw/filesets.json`. To write the requests again too, also delete `data/requests_raw.jsonl`, `data/train_pool.jsonl`, `data/test.jsonl` and `data/MANIFEST.json`.
- Do not edit the frozen files. The runner compares them with `data/MANIFEST.json` and stops.
- Training on the graphics chip may not repeat bit for bit.
- `tests/test_dry_run.py` runs the whole path on made-up answers. It and the last part of `tests/test_canon.py` need the index.
- `python build.py queries` makes the gold queries again. It also needs `index/chunks.jsonl`, which `./sleuth chunks` writes. That command needs the code navigation part of sleuth, with Postgres.
- The downloads, the building of the index and the training were not repeated from this package.

## What can be computed again from this package alone

| Numbers | From this package alone |
|---|---|
| Every value in `results.json` and `tables.md` | Yes, from `raw/` and `data/` |
| The numbers of the second calculation | Yes. Only the check of the models on disk needs the downloads |
| The training pool and the test set | Yes, from `data/queries.jsonl` and `data/requests_raw.jsonl`. It gives the same files |
| Which training rows each run saw, and in which order | Yes, with `schedule.py`. The hash of each order is in `raw/meta/` |
| The planning numbers in the plan | Yes, with `tests/sim_interval.py` |
| Which files a query finds | No, it needs the index. `raw/filesets.json` holds the number of files and a hash of the list for each query |
| The gold queries | No, they need the index and the list of code chunks |
| The requests and the answers of the models | No. They need the models |
| The labels in `hand_check_labelled.jsonl` | No. An AI assistant read the 50 answers with the label of the script in view. It agreed with all 50. No person read them |
| `results_saved.json` and `tables_saved.md` | No, they need the index and old answers that are public in `eval/qmodel/` of sleuth. They are for the appendix note of the plan and not part of this study |

## What the data holds from other projects

The queries were made from the source of twelve open-source repositories. They hold names of symbols, files and directories. 781 of the 4,529 queries quote one error message each, of 12 to 70 characters. The requests repeat these names and messages. Nothing longer was found: every run of 12 or more words that the data shares with the searched code lies inside one of these messages. The system prompt in `frames.py` comes from sleuth, the author's own older project.

## What is left out, and why

- The 28 trained adapters in `adapters/`, about 42 MB each and 1.2 GB together, because of their size. The hash of each one is in `raw/meta/`.
- The weights of the two models, for the same reason.
- `index/`, because it holds the full source code of the twelve repositories.
- Three trial files of the request writer, from before the plan was fixed. No script reads them.
- `logs/data_sample.txt`, because `build.py show` prints it again.
- The copies of old answers, requests and a grammar in `saved/`. Only the appendix note of the plan uses them, and sleuth holds them. `saved_section.py` does not run without them.
- Internal working notes. The recheck names one of them, `LEAD-NOTES.md`. What matters in it is in [PLAN-CORRECTIONS.md](PLAN-CORRECTIONS.md).

## Changes made to the copies

Removed for this package:

- Nothing.

`FREEZE-COMMIT.json` lists the 29 shared files that were already in the private commit made before the main run (2026-12-30 08:41:08 +0530). All have the same hash now. None of them was scrubbed. The requests were written later that day. At 18:04, before the first training run, `data/MANIFEST.json` then locked the pool, the test set and the code that makes and scores them. There is no time stamp from outside.

## Where the plan and the code differ

- The plan says that 50 wrong answers are read by hand. An AI assistant read them, not a person.
- The plan gives the interval in words and points to `stats.py` for the formula.
- For "how often file sets cannot reveal a dropped operator" the plan does not say what dropping `or` means. The code keeps the first name only.
- The plan names no revision of the two models, see above.

No run crashed or was repeated, and the fallback with 350 steps was not used.

## Licences

| Part | Licence |
|---|---|
| The code, the queries and the requests | MIT, see the [first page](../README.md). The names and error messages in them come from the repositories below |
| [Qwen2.5-Coder-1.5B-Instruct](https://huggingface.co/Qwen/Qwen2.5-Coder-1.5B-Instruct), tuned here, used as the [bf16 copy by mlx-community](https://huggingface.co/mlx-community/Qwen2.5-Coder-1.5B-Instruct-bf16) | Apache 2.0, on both pages |
| [Qwen2.5-7B-Instruct](https://huggingface.co/Qwen/Qwen2.5-7B-Instruct), which wrote the requests and is one of the two untuned models, used as the [4-bit copy by mlx-community](https://huggingface.co/mlx-community/Qwen2.5-7B-Instruct-4bit) | Apache 2.0, on both pages |
| [Zoekt](https://github.com/sourcegraph/zoekt), the search tool and its query language, not included | Apache 2.0 |
| [kubernetes](https://github.com/kubernetes/kubernetes), [prometheus](https://github.com/prometheus/prometheus), [etcd](https://github.com/etcd-io/etcd), [containerd](https://github.com/containerd/containerd), [grpc-go](https://github.com/grpc/grpc-go), [caddy](https://github.com/caddyserver/caddy), [hugo](https://github.com/gohugoio/hugo), [cobra](https://github.com/spf13/cobra), not included | Apache 2.0 |
| [cli](https://github.com/cli/cli), [gin](https://github.com/gin-gonic/gin), [hono](https://github.com/honojs/hono), [vitest](https://github.com/vitest-dev/vitest), not included | MIT |

Looked up on 30 December 2026. No weights are in this package, only answers of the models. Apache 2.0 sets no rule for the answers of a model. This is a reading by the author, not legal advice.

## Files

| Path | What |
|---|---|
| `canon.py` | when two queries count as equal, and the checks of the operator clause |
| `frames.py` | the query frames, the system prompt, the checks of a request |
| `build.py`, `describe.py` | make the gold queries, write the requests with the 7B model, lock the data |
| `schedule.py`, `run_one.py`, `run.py`, `run_main.sh`, `logs/main.log` | the 28 runs, one run, all steps in order, and the log |
| `stats.py`, `analyze.py` | the interval and the rule; reads `raw/`, writes `results.json`, `tables.md` and `hand_check.jsonl` |
| `data/queries.jsonl`, `data/query_stats.json` | 4,529 gold queries with their facts, and the counts of the search for them |
| `data/requests_raw.jsonl` | 2,959 answers of the request writer, with seeds |
| `data/train_pool.jsonl`, `data/test.jsonl` | 2,940 training rows and 480 test items |
| `data/MANIFEST.json` | the lock: hashes, rows per frame, and why requests were rejected |
| `raw/preds/`, `raw/meta/` | every answer of the 28 runs and the two untuned models; settings, seeds, losses, times, training rows |
| `raw/gate.json`, `raw/filesets.json` | the first two checks; what each query finds |
| `raw/build_queries.log`, `raw/sim_interval.txt` | logs of the steps before the plan was fixed |
| `raw/smoke/` | two trials before the plan was fixed, not results. A test of the second calculation reads their answers |
| `hand_check.jsonl`, `hand_check_labelled.jsonl` | 50 wrong answers drawn by script; the same with the labels of the reader |
| `saved/lock.json` | the twelve repositories with release and commit |
| `saved_section.py`, `results_saved.json`, `tables_saved.md` | the appendix note of the plan |
| `tests/` | tests of the code, and the rule on made-up data |
| `recheck/` | the second calculation, its hashes and its output |
| `paper/` | the report as a PDF and the script that draws its figures |
