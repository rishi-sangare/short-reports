# Escalation rate of requests that a small model never saw in training

Code and data for the report [Escalation Rate on Request Kinds Hidden from Training: A Ten-Kind Test in Code Search](paper/Sangare-2026-Escalation-Rate-Hidden-Kinds.pdf).

A small fine-tuned model turns plain-English requests into code-search queries. Requests where it is least sure go to a bigger model. The cut-off is set so that 20% of the validation requests escalate. What happens to that rate when a new kind of request arrives? Each of ten kinds was hidden from training in turn, and the same requests were scored by models that did or did not see that kind. Hiding a kind of request from training raised its escalation rate by 47.9 points on average, with a 95% interval from 26.3 to 69.4, over ten kinds, from 0.0 to 85.5. This is in this task only, with one training seed.

The plan is in [PROTOCOL.md](PROTOCOL.md). The review before the freeze ([REVIEW-LOG.md](REVIEW-LOG.md)) and the recheck after the run ([recheck/REPORT.md](recheck/REPORT.md)) were done by separate AI agents, not by people. In the file names, `all` is the model that saw every kind, and `hide_<kind>` is the model that never saw that kind.

## Repeat the analysis

Run from this folder, with the environment from the [first page](../README.md). It takes about a minute and a half.

    ../.venv/bin/python code/analyze.py --out results-new
    diff -r results results-new && echo same

On another kind of computer the last digits may differ.

For the tests on made-up answers with known truth (under a minute):

    ../.venv/bin/python tests/test_analyze.py

To make the training files again, from the queries in `data/source/`:

    ../.venv/bin/python code/build_data.py        # writes every file in data/ again, and data/train/

It stops if a rule of the plan is broken. `data/manifest.json` holds the hash of every file and must stay the same.

For the numbers of the recheck, after the step above:

    cd recheck
    ../../.venv/bin/python step2_recompute.py     # own calculation from the raw answers, writes numbers.json
    ../../.venv/bin/python step3_compare.py       # every value against results/results.json
    ../../.venv/bin/python step4_extra.py         # numbers added after the run, writes extra_numbers.json
    ../../.venv/bin/python step4_more.py
    ../../.venv/bin/python step1_read.py          # the 80 answers that were read

## Repeat the whole study

This needs an Apple computer (an M5 Pro with 24 GB was used), about 110 minutes of chip time, 7.4 GB for the model weights and 1 GB for the code index. The run script expects the environment in `../_env/.venv`.

    python3.12 -m venv ../_env/.venv && ../_env/.venv/bin/pip install -r requirements.txt
    P=../_env/.venv/bin
    $P/python code/build_data.py
    $P/hf download mlx-community/Qwen2.5-Coder-1.5B-Instruct-bf16      # used at 7bbfcac4ac726229801bc0fa6eac1abaf1918f93
    $P/hf download mlx-community/Qwen2.5-7B-Instruct-4bit              # used at c26a38f6a37d0a51b4e9a1eb3026530fa35d9fed

The code loads the newest revision in the local cache of the main branch. On 30 December 2026 this was the revision named above, for both. Each new run writes the revision it used to `raw/small/*/train.json` and `raw/big/*/predict.json`.

The search needs [Zoekt](https://github.com/sourcegraph/zoekt) in `~/go/bin`, and an index of twelve public repositories at fixed releases. The older project [sleuth](https://github.com/rishi-sangare/sleuth) builds it, from the list in its `corpus/lock.json`. It needs Go and universal-ctags.

    go install github.com/sourcegraph/zoekt/cmd/zoekt-git-index@c639b2fafda5
    go install github.com/sourcegraph/zoekt/cmd/zoekt-webserver@c639b2fafda5
    git clone https://github.com/rishi-sangare/sleuth ../../sleuth
    (cd ../../sleuth && git checkout b83bec3 && go build -o sleuth ./cmd/sleuth && ./sleuth corpus sync && ./sleuth index)
    cp -R ../../sleuth/data/index index
    ./run_main.sh

- Finished parts are skipped. With the files of this package in place, only the search and the analysis run again, in about three minutes. To start from zero, delete `raw/` and `gates/`.
- This was tested with a copy of this package on the author's computer: a new environment, the index already built, and the files of `raw/` in place. The search gave the same `raw/search.jsonl` and the analysis the same `results/`. The downloads, the building of the index and the training were not repeated.
- `tests/test_pipeline.py` needs the index and the full environment. `tests/smoke.py` and `tests/smoke_main.py` also need the graphics chip.
- Training on the graphics chip may not repeat bit for bit.

## What can be computed again from this package alone

| Numbers | From this package alone |
|---|---|
| Every value in `results/results.json` and `results/tables/`: the rise of each kind, the mean with its interval and test, the gates, the sensitivity checks, accuracy, the simulated streams | Yes, from `data/` and `raw/` |
| The numbers of the recheck, planned and added after the run | Yes, from `data/` and `raw/` |
| The split, the training files and the requests for the big model | Yes, with `code/build_data.py`. It gives the same files |
| Which files a query finds | No, it needs the index. `raw/search.jsonl` holds the number of files and a hash of the list for each query |
| How often a left-out filter changes nothing | No, it needs the index. The counts are in `raw/filter_check.json` |
| The answers of the small and the big models | No. They need the models |
| The 2,620 queries and their requests | No. They were made in sleuth, by a program and by Qwen2.5-7B-Instruct. They are in `data/source/old_split.jsonl` |

`recheck/step1_integrity.py` needs the adapters, and `recheck/step1_decode.py` needs the tokenizers of both models. Their output is in the `.out` files.

## What the data holds from other projects

The queries were made from the source of twelve open-source repositories. Eight are under Apache 2.0 (kubernetes, prometheus, etcd, containerd, grpc-go, caddy, hugo, cobra) and four under MIT (cli, gin, hono, vitest). The files here hold names of symbols, files and directories, and 446 of the 2,620 queries quote one error message each, of 12 to 70 characters. Nothing longer was found: every run of 12 or more words that the data shares with the searched code lies inside one of these messages. The requests are synthetic, written by Qwen2.5-7B-Instruct.

## What is left out, and why

- The 11 trained adapters and all model weights, because of their size. The hash of each adapter is in `raw/small/*/train.json`.
- The code index, because it holds the full source code of the twelve repositories.
- `data/train/`, because `code/build_data.py` writes the same files again.
- The log of the search server, which was empty, and internal working notes.

## Changes made to the copies

Removed for this package:

- `logs/main.log`: the folder path on the author's computer, 4 times.
- `raw/small/*/lora.yaml`: the same path, 22 times in 11 files.
- `raw/small/*/train.log`: the same path, 22 times in 11 files.

`FREEZE-COMMIT.json` lists the 23 shared files that were already in the private commit made before the main run (2026-12-30 08:22:20 +0530). All have the same hash now. None of them was scrubbed.

## Where the plan and the code differ

The recheck and the later reviews found these points. None changes the main result.

- The plan and the review log say that no test request had been answered by any model. This is wrong. Models of the older project had already answered 146 of the 949, among them all 98 of `or_terms`. Without that kind the mean rise is 49.3 points. Without all 146 it is 48.7 points, 95% interval 24.3 to 73.0, over nine kinds.
- The plan calls a cut-off made for the hidden kind itself an upper bound. It is not one.
- The plan says 32-bit arithmetic and batches of 32. This holds for the small models. The big model ran without the 32-bit step and in batches of 16. Only its answers are used, not its scores.
- In the simulated streams, familiar requests are only those that the big model also answered.

## Files

| Path | What |
|---|---|
| `code/common.py` | every setting, the ten kinds, and how a query is cut into filters |
| `code/build_data.py`, `data/` | the split, the requests and their reference queries, with a hash of every file |
| `code/run.py`, `code/generate.py`, `run_main.sh`, `logs/` | training and answers, in order, and the log |
| `code/score.py` | runs every query on the local index |
| `code/gate.py`, `gates/` | checks that stop the run, and their results |
| `code/analyze.py`, `results/` | reads the raw files, writes `results.json` and the tables |
| `raw/small/<model>/` | answers with the log probability of every token, settings, seed, training log, versions |
| `raw/big/<model>/`, `raw/repeat/` | answers of the big model, and the repeat check |
| `raw/search.jsonl`, `raw/filter_check.json` | what each query finds, and the left-out filters |
| `tests/` | tests of the analysis and of the parts around the model |
| `recheck/` | second calculation by a separate AI agent |
| `paper/` | the report as a PDF, the script that draws its figures, and a few numbers computed for the report after the run |
