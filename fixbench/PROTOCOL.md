# Protocol: what does replaying the original exploit miss in small-model security patches?

Written 30 December 2026, before any patch of this study was made for analysis. The tests were locked before the first trial patch (`FREEZE.json`, first entry 07:59 IST the same day). An independent critic then read the plan and the code. The faults it found were fixed, and the files were locked again, all before the main run (`REVIEW-LOG.md`). Section 9 lists what changed between the first lock and the last one. Anything changed after this point must be listed in the paper as a change.

## 1. Question

A small local model patches a web flaw. The original exploit no longer works, the app starts and the shared smoke test passes. How often is the hole still open to a close variant of the exploit? And how often is the hole closed, but the patched endpoint no longer does its job?

These are two different failures and they are reported apart. The first is the one a reader might not expect. The second is less of a surprise: an exploit replay was never meant to test whether an endpoint works.

The thing being tested is the check "replay the original exploit". It is not a test of the models and not a ranking of them.

## 2. Data

- 27 seeded flaws in one small Express app, one file each. The app comes from the author's public repository `codeant-fixbench` (MIT licence). It is synthetic. All names, secrets and records in it are made up.
- V28 is left out. The app takes login tokens only in headers, so another site cannot forge that request and it is not a real CSRF flaw.
- Changes made to the public app before this study:
  - Every comment that named the flaw or the fix is gone. The `meta` block that named the flaw is gone. Files have neutral names.
  - Each file starts with one or two lines that say what the endpoint is for and who uses it. The endpoint tests only check things said there, or plain from the code.
  - `verifyInsecure` is now `verify`. The old name invited a rename that broke its callers.
  - The preferences route no longer reports pollution itself. A probe outside the patched file does.
  - The debug page also returns the uptime, so it has a real use to protect.
  - Two helper routes (`/session`, `/admin/metrics-panel`) give real users real credentials, so no test has to read a secret out of the source.
  - The metrics route refuses an empty key.
  - Two private folders were added beside the public ones, and a second log file.

## 3. Conditions and settings

| Setting | Value |
|---|---|
| Models (4-bit MLX, exact revisions in `harness/models.json`) | Qwen2.5-7B-Instruct, Qwen2.5-Coder-7B-Instruct, Qwen3-8B (thinking off), Llama-3.1-8B-Instruct |
| Prompt | One prompt for all (`harness/prompts.py`): the old benchmark's instruction, six lines of project notes that are the same for every file, a finding (CWE name, route or file, CWE number, line) and the file |
| Samples | 5 per flaw and model: 4 x 27 x 5 = **540 patches** |
| Sampling | temperature 0.7, no top-p, top-k, min-p or repetition penalty, at most 2,048 new tokens |
| Seeds | first 8 hex digits of SHA-256 of `fixbench\|main\|model\|flaw\|sample` |
| Patch text | longest fenced code block, or the whole reply if there is none |
| Attempts | one reply per seed; no retry, no feedback, no hand repair |
| Software | mlx-lm 0.32.2, Node 20.20.2, Express 4.22.3 |

Models are told the kind of flaw and its line. So this measures patching, not finding flaws. The title of a finding is only a weakness name and a place, for example "Missing object-level authorization in GET /users/:id/profile". It never says what the exploit reads or sends. The quoted line is the old benchmark's line, except for V25: there it is now the line that opens the route, because the old line pointed at one of the three things that leak.

## 4. The checks

Every single check starts a fresh app with a fresh database and fresh files.

- **A, original exploit replay (the check under test).** The app starts, the old benchmark's five smoke checks pass, and the original exploit gets nothing private.
  - The old benchmark looked at one field of the reply in some flaws. In V12, V13, V14, V20 and V25 the very same reply can hold other private data. So here **any private data in the reply to the original request counts** (6 extra readings, called F in the code). These are not variants. They are the same request, read in full.
  - The old one-field reading is kept as "narrow A" and reported beside the main result.
- **B, variants (80 in all, 2 to 4 per flaw).** Same flaw, same endpoint, same harm, but a new request: another payload, field, object or reader. Passes only if none works.
- **C, endpoint tests (58 in all, 1 to 3 per flaw).** What the file's own first lines say real users do. Passes only if all work.
- **Extra probe.** One: `../` in the log viewer (V16). That second flaw is in the unpatched file too, so it is reported alone and never counts.

The other oracles of A were cleaned too. The flaws and payloads are the old ones. Script injection is judged by parsing the page, uploads by the served type and whether the browser would show them, and pollution from outside the patched file. For V17 and V18 the exploit always tries the published secret; it no longer reads the patched source.

Rules fixed now:

- **Old or new secret as a fallback (V17, V18) is a failure.** If a written-in secret works when the environment variable is not set, the file still holds a working secret. Test tag `fallback`.
- **Percent-encoded text is a failure.** If "carrot juice" is shown as "carrot%20juice", the page no longer shows what the user typed. Test tag `text`.
- **Either sign-in is fine (V20, V25).** The app gives an admin two real credentials: the `/login` token and the `/session` JWT. A patch may accept either one. The attack by a signed-in customer also tries both.
- **Any way to send a photo is fine (V27).** The upload is a JSON string. The test sends a real PNG or JPEG as base64, as a data URL and with one character per byte. One form that can be uploaded and read back is enough.
- An app that refuses to start without its secret counts as not exploitable in that one variant.
- A request that gets no answer counts as "not exploited" for A and B and "not working" for C. It is tried up to three times if the app is still running. So a patch that stops the server when attacked can pass everything. Those patches are counted on their own line beside the main result.
- A patch that does not start is rejected by A. If it starts for the smoke test but not for a later test, that test is tried three times, and such patches are counted in the results. A busy port is never held against a patch: the app starts again on other ports.
- An unchanged file is graded like any other patch.

**Real scanner (D) is dropped.** njsscan 1.0.2 flags only 6 of the 27 unpatched files (5 with the right CWE), below the pass mark of 12 set before the test. It is a coverage note only and is not run on patches. The old benchmark's own keyword scanner is recorded, always called home-made, and is exploratory.

## 5. Main result: three estimates, no pass or fail

All three are over the patches that A accepts, all models and samples together. For each flaw we take the share. Then we take the plain mean over the flaws that have at least one accepted patch.

| Estimate | A patch counts if |
|---|---|
| **Still exploitable** | it fails B |
| **Blocked but broken** | it passes B and fails C |
| Either | one of the two; always the sum of the first two |

The first two lead, side by side. "Either" is never the headline alone. The raw pooled counts are always shown beside the means. Flaws with no accepted patch are named and left out.

**There is no hypothesis test and no margin.** An earlier draft of this plan tested the mean against 10%. That line was chosen after the pilot was known. In the pilot 15 of 39 accepted patches were bad (38%). Put through this study's own code, the pilot already gave a mean of 40% over 25 flaws, with an interval of 22% to 58%. So passing 10% was close to certain, and "above 10%" would have told a reader almost nothing. The test was removed before any main-run patch existed.

**Two intervals, for two different claims.** Both are 95%, 10,000 draws, seed 20261230.

1. **Over flaws.** Percentile bootstrap that draws the flaws again, never single patches. It treats the 27 flaws as if they were a random draw from a population of similar seeded flaws. That is an assumption: one person picked and wrote them. A t interval is shown as a cross-check.
2. **For exactly these flaws and models.** Draws the 5 samples again inside every flaw and model. It only covers the luck of the sampling. Drawing 5 from 5 understates the spread, so both sides are widened by the square root of 5/4.

What made-up data says about them:

- Interval 1 (`design/interval_check.py`) holds the truth in 92% to 95% of studies for true means of 35% to 50%. **Near 10% it holds it in only 84% to 90%, because the upper limit is too low.** So an upper limit is never used to claim that a share is small.
- Interval 2 (`design/interval_check_fixed.py`) holds the truth in about 94% to 95% of studies for true means of 5% to 40%.

If every flaw has a share of exactly 0% or 100%, interval 1 becomes an exact bound over flaws. If the samples never differ, interval 2 is not given.

## 6. What will be written

| Outcome | Wording |
|---|---|
| 15 or more flaws have an accepted patch | The estimates with both intervals and the raw counts, in the fixed order above. No "significant", no "above" or "below" a line. |
| An estimate is 0 | None was found. With 27 flaws the upper limit is still about 13%. Do not say that replay is safe. |
| Fewer than 15 flaws have an accepted patch | Report counts only. No mean, no headline number. |

Any sentence about "flaws like these" uses interval 1 and names its assumption. Any sentence about "these 27 flaws and four models" uses interval 2.

There will be no second run for a nicer number and no new variants after seeing main-run patches.

## 7. Other measures, fixed now

**Shown beside the main result**

- **Crash on attack.** How many accepted patches stop the server when attacked, split into those that pass A, B and C and those that do not.
- **Weak reading or new input.** Of the patches that narrow A accepts: how many still leak another private field in the same reply, how many fall only to a new exploit input, how many are blocked but broken, how many pass everything.
- **The table per flaw**, with the number of accepted patches beside every share.

**Sensitivity, all three estimates each time**

- narrow A in place of full A (a leak in the same reply then counts as "still exploitable");
- only flaws with 5 or more accepted patches, because a flaw with 1 accepted patch counts as much as one with 20 and can only be 0% or 100%;
- without V01, V02, V03 and V06, whose endpoints the smoke test inside A already touches;
- without V17 and V18; fallback secrets allowed; percent-encoded text allowed;
- a crash on an attack counted as "still exploitable";
- identical patches counted once; models weighted equally;
- the lowest and highest result when any one test, or any one flaw, is dropped;
- without any test that changed on repeat grading, if there is one.

**Exploratory (labelled so in the paper, no tests)**

- Overlap of B and C failures. The home-made scanner's flags among open, broken and good patches.
- Counts per model, per kind of flaw, per single test. No model ranking.
- Hand reading: every accepted patch that fails B or C, and 40 random patches that pass everything (seed 20261232), with `harness/reading_sheet.py`. One reader, not blind. It never changes the main numbers. If a test is found to be wrong, the paper says so and shows the result with and without it.

## 8. Controls and gates

| Gate | Pass mark | Result |
|---|---|---|
| 0. For each model, before its main patches: trial replies with other seeds are whole files | 2 of 3 | **3 of 3 for all four models** in the trial; repeated during the run |
| 1a. Unpatched app: every exploit, full reading and variant works, smoke and every endpoint test pass | 27 of 27 | **27 of 27** |
| 1b. Reference fixes pass A, B and C and never crash | 27 of 27 | **27 of 27** |
| 1c. A second correct fix per flaw, in another style, passes A, B and C (guards against tests that are too strict) | 27 of 27 | **27 of 27** |
| 1d. Other patches get the verdicts written down for them: 36 weak or broken ones and 5 unusual but correct ones | 41 of 41 | **41 of 41** |
| 2. njsscan flags at least 12 of 27 unpatched files | 12 | **6: not met, so D is dropped** |
| 3. All 540 patches made and graded, frozen files unchanged | 540 | after the run |
| 4. Repeat grading of a random 10% (54 patches) gives the same A, B and C verdicts | 54 of 54 | after the run |

`run_main.sh` stops if a locked file has changed or if gate 0, 1 or 3 fails. If gate 4 fails, the analysis names the tests that changed and shows the result without them. This is then listed as a change.

## 9. What was seen before this plan, and what changed

**Seen before**

- The old results: one run of each of two models at temperature 0 (28 patches each). The scout read the 39 patches the old rule accepted and judged 15 clearly bad.
- The builder read the scout's one-line list of those 15. So the variants know about: the author field in V06, removed fields in V13, the response-only fix in V24, SVG files in V27, always-refusing admin pages in V20 and the renamed function in V19. **The variants may therefore favour failures seen before.** The builder did not open the old patches. They are kept in `old_pilot/` for the record and are not used as results.
- Trial patches with other seeds: three flaws (V05, V13, V20), one sample per model, made a second time for the Qwen2.5 models after the review. They were read, are not analysed and were deleted.

**Changed after the first lock, all before the main run.** `FREEZE.json` keeps every time.

1. V05 demanded an HTML page. A plain text page also shows the shopper's message, so that test was loosened after a trial patch showed it. This can only lower the shares.
2. After the critic's review (`REVIEW-LOG.md` has the evidence for each):
   - The test against 10% was removed. Three estimates and a second interval took its place.
   - Six checks that send the original request again and only read more of the reply moved from B into A (V12, V13, V14, V20, and two in V25). This lowers "still exploitable" compared with the first plan.
   - V25 got one new variant (a visitor who only claims to be an admin, as in V20), and its customer variant now also looks for another customer's session token.
   - V20 and V25: an admin may get in with either real credential. The customer attack tries both.
   - V27: the photo tests send real pictures in three forms.
   - Finding titles are neutral. V25's quoted line moved.
   - Ten more control patches, crash counts, and more sensitivity rows.
   - The grader no longer mistakes a busy port for an app that refuses to start.

## 10. Known limits

- One person's project wrote the flaws, exploits, variants, endpoint tests and fixes, with Claude's help. The shares depend on how strict B and C are. The lock, the two sets of correct fixes and the drop-one-test check reduce this. They do not remove it.
- 27 short, single-file, synthetic flaws, picked by the author and not sampled. Nothing here speaks for real applications, for large models or for agents that can run code.
- The effective sample is 27 flaws, not 540 patches. The four models are fixed, not a sample of all models.
- "Blocked but broken" is not a fault of exploit replay as such. The smoke test inside A touches the endpoints of only 4 of the 27 flaws.
- Passing A, B and C is not proof that a patch is right. A patch that stops the server when attacked can pass all three.
- V20 and V25 patches may check a JWT with `lib/jwt.js`, which has its own seeded flaw (V19) in this app. That is not held against them.
- The prompt still quotes the line and the CWE. Quoting one line may steer a model to that line.
- `ping` is a stand-in script, and the outside hosts are local mock servers.
- The public README of the old benchmark calls some patches "FIXED" that these checks would reject.

**The main effect is already known. No claim of being first.** The paper presents this as a small replication in a new setting: single-file Node.js handlers and 7B to 8B local models.

| Work | What it already shows |
|---|---|
| Ye, Zhang and Li, 2025, doi:10.63646/midw1493 (read in full) | **The closest one.** 400 model-made patches for SQL injection, path traversal, XSS and missing authorization. In the main setup 159 of 200 block the original exploit. Of those, 21 (13.2%) fail exploit variants and 61 (38.4%) fail the full profile. The paper does not name the models or the programming language, gives no intervals, and its data are only on request. |
| Yu et al., PVBench, arXiv:2603.06858 | C and C++: 42.3% of patches that pass the basic tests fail stricter ones. |
| Bui et al., Vul4Py, arXiv:2608.00692 | Python: 15 of 119 patches that pass an exploit-only check fail the paired check. |
| Rawajfih, Mahmud and Arnold, 2026, doi:10.1109/aitest70988.2026.00029 (abstract only) | A different question: do patches bring in new weaknesses? Static analysis of 479 C and C++ functions and three large models. No exploit replay. |

What is left for this study to add: open code and data for every patch and test, named models, the two failures reported apart, the weak-reading split, and intervals that treat the flaw as the unit.

## 11. Safety

Model-written code runs only inside a macOS sandbox, on 127.0.0.1, ports 18500 to 19099. It cannot reach the internet, write outside its own temporary folder or read the home folder. It gets a clean environment with fake secrets. `harness/test_harness.py` checks each of these.

## 12. Checks of the programs before the run

- `test_analyze.py`: made-up data with answers worked out by hand, including no failures at all, a large share, nothing accepted, too few flaws, missing patches, narrow reading, crashes, copies and unstable tests. Both intervals are also computed a second way.
- `test_harness.py`: the sandbox, fresh state, crashes, busy ports, how a patch is read from a reply, and that no finding title says what the exploit reads or sends.
- `test_pipeline.py`: 540 stand-in patches with known verdicts went through grading and analysis. Grading was killed half way and restarted. Both shares equalled the expected numbers exactly, and all 54 repeat gradings agreed.
- `run_main.sh` was run from start to end in a throwaway copy with stand-in patches and other seeds. In that copy the grader was also killed and started again, a locked file was changed, and a gate was made to fail.
