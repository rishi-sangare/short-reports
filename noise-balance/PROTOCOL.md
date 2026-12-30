# Protocol: what an LLM agreement filter costs, split into three parts

Written 30 December 2026, before any judge pass or training run on the study's data. An independent review the same day led to changes, also before any such run. They are listed in `REVIEW-LOG.md`. The date that counts is the commit that adds this file. Any later change is listed in the paper as a change.

## 1. Question

An agreement filter keeps a training example only when a judge model gives the same label. The kept set differs from a clean, balanced set of the same size in three ways:

1. Some wrong labels remain.
2. Inside each class, only articles for which the judge returns the class label survive.
3. The class counts are skewed.

How much student accuracy does each one cost? The main question is number 2. With no wrong labels and the same class counts, is a judge-selected set worse for training than a random one? If it is, a check of noise rate and class counts would miss the problem.

This follows a first report (Sangare 2026, `../../paper/paper.html`), which could not separate the causes. No article, noise draw, training run or test article from that report is used here.

### What is already known

It is known that selection against label noise skews the classes and prefers easy examples. The paper must say so early. Two papers are especially close. The main text of both was read before this plan was fixed.

- S. Wang, Z. Tan, R. Guo, J. Li, "Noise-Robust Fine-Tuning of Pretrained Language Models via External Guidance", 2023, arXiv:2311.01108. **This paper uses the same filter rule on the same dataset.** It calls the articles where the LLM label equals the given label "Easy Clean". It names the articles we study, correctly labelled but missed by the LLM, "Hard Clean", and trains on them with a separate loss. On AG News with 20% symmetric noise it reports 99.03% correct labels in the Easy Clean set. It does not report class counts of the kept set or a comparison of matched sets.
- S. Yuan, L. Feng, B. Han, T. Liu, "Enhancing Sample Selection Against Label Noise by Cutting Mislabeled Easy Examples", NeurIPS 2025, arXiv:2502.08227. Images. Wrong labels that a model learns early do more harm than those it learns late. It cites earlier work that hard clean examples matter for accuracy. It has no LLM filter and no matched clean sets that differ only in which articles of a class were chosen.

What this study adds is a measured size for each of the three parts in one LLM-judge text pipeline. The claim must stay that small.

## 2. Data

- AG News, `fancyzhx/ag_news`, revision `eb185aade064a813bc0b7f42de02595523103ca4`. "True label" means the dataset's own label.
- **Test set:** 1,000 articles from the official test split, 250 per class. All new: none of the first report's 500.
- **Training pool:** the official training split without repeated texts, without the first report's articles, and without near copies of a test article (30% or more shared 8-word runs, measured against the shorter text).
- **Blocks:** 15 blocks of 2,000 articles, 500 per class. No article is in two blocks. Block 90 is a spare for pipeline tests and for the reading in section 11. It is never used in a result.
- **Noise:** in each block exactly 800 labels (40%) move to one of the other three classes, picked at random.
- Row numbers and labels are in `design/`, built by `build_blocks.py`. Seeds: articles 20261230, noise 1000 + block, set building 2000 + block, training 100 + block, run order 3000 + block.

## 3. Judge and filter

- `mlx-community/Qwen2.5-3B-Instruct-4bit`, revision `4f83f8f146fdf28b512a06562b671d7af4fab457`.
- The first report's prompt, no examples, greedy decoding, at most 8 new tokens. The judge does not see the given label.
- The first report's lenient reading of answers (label at the start of the answer, any letter case).
- Kept: judge answer equals the given (noisy) label.
- **Two ways to be dropped.** The judge may name another class, or give an answer that is none of the four labels, such as "Politics" or "Health". The filter drops both. In this plan and in the paper, "the judge does not return the label" covers both. "The judge picks another class" is used only for the first. The two are counted apart for every class (section 8). The reading rule is not changed.
- The judge also answers the 1,000 test articles once. This does not touch training. It is used only to split the test articles in section 8.

## 4. Conditions

All sets in a block share the articles, the noise and the training seed.

| | Set | Wrong labels | Class counts | Articles inside a class |
|---|---|---|---|---|
| F | what the filter keeps | leftover errors | skewed | judge-selected |
| B | F with each wrong-label example swapped for a correctly labelled article of the class it was labelled as. The new article is one whose label the judge returns and the noise had removed | none | same as F | judge-selected |
| C | clean articles, random inside each true class | none | same as F | random |
| D | clean articles, drawn at random | none | equal (within 1) | random |

All four have exactly the same size. B, C and D need the true labels, so they are measuring tools and not methods.

**Blocks 0 to 9** train all four sets. **Blocks 10 to 14** train only B and C, to make the main comparison sharper.

The random noise does not depend on the judge, so the correct part of F is a random sample of the articles whose label the judge returns, class by class. B is therefore a sample of judge-selected articles, and C a sample of all articles, with the same class counts.

**B and C are coupled.** mlx-lm makes batches from consecutive lines, so two sets with a different line order also differ in batch make-up. C is therefore built from B in place. For each class: draw a plain random sample of the class, take from it the articles whose label the judge does not return, and put them in randomly chosen places of that class in B. The articles of B that stay are a random subset of the judge-selected ones, so C is still a plain random sample of its class. B and C then have the same class on every line, and differ in about 1 line in 6. F and B are coupled in the same way. D is not coupled to C.

## 5. Student

- `mlx-community/Qwen2.5-0.5B-Instruct-4bit`, revision `a5339a4131f135d0fdc6a5c8b5bbed2753bbe0f3`.
- LoRA with mlx-lm 0.32.2: last 16 layers, rank 8, scale 20, no dropout, Adam, learning rate 1e-4, batch 8, 500 steps, longest input 512 tokens, loss on the answer only. These are the first report's settings.
- No validation during training and no choice of checkpoint. The adapter after step 500 is used.
- For chat data, mlx-lm 0.32.2 in effect makes batches from consecutive lines of the file and shuffles the order of the batches. It leaves out an incomplete last batch (at most 7 examples). All sets are in random order for this reason.
- Test: greedy answer, at most 8 new tokens, same reading rule as the judge. An unreadable answer is wrong.

## 6. Size of the study

10 blocks x 4 sets + 5 blocks x 2 sets = 50 training runs. The number is fixed.

In the first report the standard deviation (SD) between seeds was 3.2 points, pooled over conditions. If pairing does not help, the SD of a difference is about 4.5 points. With 15 blocks, a two-sided paired t-test at 5% then has these chances of finding a true gap:

| SD of the difference | Half width of the 95% interval | 2 points | 3 points | 4 points | 5 points |
|---|---|---|---|---|---|
| 3 | 1.7 | 67% | 95% | 100% | 100% |
| 4 | 2.2 | 44% | 77% | 95% | 99% |
| 4.5 | 2.5 | 36% | 67% | 89% | 98% |
| 5 | 2.8 | 30% | 58% | 82% | 95% |

So the study can find a gap of about 4 points. It can still miss one of 2 or 3 points. Two rough stand-ins without a language model, made by the reviewer, gave gaps of about 0.5 and 2.3 points. They do not predict the result, but they do not suggest 5 points either. The coupling of B and C may lower the SD. This was not measured, so the table does not count on it.

The other steps (B minus F, D minus C, D minus F) use 10 blocks. At SD 4.5 their half width is 3.2 points.

## 7. Primary measure and primary comparison

- **Measure:** accuracy on the 1,000 test articles, in percent. Classes are equal in size, so this is also the mean recall over classes.
- **Comparison:** C minus B, one difference per block, over all 15 blocks. A positive number means judge selection inside classes hurt.
- **Test:** two-sided paired t-test on the 15 differences (14 degrees of freedom), 5% level, with the matching 95% t interval. This decides the result.
- **Fragile, reason 1:** an exact two-sided sign-flip test over all 32,768 sign patterns gives the other answer at the 5% level.
- **Fragile, reason 2:** the t interval excludes 0, but the bootstrap interval over blocks and test articles together (10,000 draws, seed 0) includes 0. If only the bootstrap excludes 0, nothing changes, because a bootstrap over so few blocks tends to be too narrow.
- If a reason holds, the result is called fragile wherever it is stated, also in the abstract.
- The t interval covers new training blocks on this test set. It does not cover new test articles. The paper says so.
- All 15 differences are shown in the paper.

### What will be concluded

| 95% interval for C minus B | Conclusion |
|---|---|
| all above 0 | In this setup, judge selection inside classes cost accuracy, even with no wrong labels and equal class counts. Give the size and interval. |
| all below 0 | In this setup, the judge-selected articles were better training examples than random ones. The worry in the question is not supported. |
| includes 0 and lies fully inside -3 to +3 | No effect on accuracy was shown, and a mean effect of 3 points or more is not compatible with this interval. |
| includes 0 and reaches 3 points or more on either side | Not settled. Report the range that is still possible. Do not write "no effect". |

Three points is used because the first report called smaller gaps unreliable.

**In both rows that include 0:** a null on accuracy does not mean that the two students behave the same. Gains in one class can cancel losses in another. The key secondary measure is reported next to it.

**How a positive result may be read.** The articles that C has and B lacks are of two main kinds (section 11). For some, the judge draws the line between classes in another place than AG News does, or answers outside the four labels. Others are truly mixed. The test set uses the line of AG News, which favours C. So a positive result means: *filtering with a judge whose class boundary differs from that of the label source costs accuracy on test labels from that source.* It must not be written as "selection removes hard articles" or "selection removes variety" in general. The study cannot separate the two kinds.

## 8. Secondary measures

No correction for multiple tests. All are reported with 95% paired t intervals and are exploratory. One is named in advance as the most important.

**Key secondary, over all 15 blocks:**

1. C minus B on the test articles whose label the judge does not return, shown beside C minus B on those whose label it does return. The split is made from the judge's answers to the test articles and does not use any student. In the first report's saved predictions the filtered students scored 39% to 42% on the first group, and clean students of the same size 75% to 84%.
2. C minus B in recall for Sci/Tech and for Business, always shown as a pair. The expected pattern is Sci/Tech up and Business down, which partly cancel in accuracy.

A clear result here with a null on accuracy is reported as "accuracy hides a shift". It does not replace the primary result.

**Exploratory:**

3. B minus F: the cost of the leftover wrong labels (blocks 0 to 9).
4. D minus C: the cost of the skewed class counts (blocks 0 to 9).
5. D minus F: the total (blocks 0 to 9). It equals the sum of the three steps exactly, with C minus B taken over the same 10 blocks. The split depends on the order of the steps, and only this order is tested. The paper must say so.
6. Differences between two steps (blocks 0 to 9). One cause is called larger than another only if the interval of their difference excludes 0.
7. Recall for every class, and C minus B by class and judge group together.
8. For every class: how many articles the judge gave another class and how many answers were unreadable. Counted for all training articles, for the correctly labelled articles that the filter dropped, for C, and for the test articles.
9. Class counts predicted before filtering from the judge's saved answers on the first report's 500 test articles, against the actual counts. This is simple arithmetic and is presented as a practical check.
10. Tables per block: class counts, leftover error rate, and which class was mistaken for which.
11. Bootstrap for C minus B over test articles only, beside the one in section 7.

## 9. Gates, fixed now

| Gate | When | Pass mark | If it fails |
|---|---|---|---|
| G1 judge pipeline | before the judge pass | on the first report's 500 test articles, at least 98% of readings equal the saved ones | batched answers fail: use one-by-one answers with the same mark. If those fail too: stop |
| G2 student pipeline | before training | same rule, with the first report's saved adapter `clean-s0` | same |
| G3 data checks | when sets are built | every assert in `build_blocks.py` and `build_sets.py` holds. Among them: F, B and C have the same class on every line, and B and C differ exactly where C has an article whose label the judge does not return | stop, find the bug, list the fix |
| G4 the sets really differ | after the judge pass, before training | the judge does not return the label for at least 10% of the articles in C (mean over 15 blocks). In B it is 0% by design. From the first report about 17% is expected | stop: there is no contrast to test |
| G5 complete runs | after training | all 50 runs finished, finite loss, 1,000 answers each, one version of code and plan for all runs, and every run trained on the set files that are analysed | see section 10 |

One reading to state in advance: if the interval of D minus F includes 0, the filter's total cost was not shown here. The three-part split is then reported as a table only, with no story about shares. The primary comparison is still reported.

## 10. Exclusions and stops

- No run is left out because of its score.
- A run that crashes is started again with the same seed. If it crashes three times, its whole block is left out of every comparison, the study goes on with the next block, and this is reported. Every crash is written to `failures/log.jsonl`. A stop by hand is not a crash.
- If a second block is lost this way, the script stops, because the cause is then probably general. The cause is found and reported, and the lost runs are started again with the same seeds. The old failure log is kept.
- The code and this file may not change after the gates. `run.py` compares their hashes and stops if they did. If a change is needed, everything after the gates starts again and the paper says so.
- If time runs out, only whole blocks count, and the paper reports how many are missing. Blocks run in order, 0 to 14.
- Accuracy is not printed during the runs. `analyze.py` is run on real data only after the last run.

## 11. What was seen before this plan

From the first report: the filter kept 898 of 2,000 articles, with 65 wrong labels (7.2%). 49 of the 65 were Sci/Tech articles labelled Business. Kept counts were 167 World, 275 Sports, 361 Business, 95 Sci/Tech. On correctly labelled training articles the judge was right for 58% of World, 98% of Sports, 95% of Business and 30% of Sci/Tech. Mean accuracy was 79.3% for the filtered set and 87.5% for a clean random set of the same size, over three seeds each. So a total gap between D and F is expected. Nothing seen there gives the size of C minus B.

Pipeline tests before the main run used the first report's test articles and block 90 only:

- G1 and G2 passed twice with batched answers, once in the first draft and once after the review. All 500 judge readings and all 500 student readings equalled the saved ones. The gates run once more at the start of the main run.
- On the 2,000 articles of block 90 the judge returned the label for 61% of World, 99% of Sports, 98% of Business and 31% of Sci/Tech, close to the first report. The filter kept 946 articles, 69 with a wrong label. The judge does not return the label for 154 of the 946 articles in C (16.3%).
- Three training runs on block 90 tested the pipeline: one full run in the first draft and two of 50 steps after the review. Their accuracy was not computed, and their files were deleted.
- Example sets from the first draft were read by eye, at least 16 items per condition and all 17 swaps.
- The pass mark of G4 was first written as 15%, then set to 10% in the first draft, because the first report's numbers predict about 17% and a mark that close would fail by chance. No judge answer on blocks 0 to 14 existed at that time.

**What kind of articles does C have that B lacks?** 60 of the 154 articles in C of block 90 whose label the judge does not return were drawn at random and mixed with 20 whose label it returns. One reader, the AI assistant Claude, saw the first 330 characters of each, without the label and without the judge's answer. It gave a best class and, where two classes fit, a second one. No student result existed. The marks are in `pretest/reading_block_90.json`, and `pretest/score_reading.py` counts them.

| Articles | Clearly the dataset's class | Mixed, dataset's class is one of two that fit | Dataset mistake |
|---|---|---|---|
| judge does not return the label (60) | 33 | 22 | 5 |
| judge returns the label (20) | 20 | 0 | 0 |

So a little over half are plain cases where the judge draws the line elsewhere or answers outside the four labels (20 of the 60 answers were unreadable). About a third are truly mixed, mostly Sci/Tech with Business. Few are dataset mistakes. This is one pass by one AI reader on one spare block, not a human check. The paper says so.

## 12. Known limits

- One judge, one student, one easy task with four classes, artificial noise at 40%. This is one case.
- The conclusion covers a judge whose class boundary differs from that of the label source. The study cannot say what selection does when judge and labels draw the same lines.
- "The judge returns the label" is not the same as "easy". Difficulty is not measured.
- Part of the selection comes from the answer format. For World, many of the dropped articles got an answer outside the four labels. A prompt or a decoder that forces one of the four labels could give another result.
- AG News has its own label mistakes and many truly mixed Business and Sci/Tech articles. In the reading of section 11, B's kind of article had fewer of both. Fewer mistakes work in favour of B, so C minus B is a net effect.
- The contrast between B and C is thin. The judge returns the label for nearly all Business and Sports articles, and the filter keeps few World and Sci/Tech articles. So only about 1 in 6 articles in C is of a kind that B never contains. The effect on accuracy may be too small for 15 blocks to show.
- All blocks share one test set of 1,000 articles.
- No repair of the filter is tested. An earlier draft had one (repeating the small classes). It was dropped before any run, to spend its 10 runs on the main comparison.
- Some news stories appear in more than one version inside the pool. Exact repeats are removed, close rewrites inside a block are not.
- The models may have seen AG News in pretraining. This touches all conditions.
- Training on the graphics chip may not repeat bit for bit.
