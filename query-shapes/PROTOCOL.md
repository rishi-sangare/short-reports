# Test plan: teaching a small query model a new operator

Written 30 December 2026, before any real training run. Changes after this point must be listed in the paper as changes.

## Question

A small model is tuned to turn a plain-English request into a Zoekt code search query. Three operators never appear in its training queries. We then add a fixed, small number of repair examples per operator.

1. Main question: with 40 repair examples per operator, is it better to spread them over four query frames or to put all 40 in one frame, when the model is tested on frames that neither arm has seen? The score is whole queries right.
2. Side questions: is the operator clause itself right more often, or only the clauses around it; how accuracy changes when 0, 12, 40 or 160 examples are mixed into a fixed 250-step run; whether an operator learned in one frame works in other frames; how often a wrong answer is a valid query that silently leaves the operator out.

A frame is a query template, for example `(A or B) file:^dir/ repo:^name$`.

## What is already known

- SoraniSQL (Hussein, Research Square rs-11715844/v1, 2026) reports, for the same 1.5B model, 95.0% on unseen combinations of known parts and 3.5% on unseen constructs. So "the model fails on an operator it never saw" is not our finding. We must cite this work clearly.
- Oren et al. 2021 (arXiv:2109.02575) report that structurally diverse examples beat larger random samples.
- Gupta, Singh and Gardner (Findings of EMNLP 2022, arXiv:2203.08445) fine-tune BART-base on training sets of varying size picked from a pool. Structurally diverse sets beat random sets in 9 of 10 pairs of dataset and split type, with about twice the sample efficiency on template splits of four of five datasets. In their template splits every output token also occurs in the training pool, so they do not test a new operator.
- Li et al. (EACL 2021, arXiv:2101.10708) teach an LSTM parser new predicates from one or two examples each. Their best model reaches 19 to 27% with one example and 22 to 48% with two. Only about 10% of test templates on GeoQuery also occur in the one-shot support set, so they do test new predicates in new templates. They note that support sets that are spread out in feature space did better, from a picture of two sets, not from a controlled test.

So neither "a few examples can teach a new operator" nor "spread examples help" is new. "Spread wins" is the expected result. The open part is narrow: how large the gain from spreading is for a new operator, at one small fixed budget with the same examples in both arms, for one LoRA-tuned 1.5B model and one small query language. We found no paper with this exact comparison, but our search was short, and the paper must say so.

## What was seen in old data before this plan

- From the source project (sleuth, November 2026): a LoRA model that never saw `or` got 0 of 569 `or` requests exactly right. It wrote a top-level `or` 25 to 29 times and never the bracketed form. An 8-shot 7B model kept both names in 563 of 569 but mostly wrote `A|B`. This is why `A|B` is accepted by the canonicaliser.
- The training loss in the old log was nearly flat after about 200 steps. This is why 250 steps was chosen.
- While building: three short smoke tests of the request writer (540, 450 and 540 queries), used to fix the prompt and the request checks. One 60-step training smoke test on 277 mixed rows, of which five outputs were looked at. One smoke test of the untuned 1.5B model with 8 examples on 291 items: it was right on 0 to 8 of 9 to 12 items per cell. On unseen frames it wrote the operator clause right on 33 of 34 `-file` items, 26 of 36 `lang:` items and 4 of 33 `or` items. So two of the three operators may turn out easy, and the rules below allow for that. After the review, one more short smoke test of the whole path: requests for 180 queries, 25 training steps, and both untuned baselines on 104 items. It was used to see that every step runs. We read 28 requests and the baseline scores (the 7B model had 15 of 36 unseen-frame items exactly right, the 1.5B model 5 of 36), and added one more request check for leaked wording such as "without extra conditions". No run of either arm existed when this plan was written, and no arm was compared.

## Data

Source: 12 open-source repositories at pinned versions (`saved/lock.json`), as an existing Zoekt index and a list of code chunks. Queries are filled in from real names, paths and error texts by script. Every query is run on the full index and kept only if it returns 1 to 200 files.

- Names must have 6 to 40 characters and mixed case or an underscore. Material with "test" in it is left out, so that "test" in a request always means the exclusion.
- Repositories are drawn with weight equal to the square root of the amount of material, to reduce the weight of kubernetes.
- Each name, error text and file name to be searched for is assigned by a hash to training (3 in 4) or test (1 in 4). It is used in one query only. A file name used as a filter in the `or` file frame may repeat within its side. Test queries whose names also occur inside a training query are dropped.
- `lang:` is `go` or `typescript` with equal chance where material allows. TypeScript error texts are scarce, so the error frames are mostly `go`. Go-method frames are always `go`.

Requests are written by Qwen2.5-7B-Instruct, 4-bit, run locally (temperature 0.7, top-p 0.9, seeds saved). It sees a list of plain-English constraints, not the query. A script (`check` in `frames.py`) rejects a request that does not state every fact of the gold query, states a constraint that the gold query lacks, or contains query syntax. Up to 4 attempts per query. All raw answers and reject counts are saved. The writer does not know which arm a row will go to.

### Frames

| Group | Frames | Rows |
|---|---|---|
| Six old shapes, no new operator | definition in repo; error text in repo; file name in repo; name in directory; definition in directory; Go method in repo | 250 training rows each (1,500), 15 test items each (90) |
| Repair frames, `or` | `(A or B)` with directory and repo; with repo; with file name and repo; alone | 80 or 160 pool rows, 10 test items each |
| Repair frames, `-file:_test\.go$` | with error text; name and repo; definition and repo; name, directory and repo | same |
| Repair frames, `lang:` | with definition; with name; with error text; with name and directory | same |
| Unseen frames, `or` | `(sym:A or sym:B)` with repo; three names with repo; `(sym:A or sym:B)` with directory and repo | 30 test items each |
| Unseen frames, `-file` | definition, directory and repo; Go method and repo; error text and repo | 30 test items each |
| Unseen frames, `lang:` | file name; Go method; error text and repo | 30 test items each |

Test set: 480 items = 270 on unseen frames, 120 on repair frames, 90 on old shapes. Each test item is a different query. No frame uses two of the three operators.

The system prompt describes all three operators in every condition. It is the source project's prompt, word for word.

## Conditions: 28 training runs

| Repair examples per operator | Spread arm | One-frame arm |
|---|---|---|
| 0 | 4 seeds (shared, no repair) | |
| 12 | 2 seeds | 2 seeds |
| 40 (primary) | 8 seeds | 8 seeds |
| 160 | 2 seeds | 2 seeds |

- One repair example is one request with one query. All repair examples of a run are different queries.
- All three operators are repaired in the same run.
- Spread arm: a quarter of the examples from each of the four repair frames.
- One-frame arm: the frame rotates with the seed, so over seeds 0 to 7 each of the four frames is used twice for each operator. The three operators rotate together. So there are only 4 frame combinations, and seeds 4 to 7 repeat those of seeds 0 to 3 with other examples, another adapter start and another order.
- Over the 8 seeds, both arms at dose 40 use exactly the same 320 examples per operator. Only the grouping into runs differs.
- For one seed, the two arms get the same base rows in the same places of the training stream, the same starting weights for the adapter, and the same number of steps. Only the content of the repair slots differs.
- Smaller doses are subsets of larger doses for the same seed.

The scout's memo proposed 4 seeds in every cell. We moved runs to the primary dose, still 28 in total. The run noise is measured from repeats of the same frame combination, and 4 seeds would give no repeats. The cost is a thin dose curve with 2 seeds at 12 and 160.

### Settings

- Model: mlx-community/Qwen2.5-Coder-1.5B-Instruct-bf16. LoRA rank 16, scale 20, dropout 0.05, top 16 layers. AdamW, learning rate 1e-4, batch 8, 250 steps, loss on the answer only, no early stopping, last weights used.
- The run seed sets adapter start, dropout and row order. Training stream: exactly 2,000 rows, going through the run's own table in a random order and starting again when it ends.
- Because steps are fixed, a larger dose also means a larger share of repair rows. In the dry run, 44 to 45 of the 2,000 training slots held repair rows at dose 12, 139 to 154 at dose 40 and 484 at dose 160, for all three operators together. So at doses 12 and 40 each repair example is seen about 1.2 times. Someone who repeats the repair rows more often may need fewer examples. This affects the dose curve, not the primary comparison, where both arms have the same slots. The real number of slots is saved for every run.
- Answers: greedy, at most 128 new tokens, batches of 32 in a fixed order. The answer is the first line with code marks removed.
- Baselines: the untuned 1.5B model and Qwen2.5-7B-Instruct 4-bit, each with the same 8 examples in the prompt (2 per operator from two repair frames, 2 old shapes). One run each. They are reference points, not arms.

## Primary measure

Exact match after canonicalising (`canon.py`, frozen). Clause order, `or` order, extra brackets and known aliases are ignored. `A|B` counts as `(A or B)`. A top-level `A or B repo:x` is not accepted, because Zoekt reads it as "A anywhere, or B in x". Each accepted rule was checked by comparing file lists from the search tool.

## Primary comparison

Dose 40, 270 unseen-frame items, spread minus one-frame, paired by seed and item. Each operator has 90 items, so operators count equally.

- Interval: 95% t interval with 4 degrees of freedom (`stats.py`). The conclusion is about the average over the four frame combinations we chose. A difference between combinations is therefore not noise. Noise between runs comes only from the four pairs of repeats (seeds 0 and 4, 1 and 5, 2 and 6, 3 and 7). To this we add the variation between items within a frame, and subtract the part counted twice.
- Test: the interval leaves out 0. This is the same as p below 0.05. There is no second test in the rule.
- The exact sign-flip test on the 8 seed differences is printed beside it. The rule does not use it, because it counts differences between source frames as noise.
- Smallest difference we call useful: 10 points, fixed now.
- The same interval is given for each operator. The difference for `or` is always shown next to the pooled one, because `or` is the only operator with inner structure.

How this behaves on made-up data (`tests/sim_interval.py`, `raw/sim_interval.txt`, 2,000 experiments per row). The settings cover run noise of 0.5 and 1.0 logits, and source-frame effects of 0, 0.75 and 1.5 logits.

| True difference | Low run noise | High run noise |
|---|---|---|
| None: a better arm is named by mistake | 3 to 4% | 4 to 5% |
| 10 points: found | 73 to 81% | 34 to 41% |
| 15 points: found | 97 to 99% | 67 to 74% |
| Half width of the interval, all operators | about 7 to 8 points | about 11 to 13 points |
| Half width, one operator | about 10 to 11 points | about 15 to 17 points |

The interval covered the truth in 95 to 97% of cases. An earlier version of the plan used all 8 seeds as noise. With large source-frame effects it found a 10-point gain only 38% of the time where the present rule finds it 81% of the time. We changed it before any run.

The test is weak in one direction. When there was no true difference and all three operators could move, the rule reached the "no difference" sentence in at most 2% of cases, because the interval of a single operator is too wide. In that case the likely outcome is "pooled average small" or "inconclusive".

## What we will conclude

An operator is stuck if both arms are above 95% on it, or both below 5%. This is printed for each operator next to the primary result.

| Outcome | Rule, applied in this order | What the paper says |
|---|---|---|
| Floor or ceiling | pooled score of both arms above 95% or both below 5%, or all three operators stuck | This dose cannot tell the arms apart. We do not switch to another dose. |
| Spread better | interval above 0 | Spreading helped for this model, language and operators, by the size shown. If the interval includes gains below 10 points, we say the gain may be small. We name the operators that moved and those that were stuck. |
| One frame better | interval below 0 | The reverse. |
| No difference of 10 points | pooled interval inside -10 to +10, and the interval of every operator that is not stuck is inside too | We rule out a gain or loss of 10 points or more, for the operators that could move. Stuck operators are named, and we say they could not show a difference. |
| Pooled average small, operators differ or not settled | pooled interval inside -10 to +10, but not for every operator that could move | Exactly that. We do not say that one frame was enough. |
| Inconclusive | anything else | The data do not settle it. We give the interval and stop. |

Wording: the claim is "whole query right on new frames". We write "the operator carried over better" only if the operator clause alone (next section) also has an interval clear of 0 on the same side.

We do not claim anything about operators in general. There are three, and only `or` has inner structure.

## Secondary measures

Exact match also fails when another clause is wrong, and repair can change the other clauses. All old shapes name a repository, and six of the twelve repair frames do not. `lang:` with a repository is never trained in either arm. So for each arm and operator we also give, on unseen frames:

- answers split into four kinds: all right; operator clause right but another clause wrong; operator clause wrong but the rest right; both wrong. For `or`, the names count as part of the operator clause. A top-level `A or B repo:x` counts as both wrong, because the repository then belongs to B only;
- the arm difference in "operator clause right", with the same interval as the primary result.

## Exploratory measures

No tests are attached to these. Neither these nor the secondary measures may replace the primary result: dose curve with every seed shown; each frame alone; accuracy on the repaired frame and on the other repair frames; the four frame combinations of the one-frame arm; share of wrong answers that are valid queries with the operator missing; same full file set as the gold query (uncapped); how often file sets cannot reveal a dropped operator; the untuned baselines.

The dose curve is described as "examples mixed into a fixed 250-step run". We do not say how many examples an operator needs. The table of frame combinations has 2 runs per row, and all three operators change frame together, so we make no claim about any single source frame.

After the runs, 50 wrong answers from the dose-40 runs, drawn at random by script (`hand_check.jsonl`), are read by hand to check the "operator missing" label. The count of disagreements is reported.

## Controls and gates

| Gate | Pass mark, set now | If it fails |
|---|---|---|
| 0. Data | all cells full, all asserts pass | No training. |
| 1. Learning | first zero-repair run (seed 0) reaches at least 80% exact on the 90 old-shape items | One fallback only: all runs restart with 350 steps and dose 160 is dropped (24 runs). If it fails again, the paper is dropped. |
| 2. Operator is new | zero-repair runs write the operator clause right on at most 30% of unseen-frame items, for each operator. Exact match is shown beside it. | Printed for the first zero-repair run, right after gate 1 and before the 27 other runs. If all three operators fail there, we stop and drop the paper. Otherwise all runs go on. The final check uses the average of the four zero-repair runs. An operator that fails was not unknown. The primary result stays on all three operators, the paper says so, and the pooled difference without that operator is given with the same interval. |
| 3. No damage | old-shape accuracy of a repair cell is at most 5 points below the zero-repair runs | Reported as damage. |

Over-use control: how often a model adds an operator that was not asked for.

## Exclusions

No test item, run or seed is removed after the runs start. A run that crashes is run again with the same seed and noted. Broken or empty answers count as wrong.

## Known limits

- One model, one adapter setting, one query language, 12 repositories.
- Requests are written by a 7B model from a constraint list. They are cleaner than real requests, and `or` requests nearly always contain the word "or" between the names. We make no claim about real users.
- `-file:_test\.go$` is one fixed string, also shown in the system prompt. `lang:` has two values and is mostly `go` in the error frames. Only `or` has inner structure.
- The conclusion is about the average over the four frame combinations we chose, not about source frames in general. The effect of a single source frame cannot be read from this design.
- The run noise is estimated from only four pairs of runs.
- All three operators are repaired in the same run. A repair frame of one operator may change how the model writes queries for another.
- Repair examples and training exposure are tied together, see Settings.
- Old training shapes always name a repository. All four `lang:` repair frames, `or_bare` and `nt_err` do not. `lang:` with a repository, one of the unseen frames, is a pairing that neither arm sees. Every repaired run therefore sees some queries without a repository, and zero-repair runs see none.
- The unseen frames were chosen by us and are close to the repair frames.
- In the one-frame arm, some of the four repair frames are closer to the unseen frames than others.

## Appendix note: old saved files

Not part of this study and not used for its conclusion. `saved_section.py` rescored six saved prediction files of another adapter, trained on another set that never contained `or`. Everything in it was known before this plan. Exact match on the `or` shape was 0 of 569 in all six files, whatever the precision or grammar. A floor of 0 everywhere cannot show whether precision or grammar matters, so we draw no conclusion about either. The paper may mention this in a short appendix note, or leave it out. If it is mentioned, we give the counts of `results_saved.json`, say that the grid is incomplete, that the strict grammar was written after seeing these outputs, and that there is one adapter and one training seed.
