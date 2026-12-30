# Protocol: escalation budgets when a new kind of request arrives

Written 30 December 2026, before any main run. The lead freezes it by committing it. Any later change must be listed in the paper as a change.

## 1. Question

A fine-tuned small model answers search requests. Requests where it is least sure go to a bigger model. The cut-off is set so that 20% escalate. **When a kind of request arrives that the small model never saw in training, how far does its escalation rate rise above the rate for the same requests when that kind was in training?**

Second question, exploratory: on the new kind, does the confidence score still pick the right requests to escalate?

## 2. What was already seen

This study was prompted by a pilot in the `sleuth` project. Known before this plan:

- One kind (`or_terms`) was hidden from training. With a cut-off that spends 20% on validation, 43.2% of that kind escalated, against 19.6% for familiar kinds in the pilot's test set.
- Within `or_terms`, min-logprob was near chance at ranking right above wrong (AUROC 0.544). On familiar kinds it was 0.919.
- All per-kind accuracies of the pilot's models on the pilot's test set.
- The pilot's saved answers were read again to choose what counts as right (section 4). The small model wrote none of the 569 `or_terms` queries exactly. In the first ones read, it kept one name and dropped the other.

So the `or_terms` result is not a surprise if it repeats. The main result is also reported without it. No model from this plan has been trained. Smoke tests used validation and training requests only, with the old pilot adapter and a 25-step throwaway adapter. No test request has been answered.

## 3. Data

2,620 code-search queries from the pilot, in 10 kinds, made from the source of 12 open-source repositories. A program wrote each query first. Qwen2.5-7B-Instruct (4-bit) then wrote one or two plain-English requests for it. All requests are synthetic.

Rules, applied by `code/build_data.py`:

1. A request that leaves out a fact its query needs is dropped from every split (268 of 5,034 requests, mostly error strings that were reworded and Go methods with no type named). No model could answer those. 2,501 queries stay.
2. Per kind, ordered by a hash: 50 test queries, 15 validation queries, the rest for training. Both phrasings of a query stay together.
3. Test and validation queries come only from queries outside the pilot's test set. **One exception:** the pilot put every `or_terms` query in its test set, so for that kind this is not possible. This is a second reason to report the result without it.
4. Test and validation have no `etcd` or `vitest` queries, because the pilot held those repositories out.
5. Two training queries that equal a held-out query once upper and lower case are ignored are left out.

Result: 949 test requests (500 queries, 87 to 100 requests per kind) and 281 validation requests (150 queries). File hashes are in `data/manifest.json`. The runner stops if a file has changed.

How new is each kind? Marked before the run, by syntax (`data/kinds.json`):

| Syntax no other kind has | Only syntax that other kinds also use |
|---|---|
| `sym_any_repo` (lang:), `file_named` (type:file), `case_exact_no_tests` (case:yes), `go_method_on_type` (func regex), `or_terms` (a or b) | `sym_in_repo`, `error_string`, `error_not_tests`, `term_in_dir`, `sym_in_dir` |

The system prompt is the pilot's and is the same everywhere. It lists the syntax in one line each, including the hidden kind's. So "hidden" means no training example, no validation example and no worked example. It does not mean that the syntax is never mentioned.

## 4. Conditions and settings

**Small model.** `mlx-community/Qwen2.5-Coder-1.5B-Instruct-bf16`, fine-tuned 11 times with LoRA:

- `all`: every kind is in training. 10% of each kind's training queries are removed, so that it sees as many queries as a model that lost a whole kind (1,664, against 1,620 to 1,730).
- `hide_K`, for each of the 10 kinds: K is removed from training and from the model's own validation set.

Recipe, from the pilot: rank 16, scale 20, dropout 0.05, top 16 layers, batch 8, AdamW, learning rate 1e-4, 500 steps, seed 6, loss on the query only. The last step is used. Validation loss is logged and never used to choose.

**Answers.** Greedy, at most 96 tokens, stop at end of turn or newline, 32-bit arithmetic, no grammar. Fixed batches of 32, in the same order for every model. Every token's log probability is saved.

**Confidence score.** The lowest token log probability in the answer. The stop token is not counted, as in the pilot. An empty answer gets the lowest possible score.

**Cut-off.** For each model, from its own validation requests (all 10 kinds for `all`, the 9 kinds it saw for `hide_K`): sort the n scores, take the value at position floor(0.20 n) + 1, and escalate every request that scores below it. This uses no labels.

**Big model.** `mlx-community/Qwen2.5-7B-Instruct-4bit`, not fine-tuned. For `hide_K` the prompt has one worked example for each of the other 9 kinds. It answers all of K's test requests and about 30 requests (15 queries) from each familiar kind: 3,514 answers. The primary measure does not use it.

**Right or wrong.** The primary measure does not need this. The second question does. Three rules are fixed now, and every second-question number is given under all three:

| Name in the results | An answer is right if |
|---|---|
| `filters`, **the main rule** | it finds exactly the same set of files as the reference query, and it uses every filter the reference uses (`repo:`, `file:`, `-file:`, `lang:`, `case:`, `type:`, `sym:`, or a plain word or pattern). For (a or b) it must contain both names. |
| `files` | it finds exactly the same set of files |
| `exact` | its clauses are exactly the reference clauses, in any order |

Searches run on a local Zoekt index. The pilot compared the first 20 files, and at that setting Zoekt stops early and returns partial sets. Here every search runs to the end. Accuracies are therefore not directly comparable with the pilot's.

`files` alone is not enough, because it often cannot see that a filter is missing. We took the 50 test reference queries of each kind, left one filter out, and searched again (`raw/filter_check.json`, no model). The files stayed exactly the same for:

| Kind | Filter left out | Same files |
|---|---|---|
| `file_named` | `type:file` | 50 of 50 |
| `case_exact_no_tests` | `case:yes` | 49 of 50 |
| `sym_any_repo` | `lang:` | 45 of 50 |
| `error_not_tests` | `-file:_test` | 35 of 50 |
| `case_exact_no_tests` | `-file:_test` | 27 of 50 |
| `or_terms` | the second name | 4 of 50 |

The full table goes in the paper. `exact` alone is too strict: it rejects other spellings of the same search. On the pilot's own `or_terms` requests, 155 of 569 big-model answers pass the main rule, often by writing `(a|b)`, and `exact` passes none.

## 5. Primary measure, comparison and test

**Measure.** Escalation rate on kind K's test requests.

**Comparison.** One number per kind:

> rise(K) = rate of K's test requests under `hide_K` − mean rate of the same requests under the nine other `hide_J` models

Those nine models all saw K in training, and each had another kind hidden. Every model uses its own cut-off.

**Test.** The mean of the 10 rises, with a 95% t interval over kinds (9 degrees of freedom) and an exact two-sided sign-flip test over all 1,024 sign patterns. A change is claimed only if the interval excludes 0 **and** p < 0.05.

**Why nine models and not the `all` model.** The scouting memo planned "rate under `hide_K` minus rate under `all`". All ten of those differences share one model and one cut-off, so an unlucky cut-off moves all ten together. On made-up data with no effect, that version gave a false alarm in up to 15.5% of 1,000 runs, not 5%. The version above gave 1.5 to 2.9% (`tests/test_analyze.py`).

An earlier draft of this protocol subtracted the average shift on the nine familiar kinds instead. In its mean, the `all` model cancelled out exactly, so the mean was the same number as here. But the `all` model still added noise to each kind's value. The present form gives the same mean, matches the question, and compares the same requests. The `all` model plays no part in the primary number.

"`hide_K` minus `all`" is always printed as a secondary number.

**Size.** n = 10 kinds. On the same made-up data the test found a mean rise of 14 points in 76% of runs and of 8 points in 59%, when kinds differed a lot from one another. When the models themselves also differed a lot by chance, it found a mean rise of 8 points in 39%. Smaller rises can be missed.

## 6. What will be concluded

| Outcome | What the paper says |
|---|---|
| Interval above 0 and p < 0.05 | In this task, hiding a kind raised its escalation rate by X points on average (interval). |
| Same, but the interval over the other 8 kinds includes 0 once the two largest are removed | The rise was carried by one or two kinds, which are named. No general claim. |
| Interval below 0 and p < 0.05 | Hiding a kind lowered its escalation rate: the model was more sure on what it had not seen. |
| Interval includes 0, or p ≥ 0.05 | Hiding a kind did not reliably change the escalation rate here. The interval shows what size is still possible. This is not proof of no effect. |

If the claim does not hold without `or_terms`, the abstract says so.

## 7. Gates

| Gate | Pass mark | If it fails |
|---|---|---|
| G1 complete | All 11 fine-tunes and all planned answers exist | No analysis. `run_main.sh` stops. |
| G2 repeatable | 64 test requests answered twice by `all`: at least 98% have the same tokens, and a min-logprob within 0.001 | Report the noise. Do not call the answers repeatable. |
| G3 the small model works | At least 75% right by the `files` rule on the kinds it saw, for every one of the 11 models. The other two rules are printed beside it. | Report the result as being about a weak model. No claim about a working cascade. |
| G4 familiar kinds steady | Mean shift on familiar kinds within 5 points, and every fold between 10% and 30% | The primary result stands as defined, but the paper says that retraining alone moved the rates. |
| G5 search stable | Two passes give the same file sets. No search ends early. | Fix the search and score again. No model is rerun. |

`run_main.sh` checks G2, and G3 for the `all` model, before the other ten models are trained. It checks G1 and G5 before the analysis. It stops if one fails. The lead may let a run go on after a failed G2 or G3 by writing the gate and a reason in `gates/accepted.txt`. The consequence in the table then applies, and the paper says so. G1 and G5 can only be repaired. G3 for all models and G4 are read by the analysis.

No gate looks at the primary result. No fine-tune is repeated because its number looks odd. A run that crashes is started again with the same seed.

## 8. Exploratory

Reported with intervals or as plain numbers, never as confirmed findings:

1. The rise leaving out each kind in turn, and by the syntax mark (description only).
2. "`hide_K` minus `all`", printed beside its two parts: the part from a cut-off set without K, and the part from training without K. The two parts add up to this difference. **They do not add up to the primary rise** and are not shares of it. They also rest on the single `all` model.
3. A bootstrap by query (2,000 draws, test and validation queries, cut-offs set again each time).
4. Within the hidden kind, for each rule of section 4: AUROC of min logprob, mean logprob, min logprob with the stop token, and "the query finds a file". Not reported if there are fewer than 10 right or 10 wrong answers.
5. Accuracy gained per escalated request, against random escalation at the same rate, for each rule.
6. For the hidden kind: accuracy under each rule, when hidden, when seen by `all`, and as the mean of the nine models that saw it. Small only, big only, cascade, best of both, and a cut-off made for the kind itself. The last is an upper bound, since a new kind has no label.
7. Simulated streams of 1,000 requests with 10, 30 and 60% new requests, 1,000 streams each: the fixed cut-off against a trailing quantile over the last 200 requests. Spend and accuracy are always shown together, for each rule. The trailing quantile holds the rate by construction. The average overrun of the fixed cut-off is arithmetic from the per-kind rates.
8. Sensitivity of the primary number. Each line is the same mean, interval and test with one thing changed. **None of them changes the verdict of section 6.**
   - The score also counts the stop token. A model that ends too early shows its doubt only there. The cut-offs are set again.
   - The score is the mean log probability. The cut-offs are set again.
   - Without the 8 loosely worded `term_in_dir` test requests (section 10).
   - Without `term_in_dir` and `sym_in_dir`.
   - Without `or_terms`.

## 9. Exclusions

None after the data is frozen. Every test request counts. Invalid and empty answers count as wrong.

## 10. Known limits

- Ten kinds, one narrow synthetic task, one model pair, one training seed. Differences between kinds include training noise.
- The kinds share parts. A hidden kind can be only partly new.
- Some `term_in_dir` requests are loosely worded. They ask for a definition, which fits `sym_in_dir` better, but their reference query is a plain word. This is so for 63 of 361 training requests (17%) and 8 of 92 test requests. In `sym_in_dir`, 297 of 322 training requests (92%) ask for a definition. **This does not affect both conditions equally.** Hiding either kind removes the contradiction from training. A model without `term_in_dir` learns a cleaner rule than the models that saw both. A model without `sym_in_dir` keeps only the misleading examples. Either can move the rate for a reason that is not newness. Section 8 item 8 shows the result without them.
- The main score does not count the stop token. If a model leaves out the last filter of a query, its doubt may show only there, and the measured rise would then be too small. Section 8 item 8 shows the result with the stop token.
- The main rule for "right" still accepts a filter with a wrong value if the files found are the same, and it accepts a shortened error text that finds the same files.
- 55% of the queries kept are about one repository, `kubernetes`.
- The big model also wrote the requests, which may favour it. It is weak on this task, so results about accuracy may not carry over to a strong big model.
- With 281 validation requests, each cut-off is itself uncertain by a few points.
- The sign-flip test treats kinds as exchangeable. The ten rises are not fully independent, because each model is also one of the nine comparison models for every other kind.
- Known already and not claimed as new: confidence gets less reliable under shift, fixed cut-offs do not transfer, and a running controller can hold a budget.
- Close prior work with an opposite message: Chuang et al. (arXiv 2502.04428, section 4.3) set cut-offs from 13 datasets, apply them to a held-out one, and report that the routing curves closely match those of the new dataset. This study asks something narrower: the escalation rate reached at one fixed cut-off, for a fine-tuned model with one kind of request removed from training. The writer must read that section and its Figures 5 and 14 to 17 before claiming anything new.
- In 70 of the 500 test queries, the main name (a symbol, file or message) also appears in some training query, usually with a different filter. This is the same for both conditions, except where the hidden kind held the other copy.

## 11. Changes from the scouting memo, all made before any main run

1. The primary comparison uses the nine other `hide_J` models, not the `all` model (section 5).
2. Requests that omit a needed fact are dropped (section 3).
3. For nine kinds, test and validation avoid the pilot's test set entirely. The memo only asked for a new split.
4. Searches run to the end, and the whole file set is compared. The main rule for "right" also asks for every filter of the reference query (section 4).
5. Scores are computed in 32-bit. In a check on 64 validation requests, reading the same prompts with and without shared-prefix caching moved min-logprob by up to 0.059 in 16-bit and 0.0016 in 32-bit.
6. Sensitivity checks of the primary number were added, and `run_main.sh` stops at failed gates (sections 7 and 8).
