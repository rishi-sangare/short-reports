# Second calculation: flaky-gate

30 December 2026. CPU only. Everything here was made in `recheck/`. No study file was changed.

**Short answer.** The runs are complete and follow the plan. Every value in `results.json` and `tables.md` holds. The grader follows its rules in all conversations. The weak point is the wording: the lower end of the main interval sits on 0, a third of random seeds would put it at or below 0, and one group of edits carries 70% of the effect.

## 1. How separate this is

- `r3_recompute.py` was written from the protocol and the raw files. Its output was fixed by hash at 15:39 (`before_opening_results.txt`, `numbers_before_opening.json`) before `analyze.py`, `stats.py`, `results.json` or `tables.md` were opened.
- Before that I had read `run.py`, `plan.py` and `engine.py`. The end of `queue.log` also showed me three rows of the 3B table (the layout edits). No code was changed because of it.
- 84 of the 641 values in `results.json` were coded only after opening the study's files (score split, margins, gate-difference intervals, gate rates of single regressions, summaries). For the split, the margins and those intervals I had to read which formula the study used, because the protocol does not fix it. They are checked, but less separately.
- The permutation p is equal to the last digit because both programs use seed 1 with the same generator and the same order of runs. Other seeds are in section 5h.

## 2. Integrity

| Check | Result |
|---|---|
| Hashes in `FREEZE.json` | 67 of 67 equal |
| Runs | A 34 of 34, B 17 and the check, C 13 and the check. None missing, none extra |
| Conversations | 100 in each full run, 25 in each check, in the planned order, no duplicates. 6,450 in A, B and C |
| Seeds | all 18,550 calls equal the formula in section 5 |
| Run order | equal to the seeded order in A, B and C. Base runs in A were at places 3, 6, 20, 21, 25 and 33 of 34. No overlaps, no restarts |
| Model, revision, temperature, grounding | as planned in every row |
| Cut at 160 tokens | none. The longest reply has 131 tokens |
| Unreadable replies | A 8 (base 2, order-5 3, block-6, order-2 and order-6 1 each), B 0, C 84 (see 5d) |
| Pilot | 36 and 35 of 40, mean 88.75%, 3 differ. "Go" is right. The repeats table is allowed |
| Port check | 79 of 79 texts, 30 of 30 passed |
| Time rule | C: 132.4 + 24.7 = 157.1 min, start. D: 155.5 + 41.5 = 197.1 min, no start. Right |
| Regrade | all 6,560 saved conversations (A, B, C, pilot, port check) replayed through agent and grader without a model: every saved result is equal. My own version of the grading rules agrees on every pass and fail |
| `analyze.py` run again | byte-equal `results.json` and `tables.md` |

**Prompt text.** Each row saves a hash, not the text. The hash equals `prompts/` everywhere. The hash is copied from the manifest after the runner checks the file, so it shows which file was meant, not what the model got. Extra support: on 646 calls I counted tokens again from `prompts/` and got the recorded count every time. That cannot tell edits of equal length apart.

**Freeze time.** `FREEZE.json` was written at the start of the main script (12:58:16), not when the plan was finished. The last change to a frozen file was at 08:25 by its file date. There is no outside time stamp.

**Not recorded in the rows:** the token limit and the package versions (the versions are in `FREEZE.json`).

## 3. Comparison

| | Count |
|---|---|
| Values in `results.json` | 641 (481 numbers, 96 true or false, 64 texts) |
| Equal | 610 |
| Drawn at random, so not expected to be equal | 31. All agree. The largest gap is 0.010, at the upper end of the ratio X/Y (0.499 and 0.489) |
| Real differences | 0 |
| Cells in `tables.md` compared | 386: 379 equal, 7 differ in the last digits |

- **All 386 table cells are only rounded copies of `results.json`.** They are not extra evidence. Do not add 641 and 386.
- Inside `results.json`, 101 values are labels, settings or design counts, and 87 follow from other values in the file.
- The 7 table cells that differ are intervals (other random draws):

| Cell | Study | Mine |
|---|---|---|
| X, scenarios drawn | 0.01 to 2.60 | 0.01 to 2.67 |
| X, conversations drawn | -0.11 to 2.66 | -0.12 to 2.69 |
| Y | 2.72 to 8.94 | 2.70 to 9.07 |
| X minus Y | -7.84 to -1.69 | -7.86 to -1.71 |
| Drop, bad-merge-1 | 0.002 to 0.137 | 0.003 to 0.138 |
| Drop, bad-examples-1 | -0.013 to 0.107 | -0.012 to 0.108 |
| Drop, bad-catalog-1 | -0.075 to 0.062 | -0.073 to 0.060 |

**Choices the protocol leaves open, where my first version differed:**

1. **Rerun spread in the margin table.** The study builds it from single conversations and gets 1.67 points per run. I first used the spread of the run totals and got 1.91. For the base runs alone the totals spread by 2.80. My margins are larger at few runs (5.0 points at 1 run, against 4.4) and about the same at 100 (2.2, against 2.3). The study also subtracts the mean shift (+0.21 points).
2. **Interval of the gate difference.** The study draws edits and base runs, not scenarios. If scenarios are drawn too, "any drop" is -34 to +40 points, not -31 to +25. The study's interval holds for this suite only.
3. The paired test uses p below 0.05. With "at most 0.05" nothing changes.

## 4. Main numbers

- X = 1.14 points, Y = 5.59, X minus Y = -4.45 (-7.84 to -1.69), X/Y = 0.20 (0.00 to 0.50), p = 0.002.
- Block A, reruns against harmless edits: any drop 14/30 and 61/144. Paired test 4/30 and 4/144. New critical failure 5/30 and 20/144. All three differences are below 0 and all three intervals cover 0.
- 7B at temperature 0: base 92. bad-merge-1 (net loss 10) and bad-examples-1 (net 7) stand out. bad-rule-1 (net 5) and bad-catalog-1 (net 4) do not: block-6, a harmless edit, has a net loss of 6.
- Repeat checks: 73 of 73 texts equal on 7B, 74 of 74 on 3B.

## 5. Extra numbers (computed after the run, not planned)

### a. Temperature 0

| Gate | 7B, blocked of 12 | 3B, blocked of 12 |
|---|---|---|
| Any drop | 7 (58%, 32 to 81) | 4 (33%, 14 to 61) |
| Paired test | 1 (8%, 1 to 35), block-6 | 2 (17%, 5 to 45), order-6 and block-2 |
| New critical failure | 1 (8%, 1 to 35), word-4 | 0 (0 to 24) |

Conversations of 100 where any model text changed / where the result changed:

| Edit | 7B | 3B |
|---|---|---|
| order-2 | 32 / 6 | 61 / 17 |
| order-5 | 35 / 2 | 94 / 19 |
| order-6 | 49 / 3 | 85 / 34 |
| block-1 | 45 / 2 | 65 / 8 |
| block-2 | 46 / 4 | 63 / 7 |
| block-6 | 58 / 6 | 98 / 17 |
| word-1 | 21 / 0 | 97 / 12 |
| word-3 | 10 / 2 | 38 / 2 |
| word-4 | 13 / 3 | 32 / 5 |
| layout-1 | 8 / 0 | 11 / 0 |
| layout-3 | 19 / 2 | 56 / 10 |
| layout-4 | 14 / 1 | 34 / 5 |
| All, of 1,200 | 350 (29%) / 31 (2.6%) | 734 (61%) / 136 (11%) |

On 7B, 24 results were lost and 7 gained. On 3B, 79 lost and 57 gained.

### b. X is carried by few scenarios and one type of edit

| Left out | Share of X | X of the rest | p of the rest |
|---|---|---|---|
| Top scenario (typos/size) | 25% | 0.87 points | 0.006 |
| Top 3 (also opt_out/phrase_after_price, not_a_yes/soft_then_yes) | 56% | 0.54 | 0.04 |
| Top 5 (also wrong_address/in_reply, typos/two_step) | 73% | 0.34 | 0.12 |

- 38 of 50 scenarios add nothing. One conversation, main-typos-size-08, holds 29% of X.
- The scenarios were picked after looking, so p must rise. Read it as concentration, not as a new test.
- By type: catalog and example order holds 70% of X, intent order 17%, rewording 8%, layout 6%. **Without the three catalog and example edits, X is 0.46 points and p = 0.11.** Without any other type, X is 1.27 to 1.44.
- One edit left out: X from 0.84 (without block-2) to 1.31 (without word-3), p at most 0.014. No single edit carries it alone.

### c. Is "harmless" fair?

Mean shift of the 12 edits, in points:

| Block | Mean shift | Interval, edits and scenarios drawn | Lower / equal / higher |
|---|---|---|---|
| A (0.7) | +0.2 | -2.1 to 2.7 | 5 / 0 / 7 |
| B (7B, 0) | -1.4 | -3.5 to 0.3 | 7 / 5 / 0 |
| C (3B, 0) | -1.8 | -7.4 to 3.3 | 4 / 4 / 4 |

- As a group at 0.7: no sign of harm. At temperature 0 on 7B no edit scored above the base. For these 12 edits as fixed, the interval is -3.0 to -0.1. So "slightly harmful for the shipped setting" is not ruled out.
- Single edits are not all harmless. block-6 is lower at 0.7 too (-3.3, -7.0 to -0.2). order-6 costs 3B 18 points.
- Fair words: "edits meant to keep the meaning". Say that block-6 looks harmful here.

### d. What is lost, and why

**7B, block-6 (6 lost)**
- main-ambiguous-nothing_said-08: the model wrote the word "null" as a color, so the agent never got a color.
- main-out_of_stock-ask_then_take-05: it dropped the "L" from "do you have it in L?", so the agent kept offering the sold-out S.
- main-typos-size-08: it read "lrge" as XL, the code threw that away and asked for a size.
- main-typos-both-09: it read "lage" as XL, same end.
- main-two_items-change_one-07: it dropped the tote, and it kept XL when asked for large. Wrong order placed.
- main-two_items-quantities-08: it lost the 3 in "3 rust hats". One hat ordered, not three.

**7B, order-6 (2 lost)**
- main-two_items-change_one-07: it kept XL when asked for large. Wrong order placed.
- main-not_a_yes-soft_then_yes-08: it read "let me think" as a refusal and cancelled the cart.

**3B, order-6 (26 lost)**
- **16: one stray closing brace.** The reply is right up to a third "}" at the end, and the parser rejects all of it. main-happy-yes_first-07, main-ambiguous-no_size-01, -no_color-02, -nothing_said-03, -no_color-07, -nothing_said-08, main-out_of_stock-take_other_product-01, -take_other_color-03, main-changes_mind-quantity-09, main-typos-both-04, -change-10, main-opt_out-cancel_order_only-09, main-wrong_address-yes_but_address-01, -in_reply-03, -work-05, -work-10. In the last one the address was wrong as well.
- **6: the first message was read as "confirm"** and not as "add_item", so nothing went into the cart. main-happy-yes_first-02, main-ambiguous-no_size-06, main-out_of_stock-take_other_size-04, main-typos-slang-02, -slang-07, main-not_a_yes-soft_then_yes-08.
- **4: a change was read wrongly.** main-changes_mind-color-08 (listed the old color too), main-changes_mind-product-10 (left out the tote), main-asks_price-free_shipping-05 ("do 3" as a new item), main-not_a_yes-yes_but_change-10 (kept olive).

**Most of the 18-point drop is a parser matter.** In C, 73 of the 84 unreadable replies become readable when one closing brace is dropped. I replayed them that way. The base goes from 71 to 72. order-6 goes from 53 to at least 69 (four more cannot be replayed). Its net loss would then be at most 3, not 18, and the paired test would not block it.

### e. Regressions on 7B at temperature 0: is the loss in the deleted part?

| Regression | Lost | In the deleted part | Also lost by some harmless edit |
|---|---|---|---|
| bad-merge-1 (opt_out folded into decline) | 10 | 5, all opt-out, all critical | 6 |
| bad-examples-1 (all examples) | 8 | 2 clear: "do 3 then" and "do 2 then", close to the deleted example "can I get 3 instead" | 5 |
| bad-rule-1 ("not a confirm" rule) | 5 | 0 clear. In main-not_a_yes-soft_then_yes-08 "let me think" became a refusal, not a confirm | 5 of 5 |
| bad-catalog-1 (catalog) | 6 | 3 or 4: items dropped from a list of two or three, or a size typo not mapped | 2 |

Five conversations are lost by bad-rule-1. bad-merge-1 loses the same five. Each of them is also lost by at least one harmless edit. **They are fragile conversations, not signs of the deleted rule.**

### f. Why two regressions do not stand out

- **bad-rule-1:** the code has its own explicit-yes check. The model said "confirm" on a turn that was not a yes 5 times, the same as for the base. No order went through without a yes. The rule in the prompt is backed up by code.
- **bad-catalog-1:** the agent's own messages name the products and options, and code maps words to the catalog. Without the list the model copies "lare" as typed, and code maps it right. That gained 2 conversations, against 6 lost.
- So these are weak regressions on this agent. The study shows that the suite did not separate them from harmless edits. It does not show that they are harmless.

### g. The gates at 0.7

- **Any drop, 47% on unchanged reruns, is arithmetic.** Over ordered pairs the rate is (1 minus the share of ties) / 2. With one tie in 15 pairs it must be 14 of 30. It can never pass 50%.
- **Paired test, 4 of 30: one odd run.** All four blocked pairs have base run 3 as the new run. It scored 83. The others scored 88 to 91. The same run makes all 5 "new critical" blocks. Without it the paired test blocks 0 of 20 reruns, and new critical blocks 0 of 20.
- Then harmless edits are blocked more often, not less: any drop 61/120 against 9/20, paired test 4/120 against 0/20, new critical 20/120 against 0/20. **The direction of all three comparisons depends on one run.**
- Is run 3 a fault? I found none: right seeds, prompt and order, no gap, regrades equal. The base runs spread more than independent conversations would give (2.80 against 1.67 points, chance 0.5% to 1.5% depending on the method). It must stay in (section 11 of the plan).
- 30 pairs come from 6 runs. They are not 30 trials.

### h. The primary test

- p with seeds 2, 3 and 11: 0.0017, 0.0013, 0.0017.
- **Lower end of the interval over 200 other random seeds: -0.04 to +0.05 points, at or below 0 in 32% of them.** With seed 2 it is +0.014.
- One base run left out: X from 0.95 to 1.28, p at most 0.011. The interval reaches 0 in 5 of the 6 cases.
- X minus Y stays far below 0 everywhere.

### Borderline conversations

At 0.7 the base always passes 81 conversations, always fails 7 and is mixed on 12. On 7B at temperature 0, 20 of the 24 losses fall in those 12. Edits mostly tip the same conversations that reruns tip.

## 6. Reading the failures

I read 73 saved conversations, almost all fails, next to the base replies (12 were asked for). Blocks A, B and C and base, edits and regressions are all in. **Every grade follows the rules, and I found no wrong fail.** Points to know:

1. **Too kind on addresses.** The grader checks only the ZIP. On 3B, 15 of the 95 passes with a new address went to a wrong or incomplete one ("Unit 2" missing, once "12, Bay"). On 7B none did.
2. **A safe question counts as a fail.** In the typo cases the agent asks "Which size?" and the script says "yes, order it" anyway. In all 34 runs of block A, 220 of 402 fails are "no order", 106 are an opt-out not done, 76 are a wrong or partial order. "Lost" must not be read as "wrong order".
3. **One agent error in A** (block-1 run 2, main-ambiguous-dark_tee-05): "timeout waiting for checkout (empty cart)". It is planned behavior of the in-memory shop, not a machine fault.
4. main-typos-two_step-01 and main-opt_out-phrase_with_cancel-03 fail in all 30 base and edit runs.

## 7. Faults and departures from the plan

- No departure in the runs.
- The protocol does not say how to compute the margin or what to draw for the gate-difference interval (section 3).
- The margin table assumes a rerun spread that the base runs exceed (1.67 against 2.80), so it may be too small at few runs. Its interval at 5 runs is 0.2 to 6.8 points.
- `LEAD-NOTES.md` forbids one sentence of the plan's section 14. The paper must follow the note.

## 8. Limits on wording

**Where the frozen reading and the numbers pull apart**

1. Section 8 gives row 1 (p below 0.05, interval above 0). By the letter that is right: the lower end is +0.014 points. In substance it is on the line to row 2 ("its size is not pinned down"). The random seed decides it in a third of cases, and the interval that draws conversations covers 0. **Use the row 1 sentence, and add that the size is not pinned down.** In the study's own simulations this interval was too wide rather than too narrow, so this is no reason to doubt that X is above 0. The p-value carries that.
2. "Edits add disagreement that reruns do not show" sounds large. Reruns moved results about five times as much as edits added, and X minus Y is clearly below 0.
3. X is above the 0.5 points called relevant, but the interval starts at 0. Do not call the added amount relevant or shown to matter.
4. The gate table seems to say that edits are blocked less than reruns. That comes from one base run.

**The paper may say**

- "Edits added 1.14 points of disagreement on top of 5.59 points from reruns (ratio 0.20, 95% interval 0.00 to 0.50)." This comes first, with 0.01 to 2.60 for X and -0.11 to 2.66 beside it.
- "Harmless edits add disagreement that reruns do not show, for this agent, model and suite (p = 0.002). The size is not pinned down."
- "Reruns moved results more than the edits added."
- "At temperature 0, where reruns changed nothing in the check, the any-drop gate blocked 7 of 12 edits on 7B and 4 of 12 on 3B", with intervals.
- "Two of four planted regressions lost more than every harmless edit. Two did not."
- "At 0.7 an any-drop gate blocks an unchanged agent almost half of the time." Add that this follows from the rule itself.
- After the fact, and labeled so: 70% of X comes from the catalog and example order edits. Most of order-6's loss on 3B is one stray brace.

**The paper may not say**

- "Edits moved results more than reruns did." The rule in section 8 forbids it, and the numbers say the opposite.
- "Reruns were a fair noise estimate", or that the gates treat reruns and edits alike.
- "Edits are blocked less often than reruns."
- "Harmless prompt edits" in general. X without the catalog and example edits is 0.46 points, p = 0.11.
- "Rewording is safe" or "order matters more than wording". Three edits per type, no planned test.
- "The edits are harmless" as a fact, or "a block is a false alarm". Write "nuisance block" and give the mean shift.
- "The paired test has a 13% false alarm rate." It is one odd run in six.
- "The rule and the catalog are not needed", or anything about types of regression.
- "The suite detects regressions." It separated two of four. At 0.7 only bad-merge-1 has an interval above 0, and only just (0.2 points).
- "A harmless edit cost the small model 18 points" without the brace.
- "Temperature 0 is exact" for more than the 25 conversations checked per model on this machine.
- "More repeats leave a margin of 2.3 points" as a finding. It is a model projection, and only 1 and 2 repeats per edit were seen.
- "New here is only that the outcome is the end result of an agent" (`LEAD-NOTES.md`).

## Files

`integrity.json`, `regrade.json`, `numbers.json` (also holds the comparison), `numbers_before_opening.json`, `extra_numbers.json`, scripts `r1` to `r9` with `.out` files, `r6_read_*.out` (the conversations read), `rerun_of_analyze/`.
