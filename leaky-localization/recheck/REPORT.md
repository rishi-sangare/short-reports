# Independent recheck

30 December 2026. Own code in this folder, nothing imported from `src/`. CPU only. My numbers were saved (`mine_*.json`, 10:30:32) before `results/`, `logs/`, `src/analyze.py` and `src/stats.py` were opened.

## Verdict

**The numbers are confirmed.** 4,545 values compared, 4,542 agree. The other 3 are bootstrap ends on one very small subset (cause below). No bug found that changes the reading.

Row of PROTOCOL.md section 7 that applies: **"Covers 0"**. It was not shown that the two methods differ. The "these repositories only" sentence also applies, because the issue bootstrap excludes 0 and CR2 does not.

## Headline from my own code (BM25, Acc@5, CR2)

| set | gap | effect | rest | rest after frame_deleted |
|---|---|---|---|---|
| loc | 0.1175 [-0.0008, 0.2357] | 0.0112 [-0.0114, 0.0338] | 0.1063 [-0.0102, 0.2228] | 0.0531 [-0.0618, 0.1680] |
| verified | 0.1623 [-0.0040, 0.3286] | 0.0078 [-0.0096, 0.0251] | 0.1546 [-0.0274, 0.3365] | 0.0771 [-0.1049, 0.2591] |
| gots | 0.1874 [0.0418, 0.3330] | 0.0370 [-0.0055, 0.0795] | 0.1503 [0.0123, 0.2884] | 0.1355 [-0.0003, 0.2713] |

## What was checked, and how

| Check | Result |
|---|---|
| Group sizes | loc 179/373, verified 129/371, gots 135/176. Same |
| Issue text, repository, commit against the source files | Same for all issues |
| Excluded issues | Same 8: 6 repeated texts, 2 without a public repository |
| Gold files from the patches and git trees | Same for all 552 and 500. gots: same as the mined file, not checked against pull requests |
| Number of searched files per issue | Same for all 552 and 500 |
| Named tag, my own rule | loc 0 differences. verified 1: matplotlib-25287, named only by `a/axis.py` and `b/axis.py` in a diff. gots 3: cobra#2323, gin#4468 (URL of a file in the top folder), hono#5625 (HTML glued to the path). In all 4 the stored tag follows section 3 and my rule was too strict |
| Raw rankings | No repeated file, scores in order, gold ranks agree with the lists, other issues unchanged by name deletion |
| BM25, 15 random Loc-Bench issues, tokeniser written from section 5 | orig: top 5 the same in 14 of 15, one with two near-tied files swapped. Small score differences everywhere. Cause: finding 1 |
| BM25, all 552 + 500 issues, 3 conditions, from git, with the token rule of the code | Top 100 identical for all 3,156 rankings, largest score difference 0.000005 (rounding) |
| Dense, 25 random issues on each of 2 sets, 3 conditions, from the stored vectors | Top 5 the same in 150 of 150 |
| Name deletion, 15 random named Loc-Bench issues read | Name gone in all 15, nothing else damaged |
| Name deletion, all issues of all sets, automatic | No gold name left by my rule. Edits rebuild exactly from the stored spans |
| frame_deleted, loc and verified, automatic | Every deleted line holds the gold name, equals a gold line, or is directly below another deleted line. One copied line stays (finding 5) |
| FREEZE.json, 219 files | No file changed since the freeze at 09:20:24 |
| Queries cut by the embedding limit | 0 |

## The three mismatches

All are the upper end of the repository bootstrap of the rest in `*_no_stem_or_gold_symbol_left` on Verified (mine 0.565, 0.300, 0.444; theirs 0.579, 0.3125, 0.460). Only 21 named issues are left there, so the bootstrap takes few distinct values and its ends jump with the seed. Neither side is wrong. These intervals should not be quoted.

## Findings

1. **The token rule in the code is not the rule in section 5.** `common.tokens` adds parts only if an identifier has two or more. So `_private` gives only `_private`, never `private`. Section 5 says whole identifiers plus their parts. I ran both rules on all issues:

| set | rule | gap | effect | rest | rest after frame_deleted |
|---|---|---|---|---|---|
| loc | code | 0.1175 [-0.0008, 0.2357] | 0.0112 [-0.0114, 0.0338] | 0.1063 [-0.0102, 0.2228] | 0.0531 [-0.0618, 0.1680] |
| loc | section 5 read literally | 0.1172 [-0.0009, 0.2354] | 0.0223 [-0.0002, 0.0449] | 0.0949 [-0.0205, 0.2103] | 0.0278 [-0.0846, 0.1403] |
| verified | code | 0.1623 [-0.0040, 0.3286] | 0.0078 [-0.0096, 0.0251] | 0.1546 [-0.0274, 0.3365] | 0.0771 [-0.1049, 0.2591] |
| verified | section 5 read literally | 0.1569 [-0.0092, 0.3231] | 0.0078 [-0.0096, 0.0251] | 0.1492 [-0.0327, 0.3311] | 0.0744 [-0.1030, 0.2517] |

   The reading stays the same. But the Loc-Bench effect doubles, from 1.1 to 2.2 points, and its upper end moves from 3.4 to 4.5 points. The paper must describe the rule as coded and should report this.

2. **The repository bootstrap on Loc-Bench sits exactly on 0.** Theirs is [0.0007, 0.2161], which excludes 0. Over 200 other seeds of 10,000 draws the lower end runs from -0.0046 to 0.0045 and is above 0 in 34% of them. One run of 400,000 draws gives [-0.0006, 0.2153]. Do not write that the repository bootstrap excludes 0. Section 7 asks for a note if it gives another reading; the honest note is that its lower end is at 0 and depends on the seed.

3. **On Verified the other methods do exclude 0** (BM25 rest: repository bootstrap 0.092 to 0.306, issue bootstrap 0.070 to 0.237, equal weight 0.018 to 0.340), while CR2 covers it. Dense on Verified gives a rest of -0.007, hybrid 0.093 [0.021, 0.166]. The BM25 picture does not carry over to dense search there. Section 7 of the plan asks the abstract to say when another method reads differently.

4. **`tables.md` prints the primary-test sentence for secondary results**, such as "above 0: filtering overstates what the name itself is worth" for hybrid on Verified and all three systems on gots. The plan allows no significance claims there. Do not copy these sentences.

5. **One copied gold line survives frame_deleted** in scikit-learn-10844 (Verified), because the file name and the code share one line. Section 4 says every such line goes. One issue, no effect on the reading.

6. **Control 4 matches lines, not words.** It removes about twice as many words as the frame condition (Loc-Bench named: mean 61.9 against 28.2). This works against the frame effect, so the finding that frame lines matter more is not weakened, but the paper should say it.

7. **Some intervals have width 0.** `bm25_path40` effect on Verified is 0.000 [0.000, 0.000] with 1 lost and 1 gained, because both are in the same repository. The same happens when nothing changed. These are not evidence of a zero effect.

## Read in the code, no fault found

Unit of analysis (issue, clustered by repository), both groups in every contrast, frame deletion applied to both groups, a gold file outside the top 5 counts as a miss, ties by path. Gold files are used to edit the text, as the plan says, and never to rank. Per-repository vocabularies do not leak between commits: document counts and lengths come from the files of the issue's own commit.

## Not checked

- The embedding step: no vector was computed again. Dense was checked only from the stored vectors, chunks and file lists, and Python chunking was not rebuilt.
- BM25 on the Go/TypeScript set was not rebuilt from the files.
- Gold files of the Go/TypeScript set against the real pull requests.
- That the control deletions follow their seeds. Only their results, counts and side effects were checked.
- The simulation in section 6, the literature claims, and the counts in sections 2 and 4 beyond those listed above.
- `gold_symbols`, `stem_left`, `module_left` and `has_traceback` were taken from the stored facts for the subsets.
- The 15 edits were read by a language model, not a person.

## Side by side

All 4,545 values are in `compare.tsv`. Below: main systems and controls. Bootstrap ends may differ by up to 0.012; everything else must agree to rounding.

| set | quantity | mine | theirs | |
|---|---|---|---|---|
| loc | named | 179 | 179 | ok |
| loc | other | 373 | 373 | ok |
| loc | bm25/n_named | 179 | 179 | ok |
| loc | bm25/n_other | 373 | 373 | ok |
| loc | bm25/repos | 164 | 164 | ok |
| loc | bm25/all | 0.6413 | 0.6413 | ok |
| loc | bm25/named | 0.72067 | 0.7207 | ok |
| loc | bm25/other | 0.60322 | 0.6032 | ok |
| loc | bm25/named_deleted | 0.7095 | 0.7095 | ok |
| loc | bm25/gap/est | 0.11745 | 0.1175 | ok |
| loc | bm25/gap/cr2_lo | -0.00081 | -0.0008 | ok |
| loc | bm25/gap/cr2_hi | 0.23571 | 0.2357 | ok |
| loc | bm25/gap/df | 45.92317 | 45.9232 | ok |
| loc | bm25/gap/p | 0.05152 | 0.05152 | ok |
| loc | bm25/effect/est | 0.01117 | 0.0112 | ok |
| loc | bm25/effect/cr2_lo | -0.01143 | -0.0114 | ok |
| loc | bm25/effect/cr2_hi | 0.03377 | 0.0338 | ok |
| loc | bm25/effect/df | 41.8099 | 41.8099 | ok |
| loc | bm25/effect/p | 0.3241 | 0.3241 | ok |
| loc | bm25/rest/est | 0.10628 | 0.1063 | ok |
| loc | bm25/rest/cr2_lo | -0.01023 | -0.0102 | ok |
| loc | bm25/rest/cr2_hi | 0.22279 | 0.2228 | ok |
| loc | bm25/rest/df | 45.92317 | 45.9232 | ok |
| loc | bm25/rest/p | 0.07279 | 0.07279 | ok |
| loc | bm25/lost | 3 | 3 | ok |
| loc | bm25/gained | 1 | 1 | ok |
| loc | bm25/score_drop_if_filtered | 0.03809 | 0.0381 | ok |
| loc | bm25/score_drop_if_deleted | 0.00362 | 0.0036 | ok |
| loc | bm25/within/est | 0.11413 | 0.1141 | ok |
| loc | bm25/within/lo | -0.00313 | -0.0031 | ok |
| loc | bm25/within/hi | 0.23139 | 0.2314 | ok |
| loc | bm25/within/df | 27.22885 | 27.2289 | ok |
| loc | bm25/repo_mix | -0.00785 | -0.0079 | ok |
| loc | bm25/rest_frame/named | 0.65363 | 0.6536 | ok |
| loc | bm25/rest_frame/other | 0.60054 | 0.6005 | ok |
| loc | bm25/rest_frame/est | 0.0531 | 0.0531 | ok |
| loc | bm25/rest_frame/lo | -0.06184 | -0.0618 | ok |
| loc | bm25/rest_frame/hi | 0.16803 | 0.168 | ok |
| loc | bm25/rest_frame/minus | 0.05318 | 0.0532 | ok |
| loc | bm25/equal/n | 22 | 22 | ok |
| loc | bm25/equal/est | 0.1132 | 0.1132 | ok |
| loc | bm25/equal/lo | -0.00867 | -0.0087 | ok |
| loc | bm25/equal/hi | 0.23508 | 0.2351 | ok |
| loc | bm25/equal/gap | 0.14351 | 0.1435 | ok |
| loc | bm25/rest/repo_boot_lo | -0.0 | 0.0007 | ok |
| loc | bm25/rest/repo_boot_hi | 0.21684 | 0.2161 | ok |
| loc | bm25/rest/issue_boot_lo | 0.0227 | 0.0238 | ok |
| loc | bm25/rest/issue_boot_hi | 0.1894 | 0.1883 | ok |
| loc | name_matcher/named_orig_acc5 | 0.94972 | 0.9497 | ok |
| loc | name_matcher/named_orig_any5 | 0.99441 | 0.9944 | ok |
| loc | name_matcher/named_name_deleted_acc5 | 0.0 | 0.0 | ok |
| loc | name_matcher/named_name_deleted_any5 | 0.0 | 0.0 | ok |
| loc | name_matcher/other_orig_acc5 | 0.0 | 0.0 | ok |
| loc | name_matcher/other_orig_any5 | 0.0 | 0.0 | ok |
| loc | name_matcher/other_name_deleted_acc5 | 0.0 | 0.0 | ok |
| loc | name_matcher/other_name_deleted_any5 | 0.0 | 0.0 | ok |
| loc | bm25_vs_other_name_deleted/issues | 64 | 64 | ok |
| loc | bm25_vs_other_name_deleted/drop_name | 0.03125 | 0.0312 | ok |
| loc | bm25_vs_other_name_deleted/drop_name/boot_lo | 0.0 | 0.0 | ok |
| loc | bm25_vs_other_name_deleted/drop_name/boot_hi | 0.08333 | 0.0845 | ok |
| loc | bm25_vs_other_name_deleted/drop_control | -0.01562 | -0.0156 | ok |
| loc | bm25_vs_other_name_deleted/drop_control/boot_lo | -0.05405 | -0.0556 | ok |
| loc | bm25_vs_other_name_deleted/drop_control/boot_hi | 0.0 | 0.0 | ok |
| loc | bm25_vs_other_name_deleted/name_minus_control | 0.04688 | 0.0469 | ok |
| loc | bm25_vs_other_name_deleted/name_minus_control/boot_lo | 0.0 | 0.0 | ok |
| loc | bm25_vs_other_name_deleted/name_minus_control/boot_hi | 0.10909 | 0.1111 | ok |
| loc | bm25_vs_random_words_deleted/issues | 179 | 179 | ok |
| loc | bm25_vs_random_words_deleted/drop_name | 0.01117 | 0.0112 | ok |
| loc | bm25_vs_random_words_deleted/drop_name/boot_lo | -0.01064 | -0.0105 | ok |
| loc | bm25_vs_random_words_deleted/drop_name/boot_hi | 0.03448 | 0.0351 | ok |
| loc | bm25_vs_random_words_deleted/drop_control | 0.02011 | 0.0201 | ok |
| loc | bm25_vs_random_words_deleted/drop_control/boot_lo | -0.00603 | -0.005 | ok |
| loc | bm25_vs_random_words_deleted/drop_control/boot_hi | 0.04767 | 0.0479 | ok |
| loc | bm25_vs_random_words_deleted/name_minus_control | -0.00894 | -0.0089 | ok |
| loc | bm25_vs_random_words_deleted/name_minus_control/boot_lo | -0.03892 | -0.039 | ok |
| loc | bm25_vs_random_words_deleted/name_minus_control/boot_hi | 0.02137 | 0.0214 | ok |
| loc | bm25_frame_lines_vs_other_lines/named/issues | 96 | 96 | ok |
| loc | bm25_frame_lines_vs_other_lines/named/frame | 0.09375 | 0.0938 | ok |
| loc | bm25_frame_lines_vs_other_lines/named/ctl | 0.0 | -0.0 | ok |
| loc | bm25_frame_lines_vs_other_lines/other/issues | 26 | 26 | ok |
| loc | bm25_frame_lines_vs_other_lines/other/frame | 0.03846 | 0.0385 | ok |
| loc | bm25_frame_lines_vs_other_lines/other/ctl | 0.02308 | 0.0231 | ok |
| loc | bm25_name_and_symbols/named | 0.64804 | 0.648 | ok |
| loc | bm25_name_and_symbols/other | 0.52815 | 0.5282 | ok |
| loc | bm25_name_and_symbols/drop_named | 0.07263 | 0.0726 | ok |
| loc | bm25_name_and_symbols/drop_other | 0.07507 | 0.0751 | ok |
| loc | bm25_name_and_symbols/gap_after | 0.11989 | 0.1199 | ok |
| verified | named | 129 | 129 | ok |
| verified | other | 371 | 371 | ok |
| verified | bm25/n_named | 129 | 129 | ok |
| verified | bm25/n_other | 371 | 371 | ok |
| verified | bm25/repos | 12 | 12 | ok |
| verified | bm25/all | 0.678 | 0.678 | ok |
| verified | bm25/named | 0.79845 | 0.7984 | ok |
| verified | bm25/other | 0.63612 | 0.6361 | ok |
| verified | bm25/named_deleted | 0.7907 | 0.7907 | ok |
| verified | bm25/gap/est | 0.16233 | 0.1623 | ok |
| verified | bm25/gap/cr2_lo | -0.00395 | -0.004 | ok |
| verified | bm25/gap/cr2_hi | 0.32861 | 0.3286 | ok |
| verified | bm25/gap/df | 3.76864 | 3.7686 | ok |
| verified | bm25/gap/p | 0.05341 | 0.05341 | ok |
| verified | bm25/effect/est | 0.00775 | 0.0078 | ok |
| verified | bm25/effect/cr2_lo | -0.00965 | -0.0096 | ok |
| verified | bm25/effect/cr2_hi | 0.02515 | 0.0251 | ok |
| verified | bm25/effect/df | 3.93799 | 3.938 | ok |
| verified | bm25/effect/p | 0.28214 | 0.28214 | ok |
| verified | bm25/rest/est | 0.15458 | 0.1546 | ok |
| verified | bm25/rest/cr2_lo | -0.02738 | -0.0274 | ok |
| verified | bm25/rest/cr2_hi | 0.33654 | 0.3365 | ok |
| verified | bm25/rest/df | 3.76864 | 3.7686 | ok |
| verified | bm25/rest/p | 0.07693 | 0.07693 | ok |
| verified | bm25/lost | 1 | 1 | ok |
| verified | bm25/gained | 0 | 0 | ok |
| verified | bm25/score_drop_if_filtered | 0.04188 | 0.0419 | ok |
| verified | bm25/score_drop_if_deleted | 0.002 | 0.002 | ok |
| verified | bm25/within/est | 0.13415 | 0.1342 | ok |
| verified | bm25/within/lo | -0.01269 | -0.0127 | ok |
| verified | bm25/within/hi | 0.28099 | 0.281 | ok |
| verified | bm25/within/df | 3.50787 | 3.5079 | ok |
| verified | bm25/repo_mix | 0.02043 | 0.0204 | ok |
| verified | bm25/rest_frame/named | 0.71318 | 0.7132 | ok |
| verified | bm25/rest_frame/other | 0.63612 | 0.6361 | ok |
| verified | bm25/rest_frame/est | 0.07706 | 0.0771 | ok |
| verified | bm25/rest_frame/lo | -0.10494 | -0.1049 | ok |
| verified | bm25/rest_frame/hi | 0.25906 | 0.2591 | ok |
| verified | bm25/rest_frame/minus | 0.07752 | 0.0775 | ok |
| verified | bm25/equal/n | 10 | 10 | ok |
| verified | bm25/equal/est | 0.17894 | 0.1789 | ok |
| verified | bm25/equal/lo | 0.01794 | 0.0179 | ok |
| verified | bm25/equal/hi | 0.33994 | 0.3399 | ok |
| verified | bm25/equal/gap | 0.18083 | 0.1808 | ok |
| verified | bm25/rest/repo_boot_lo | 0.09169 | 0.0916 | ok |
| verified | bm25/rest/repo_boot_hi | 0.30709 | 0.306 | ok |
| verified | bm25/rest/issue_boot_lo | 0.06797 | 0.0697 | ok |
| verified | bm25/rest/issue_boot_hi | 0.23983 | 0.2375 | ok |
| verified | dense/n_named | 129 | 129 | ok |
| verified | dense/n_other | 371 | 371 | ok |
| verified | dense/repos | 12 | 12 | ok |
| verified | dense/all | 0.792 | 0.792 | ok |
| verified | dense/named | 0.79845 | 0.7984 | ok |
| verified | dense/other | 0.78976 | 0.7898 | ok |
| verified | dense/named_deleted | 0.78295 | 0.7829 | ok |
| verified | dense/gap/est | 0.00869 | 0.0087 | ok |
| verified | dense/gap/cr2_lo | -0.06281 | -0.0628 | ok |
| verified | dense/gap/cr2_hi | 0.08019 | 0.0802 | ok |
| verified | dense/gap/df | 3.76864 | 3.7686 | ok |
| verified | dense/gap/p | 0.74788 | 0.74788 | ok |
| verified | dense/effect/est | 0.0155 | 0.0155 | ok |
| verified | dense/effect/cr2_lo | -0.00451 | -0.0045 | ok |
| verified | dense/effect/cr2_hi | 0.03552 | 0.0355 | ok |
| verified | dense/effect/df | 3.93799 | 3.938 | ok |
| verified | dense/effect/p | 0.09751 | 0.09751 | ok |
| verified | dense/rest/est | -0.00681 | -0.0068 | ok |
| verified | dense/rest/cr2_lo | -0.0776 | -0.0776 | ok |
| verified | dense/rest/cr2_hi | 0.06397 | 0.064 | ok |
| verified | dense/rest/df | 3.76864 | 3.7686 | ok |
| verified | dense/rest/p | 0.7986 | 0.7986 | ok |
| verified | dense/lost | 2 | 2 | ok |
| verified | dense/gained | 0 | 0 | ok |
| verified | dense/score_drop_if_filtered | 0.00224 | 0.0022 | ok |
| verified | dense/score_drop_if_deleted | 0.004 | 0.004 | ok |
| verified | dense/within/est | -0.00885 | -0.0088 | ok |
| verified | dense/within/lo | -0.09738 | -0.0974 | ok |
| verified | dense/within/hi | 0.07969 | 0.0797 | ok |
| verified | dense/within/df | 3.50787 | 3.5079 | ok |
| verified | dense/repo_mix | 0.00203 | 0.002 | ok |
| verified | dense/rest_frame/named | 0.75969 | 0.7597 | ok |
| verified | dense/rest_frame/other | 0.79245 | 0.7925 | ok |
| verified | dense/rest_frame/est | -0.03276 | -0.0328 | ok |
| verified | dense/rest_frame/lo | -0.16623 | -0.1662 | ok |
| verified | dense/rest_frame/hi | 0.10071 | 0.1007 | ok |
| verified | dense/rest_frame/minus | 0.02595 | 0.026 | ok |
| verified | dense/equal/n | 10 | 10 | ok |
| verified | dense/equal/est | -0.06545 | -0.0655 | ok |
| verified | dense/equal/lo | -0.23277 | -0.2328 | ok |
| verified | dense/equal/hi | 0.10186 | 0.1019 | ok |
| verified | dense/equal/gap | -0.05731 | -0.0573 | ok |
| verified | dense/rest/repo_boot_lo | -0.07851 | -0.076 | ok |
| verified | dense/rest/repo_boot_hi | 0.03042 | 0.0302 | ok |
| verified | dense/rest/issue_boot_lo | -0.09242 | -0.0914 | ok |
| verified | dense/rest/issue_boot_hi | 0.07611 | 0.0724 | ok |
| verified | hybrid/n_named | 129 | 129 | ok |
| verified | hybrid/n_other | 371 | 371 | ok |
| verified | hybrid/repos | 12 | 12 | ok |
| verified | hybrid/all | 0.776 | 0.776 | ok |
| verified | hybrid/named | 0.86822 | 0.8682 | ok |
| verified | hybrid/other | 0.74394 | 0.7439 | ok |
| verified | hybrid/named_deleted | 0.83721 | 0.8372 | ok |
| verified | hybrid/gap/est | 0.12428 | 0.1243 | ok |
| verified | hybrid/gap/cr2_lo | 0.03928 | 0.0393 | ok |
| verified | hybrid/gap/cr2_hi | 0.20928 | 0.2093 | ok |
| verified | hybrid/gap/df | 3.76864 | 3.7686 | ok |
| verified | hybrid/gap/p | 0.016 | 0.016 | ok |
| verified | hybrid/effect/est | 0.03101 | 0.031 | ok |
| verified | hybrid/effect/cr2_lo | -0.00803 | -0.008 | ok |
| verified | hybrid/effect/cr2_hi | 0.07005 | 0.07 | ok |
| verified | hybrid/effect/df | 3.93799 | 3.938 | ok |
| verified | hybrid/effect/p | 0.09177 | 0.09177 | ok |
| verified | hybrid/rest/est | 0.09327 | 0.0933 | ok |
| verified | hybrid/rest/cr2_lo | 0.02095 | 0.021 | ok |
| verified | hybrid/rest/cr2_hi | 0.16559 | 0.1656 | ok |
| verified | hybrid/rest/df | 3.76864 | 3.7686 | ok |
| verified | hybrid/rest/p | 0.02374 | 0.02374 | ok |
| verified | hybrid/lost | 4 | 4 | ok |
| verified | hybrid/gained | 0 | 0 | ok |
| verified | hybrid/score_drop_if_filtered | 0.03206 | 0.0321 | ok |
| verified | hybrid/score_drop_if_deleted | 0.008 | 0.008 | ok |
| verified | hybrid/within/est | 0.07557 | 0.0756 | ok |
| verified | hybrid/within/lo | -0.00321 | -0.0032 | ok |
| verified | hybrid/within/hi | 0.15435 | 0.1543 | ok |
| verified | hybrid/within/df | 3.50787 | 3.5079 | ok |
| verified | hybrid/repo_mix | 0.01771 | 0.0177 | ok |
| verified | hybrid/rest_frame/named | 0.7907 | 0.7907 | ok |
| verified | hybrid/rest_frame/other | 0.74124 | 0.7412 | ok |
| verified | hybrid/rest_frame/est | 0.04946 | 0.0495 | ok |
| verified | hybrid/rest_frame/lo | -0.03578 | -0.0358 | ok |
| verified | hybrid/rest_frame/hi | 0.13469 | 0.1347 | ok |
| verified | hybrid/rest_frame/minus | 0.04382 | 0.0438 | ok |
| verified | hybrid/equal/n | 10 | 10 | ok |
| verified | hybrid/equal/est | 0.05995 | 0.06 | ok |
| verified | hybrid/equal/lo | -0.08705 | -0.087 | ok |
| verified | hybrid/equal/hi | 0.20695 | 0.2069 | ok |
| verified | hybrid/equal/gap | 0.11715 | 0.1171 | ok |
| verified | hybrid/rest/repo_boot_lo | 0.03528 | 0.0365 | ok |
| verified | hybrid/rest/repo_boot_hi | 0.15365 | 0.1547 | ok |
| verified | hybrid/rest/issue_boot_lo | 0.01408 | 0.0137 | ok |
| verified | hybrid/rest/issue_boot_hi | 0.16977 | 0.1691 | ok |
| verified | name_matcher/named_orig_acc5 | 0.85271 | 0.8527 | ok |
| verified | name_matcher/named_orig_any5 | 1.0 | 1.0 | ok |
| verified | name_matcher/named_name_deleted_acc5 | 0.0 | 0.0 | ok |
| verified | name_matcher/named_name_deleted_any5 | 0.0 | 0.0 | ok |
| verified | name_matcher/other_orig_acc5 | 0.0 | 0.0 | ok |
| verified | name_matcher/other_orig_any5 | 0.0 | 0.0 | ok |
| verified | name_matcher/other_name_deleted_acc5 | 0.0 | 0.0 | ok |
| verified | name_matcher/other_name_deleted_any5 | 0.0 | 0.0 | ok |
| verified | bm25_no_stem_or_gold_symbol_left/rest/repo_boot_hi | 0.56452 | 0.579 | DIFF |
| verified | dense_no_stem_or_gold_symbol_left/rest/repo_boot_hi | 0.3 | 0.3125 | DIFF |
| verified | hybrid_no_stem_or_gold_symbol_left/rest/repo_boot_hi | 0.44444 | 0.46 | DIFF |
| verified | bm25_vs_other_name_deleted/issues | 49 | 49 | ok |
| verified | bm25_vs_other_name_deleted/drop_name | 0.0 | 0.0 | ok |
| verified | bm25_vs_other_name_deleted/drop_name/boot_lo | 0.0 | 0.0 | ok |
| verified | bm25_vs_other_name_deleted/drop_name/boot_hi | 0.0 | 0.0 | ok |
| verified | bm25_vs_other_name_deleted/drop_control | -0.0449 | -0.0449 | ok |
| verified | bm25_vs_other_name_deleted/drop_control/boot_lo | -0.08169 | -0.0818 | ok |
| verified | bm25_vs_other_name_deleted/drop_control/boot_hi | 0.02857 | 0.0286 | ok |
| verified | bm25_vs_other_name_deleted/name_minus_control | 0.0449 | 0.0449 | ok |
| verified | bm25_vs_other_name_deleted/name_minus_control/boot_lo | -0.02857 | -0.0286 | ok |
| verified | bm25_vs_other_name_deleted/name_minus_control/boot_hi | 0.08169 | 0.0818 | ok |
| verified | bm25_vs_random_words_deleted/issues | 129 | 129 | ok |
| verified | bm25_vs_random_words_deleted/drop_name | 0.00775 | 0.0078 | ok |
| verified | bm25_vs_random_words_deleted/drop_name/boot_lo | 0.0 | 0.0 | ok |
| verified | bm25_vs_random_words_deleted/drop_name/boot_hi | 0.01442 | 0.0143 | ok |
| verified | bm25_vs_random_words_deleted/drop_control | 0.01085 | 0.0109 | ok |
| verified | bm25_vs_random_words_deleted/drop_control/boot_lo | -0.008 | -0.0078 | ok |
| verified | bm25_vs_random_words_deleted/drop_control/boot_hi | 0.03743 | 0.0384 | ok |
| verified | bm25_vs_random_words_deleted/name_minus_control | -0.0031 | -0.0031 | ok |
| verified | bm25_vs_random_words_deleted/name_minus_control/boot_lo | -0.03617 | -0.0369 | ok |
| verified | bm25_vs_random_words_deleted/name_minus_control/boot_hi | 0.01053 | 0.0108 | ok |
| verified | bm25_frame_lines_vs_other_lines/named/issues | 81 | 81 | ok |
| verified | bm25_frame_lines_vs_other_lines/named/frame | 0.12346 | 0.1235 | ok |
| verified | bm25_frame_lines_vs_other_lines/named/ctl | -0.0321 | -0.0321 | ok |
| verified | bm25_frame_lines_vs_other_lines/other/issues | 39 | 39 | ok |
| verified | bm25_frame_lines_vs_other_lines/other/frame | 0.0 | 0.0 | ok |
| verified | bm25_frame_lines_vs_other_lines/other/ctl | 0.01026 | 0.0103 | ok |
| verified | bm25_name_and_symbols/named | 0.67442 | 0.6744 | ok |
| verified | bm25_name_and_symbols/other | 0.531 | 0.531 | ok |
| verified | bm25_name_and_symbols/drop_named | 0.12403 | 0.124 | ok |
| verified | bm25_name_and_symbols/drop_other | 0.10512 | 0.1051 | ok |
| verified | bm25_name_and_symbols/gap_after | 0.14342 | 0.1434 | ok |
| verified | dense_vs_other_name_deleted/issues | 49 | 49 | ok |
| verified | dense_vs_other_name_deleted/drop_name | 0.04082 | 0.0408 | ok |
| verified | dense_vs_other_name_deleted/drop_name/boot_lo | 0.0 | 0.0 | ok |
| verified | dense_vs_other_name_deleted/drop_name/boot_hi | 0.09375 | 0.093 | ok |
| verified | dense_vs_other_name_deleted/drop_control | 0.0 | 0.0 | ok |
| verified | dense_vs_other_name_deleted/drop_control/boot_lo | 0.0 | 0.0 | ok |
| verified | dense_vs_other_name_deleted/drop_control/boot_hi | 0.0 | 0.0 | ok |
| verified | dense_vs_other_name_deleted/name_minus_control | 0.04082 | 0.0408 | ok |
| verified | dense_vs_other_name_deleted/name_minus_control/boot_lo | 0.0 | 0.0 | ok |
| verified | dense_vs_other_name_deleted/name_minus_control/boot_hi | 0.09375 | 0.093 | ok |
| verified | dense_vs_random_words_deleted/issues | 129 | 129 | ok |
| verified | dense_vs_random_words_deleted/drop_name | 0.0155 | 0.0155 | ok |
| verified | dense_vs_random_words_deleted/drop_name/boot_lo | 0.0 | 0.0 | ok |
| verified | dense_vs_random_words_deleted/drop_name/boot_hi | 0.03077 | 0.0308 | ok |
| verified | dense_vs_random_words_deleted/drop_control | 0.01085 | 0.0109 | ok |
| verified | dense_vs_random_words_deleted/drop_control/boot_lo | -0.01639 | -0.0164 | ok |
| verified | dense_vs_random_words_deleted/drop_control/boot_hi | 0.02176 | 0.0217 | ok |
| verified | dense_vs_random_words_deleted/name_minus_control | 0.00465 | 0.0047 | ok |
| verified | dense_vs_random_words_deleted/name_minus_control/boot_lo | -0.00678 | -0.0067 | ok |
| verified | dense_vs_random_words_deleted/name_minus_control/boot_hi | 0.02857 | 0.0286 | ok |
| verified | dense_frame_lines_vs_other_lines/named/issues | 81 | 81 | ok |
| verified | dense_frame_lines_vs_other_lines/named/frame | 0.02469 | 0.0247 | ok |
| verified | dense_frame_lines_vs_other_lines/named/ctl | 0.00988 | 0.0099 | ok |
| verified | dense_frame_lines_vs_other_lines/other/issues | 39 | 39 | ok |
| verified | dense_frame_lines_vs_other_lines/other/frame | -0.02564 | -0.0256 | ok |
| verified | dense_frame_lines_vs_other_lines/other/ctl | 0.02051 | 0.0205 | ok |
| verified | dense_name_and_symbols/named | 0.68992 | 0.6899 | ok |
| verified | dense_name_and_symbols/other | 0.66038 | 0.6604 | ok |
| verified | dense_name_and_symbols/drop_named | 0.10853 | 0.1085 | ok |
| verified | dense_name_and_symbols/drop_other | 0.12938 | 0.1294 | ok |
| verified | dense_name_and_symbols/gap_after | 0.02955 | 0.0295 | ok |
| gots | named | 135 | 135 | ok |
| gots | other | 176 | 176 | ok |
| gots | bm25/n_named | 135 | 135 | ok |
| gots | bm25/n_other | 176 | 176 | ok |
| gots | bm25/repos | 12 | 12 | ok |
| gots | bm25/all | 0.64952 | 0.6495 | ok |
| gots | bm25/named | 0.75556 | 0.7556 | ok |
| gots | bm25/other | 0.56818 | 0.5682 | ok |
| gots | bm25/named_deleted | 0.71852 | 0.7185 | ok |
| gots | bm25/gap/est | 0.18737 | 0.1874 | ok |
| gots | bm25/gap/cr2_lo | 0.04176 | 0.0418 | ok |
| gots | bm25/gap/cr2_hi | 0.33299 | 0.333 | ok |
| gots | bm25/gap/df | 9.57047 | 9.5705 | ok |
| gots | bm25/gap/p | 0.01697 | 0.01697 | ok |
| gots | bm25/effect/est | 0.03704 | 0.037 | ok |
| gots | bm25/effect/cr2_lo | -0.00546 | -0.0055 | ok |
| gots | bm25/effect/cr2_hi | 0.07954 | 0.0795 | ok |
| gots | bm25/effect/df | 8.62861 | 8.6286 | ok |
| gots | bm25/effect/p | 0.07987 | 0.07987 | ok |
| gots | bm25/rest/est | 0.15034 | 0.1503 | ok |
| gots | bm25/rest/cr2_lo | 0.01229 | 0.0123 | ok |
| gots | bm25/rest/cr2_hi | 0.28839 | 0.2884 | ok |
| gots | bm25/rest/df | 9.57047 | 9.5705 | ok |
| gots | bm25/rest/p | 0.03578 | 0.03578 | ok |
| gots | bm25/lost | 7 | 7 | ok |
| gots | bm25/gained | 2 | 2 | ok |
| gots | bm25/score_drop_if_filtered | 0.08134 | 0.0813 | ok |
| gots | bm25/score_drop_if_deleted | 0.01608 | 0.0161 | ok |
| gots | bm25/within/est | 0.13324 | 0.1332 | ok |
| gots | bm25/within/lo | -0.02884 | -0.0288 | ok |
| gots | bm25/within/hi | 0.29532 | 0.2953 | ok |
| gots | bm25/within/df | 9.49316 | 9.4932 | ok |
| gots | bm25/repo_mix | 0.0171 | 0.0171 | ok |
| gots | bm25/rest_frame/named | 0.7037 | 0.7037 | ok |
| gots | bm25/rest_frame/other | 0.56818 | 0.5682 | ok |
| gots | bm25/rest_frame/est | 0.13552 | 0.1355 | ok |
| gots | bm25/rest_frame/lo | -0.00029 | -0.0003 | ok |
| gots | bm25/rest_frame/hi | 0.27133 | 0.2713 | ok |
| gots | bm25/rest_frame/minus | 0.01481 | 0.0148 | ok |
| gots | bm25/equal/n | 11 | 11 | ok |
| gots | bm25/equal/est | 0.11704 | 0.117 | ok |
| gots | bm25/equal/lo | -0.0298 | -0.0298 | ok |
| gots | bm25/equal/hi | 0.26387 | 0.2639 | ok |
| gots | bm25/equal/gap | 0.15064 | 0.1506 | ok |
| gots | bm25/rest/repo_boot_lo | 0.03684 | 0.036 | ok |
| gots | bm25/rest/repo_boot_hi | 0.27038 | 0.2689 | ok |
| gots | bm25/rest/issue_boot_lo | 0.04735 | 0.0449 | ok |
| gots | bm25/rest/issue_boot_hi | 0.25384 | 0.2533 | ok |
| gots | dense/n_named | 135 | 135 | ok |
| gots | dense/n_other | 176 | 176 | ok |
| gots | dense/repos | 12 | 12 | ok |
| gots | dense/all | 0.58199 | 0.582 | ok |
| gots | dense/named | 0.71852 | 0.7185 | ok |
| gots | dense/other | 0.47727 | 0.4773 | ok |
| gots | dense/named_deleted | 0.7037 | 0.7037 | ok |
| gots | dense/gap/est | 0.24125 | 0.2412 | ok |
| gots | dense/gap/cr2_lo | 0.16677 | 0.1668 | ok |
| gots | dense/gap/cr2_hi | 0.31573 | 0.3157 | ok |
| gots | dense/gap/df | 9.57047 | 9.5705 | ok |
| gots | dense/gap/p | 3e-05 | 3e-05 | ok |
| gots | dense/effect/est | 0.01481 | 0.0148 | ok |
| gots | dense/effect/cr2_lo | -0.02762 | -0.0276 | ok |
| gots | dense/effect/cr2_hi | 0.05725 | 0.0573 | ok |
| gots | dense/effect/df | 8.62861 | 8.6286 | ok |
| gots | dense/effect/p | 0.44798 | 0.44798 | ok |
| gots | dense/rest/est | 0.22643 | 0.2264 | ok |
| gots | dense/rest/cr2_lo | 0.14089 | 0.1409 | ok |
| gots | dense/rest/cr2_hi | 0.31197 | 0.312 | ok |
| gots | dense/rest/df | 9.57047 | 9.5705 | ok |
| gots | dense/rest/p | 0.00017 | 0.00017 | ok |
| gots | dense/lost | 3 | 3 | ok |
| gots | dense/gained | 1 | 1 | ok |
| gots | dense/score_drop_if_filtered | 0.10472 | 0.1047 | ok |
| gots | dense/score_drop_if_deleted | 0.00643 | 0.0064 | ok |
| gots | dense/within/est | 0.22445 | 0.2245 | ok |
| gots | dense/within/lo | 0.14281 | 0.1428 | ok |
| gots | dense/within/hi | 0.30609 | 0.3061 | ok |
| gots | dense/within/df | 9.49316 | 9.4932 | ok |
| gots | dense/repo_mix | 0.00198 | 0.002 | ok |
| gots | dense/rest_frame/named | 0.7037 | 0.7037 | ok |
| gots | dense/rest_frame/other | 0.47727 | 0.4773 | ok |
| gots | dense/rest_frame/est | 0.22643 | 0.2264 | ok |
| gots | dense/rest_frame/lo | 0.14089 | 0.1409 | ok |
| gots | dense/rest_frame/hi | 0.31197 | 0.312 | ok |
| gots | dense/rest_frame/minus | 0.0 | 0.0 | ok |
| gots | dense/equal/n | 11 | 11 | ok |
| gots | dense/equal/est | 0.21506 | 0.2151 | ok |
| gots | dense/equal/lo | 0.12624 | 0.1262 | ok |
| gots | dense/equal/hi | 0.30387 | 0.3039 | ok |
| gots | dense/equal/gap | 0.23021 | 0.2302 | ok |
| gots | dense/rest/repo_boot_lo | 0.15529 | 0.1566 | ok |
| gots | dense/rest/repo_boot_hi | 0.3 | 0.3 | ok |
| gots | dense/rest/issue_boot_lo | 0.11776 | 0.12 | ok |
| gots | dense/rest/issue_boot_hi | 0.33288 | 0.3324 | ok |
| gots | hybrid/n_named | 135 | 135 | ok |
| gots | hybrid/n_other | 176 | 176 | ok |
| gots | hybrid/repos | 12 | 12 | ok |
| gots | hybrid/all | 0.67524 | 0.6752 | ok |
| gots | hybrid/named | 0.77778 | 0.7778 | ok |
| gots | hybrid/other | 0.59659 | 0.5966 | ok |
| gots | hybrid/named_deleted | 0.77037 | 0.7704 | ok |
| gots | hybrid/gap/est | 0.18119 | 0.1812 | ok |
| gots | hybrid/gap/cr2_lo | 0.07838 | 0.0784 | ok |
| gots | hybrid/gap/cr2_hi | 0.284 | 0.284 | ok |
| gots | hybrid/gap/df | 9.57047 | 9.5705 | ok |
| gots | hybrid/gap/p | 0.00297 | 0.00297 | ok |
| gots | hybrid/effect/est | 0.00741 | 0.0074 | ok |
| gots | hybrid/effect/cr2_lo | -0.02363 | -0.0236 | ok |
| gots | hybrid/effect/cr2_hi | 0.03845 | 0.0384 | ok |
| gots | hybrid/effect/df | 8.62861 | 8.6286 | ok |
| gots | hybrid/effect/p | 0.6006 | 0.6006 | ok |
| gots | hybrid/rest/est | 0.17378 | 0.1738 | ok |
| gots | hybrid/rest/cr2_lo | 0.08689 | 0.0869 | ok |
| gots | hybrid/rest/cr2_hi | 0.26067 | 0.2607 | ok |
| gots | hybrid/rest/df | 9.57047 | 9.5705 | ok |
| gots | hybrid/rest/p | 0.00131 | 0.00131 | ok |
| gots | hybrid/lost | 2 | 2 | ok |
| gots | hybrid/gained | 1 | 1 | ok |
| gots | hybrid/score_drop_if_filtered | 0.07865 | 0.0787 | ok |
| gots | hybrid/score_drop_if_deleted | 0.00322 | 0.0032 | ok |
| gots | hybrid/within/est | 0.17192 | 0.1719 | ok |
| gots | hybrid/within/lo | 0.05134 | 0.0513 | ok |
| gots | hybrid/within/hi | 0.2925 | 0.2925 | ok |
| gots | hybrid/within/df | 9.49316 | 9.4932 | ok |
| gots | hybrid/repo_mix | 0.00186 | 0.0019 | ok |
| gots | hybrid/rest_frame/named | 0.77037 | 0.7704 | ok |
| gots | hybrid/rest_frame/other | 0.59659 | 0.5966 | ok |
| gots | hybrid/rest_frame/est | 0.17378 | 0.1738 | ok |
| gots | hybrid/rest_frame/lo | 0.08689 | 0.0869 | ok |
| gots | hybrid/rest_frame/hi | 0.26067 | 0.2607 | ok |
| gots | hybrid/rest_frame/minus | 0.0 | 0.0 | ok |
| gots | hybrid/equal/n | 11 | 11 | ok |
| gots | hybrid/equal/est | 0.16192 | 0.1619 | ok |
| gots | hybrid/equal/lo | 0.04312 | 0.0431 | ok |
| gots | hybrid/equal/hi | 0.28071 | 0.2807 | ok |
| gots | hybrid/equal/gap | 0.17077 | 0.1708 | ok |
| gots | hybrid/rest/repo_boot_lo | 0.09176 | 0.0949 | ok |
| gots | hybrid/rest/repo_boot_hi | 0.24583 | 0.2469 | ok |
| gots | hybrid/rest/issue_boot_lo | 0.07374 | 0.0718 | ok |
| gots | hybrid/rest/issue_boot_hi | 0.27383 | 0.2763 | ok |
| gots | name_matcher/named_orig_acc5 | 0.85926 | 0.8593 | ok |
| gots | name_matcher/named_orig_any5 | 1.0 | 1.0 | ok |
| gots | name_matcher/named_name_deleted_acc5 | 0.0 | 0.0 | ok |
| gots | name_matcher/named_name_deleted_any5 | 0.0 | 0.0 | ok |
| gots | name_matcher/other_orig_acc5 | 0.0 | 0.0 | ok |
| gots | name_matcher/other_orig_any5 | 0.0 | 0.0 | ok |
| gots | name_matcher/other_name_deleted_acc5 | 0.0 | 0.0 | ok |
| gots | name_matcher/other_name_deleted_any5 | 0.0 | 0.0 | ok |
| gots | bm25_vs_other_name_deleted/issues | 28 | 28 | ok |
| gots | bm25_vs_other_name_deleted/drop_name | 0.03571 | 0.0357 | ok |
| gots | bm25_vs_other_name_deleted/drop_name/boot_lo | 0.0 | 0.0 | ok |
| gots | bm25_vs_other_name_deleted/drop_name/boot_hi | 0.125 | 0.1304 | ok |
| gots | bm25_vs_other_name_deleted/drop_control | 0.03571 | 0.0357 | ok |
| gots | bm25_vs_other_name_deleted/drop_control/boot_lo | 0.0 | 0.0 | ok |
| gots | bm25_vs_other_name_deleted/drop_control/boot_hi | 0.125 | 0.1304 | ok |
| gots | bm25_vs_other_name_deleted/name_minus_control | 0.0 | 0.0 | ok |
| gots | bm25_vs_other_name_deleted/name_minus_control/boot_lo | 0.0 | 0.0 | ok |
| gots | bm25_vs_other_name_deleted/name_minus_control/boot_hi | 0.0 | 0.0 | ok |
| gots | bm25_vs_random_words_deleted/issues | 135 | 135 | ok |
| gots | bm25_vs_random_words_deleted/drop_name | 0.03704 | 0.037 | ok |
| gots | bm25_vs_random_words_deleted/drop_name/boot_lo | 0.0 | 0.0 | ok |
| gots | bm25_vs_random_words_deleted/drop_name/boot_hi | 0.07438 | 0.0732 | ok |
| gots | bm25_vs_random_words_deleted/drop_control | 0.0163 | 0.0163 | ok |
| gots | bm25_vs_random_words_deleted/drop_control/boot_lo | 0.00345 | 0.0041 | ok |
| gots | bm25_vs_random_words_deleted/drop_control/boot_hi | 0.02946 | 0.029 | ok |
| gots | bm25_vs_random_words_deleted/name_minus_control | 0.02074 | 0.0207 | ok |
| gots | bm25_vs_random_words_deleted/name_minus_control/boot_lo | -0.00806 | -0.0085 | ok |
| gots | bm25_vs_random_words_deleted/name_minus_control/boot_hi | 0.04921 | 0.0491 | ok |
| gots | bm25_frame_lines_vs_other_lines/named/issues | 31 | 31 | ok |
| gots | bm25_frame_lines_vs_other_lines/named/frame | 0.03226 | 0.0323 | ok |
| gots | bm25_frame_lines_vs_other_lines/named/ctl | -0.0129 | -0.0129 | ok |
| gots | bm25_frame_lines_vs_other_lines/other/issues | 10 | 10 | ok |
| gots | bm25_frame_lines_vs_other_lines/other/frame | 0.0 | 0.0 | ok |
| gots | bm25_frame_lines_vs_other_lines/other/ctl | 0.0 | 0.0 | ok |
| gots | bm25_name_and_symbols/named | 0.67407 | 0.6741 | ok |
| gots | bm25_name_and_symbols/other | 0.52273 | 0.5227 | ok |
| gots | bm25_name_and_symbols/drop_named | 0.08148 | 0.0815 | ok |
| gots | bm25_name_and_symbols/drop_other | 0.04545 | 0.0455 | ok |
| gots | bm25_name_and_symbols/gap_after | 0.15135 | 0.1513 | ok |
| gots | dense_vs_other_name_deleted/issues | 28 | 28 | ok |
| gots | dense_vs_other_name_deleted/drop_name | 0.03571 | 0.0357 | ok |
| gots | dense_vs_other_name_deleted/drop_name/boot_lo | 0.0 | 0.0 | ok |
| gots | dense_vs_other_name_deleted/drop_name/boot_hi | 0.10714 | 0.1071 | ok |
| gots | dense_vs_other_name_deleted/drop_control | 0.0 | 0.0 | ok |
| gots | dense_vs_other_name_deleted/drop_control/boot_lo | 0.0 | 0.0 | ok |
| gots | dense_vs_other_name_deleted/drop_control/boot_hi | 0.0 | 0.0 | ok |
| gots | dense_vs_other_name_deleted/name_minus_control | 0.03571 | 0.0357 | ok |
| gots | dense_vs_other_name_deleted/name_minus_control/boot_lo | 0.0 | 0.0 | ok |
| gots | dense_vs_other_name_deleted/name_minus_control/boot_hi | 0.10714 | 0.1071 | ok |
| gots | dense_vs_random_words_deleted/issues | 135 | 135 | ok |
| gots | dense_vs_random_words_deleted/drop_name | 0.01481 | 0.0148 | ok |
| gots | dense_vs_random_words_deleted/drop_name/boot_lo | -0.01587 | -0.0175 | ok |
| gots | dense_vs_random_words_deleted/drop_name/boot_hi | 0.05369 | 0.0526 | ok |
| gots | dense_vs_random_words_deleted/drop_control | 0.00889 | 0.0089 | ok |
| gots | dense_vs_random_words_deleted/drop_control/boot_lo | -0.01 | -0.0098 | ok |
| gots | dense_vs_random_words_deleted/drop_control/boot_hi | 0.02679 | 0.027 | ok |
| gots | dense_vs_random_words_deleted/name_minus_control | 0.00593 | 0.0059 | ok |
| gots | dense_vs_random_words_deleted/name_minus_control/boot_lo | -0.025 | -0.0261 | ok |
| gots | dense_vs_random_words_deleted/name_minus_control/boot_hi | 0.04 | 0.0409 | ok |
| gots | dense_frame_lines_vs_other_lines/named/issues | 31 | 31 | ok |
| gots | dense_frame_lines_vs_other_lines/named/frame | 0.0 | 0.0 | ok |
| gots | dense_frame_lines_vs_other_lines/named/ctl | -0.03226 | -0.0323 | ok |
| gots | dense_frame_lines_vs_other_lines/other/issues | 10 | 10 | ok |
| gots | dense_frame_lines_vs_other_lines/other/frame | 0.0 | 0.0 | ok |
| gots | dense_frame_lines_vs_other_lines/other/ctl | 0.0 | 0.0 | ok |
| gots | dense_name_and_symbols/named | 0.59259 | 0.5926 | ok |
| gots | dense_name_and_symbols/other | 0.41477 | 0.4148 | ok |
| gots | dense_name_and_symbols/drop_named | 0.12593 | 0.1259 | ok |
| gots | dense_name_and_symbols/drop_other | 0.0625 | 0.0625 | ok |
| gots | dense_name_and_symbols/gap_after | 0.17782 | 0.1778 | ok |

Frame lines against control 4, difference with intervals (mine only, not in results.json):

| set | group | issues | drop, frame lines | drop, other lines | difference, CR2 | repository bootstrap |
|---|---|---|---|---|---|---|
| loc | bm25/lines/named | 96 | 0.0938 | 0.0000 | 0.0938 [0.0347, 0.1528] | [0.0426, 0.1539] |
| loc | bm25/lines/other | 26 | 0.0385 | 0.0231 | 0.0154 [-0.0071, 0.0379] | [0.0000, 0.0370] |
| verified | bm25/lines/named | 81 | 0.1235 | -0.0321 | 0.1556 [0.0902, 0.2209] | [0.1030, 0.2186] |
| verified | bm25/lines/other | 39 | 0.0000 | 0.0103 | -0.0103 [-0.2340, 0.2135] | [-0.0545, 0.1154] |
| verified | dense/lines/named | 81 | 0.0247 | 0.0099 | 0.0148 [-0.0469, 0.0766] | [-0.0126, 0.0576] |
| verified | dense/lines/other | 39 | -0.0256 | 0.0205 | -0.0462 [-0.2096, 0.1173] | [-0.0779, 0.0231] |
| gots | bm25/lines/named | 31 | 0.0323 | -0.0129 | 0.0452 [-0.0307, 0.1210] | [0.0000, 0.1250] |
| gots | bm25/lines/other | 10 | 0.0000 | 0.0000 | 0.0000 [0.0000, 0.0000] | [0.0000, 0.0000] |
| gots | dense/lines/named | 31 | 0.0000 | -0.0323 | 0.0323 [-0.0932, 0.1578] | [-0.0571, 0.1167] |
| gots | dense/lines/other | 10 | 0.0000 | 0.0000 | 0.0000 [0.0000, 0.0000] | [0.0000, 0.0000] |
