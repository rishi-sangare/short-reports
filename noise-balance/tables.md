Blocks used for C minus B: 15. For the split: 10. Left out: none. Crashes: 0.

## Primary: C minus B (accuracy points, all blocks)

| | Mean | 95% t interval | SD | p (t) | p (sign flip) | Blocks above 0 |
|---|---|---|---|---|---|---|
| C-B | +2.9 | +1.3 to +4.4 | 2.8 | 0.001 | 0.002 | 13/15 |

Judge selection inside classes cost accuracy in this setup.

Bootstrap 95%: articles only +1.8 to +3.9, blocks and articles +1.1 to +4.6.

## Key secondary: C minus B by what the judge does with the test article

| | Mean | 95% t interval | SD | p (t) | p (sign flip) | Blocks above 0 |
|---|---|---|---|---|---|---|
| judge does not return the label, 309 articles, B 47.4%, C 62.9% | +15.5 | +10.7 to +20.4 | 8.8 | 0.000 | 0.000 | 15/15 |
| judge returns the label, 691 articles, B 97.3%, C 94.4% | -2.8 | -3.7 to -1.9 | 1.6 | 0.000 | 0.000 | 1/15 |
| recall World | +4.3 | +2.8 to +5.8 | 2.7 | 0.000 | 0.000 | 15/15 |
| recall Sports | -0.3 | -0.9 to +0.4 | 1.1 | 0.371 | 0.424 | 4/15 |
| recall Business (named pair) | -5.0 | -7.1 to -2.9 | 3.9 | 0.000 | 0.000 | 0/15 |
| recall Sci/Tech (named pair) | +12.4 | +3.9 to +20.9 | 15.3 | 0.007 | 0.009 | 12/15 |

## Exploratory steps (blocks 0 to 9)

| | Mean | 95% t interval | SD | p (t) | p (sign flip) | Blocks above 0 |
|---|---|---|---|---|---|---|
| B-F leftover wrong labels | +3.7 | +1.9 to +5.5 | 2.5 | 0.001 | 0.006 | 9/10 |
| C-B judge selection inside classes, blocks 0 to 9 only | +3.3 | +1.0 to +5.5 | 3.1 | 0.010 | 0.014 | 9/10 |
| D-C skewed class counts | +2.1 | -0.7 to +4.8 | 3.8 | 0.120 | 0.104 | 8/10 |
| D-F total | +9.0 | +6.1 to +11.9 | 4.1 | 0.000 | 0.002 | 10/10 |
| (B-F) - (C-B) | +0.4 | -3.3 to +4.1 | 5.2 | 0.812 | 0.816 | 5/10 |
| (D-C) - (C-B) | -1.2 | -5.5 to +3.1 | 6.0 | 0.549 | 0.574 | 3/10 |
| (B-F) - (D-C) | +1.6 | -1.0 to +4.2 | 3.6 | 0.203 | 0.213 | 7/10 |

## Accuracy and recall (%, blocks 0 to 9)

| Set | Accuracy | SD | World | Sports | Business | Sci/Tech |
|---|---|---|---|---|---|---|
| F | 77.7 | 2.7 | 78.4 | 99.1 | 94.8 | 38.4 |
| B | 81.3 | 2.3 | 80.2 | 98.5 | 93.3 | 53.3 |
| C | 84.6 | 2.8 | 85.0 | 98.4 | 87.7 | 67.1 |
| D | 86.7 | 2.0 | 88.1 | 96.6 | 79.2 | 82.7 |

## Accuracy per block (%)

| Block | F | B | C | D | C-B |
|---|---|---|---|---|---|
| 0 | 78.3 | 84.3 | 85.6 | 86.8 | +1.3 |
| 1 | 79.9 | 85.0 | 86.4 | 82.5 | +1.4 |
| 2 | 76.7 | 82.0 | 84.3 | 87.9 | +2.3 |
| 3 | 73.1 | 77.1 | 85.3 | 88.6 | +8.2 |
| 4 | 77.2 | 81.0 | 84.8 | 84.9 | +3.8 |
| 5 | 77.4 | 80.6 | 83.0 | 88.2 | +2.4 |
| 6 | 79.3 | 80.6 | 86.6 | 86.8 | +6.0 |
| 7 | 81.3 | 79.4 | 85.0 | 84.6 | +5.6 |
| 8 | 79.7 | 82.7 | 87.4 | 88.6 | +4.7 |
| 9 | 73.7 | 80.5 | 77.4 | 87.7 | -3.1 |
| 10 |  | 83.7 | 86.8 |  | +3.1 |
| 11 |  | 83.7 | 86.5 |  | +2.8 |
| 12 |  | 81.8 | 82.7 |  | +0.9 |
| 13 |  | 81.5 | 85.7 |  | +4.2 |
| 14 |  | 83.7 | 82.9 |  | -0.8 |

## What the filter kept

| Block | Kept | World | Sports | Business | Sci/Tech | Wrong labels left | Correct dropped | Articles of C whose label the judge does not return |
|---|---|---|---|---|---|---|---|---|
| 0 | 908 | 166 | 301 | 346 | 95 | 67 (7.4%) | 359 | 17.6% |
| 1 | 926 | 183 | 294 | 355 | 94 | 67 (7.2%) | 341 | 14.8% |
| 2 | 894 | 166 | 300 | 339 | 89 | 54 (6.0%) | 360 | 16.7% |
| 3 | 928 | 162 | 312 | 384 | 70 | 88 (9.5%) | 360 | 14.1% |
| 4 | 898 | 167 | 294 | 348 | 89 | 67 (7.5%) | 369 | 15.8% |
| 5 | 905 | 180 | 305 | 322 | 98 | 56 (6.2%) | 351 | 17.3% |
| 6 | 878 | 159 | 304 | 326 | 89 | 59 (6.7%) | 381 | 17.8% |
| 7 | 878 | 170 | 299 | 335 | 74 | 64 (7.3%) | 386 | 17.0% |
| 8 | 912 | 162 | 306 | 344 | 100 | 56 (6.1%) | 344 | 18.0% |
| 9 | 922 | 184 | 310 | 331 | 97 | 71 (7.7%) | 349 | 17.2% |
| 10 | 900 | 181 | 300 | 322 | 97 | 54 (6.0%) | 354 | 17.4% |
| 11 | 889 | 165 | 301 | 341 | 82 | 59 (6.6%) | 370 | 16.3% |
| 12 | 910 | 171 | 319 | 339 | 81 | 65 (7.1%) | 355 | 16.0% |
| 13 | 891 | 178 | 299 | 323 | 91 | 49 (5.5%) | 358 | 16.4% |
| 14 | 902 | 194 | 287 | 349 | 72 | 56 (6.2%) | 354 | 16.5% |
| predicted | 883 | 159 | 297 | 338 | 88 | | | |

## When the judge does not return the label: another class or an unreadable answer

| Articles | Class | Number | Another class | Unreadable |
|---|---|---|---|---|
| all training articles | World | 7500 | 1938 | 1218 |
| all training articles | Sports | 7500 | 95 | 23 |
| all training articles | Business | 7500 | 140 | 94 |
| all training articles | Sci/Tech | 7500 | 4953 | 459 |
| correctly labelled, dropped by the filter | World | 4480 | 1172 | 733 |
| correctly labelled, dropped by the filter | Sports | 4535 | 53 | 10 |
| correctly labelled, dropped by the filter | Business | 4450 | 82 | 60 |
| correctly labelled, dropped by the filter | Sci/Tech | 4535 | 3005 | 276 |
| in C | World | 2588 | 676 | 410 |
| in C | Sports | 4531 | 49 | 13 |
| in C | Business | 5104 | 103 | 59 |
| in C | Sci/Tech | 1318 | 869 | 68 |
| test articles | World | 250 | 65 | 41 |
| test articles | Sports | 250 | 3 | 0 |
| test articles | Business | 250 | 9 | 6 |
| test articles | Sci/Tech | 250 | 166 | 19 |
