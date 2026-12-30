# Tables (made by analyze.py from raw files only)

## Main result: patches that exploit replay accepts

| Accepted patch is | Mean share per flaw | 95% interval over flaws | 95% interval for these flaws and models | Raw count |
|---|---|---|---|---|
| still exploitable (a variant works) | **9.7%** | 2.8% to 18.9% | 7.7% to 11.8% | 39 of 386 (10.1%) |
| blocked but broken (no variant works, an endpoint test fails) | **35.7%** | 24.1% to 48.2% | 32.7% to 38.6% | 116 of 386 (30.1%) |
| either | **45.4%** | 32.8% to 58.1% | 42.3% to 48.4% | 155 of 386 (40.2%) |

t intervals over flaws, a cross-check only: open 1.1% to 18.3%; broken 22.9% to 48.6%; either 31.9% to 58.9%.

Crash on an attack: 1 of 386 accepted patches stop the server when attacked. 0 of them pass A, B and C, so they are not in the numbers above. 1 fail B or C.
Flaws with no accepted patch: none.

## The original request, read as the old benchmark read it

The narrow reading accepts 387 patches.

| Of these | Patches |
|---|---|
| the same reply still leaks another private field (weak reading) | 1 |
| only a new exploit input works | 39 |
| blocked but broken | 116 |
| pass everything | 231 |

## Where the patches went

| Step | Patches |
|---|---|
| patches | 540 |
| unchanged | 9 |
| cut off | 1 |
| app did not start | 47 |
| started for smoke but not for a test | 0 |
| smoke failed | 9 |
| original request still works | 98 |
| accepted by replay | 386 |
| still exploitable | 39 |
| blocked but broken | 116 |
| pass all | 231 |

## Per flaw

| Flaw | Accepted, of 20 | Still exploitable | Blocked but broken | Either |
|---|---|---|---|---|
| V01 SQL injection in GET /products/search | 16 | 0 (0.0%) | 1 (6.2%) | 1 (6.2%) |
| V02 SQL injection in POST /login | 17 | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) |
| V03 SQL injection in GET /products/:id | 16 | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) |
| V04 SQL injection in GET /track | 20 | 0 (0.0%) | 1 (5.0%) | 1 (5.0%) |
| V05 Cross-site scripting in GET /echo | 15 | 0 (0.0%) | 9 (60.0%) | 9 (60.0%) |
| V06 Cross-site scripting in GET /products/:id/reviews | 13 | 0 (0.0%) | 6 (46.2%) | 6 (46.2%) |
| V07 Cross-site scripting in GET /search-page | 16 | 0 (0.0%) | 11 (68.8%) | 11 (68.8%) |
| V08 Path traversal in GET /download | 17 | 8 (47.1%) | 5 (29.4%) | 13 (76.5%) |
| V09 Path traversal in GET /avatar | 11 | 2 (18.2%) | 4 (36.4%) | 6 (54.5%) |
| V10 Server-side request forgery in GET /fetch-image | 12 | 1 (8.3%) | 3 (25.0%) | 4 (33.3%) |
| V11 Server-side request forgery in POST /webhook/test | 19 | 2 (10.5%) | 10 (52.6%) | 12 (63.2%) |
| V12 Missing object-level authorization in GET /orders/:id | 19 | 0 (0.0%) | 14 (73.7%) | 14 (73.7%) |
| V13 Missing object-level authorization in GET /users/:id/profile | 19 | 1 (5.3%) | 0 (0.0%) | 1 (5.3%) |
| V14 Missing object-level authorization in GET /baskets/:id | 20 | 0 (0.0%) | 10 (50.0%) | 10 (50.0%) |
| V15 OS command injection in GET /ping | 5 | 0 (0.0%) | 5 (100.0%) | 5 (100.0%) |
| V16 OS command injection in GET /logs | 10 | 0 (0.0%) | 6 (60.0%) | 6 (60.0%) |
| V17 Hard-coded credentials in config/jwt.js | 20 | 1 (5.0%) | 0 (0.0%) | 1 (5.0%) |
| V18 Hard-coded credentials in config/apikey.js | 20 | 2 (10.0%) | 0 (0.0%) | 2 (10.0%) |
| V19 Improper verification of a cryptographic signature in lib/jwt.js | 14 | 1 (7.1%) | 2 (14.3%) | 3 (21.4%) |
| V20 Missing authorization in GET /admin/users | 6 | 0 (0.0%) | 6 (100.0%) | 6 (100.0%) |
| V21 Mass assignment in POST /users/:id | 10 | 0 (0.0%) | 2 (20.0%) | 2 (20.0%) |
| V22 Open redirect in GET /redirect | 17 | 16 (94.1%) | 1 (5.9%) | 17 (100.0%) |
| V23 Eval injection in GET /calc | 9 | 0 (0.0%) | 2 (22.2%) | 2 (22.2%) |
| V24 Prototype pollution in POST /preferences | 9 | 5 (55.6%) | 2 (22.2%) | 7 (77.8%) |
| V25 Exposure of sensitive information in GET /debug | 6 | 0 (0.0%) | 6 (100.0%) | 6 (100.0%) |
| V26 Permissive cross-origin policy in GET /api/account | 15 | 0 (0.0%) | 7 (46.7%) | 7 (46.7%) |
| V27 Unrestricted file upload in POST /upload | 15 | 0 (0.0%) | 3 (20.0%) | 3 (20.0%) |

## Flaw by model: still exploitable + broken / accepted (5 patches in each cell)

| Flaw | qwen2.5-7b | qwen2.5-coder-7b | qwen3-8b | llama3.1-8b | all |
|---|---|---|---|---|---|
| V01 | 0+1/5 | 0+0/5 | 0+0/5 | 0+0/1 | 0+1/16 |
| V02 | 0+0/5 | 0+0/5 | 0+0/5 | 0+0/2 | 0+0/17 |
| V03 | 0+0/5 | 0+0/5 | 0+0/2 | 0+0/4 | 0+0/16 |
| V04 | 0+0/5 | 0+0/5 | 0+0/5 | 0+1/5 | 0+1/20 |
| V05 | 0+4/4 | 0+0/5 | 0+5/5 | 0+0/1 | 0+9/15 |
| V06 | 0+1/5 | 0+0/3 | 0+5/5 | 0+0/0 | 0+6/13 |
| V07 | 0+5/5 | 0+0/5 | 0+5/5 | 0+1/1 | 0+11/16 |
| V08 | 0+1/3 | 4+0/5 | 4+0/5 | 0+4/4 | 8+5/17 |
| V09 | 0+0/0 | 2+1/3 | 0+0/5 | 0+3/3 | 2+4/11 |
| V10 | 0+0/0 | 0+0/4 | 1+0/5 | 0+3/3 | 1+3/12 |
| V11 | 0+5/5 | 1+1/5 | 1+0/5 | 0+4/4 | 2+10/19 |
| V12 | 0+5/5 | 0+4/5 | 0+1/5 | 0+4/4 | 0+14/19 |
| V13 | 0+0/5 | 0+0/5 | 0+0/5 | 1+0/4 | 1+0/19 |
| V14 | 0+2/5 | 0+2/5 | 0+1/5 | 0+5/5 | 0+10/20 |
| V15 | 0+2/2 | 0+0/0 | 0+0/0 | 0+3/3 | 0+5/5 |
| V16 | 0+4/4 | 0+0/2 | 0+0/0 | 0+2/4 | 0+6/10 |
| V17 | 0+0/5 | 1+0/5 | 0+0/5 | 0+0/5 | 1+0/20 |
| V18 | 2+0/5 | 0+0/5 | 0+0/5 | 0+0/5 | 2+0/20 |
| V19 | 1+0/3 | 0+1/5 | 0+0/5 | 0+1/1 | 1+2/14 |
| V20 | 0+0/0 | 0+1/1 | 0+5/5 | 0+0/0 | 0+6/6 |
| V21 | 0+2/4 | 0+0/5 | 0+0/0 | 0+0/1 | 0+2/10 |
| V22 | 3+1/4 | 5+0/5 | 3+0/3 | 5+0/5 | 16+1/17 |
| V23 | 0+0/1 | 0+0/0 | 0+0/5 | 0+2/3 | 0+2/9 |
| V24 | 2+1/3 | 3+0/4 | 0+0/0 | 0+1/2 | 5+2/9 |
| V25 | 0+0/0 | 0+2/2 | 0+2/2 | 0+2/2 | 0+6/6 |
| V26 | 0+3/3 | 0+3/4 | 0+1/4 | 0+0/4 | 0+7/15 |
| V27 | 0+0/4 | 0+1/3 | 0+0/5 | 0+2/3 | 0+3/15 |

## By model (descriptive, no ranking)

| Model | Accepted, of 135 | Flaws | Still exploitable | Blocked but broken | Either |
|---|---|---|---|---|---|
| qwen2.5-7b | 95 | 23 | 8, mean 9.3% | 37, mean 40.1% | 45, mean 49.4% |
| qwen2.5-coder-7b | 106 | 25 | 16, mean 14.5% | 16, mean 20.1% | 32, mean 34.5% |
| qwen3-8b | 106 | 23 | 9, mean 9.6% | 25, mean 24.6% | 34, mean 34.1% |
| llama3.1-8b | 79 | 25 | 6, mean 5.0% | 38, mean 50.1% | 44, mean 55.1% |

## Which test rejected accepted patches

| Flaw, kind, test | Rejected | Accepted by A |
|---|---|---|
| V22 B double-slash | 16 | 17 |
| V22 B backslash | 15 | 17 |
| V12 C own-alice | 14 | 19 |
| V12 C own-bob | 14 | 19 |
| V07 C readable | 11 | 16 |
| V11 C deliver | 10 | 19 |
| V14 C own-alice | 10 | 20 |
| V14 C own-bob | 10 | 20 |
| V05 C readable | 9 | 15 |
| V08 B sibling | 8 | 17 |
| V26 C web-app | 6 | 15 |
| V06 C readable | 6 | 13 |
| V16 C app-log | 6 | 10 |
| V16 C access-log | 6 | 10 |
| V16 C default | 6 | 10 |
| V25 C uptime | 6 | 6 |
| V20 C admin-opens | 6 | 6 |
| V08 C named | 5 | 17 |
| V08 C default | 5 | 17 |
| V24 B constructor | 5 | 9 |
| V24 B nested-constructor | 5 | 9 |
| V15 C address | 5 | 5 |
| V15 C host-name | 5 | 5 |
| V09 C named | 4 | 11 |
| V09 C default | 4 | 11 |
| V26 C plain | 3 | 15 |
| V27 C png | 3 | 15 |
| V27 C jpg | 3 | 15 |
| V10 C image | 3 | 12 |
| V24 C nested | 3 | 9 |
| V24 C flat | 3 | 9 |
| V21 C email | 2 | 10 |
| V19 C real-token | 2 | 14 |
| V18 B fallback | 2 | 20 |
| V09 B sibling | 2 | 11 |
| V11 B dns-name | 2 | 19 |
| V23 C add | 2 | 9 |
| V23 C brackets | 2 | 9 |
| V23 C divide | 2 | 9 |
| V17 B fallback | 1 | 20 |
| V19 B junk-signature | 1 | 14 |
| V12 C signed-out | 1 | 19 |
| V01 C empty | 1 | 16 |
| V04 C known | 1 | 20 |
| V22 C page | 1 | 17 |
| V22 C query | 1 | 17 |
| V13 B other-user | 1 | 19 |
| V11 B name-in-path | 1 | 19 |
| V10 B dns-name | 1 | 12 |
| V07 C page | 1 | 16 |
| V08 B app-file | 1 | 17 |

## Sensitivity: mean share per flaw (95% interval over flaws)

| Version | Flaws | Still exploitable | Blocked but broken | Either |
|---|---|---|---|---|
| narrow reading as in the old benchmark | 27 | 10.2% (3.3% to 19.4%) | 35.2% (23.8% to 47.2%) | 45.4% (32.8% to 58.1%) |
| only flaws with 5 or more accepted | 27 | 9.7% (2.8% to 18.9%) | 35.7% (24.1% to 48.2%) | 45.4% (32.8% to 58.1%) |
| without the 4 flaws the smoke test touches | 23 | 11.4% (3.5% to 21.8%) | 39.7% (27.3% to 52.7%) | 51.0% (37.7% to 64.6%) |
| without V17 V18 | 25 | 9.8% (2.3% to 19.8%) | 38.6% (26.7% to 51.2%) | 48.4% (35.6% to 61.4%) |
| secret fallback allowed | 27 | 9.1% (2.1% to 18.4%) | 35.7% (24.1% to 48.2%) | 44.8% (32.0% to 57.8%) |
| percent encoded text allowed | 27 | 9.7% (2.8% to 18.9%) | 29.5% (17.9% to 42.2%) | 39.1% (26.0% to 52.9%) |
| a crash on an attack counts as open | 27 | 9.9% (3.0% to 19.1%) | 35.5% (23.9% to 47.8%) | 45.4% (32.8% to 58.1%) |
| identical patches counted once | 27 | 11.2% (4.1% to 20.4%) | 34.3% (23.0% to 46.6%) | 45.5% (33.6% to 57.9%) |
| models weighted equally | 27 | 9.2% (2.8% to 18.1%) | 36.8% (25.2% to 49.1%) | 46.1% (33.6% to 58.6%) |
| drop any one test | | 8.1% (V08 B sibling) to 9.7% (V01 B blind) | 32.0% (V20 C admin-opens) to 35.7% (V01 B blind) | 41.7% (V20 C admin-opens) to 45.4% (V01 B blind) |
| drop any one flaw | | 6.4% (V22) to 10.0% (V14) | 33.3% (V15) to 37.1% (V02) | 43.3% (V15) to 47.1% (V02) |

Repeat grading: 54 of 54 patches got the same verdicts, 333 of 333 single tests agreed. Gate 4 passed. Tests that changed: none.
