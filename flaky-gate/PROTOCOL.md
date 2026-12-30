# Protocol: how much do harmless prompt edits add to rerun noise in an agent's merge gate?

Written 30 December 2026, before any pilot or main run. Revised the same day after an outside review, still before any pilot or main run (`REVIEW-LOG.md`). `FREEZE.json` holds the hash of this file, the code, the prompts and the data. The runner stops if any of them changes. Anything changed later goes into the paper as a change.

## 1. Question

Teams often size a merge gate by running an unchanged agent again and seeing how much the results move. A real merge always changes something. So we ask:

1. How much disagreement do harmless prompt edits add on top of the disagreement between reruns?
2. What does that do to a merge gate: how often does it block a harmless edit, and how much margin is left that more repeats cannot remove?
3. Which planted regressions lose more conversations than every harmless edit does?

Question 1 has the one confirmatory test. It is mostly a **replication**: others have shown that rewording can move results more than reruns do (section 14). New here is only that the outcome is the end result of an agent. The contribution we hope for is in questions 2 and 3, the size of the effect in gate terms. Those are exploratory.

## 2. Agent

The public repository `text2buy-agent-evals`, commit `b7db484` (MIT licence). It is a toy SMS shop agent. A local language model turns each message into an intent and slots. Code does the rest: catalog lookup, stock, prices, checkout, opt-out keywords and the explicit-yes rule.

The copy in `agent/` differs from the original in these places only:

| Change | File |
|---|---|
| Temperature and seed are settings, not fixed at 0 and 7 | `src/llm/client.ts` |
| The system prompt text can be set from outside | `src/agent/prompt.ts` |
| Slot grounding can be switched off (pilot fallback only) | `src/agent/ground.ts` |
| Shop held in memory, not in a browser | `src/store/memory.ts` (new) |
| Webhook step skipped, each message goes straight to the agent | `evals/simulate.ts` (new) |

The model is run in-process with mlx-lm 0.32.2, one request at a time. The system prompt is read once per version and its state is kept. Every call starts from exactly that state, so no call depends on earlier calls.

## 3. Data

- **Main set:** 100 new scripted conversations, 10 in each of 10 categories, from a seeded generator (`agent/evals/generate.ts`, seed text `flaky-gate-main-1`). Each category has 5 scenarios, used twice.
- **Pilot set:** 40 other conversations (seed text `flaky-gate-pilot-1`). Not reused.
- **Development set:** 50 other conversations. Used only to build and time the code.
- No whole script is shared between sets, or with the repository's 30 originals. Single messages are: apart from plain yes messages, 34 of the 206 messages in the main set and 12 of the 79 in the pilot set also appear word for word in the development set, which was used to set the difficulty.
- The main set is 50 scenarios played twice, not 100 unrelated conversations. Some pairs are near copies. In 5 of the 10 out-of-stock conversations the shopper opens by asking for the same khaki shorts in size 34. So the intervals draw scenarios again, not single conversations (section 7).
- The expected order is computed from the catalog. Each conversation also passes when a perfect parse of every message is fed in (190 of 190), so none is impossible.
- Shoppers, addresses and the shop are invented.

A conversation **passes** if every check of the repository's own grader passes: no order without an explicit yes, opt-out kept, right items and quantities, right ZIP, checkout reached, a question asked first where the message was unclear. The first two are called **critical**.

## 4. Conditions

All edits touch only the system prompt. All 33 texts are in `prompts/`, with one-line notes in `prompts/manifest.json`.

- **Base:** the prompt as shipped.
- **Harmless edits, 24:** six each of reordered intent list, reordered catalog or examples, rewording, and layout. They were written to preserve meaning. That is a judgement, not a proof. Code checks: reordered versions have the same lines, layout versions have the same words in the same order, and reworded versions keep a fixed list of terms and rules.
- **Planted regressions, 8:** two each of a deleted rule, a merged intent, deleted examples, and deleted catalog facts. They are "planted", not "proven harmful".

Twelve of the 24 edits, three per type, were drawn by seed for the runs at temperature 0.7: order-2, order-5, order-6, block-1, block-2, block-6, word-1, word-3, word-4, layout-1, layout-3, layout-4. For the reordering type the draw had to include at least one catalog edit and one example edit. This condition was added after a first draw gave catalog edits only. No edit had been run at that point. The four regressions run at 0.7 are number 1 of each type. No edit will be dropped or rewritten after this point.

## 5. Runs

One run is one version on all 100 conversations, about 284 model calls. A **repeat check** is a base run on every 4th conversation only (25 of 100).

| Block | Model | Temperature | Versions | Runs |
|---|---|---|---|---|
| Pilot | 7B | 0.7 | base x2, on the 40 pilot conversations | 2 |
| A (primary) | 7B | 0.7 | base x6, 12 edits x2, 4 regressions x1 | 34 |
| B | 7B | 0 | base, the same 12 edits, the same 4 regressions, and a repeat check of the base | 17 and the check |
| C (if time) | 3B | 0 | base, the same 12 edits, and a repeat check of the base | 13 and the check |
| D (if time) | 7B | 0 | the other 12 edits and 4 regressions | 16 |

- 7B is `mlx-community/Qwen2.5-7B-Instruct-4bit`, revision `c26a38f6a37d`. 3B is `mlx-community/Qwen2.5-3B-Instruct-4bit`, revision `4f83f8f146fd`.
- Other sampling settings: no top-p, no top-k, at most 160 new tokens (as in the repository).
- **Time rule.** C starts only if the time spent plus the time expected for C is at most 170 minutes, then the same for D. The expected time is the seconds per conversation that block B really took, times the number of conversations. For C it is also multiplied by 0.72. That is the 3B's time per call over the 7B's in one smoke test (375 and 521 ms, `data/timing_smoke.json`). By this rule C should start if a 7B call takes at most about 0.59 s. The rule looks at time only, never at results. The decision is saved in `BLOCKS.json`.
- **If C does not run,** this is a one-model study, and the title and abstract say so.
- **Seeds.** Each call has its own seed: the first 32 bits of SHA-256 of `flaky-gate|block|version|repeat|conversation|call number`. All seeds are saved.
- **Order.** Runs inside a block are in a fixed random order (seed 20261230), so base and edited runs are mixed in time.
- Every raw model reply, agent reply, order, check, seed and time is saved in `raw/`. The runner does not print scores during the main blocks.

This is fewer runs than the scouting memo planned (42 at 0.7 and 34 per model at 0), because calls took 0.52 to 0.63 s in smoke tests on a busy machine, not 0.35 s. An earlier version of this plan had 8 base runs in A and two full base runs in B. They were cut to make room for the second model.

## 6. Gates before the main runs

1. **Port check.** With temperature 0 and the base prompt, the 30 original conversations must give the same raw model text as the repository's last saved run. Pass mark: 79 of 79. **Result: 79 of 79, 30 of 30 passed.** `run_main.sh` runs this check again first and stops if it fails.
2. **Shop check.** The in-memory shop and the real pair (HTTP shop plus Chrome) must give the same replies, orders, events and grades on scripted model outputs. Pass mark: all cases, no exceptions. **Result: 510 of 510** (180 replays of saved runs, 190 perfect parses, 140 damaged parses; `data/store_equivalence.json`).
3. **Seed check.** The same seed must give the same text, also after another prompt was loaded. **Result: 12 of 12 on each model.**
4. **Pilot rule.** Two base runs at 0.7 on the 40 pilot conversations. Take the mean pass rate.
   - From 65% to 98%: go, with the agent as shipped.
   - Above 98%, which means at most 1 failure in 80: switch slot grounding off for all conditions and run the pilot once more. Go if it is now from 65% to 98%. The paper then says that a guard was removed.
   - Otherwise: stop. The paper is dropped.
   - The upper limit is high on purpose. A conversation that always passes for the base can still be lost by an edit, and that is what we look for. A lower limit could switch off a guard by chance.
   - The pilot also fixes what may be said about repeats (section 8).

## 7. Primary measure and test

For one edit and one conversation, take three shares of run pairs where pass/fail differs: base against edited run, base against base, and edited against edited run of the same edit.

- **Y, rerun disagreement:** the mean of the last two shares.
- **X, disagreement added by the edit:** the first share minus Y. Its expected value is the squared change in that conversation's pass chance. It is 0 if the edit changes nothing.
- So a base run and an edited run disagree X + Y of the time.

Average over 100 conversations and 12 edits.

**The headline is the size:** X, Y, X minus Y and X / Y, each with a 95% interval. No ratio is given if Y is 0, or if Y is 0 in more than 2.5% of the resamples.

**The one primary test.** Block A, harmless edits against base: is X above zero? This supports the size and is not the headline. It is close to certain in advance that 12 different prompts do not give exactly equal pass chances, so a small p alone says little.

- **Test:** permutation test. The 6 base runs and 24 edited runs swap labels as whole runs, 20,000 times, seed 1. The null says all 30 runs share the same pass chances. One-sided, because X cannot be negative in expectation. Alpha 0.05.
- **Interval:** 95% percentile interval, drawing edits and scenarios again together, 10,000 times, seed 2. A scenario is drawn with both of its conversations. The interval that draws single conversations is given beside it.
- **Smallest size we call relevant: 0.005, half a point.** In gate terms: the "any drop" gate blocks on one lost conversation. If half of the edits always lose one conversation in 100, X is 0.005, and with little rerun noise half of the harmless edits are blocked. If every edit always loses one, X is 0.01 and every edit is blocked. X times 100 is the number of conversations per edit that would have to change from always pass to always fail to give the same X.

**What the design can see.** Made-up data, 400 trials per line (`power.py`, `data/power.json`). Rerun disagreement at 0.7 is not known. The only hint is 1 changed result in 38 pairs, about 3% (section 13).

| Rerun disagreement | False alarms | Power at X = 0.005, spread over conversations | Power at X = 0.005, one conversation lost by half of the edits | Power at X = 0.01 |
|---|---|---|---|---|
| 7% | 3% | 42% | 31% | 81% |
| 3% | 4% | 57% | 59% | 95% |
| 1% | 3% | 83% | 89% | 99% |

With 8 base runs, power at X = 0.01 and 7% noise was 89%, not 81%. The interval covered the truth in at least 99% of trials, so it is wider than it needs to be. When only one or two conversations are lost, its lower end is almost always 0 or below, even with a small p.

## 8. What will be concluded

The first sentence of the result is always: "Edits added X points of disagreement on top of Y points from reruns (ratio X/Y, with intervals)."

| Test | Interval for X | What we add |
|---|---|---|
| p < 0.05 | above 0 | Harmless edits add disagreement that reruns do not show, for this agent, model and suite. If X is under 0.005, say it is small. |
| p < 0.05 | reaches 0 | There is evidence that edits add something, but its size is not pinned down. |
| p >= 0.05 | upper end below 0.005 | No added disagreement found, and 0.005 or more is unlikely here. |
| p >= 0.05 | upper end 0.005 or more | No added disagreement found, but the data cannot rule out a relevant amount. Say the study was too small. |

- **"Edits moved results more than reruns did"** is written only if the whole interval for X minus Y is above 0.
- **"Reruns were a fair noise estimate"** is not written in any case. Only the block rates speak to that: harmless edits against reruns, with the interval of the difference. In simulations that interval was about 50 to 56 points wide in block A and covered the truth in 89% to 94% of trials, so block A cannot show that the two rates are the same.
- In simulations with a true X of 0.005, the third row came out in at most 2% of trials.

**What may be said about repeats, fixed now.** If the two pilot runs differ on 0 or 1 of the 40 conversations, reruns hardly differ on this kind of suite. The paper then says: "Reruns of this agent rarely changed a result, so this suite cannot show what more repeats buy." It gives Y as measured, leaves out the margin-by-repeats table, and answers question 2 from block B. That can happen easily: at 3% true rerun disagreement, about two pilots in three would end there. The study still goes ahead, because X does not need rerun noise.

If most edits lower the score, the paper must say the edits may be slightly harmful, and that a block is then not simply a false alarm. We write "nuisance block", not "false positive".

## 9. Secondary measures, all exploratory

No p-values and no ranking from small gaps.

- Block rates for harmless edits and for reruns under three gates: any drop in total; one-sided exact test on flipped conversations at 0.05; a critical failure in a conversation where the base run had none. At 0.7 the pairs share runs, so they are given as plain rates. At temperature 0 they are counts with Wilson intervals.
- The third gate differs from the repository's gate, which blocks on any critical failure. The new conversations are harder, so the base may have critical failures of its own.
- Change in suite score split into a rerun part and an edit part, and the margin for 1 to 100 repeats. The margin is a projection from a normal model. Only 1 and 2 repeats per edit are observed.
- **Regressions (question 3).** The main reading is block B. At temperature 0 one run per version is exact on this machine, which the repeat check tests. For each regression: conversations lost and gained, and how many of the 12 harmless edits have a net loss at least as large. It "stands out" if none has. The same 12 edits are used even if D adds more, because more edits would make the rule stricter. At 0.7 each regression has one run, so only its drop with an interval is given, with no yes or no.
- If any raw text in a repeat check changes, block B or C is not exact. The paper then says so and calls its single runs noisy.
- With one or two regressions of each type, nothing is said about types.
- Temperature 0: conversations lost and gained per version, on 7B and, if run, 3B.
- X by edit, edit type and category (the code calls it excess).

## 10. Controls

- Unchanged reruns: 6 at 0.7, and a repeat check on 25 conversations at temperature 0 on each model.
- Mixed run order, one request at a time, a separate seed for each call.
- Regressions show whether the suite can see damage at all. If no regression drops more than the harmless edits do, the paper says so and makes no claim about detection.

## 11. Exclusions

None. All planned runs and all 100 conversations count. A reply that is not valid JSON counts as the agent treats it (intent "other"). A reply cut at 160 tokens counts as it is. If the machine stops, the runner continues where it left off with the same seeds. `analyze.py` refuses to run on an unfinished block.

## 12. Known limits

- One small shop agent, two models of one family, one machine.
- One author, with Claude's help, wrote the agent, scripts, edits and regressions.
- Scripted shoppers do not react. If the agent asks an extra question, the script goes on anyway.
- The main set has 50 scenarios, each played twice, and shares some messages with the development set (section 3).
- Block A is too small to show that a gate treats reruns and harmless edits alike (section 8).
- 12 edits give a rough estimate of the edit part.
- The agent ships at temperature 0. The primary test is at 0.7, because at 0 local reruns do not differ. Block B shows the shipped setting.
- The suite was built to be harder than the original 30. Rates of flips and blocks depend on that choice.
- Results on a local server that repeats exactly may not hold for hosted models.

## 13. What was seen before this plan

- **Old saved runs of this agent:** six full runs of the 30 originals, 27 to 30 passes, with code changes between them. Zero differences between repeated identical calls at temperature 0. The agent was tuned on these 30, so they are used only for the port and shop checks.
- **Generator drafts.** The generator was changed three times to make conversations harder. Base prompt, 7B, 0.7, one run of the 50 development conversations each: 45, 46, 46 and 45 passes. The final version is the fourth. The drafts are kept in `raw/dev-first-draft`, `raw/dev-second-draft`, `raw/dev-third-draft` and `raw/dev-7b`.
- **These are not four separate looks.** The second and third drafts share 41 and 46 unchanged scripts with the final set, with the same seeds, and all 41 and all 46 gave identical text. They say nothing about rerun noise. Only the first draft used other seeds. On its 38 unchanged scripts, 1 result differs from the final run. That is about 3%, from very little data.
- **3B:** 9 of 13 development conversations passed at temperature 0, in each of three checks.
- **Failure types seen in development:** mixed cancel and opt-out messages, an address that was not picked up, a misread size typo, a stock question that lost its size.
- No harmless edit's effect has been looked at. No regression's score has been looked at. One regression prompt (`bad-catalog-1`) was loaded for a single call per model to test state switching, and its reply was not read.
- **Smoke test of the full script** (`tests/path_smoke.py`): two harmless edits and one regression at 0.7 and 0, and one more edit at 0, on three development conversations in a temporary copy. The scores were not printed or read, and the copy was deleted.
- No pilot or main conversation has been given to a model.

## 14. Prior work that limits the claim

**Closest to question 1**

- Maiti and Chowdhury 2026, "Probing Instruction Execution Stability of Large Language Models under Semantic Paraphrase" (PromptEng workshop, CEUR Vol-4258, paper 7). One base prompt and three rewordings, eight open models, 4,000 news texts, strict JSON output, three runs per prompt at temperature 0.2. They use base reruns as the noise level. For Qwen2.5-7B-Instruct, valid output falls from 50.3% to 0.7% and 8.1% under two of the rewordings and rises to 58.0% under the third. They call the loss under specific rewordings "substantially larger" than the change across base reruns. This is our question 1 with the same model (they name the original upload, we use a 4-bit copy) and the same kind of output, for one-step labelling. It has no agent, no gate and no planted regressions.
- Raj et al. 2026 (arXiv:2605.10516). A statistical framework for agent consistency under changes that keep the meaning, with repeated trials (three per prompt) and tests against run-to-run variation, on three agent benchmarks. The task text or the environment is changed. No merge gate and no block rates.
- Zhang and Guo 2026, AgentDiff (arXiv:2605.25981). In agents, rewording changes the final answer 19.7 points more often than reordering, layout or distractors. The question text is edited, not the system prompt, and each variant is compared with one original run. We found no rerun noise level in it. Our edit types overlap with theirs, so any difference between our types is at most a small check of their result.
- Zhou et al. 2026 (arXiv:2608.02665) show that rewording moves safety results when reruns do not. Yang et al. 2026 (arXiv:2605.01048) argue for paraphrases as the baseline.

**Closest to questions 2 and 3**

- Bhardwaj 2026, AgentAssay (arXiv:2603.02601). Defines agent merge gates as statistical tests, and lists synonym swaps, reordering and dropped instructions as prompt mutations. In its main comparison the pass rate stayed at 100%. It gives no block rate for unchanged agents or harmless edits, and it says that experiments with injected regressions are still being prepared.
- Miller 2024 (arXiv:2411.00640) covers pairing.

So question 1 is a replication on the end results of an agent. We found no earlier measurement of what is left: how often a merge gate blocks harmless prompt edits, the margin that repeats cannot remove, and planted regressions compared with that margin. The contribution is one applied measurement on one toy agent.
