import csv, json
from lib import ROOT
rows = list(csv.reader(open(f'{ROOT}/recheck/compare.tsv'), delimiter='\t'))[1:]
M = {s: json.load(open(f'{ROOT}/recheck/mine_{s}.json')) for s in ('loc', 'verified', 'gots')}
c = lambda x: '%.4f [%.4f, %.4f]' % (x['est'], x['lo'], x['hi'])
L = ["""# Independent recheck

30 December 2026. Own code in this folder, nothing imported from `src/`. CPU only. My numbers were saved (`mine_*.json`, 10:30:32) before `results/`, `logs/`, `src/analyze.py` and `src/stats.py` were opened.

## Verdict

**The numbers are confirmed.** 4,545 values compared, 4,542 agree. The other 3 are bootstrap ends on one very small subset (cause below). No bug found that changes the reading.

Row of PROTOCOL.md section 7 that applies: **"Covers 0"**. It was not shown that the two methods differ. The "these repositories only" sentence also applies, because the issue bootstrap excludes 0 and CR2 does not.

## Headline from my own code (BM25, Acc@5, CR2)

| set | gap | effect | rest | rest after frame_deleted |
|---|---|---|---|---|"""]
for s in ('loc', 'verified', 'gots'):
    o = M[s]['systems']['bm25/acc5']; L.append(f"| {s} | {c(o['gap'])} | {c(o['effect'])} | {c(o['rest'])} | {c(o['rest_frame'])} |")
L.append("""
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
""")
L += ['| set | quantity | mine | theirs | |', '|---|---|---|---|---|']
for r in rows:
    a = r[1].split('/')[0]
    if (a in ('bm25', 'dense', 'hybrid', 'named', 'other', 'name_matcher') or '_vs_' in a or a.endswith('name_and_symbols') or r[4] != 'ok'): L.append('| '+' | '.join(r)+' |')
L += ['', 'Frame lines against control 4, difference with intervals (mine only, not in results.json):', '', '| set | group | issues | drop, frame lines | drop, other lines | difference, CR2 | repository bootstrap |', '|---|---|---|---|---|---|---|']
for s in M:
    for k, v in M[s]['controls'].items():
        if '/lines/' in k: L.append(f"| {s} | {k} | {v['n']} | {v['drop_frame']:.4f} | {v['drop_control']:.4f} | {c(v['cr2'])} | [{v['repo_boot'][0]:.4f}, {v['repo_boot'][1]:.4f}] |")
open(f'{ROOT}/recheck/REPORT.md', 'w').write('\n'.join(L)+'\n'); print(len(L))
