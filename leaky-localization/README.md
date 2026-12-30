# File names in issues and BM25 file search

Code and data for the report [File Names in Issues and BM25 File Search: Comparing Groups of Issues and Deleting the Name](paper/Sangare-2026-File-Names-Issue-Localization.pdf).

Some issues name the file that must be changed. The report puts a number on the worth of that name in two ways. The gap compares issues that name the file with other issues. The effect deletes the name and searches the same issue again. On 552 Loc-Bench issues with BM25 the gap was 11.7 points and the effect 1.1 points. The one planned test, gap minus effect, gave 10.6 points with a 95% interval from -1.0 to 22.3. So it was not shown that the two ways differ.

The plan is in [PROTOCOL.md](PROTOCOL.md). In the data, `loc` is Loc-Bench V1 (the primary set), `verified` is SWE-bench Verified and `gots` is the Go and TypeScript set.

## Repeat the analysis

Run from this folder, with the environment from the [first page](../README.md). It takes under a minute.

    gunzip -k raw/loc/bm25.jsonl.gz raw/verified/bm25.jsonl.gz
    ../.venv/bin/python src/analyze.py --raw raw --out results-new
    diff results/results.json results-new/results.json && echo same
    ../.venv/bin/python -m pytest -q tests --ignore tests/smoke.py

The option `--raw raw` reads the same folder as the default. It also skips the check against `FREEZE.json`, which needs the files that are left out. On another kind of computer the last digits may differ.

For the numbers of the recheck:

    cd recheck
    ../../.venv/bin/python r2_stats.py loc            # also verified, gots: own statistics from raw/
    ../../.venv/bin/python r6_compare.py              # every value against results/results.json
    ../../.venv/bin/python r9_rebuild_stats.py        # the token rule read literally, "rule B"
    ../../.venv/bin/python after_run.py               # the numbers added after the run

`r7_extra.py` first prints the 200 other seeds of the repository bootstrap. Then it stops, because its other parts need the issue texts.

## Repeat the whole study

This needs about 6 GB of disk, and an Apple computer for the embedding steps.

    python3.12 -m venv .venv && .venv/bin/pip install -r requirements.txt
    sh src/fetch_data.sh                          # both public data sets and the embedding weights, at fixed revisions
    .venv/bin/python src/fetch_repos.py loc       # 165 public repositories, only at the needed commits; read, never run
    .venv/bin/python src/fetch_repos.py verified  # 12 public repositories
    .venv/bin/python src/build.py loc             # items and token counts, no score
    .venv/bin/python src/build.py verified
    .venv/bin/python src/build.py gots            # needs more than this package, see below
    bash run_main.sh

- `src/build.py loc` was tested with a copy of this package on the author's computer, with the data and repositories already fetched. All 168 files it made have the hashes in `FREEZE.json`. The fetch steps, the other sets and the main run were not repeated.
- One Loc-Bench repository (Standard-Labs/real-intent) was already gone. More may go.
- `run_main.sh` first compares all inputs with `FREEZE.json` and stops if one differs. To start a new run of your own, move `FREEZE.json` and `raw/` aside.
- The fixed revisions are `c44cf3b7` for `czlll/Loc-Bench_V1`, `c104f840` for `princeton-nlp/SWE-bench_Verified` and `97b0c614` for `Qwen/Qwen3-Embedding-0.6B`. The full values are in `src/fetch_data.sh`.
- **The Go and TypeScript set cannot be rebuilt from public files alone.** `src/build.py gots` reads an older project in `~/Work/sleuth`. The public repository [sleuth](https://github.com/rishi-sangare/sleuth), at commit `b83bec3`, has the issues, the commits of the searched code and the program that cuts the code into chunks. It does not have the finished file `data/chunks.jsonl` or the cloned repositories. `tests/smoke.py` needs this set too.

## What can be computed again without the texts

| Numbers | From this package alone |
|---|---|
| Every value in `results/results.json`: all gaps, effects and rests with intervals, gates, controls, subsets, all three sets. These are Tables 3 and 4 and both figures | Yes, from `raw/` |
| The effect with the token rule read literally (2.2 points), the 200 other seeds, the numbers added after the run | Yes, from `raw/`, `recheck/bm25_*.jsonl` and `results/simulation.json` |
| Group sizes, copied gold lines and tracebacks per issue | Yes, but as stored values in `facts.jsonl`. How they were found needs the texts |
| The BM25 and dense rankings themselves | No. They need the issue texts and the repositories |
| The simulation of the intervals | No. `src/simulate.py` reads `data/<set>/items.jsonl`. Its result is in `results/simulation.json` |
| The words removed by the control (mean 61.9 against 28.2) | No. It needs the issue texts |

## What is left out, and why

- Issue texts. They belong to the people who wrote them, and Loc-Bench states no licence.
- Source code of the searched repositories, the chunks and the token counts made from it.
- Embeddings and model weights. They are large, and the weights are public.
- Internal working notes.

Lists in `facts.jsonl` keep single file names and symbol names that were found in an issue. `spans` holds positions, not text.

## Changes made to the copies

Removed for this package:

- `logs/main.log`: the folder path on the author's computer, 5 times.
- `raw/loc/facts.jsonl`, `raw/verified/facts.jsonl`, `raw/gots/facts.jsonl`: user names that people had pasted into their issues as part of a file path, 55 times, now `USER`. The analysis does not read this field.

`FREEZE.json` lists 219 files with their hashes. 15 of them are in this package. All 15 have the frozen hash. None of them was scrubbed. The other 204 are the two public data sets, the embedding model and the inputs built from issue texts and source code. They are left out.

Two raw files are compressed because they are over 20 MB. `MANIFEST.tsv` on the first page has the hash of the unpacked files.

## Files

| Path | What |
|---|---|
| `src/common.py` | the frozen rules: searched files, finding and deleting names, tokeniser |
| `src/build.py` | items, token counts and chunks, with checks |
| `src/rank_bm25.py`, `src/embed.py`, `src/rank_dense.py` | rankings. They print progress, never accuracy |
| `src/stats.py`, `src/analyze.py` | estimates and tables, from `raw/` only |
| `src/simulate.py` | which interval to trust, and the power |
| `raw/<set>/facts.jsonl` | one record per issue, without its text |
| `raw/<set>/bm25.jsonl`, `dense.jsonl` | the top files of every search, with scores and the ranks of the gold files |
| `recheck/` | second calculation by a separate AI agent. `after_run.*` holds numbers added after the run, not planned |
| `logs/` | output of the build, the simulation and the main run |

`results/tables.md` prints the sentence of the one test next to secondary results too. The plan allows no such claims there, and the report does not use them.
