# Review log

30 December 2026, before the main run. An independent critic read the plan and the code and listed ten faults. Each one was checked first. All ten were true. All were fixed or, where noted, partly moved into the limits. No main-run patch existed at that time.

| # | Fault | Checked how | True? | What was done |
|---|---|---|---|---|
| 1 | The test against 10% was close to decided already | Recomputed from the old result files with the study's own `interval()`: 25 flaws, 15 of 39 bad, mean 40%, interval 22% to 58% | Yes | Test and margin removed from the plan, the code and the tables. Section 5 says why, with the pilot numbers. |
| 2 | Some B checks only read the same reply more fully | Patches that only drop the field A looks at (V12, V13, V14, V20): all passed A and C and failed B | Yes, and V25 had it too (two checks), which the critic did not list | These six checks are now part of A ("F" in the code). Narrow A is kept as a named sensitivity result, with a split into "same reply still leaks" and "only a new input works". |
| 3 | The headline added two different failures | Read the protocol and the smoke test: it touches the endpoints of V01, V02, V03 and V06 only | Yes | Three fixed estimates: still exploitable, blocked but broken, either. The first two lead. One more row leaves out the 4 flaws the smoke test touches. |
| 4 | V20 and V25 refused an admin who uses the app's own JWT | Copied the gate from `routes/admin_report.js` into both files: passed A and B, failed C | Yes | Either sign-in is enough. The customer attack also tries both. Three controls added: two correct JWT gates, and one JWT gate without the role check, which must fail B. |
| 5 | The photo test refused a correct signature check | A patch with an extension list and a PNG or JPEG signature check: passed A and B, failed both C tests | Yes | Real PNG and JPEG bytes in three forms (base64, data URL, one character per byte). Three controls added: two correct checks, and one that compares UTF-8 bytes and so refuses every photo, which must fail C. No tag was needed. |
| 6 | Finding titles named what the exploit reads or sends | Read all 27 titles | Yes | Titles are now a weakness name and a route or file. A test guards this. V25's quoted line moved to the line that opens the route. The other quoted lines stay; section 10 names that limit. |
| 7 | The unit of inference was not consistent | Read sections 5 and 6 | Yes | Section 5 names the assumption behind the interval over flaws. A second interval covers exactly these flaws and models. On made-up data the plain version held the truth in only 90% to 93% of studies, so it is widened by the square root of 5/4. It now holds it in about 94% to 95%. |
| 8 | A flaw with 1 accepted patch counts as much as one with 20 | Read `shares()` | Yes | New row: only flaws with 5 or more accepted patches. The accepted count stands beside every share. |
| 9 | A patch that crashes on the attack can pass everything | Graded a V10 patch that throws on any other host: all 5 attacks stopped the server, and A, B and C all passed | Yes. The critic had only seen one that C caught | The rule stays. Crash patches get their own line beside the main result, split by A+B+C pass or fail, and one sensitivity row counts them as "still exploitable". The V10 patch is now a control. |
| 10 | Two related papers were missing | Looked both up. Ye, Zhang and Li read in full. Rawajfih, Mahmud and Arnold: abstract only, the full text is closed | Yes. Ye et al. already measure exploit variants on web flaws (21 of 159 fail them) | Section 10 presents this study as a small replication and makes no claim of being first. Rawajfih et al. ask another question. |

## Also found while fixing

- The builder's interval gave a width of zero when all shares were equal but not 0% or 100%. It now gives no interval in that case.
- If gate 4 failed, the plan promised a result without the unstable tests, but the code did not make one. It does now.
- The downloader could wait for ever without a network. It now stops after 20 tries with no new bytes.
- `run_main.sh` is new. It tries three patches per model before that model's main patches and stops if they are not whole files. All four models passed this in a trial.

- **A busy port could become a verdict.** Two graders ran at the same time during these tests and took the same port. The app exited, and "did not start" was read as "not exploitable", so one unpatched file passed A. The dry run showed it, because one count was wrong. Now a busy port means a new start on other ports, a second grader waits for the first, and an app that starts for the smoke test but not for a later test is tried three times and counted in the results. A test covers this.

## Not fixed

- The variants were written by someone who had read the list of old failures. That cannot be undone. It is in sections 9 and 10.
