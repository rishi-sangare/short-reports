# Article selection by an LLM agreement filter

Code and data for the report [Article Selection by an LLM Agreement Filter: A Matched Comparison on AG News](paper/Sangare-2026-LLM-Agreement-Filter-Costs.pdf).

An agreement filter keeps a training example only if a judge model gives the same label. Can this hurt training even when no wrong label is left? In 15 blocks, a small student model was trained on two sets with correct labels, the same size and the same class counts. One held only articles whose label the judge returns, the other random articles of each class. The random set scored 2.9 points higher, with a 95% interval from 1.3 to 4.4. This is one judge, one student and one data set, and the test labels follow AG News, which favours the random set.

The plan is in [PROTOCOL.md](PROTOCOL.md). It names the first report as `../../paper/paper.html`. That report is public at [doi:10.5281/zenodo.25764308](https://doi.org/10.5281/zenodo.25764308).

## Repeat the analysis

Run from this folder, with the environment from the [first page](../README.md). It takes about a minute.

    cp results.json results-paper.json
    ../.venv/bin/python analyze.py                # writes results.json and tables.md again
    diff results-paper.json results.json && echo same
    ../.venv/bin/python test_pipeline.py          # tests on made-up answers

On another kind of computer the last digits may differ.

For the numbers of the recheck, and the blind reading of 80 articles:

    cd recheck
    ../../.venv/bin/python stats.py               # own statistics from the raw answers
    ../../.venv/bin/python compare.py             # every value against results.json
    cd .. && ../.venv/bin/python pretest/score_reading.py

## Repeat the whole study

This needs an Apple computer with enough memory for the 3B model, and about 170 minutes of chip time. The run script expects the environment in `../_env/.venv`.

    python3.12 -m venv ../_env/.venv && ../_env/.venv/bin/pip install -r requirements.txt
    P=../_env/.venv/bin
    $P/python -c "from common import load_ag_news as f; f('train'); f('test')"      # AG News at the fixed revision
    $P/hf download mlx-community/Qwen2.5-0.5B-Instruct-4bit --revision a5339a4131f135d0fdc6a5c8b5bbed2753bbe0f3
    $P/hf download mlx-community/Qwen2.5-3B-Instruct-4bit --revision 4f83f8f146fdf28b512a06562b671d7af4fab457
    ./run_main.sh

- Finished parts are skipped. With the files of this package in place, nothing is left to run. To start from zero, delete `gates/`, `judge/`, `sets/`, `preds/` and `runs/`.
- The gates G1 and G2 also need `old/old_test.jsonl` and `old/adapter-clean-s0/` from the first report. They are not in this package. The code at [label-noise-lora](https://github.com/rishi-sangare/label-noise-lora) draws the same articles and can train the adapter again. A new adapter may not give exactly the same answers, so the gate may fail.
- Do not edit `PROTOCOL.md`, `common.py`, `build_blocks.py`, `build_sets.py` or `run.py`. The next step would notice and stop.
- Training on the graphics chip may not repeat bit for bit.

## What can be computed again without the texts

| Numbers | From this package alone |
|---|---|
| Every value in `results.json`: accuracy, all comparisons with intervals, recall, what the judge and the filter did. These are Tables 2 to 4 and both figures | Yes, from `design/`, `judge/`, `sets/`, `preds/`, `runs/` and `old/judge-3b-zero-shot.jsonl` |
| The four training sets of each block | Yes, with `build_sets.py`, as row numbers and labels |
| The agreement in the gates G1 and G2 | Yes, from the answers in `gates/`. A new model run needs the parts named above |
| The blind reading of 80 articles | Only the counts, from the saved marks |
| Which articles were drawn, and which were dropped as repeats or near copies | No. `build_blocks.py` loads the AG News texts for it. With them it gives the same files in `design/` |
| The judge's and the students' answers | No. They need the texts and the models |

`recheck/check_sets.py` and `recheck/check_runs.py` need the texts and the adapters. Their output is in the `.out` files.

## What is left out, and why

- The text of the AG News articles, because its licence is listed as unknown. Files hold row numbers, labels and hashes instead.
- The 50 trained adapters and all model weights, because of their size. The hash of each adapter is in `runs/`.
- Internal working notes.

## Changes made to the copies

Removed for this package:

- `logs/main.log`: the folder path and the cache path on the author's computer, 100 times.

`FREEZE-COMMIT.json` lists the 42 shared files that were already in the private commit made before the main run (2026-12-30 08:09:41 +0530). All have the same hash now. None of them was scrubbed. `gates/gates.json` and every file in `runs/` also hold the hashes of the plan and of the four scripts that made the data.

## Files

| Path | What |
|---|---|
| `common.py` | every setting and seed |
| `build_blocks.py`, `design/` | test articles, blocks and noise |
| `run.py`, `run_main.sh`, `logs/` | gates, judge, training and testing, in order, and the log |
| `failures.py` | counts crashes per run. There were none |
| `gates/` | raw answers and results of the gates |
| `judge/` | raw judge answer for every article |
| `build_sets.py`, `sets/` | the four training sets of each block |
| `preds/` | raw student answer for every test article and run |
| `runs/` | seed, times, loss, versions and hashes of every run |
| `analyze.py` | reads the raw files, writes `results.json` and `tables.md` |
| `pretest/` | judge answers and sets of spare block 90, and the blind reading |
| `old/` | saved answers of the first report, and hashes of its articles |
| `recheck/` | second calculation by a separate AI agent |
