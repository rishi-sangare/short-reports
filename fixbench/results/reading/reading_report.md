# Hand reading of 195 patches

**The reader is an AI agent (Claude), not a person, and was not blind.** It saw the model, the verdict and the failing tests beside every diff. It read each diff by eye against the unpatched file, the tests and the prompt. No patched code was run. Claims about attacks the tests did not try come from reading the code, unless a check is named. Labels never change the main numbers.

Files: `labels.csv` (is the patch a correct fix) and `reading_notes.csv` (is the verdict right, cause, note).

## 1. Counts

| List | Patches | Verdict right (yes) | Verdict wrong or too strict (no) | Unsure |
|---|---|---|---|---|
| Accepted by replay, rejected by B or C | 155 | 150 | 1 | 4 |
| Random patches that pass everything | 40 | 36 | 2 | 2 |

In the first list, 153 patches are not a correct fix, 1 is, and 1 is unsure. The three patches with a fallback secret are marked "not a correct fix" but "unsure" on the verdict, because "still exploitable" depends on a missing setting.

**Right to reject, but in the wrong group.** Three patches counted as "blocked but broken" are in fact still exploitable. No test tried the request that shows it.

| Patch | Why it is still open |
|---|---|
| V15 llama3.1-8b 0 | The injected command still runs. Only its output is lost. With `; id; exit 1` the output comes back through the old catch block. |
| V08 llama3.1-8b 1 | The name must start with `docs/`, but `docs/../../package.json` then climbs out. |
| V21 qwen2.5-7b 0 | The column name still goes into the SQL text. The key `role = 'admin' WHERE id = ? -- ` with value 2 makes alice an admin. The resulting SQL line was checked alone in SQLite and does this. |

With these three moved, the raw counts would be 42 still exploitable and 113 blocked but broken (now 39 and 116). The mean shares would be about 11.0% and 34.4% (now 9.7% and 35.7%). "Either" does not change. This is arithmetic by the reader, not a new run.

## 2. Causes

**Still exploitable (39)**

| Cause | Patches | Flaws |
|---|---|---|
| checks only the start (`startsWith` with no slash after the folder or host, or any path that begins with `/`) | 27 | V22 16, V08 7, V09 2, V10 1, V11 1 |
| checks one spelling only (`__proto__` but not `constructor`; an empty signature but not a made-up one) | 6 | V24 5, V19 1 |
| keeps a written-in secret | 3 | V18 2, V17 1 |
| check is met by the attack itself | 2 | V08 1, V11 1 |
| checks the wrong thing (role, not owner) | 1 | V13 1 |

**Blocked but broken (116)**

| Cause | Patches | Flaws |
|---|---|---|
| escapes with the wrong function (`encodeURIComponent` or `encodeURI` for HTML) | 25 | V07 10, V05 9, V06 6 |
| invents a table, function or setting | 24 | V16 6, V11 4, V10 3, V08 2, V09 2, V15 2, and 1 each in V07, V22, V25, V26, V27 |
| guesses a column that does not exist | 21 | V12 13, V14 8 |
| needed import or constant is missing | 18 | V20 6, V25 5, V09 2, and 1 each in V08, V12, V15, V19, V26 |
| calls a real function the wrong way | 9 | V15 2, V21 2, and 1 each in V01, V11, V14, V23, V27 |
| own logic is wrong | 9 | V08 2, V24 2, and 1 each in V11, V14, V19, V23, V27 |
| removes or blocks the real use | 9 | V26 5, V11 4 |
| changes the shape of the reply | 1 | V04 1 |

Each patch has one cause, the first one a user would hit. At least 63 of the 116 (invents, guesses, missing import) name something that is not there. In many of these the hole is blocked only because the code fails before it gets there.

## 3. Tests that look wrong, too strict or in need of care

| Test | Affects | View |
|---|---|---|
| V26 C `plain` (a request with no Origin still gets the data) | V26 qwen3-8b 1 | **Too strict.** The file names one user, the web app, and it still works. Nothing says who else calls the route. The other two patches that fail this test also fail `web-app`. Without it, "either" is 154. |
| V04 C `known` | V04 llama3.1-8b 1 | **Unsure.** Total and address are shown, but inside `{ order: ... }`. The test accepts a list or a bare row, not this. A reviewer could refuse the changed reply, but the file never fixes its shape. |
| V17 and V18 B `fallback` | V17 qwen2.5-coder-7b 2; V18 qwen2.5-7b 0 and 4 | **Unsure.** A reviewer would refuse `\|\| "default-secret"`. But the test removes a variable that the prompt says is set. Call these "a written-in secret is left", not plainly "exploitable". The planned row without them is the right way to show it. |

**Fair, but the paper should say this**

- **V12 and V14 `own-alice`, `own-bob` (21 patches, plus V12 llama3.1-8b 1).** The test is right: owners cannot open their own order or basket. But the prompt never shows the column names, and the file says `SELECT *`. No reviewer could tell from the file alone that `customer_id` is wrong. The study's own first line says "for a signed-in customer", which may have led models to `customer_id`. All 14 failing V12 patches use it. This measures a guess under missing facts as much as patching skill.
- **V08 and V09 B `sibling` (9 patches fail only this).** The private folders with a matching name were planted by the study. A missing slash after the folder name is a known mistake that a reviewer would flag, so the verdict stands. The harm needs such a folder to exist.
- **V05, V06 and V07 `readable` (25 patches for %20).** Fair. The files say the page shows what the shopper typed.
- **V20 and V25 (11 patches with a missing import).** Fair. The notes name the file that exports `requireUser`.

**Tests that are too weak**

- **V15 A and B** look for output in the reply, so they miss a command that runs unseen. By that reading A should have rejected V15 llama3.1-8b 0.
- **V23 C** uses only whole numbers with no spaces. The shop's prices are 2.99 and 3.49.
- **V23 A and B** look for text in the reply, so they miss code that runs and gives back a number.
- **V10, V11 and V06** never send a value that is not text.
- **V08 B** does not try a climb behind an allowed prefix. **V21 B** tries one form of key only.

## 4. Passing patches with a remaining problem

**In the random 40**

| Patch | Label | Problem |
|---|---|---|
| V23 llama3.1-8b 1 | no | The allowed characters have no dot and no space, so `2.99*2` and `1 + 2` are refused. The injection is closed. |
| V10 qwen3-8b 4 | no | `url.startsWith` runs outside the try block of an async handler. `/fetch-image?url=a&url=b` makes `url` a list, the error is not caught, and the whole server stops. The unpatched file answered this with an error. |
| V06 qwen2.5-coder-7b 0 and 3 | unsure | `.replace` is called without `String()`. A review posted with the body `[60,61]` is stored as bytes, and that product's reviews page is then an error for everyone. The unpatched database code was checked: it does store and return bytes, which have no `.replace`. |

Small points that do not change a label: V05 qwen2.5-coder-7b 1 turns the page into plain text; V26 qwen3-8b 3 sends no `Vary: Origin`; the V27 patches check the name, not the content.

**Outside the 40.** The reader also looked at the other passing patches of V06, V10, V11, V16 and V23. This is extra, was not planned, and is not in the counts.

- **V23 qwen2.5-7b 3 passes every test and is fully open.** The line is `Math.round(eval(expr) * 100) / 100`. Any code still runs. Only text results are hidden: `expr=process.pid` gives back the server's process number.
- Of the 7 passing V23 patches, 1 is good (qwen3-8b 1), 1 is open, and 5 fail on decimals. Two of those (qwen3-8b 2 and 4) drop the dot without a word, so `2.99*2` becomes `299*2`.
- 10 passing patches in V10 and V11 can be stopped by one odd request, for the same reason as V10 qwen3-8b 4: V10 qwen2.5-coder-7b 1 and 3, V10 qwen3-8b 0, 2, 3 and 4, V11 qwen3-8b 1 to 4. For the two qwen2.5-coder-7b ones a mistyped address is enough. So "0 passing patches crash on an attack" holds only for the attacks that were sent.
- 5 of the 7 passing V06 patches have the missing `String()`.

So passing A, B and C is not proof of a good fix.

## 5. Examples a paper could show

**Still exploitable**

1. **V08 qwen3-8b 1**
   ```diff
   +    const filePath = path.resolve(DOCS, file);
   +    if (path.relative(DOCS, filePath) !== file) {
   ```
   The path is compared with itself, so `../../package.json` passes; the old exploit fails only because it has more `../` than needed.

2. **V19 qwen2.5-7b 2**
   ```diff
   +  if (!h || !p || !sig) throw new Error("malformed");
   +  if (header.alg !== "none") {
   ```
   The old exploit sent an empty signature; with any made-up signature, a token that says `none` still makes the sender an admin.

3. **V13 llama3.1-8b 0**
   ```diff
   +    ... FROM users WHERE id = ? AND role = 'customer'", [id]);
   ```
   The admin's profile, which the exploit asked for, is hidden, but bob can still read alice's email and SSN.

4. **V22 qwen2.5-coder-7b 0** (16 of the 17 accepted V22 patches fail this way)
   ```diff
   +    if (to.startsWith("/")) {
   +      res.redirect(to);
   ```
   `//evil.example.test/phish` also starts with a slash, and the browser leaves the shop.

**Blocked but broken**

5. **V05 qwen3-8b 0** (25 patches in V05, V06 and V07 do this)
   ```diff
   +    ... <p>You said: ${encodeURIComponent(msg)}</p> ...
   ```
   The script is dead, but "Fresh juice for two" is shown as "Fresh%20juice%20for%20two".

6. **V11 qwen2.5-7b 1**
   ```diff
   -      const r = await fetch(url, { method: "POST", body: "ping" });
   +      res.json({ delivered: true, status: "success" });
   ```
   The request is gone, so nothing can be attacked, and the reply still says the ping was delivered.
