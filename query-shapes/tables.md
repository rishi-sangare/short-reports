## Primary comparison

40 examples per operator, 9 unseen frames, exact match in percent.

| | Spread over 4 frames | One frame | Difference | 95% interval | At floor or ceiling |
|---|---|---|---|---|---|
| All operators (270 items, 8 seeds) | 23.7 | 12.4 | 11.3 | 2.4 to 20.2 | no |
| or | 3.9 | 1.2 | 2.6 | -1.5 to 6.8 | floor |
| no tests | 60.7 | 35.8 | 24.9 | -4.4 to 54.2 | no |
| language | 6.4 | 0.0 | 6.4 | 1.3 to 11.5 | no |

Verdict by the fixed rule: spread_better. Difference for 'or' alone: 2.6 (-1.5 to 6.8). p = 0.02418. Sign-flip p, not used by the rule: 0.0625. Seed differences: 16.3, 14.4, 4.8, 24.4, 11.8, -6.7, -6.7, 31.9.

The operator clause alone moves the same way, with its interval also clear of zero.

## Operator clause right, whatever the other clauses say (secondary)

| | Spread | One frame | Difference | 95% interval |
|---|---|---|---|---|
| All operators | 47.5 | 17.2 | 30.3 | 19.6 to 40.9 |
| or | 5.8 | 5.8 | 0.0 | -4.8 to 4.8 |
| no tests | 78.6 | 43.6 | 35.0 | 3.0 to 67.0 |
| language | 58.1 | 2.2 | 55.8 | 36.9 to 74.8 |

## Kinds of answer on unseen frames, 8 seeds x 90 items per row (secondary)

| Arm | Operator | all right | operator right, another clause wrong | operator wrong, rest right | both wrong |
|---|---|---|---|---|---|
| Spread | or | 28 | 14 | 440 | 238 |
| Spread | no tests | 437 | 129 | 133 | 21 |
| Spread | language | 46 | 372 | 100 | 202 |
| One frame | or | 9 | 33 | 400 | 278 |
| One frame | no tests | 258 | 56 | 375 | 31 |
| One frame | language | 0 | 16 | 199 | 505 |

## One-frame arm: 4 frame combinations, 2 runs each (exploratory)

All three operators are repaired in the same run, so no row says anything about one frame alone.

| Frames for or, no tests, language | Seeds | All | or | no tests | language |
|---|---|---|---|---|---|
| or_dir_repo, nt_term_repo, la_err | 0, 4 | 10.4, 8.5 | 0.0, 7.8 | 31.1, 17.8 | 0.0, 0.0 |
| or_repo, nt_sym_repo, la_term_dir | 1, 5 | 10.0, 29.6 | 2.2, 0.0 | 27.8, 88.9 | 0.0, 0.0 |
| or_file_repo, nt_term_dir_repo, la_sym | 2, 6 | 29.3, 11.1 | 0.0, 0.0 | 87.8, 33.3 | 0.0, 0.0 |
| or_bare, nt_err, la_term | 3, 7 | 0.0, 0.0 | 0.0, 0.0 | 0.0, 0.0 | 0.0, 0.0 |

## Unseen frames at 40 examples (exploratory)

| Frame | Spread | One frame | Spread, operator clause right | One frame, operator clause right |
|---|---|---|---|---|
| or_U_symsym_repo | 0.0 | 0.0 | 0.0 | 0.0 |
| or_U_three_repo | 11.7 | 3.8 | 17.5 | 17.5 |
| or_U_symsym_dir_repo | 0.0 | 0.0 | 0.0 | 0.0 |
| nt_U_sym_dir_repo | 75.8 | 35.8 | 79.2 | 37.5 |
| nt_U_gomethod_repo | 68.8 | 22.5 | 77.1 | 27.5 |
| nt_U_err_repo | 37.5 | 49.2 | 79.6 | 65.8 |
| la_U_fname | 2.9 | 0.0 | 62.5 | 4.6 |
| la_U_gomethod | 13.3 | 0.0 | 60.0 | 0.0 |
| la_U_err_repo | 2.9 | 0.0 | 51.7 | 2.1 |

## Repair examples mixed into a fixed-length run, unseen frames (exploratory)

| Arm and dose | Seeds | All | or | no tests | language | Old shapes | Each seed |
|---|---|---|---|---|---|---|---|
| zero-0 | 4 | 0.0 | 0.0 | 0.0 | 0.0 | 93.9 | 0.0, 0.0, 0.0, 0.0 |
| one-12 | 2 | 0.6 | 0.6 | 1.1 | 0.0 | 88.9 | 0.7, 0.4 |
| spread-12 | 2 | 0.6 | 1.7 | 0.0 | 0.0 | 91.1 | 0.0, 1.1 |
| one-40 | 8 | 12.4 | 1.2 | 35.8 | 0.0 | 92.9 | 10.4, 10.0, 29.3, 0.0, 8.5, 29.6, 11.1, 0.0 |
| spread-40 | 8 | 23.7 | 3.9 | 60.7 | 6.4 | 94.2 | 26.7, 24.4, 34.1, 24.4, 20.4, 23.0, 4.4, 31.9 |
| one-160 | 2 | 30.9 | 1.1 | 91.7 | 0.0 | 93.3 | 31.1, 30.7 |
| spread-160 | 2 | 30.6 | 4.4 | 73.9 | 13.3 | 95.6 | 34.8, 26.3 |

## Every run and baseline (exploratory)

| Run | Unseen exact | Unseen same files | Old shapes | Wrong | of which valid with operator missing | Overuse: or, no tests, language | Repair slots: or, no tests, language |
|---|---|---|---|---|---|---|---|
| base-1.5b-8shot | 43/270 | 90 | 17/90 | 227 | 86 | 1/350, 2/350, 2/350 |  |
| base-7b-8shot | 102/270 | 150 | 45/90 | 168 | 12 | 0/350, 5/350, 13/350 |  |
| one-d12-s0 | 2/270 | 102 | 82/90 | 268 | 252 | 0/350, 0/350, 0/350 | 15, 14, 15 |
| one-d12-s1 | 1/270 | 94 | 78/90 | 269 | 218 | 1/350, 0/350, 16/350 | 15, 15, 15 |
| one-d160-s0 | 84/270 | 124 | 84/90 | 186 | 41 | 0/350, 0/350, 0/350 | 162, 160, 162 |
| one-d160-s1 | 83/270 | 158 | 84/90 | 187 | 64 | 2/350, 0/350, 0/350 | 163, 161, 160 |
| one-d40-s0 | 28/270 | 120 | 82/90 | 242 | 211 | 0/350, 0/350, 0/350 | 53, 41, 51 |
| one-d40-s1 | 27/270 | 134 | 84/90 | 243 | 189 | 0/350, 0/350, 0/350 | 46, 49, 45 |
| one-d40-s2 | 79/270 | 127 | 84/90 | 191 | 135 | 0/350, 0/350, 0/350 | 50, 52, 49 |
| one-d40-s3 | 0/270 | 137 | 86/90 | 270 | 182 | 0/350, 0/350, 0/350 | 47, 46, 46 |
| one-d40-s4 | 23/270 | 118 | 84/90 | 247 | 187 | 0/350, 2/350, 0/350 | 49, 52, 53 |
| one-d40-s5 | 80/270 | 125 | 84/90 | 190 | 137 | 0/350, 0/350, 0/350 | 50, 48, 55 |
| one-d40-s6 | 30/270 | 123 | 82/90 | 240 | 147 | 2/350, 0/350, 0/350 | 49, 46, 45 |
| one-d40-s7 | 0/270 | 114 | 83/90 | 270 | 222 | 0/350, 0/350, 0/350 | 47, 49, 47 |
| spread-d12-s0 | 0/270 | 115 | 81/90 | 270 | 241 | 0/350, 1/350, 1/350 | 15, 14, 15 |
| spread-d12-s1 | 3/270 | 135 | 83/90 | 267 | 201 | 0/350, 0/350, 2/350 | 15, 15, 15 |
| spread-d160-s0 | 94/270 | 153 | 87/90 | 176 | 71 | 0/350, 0/350, 0/350 | 162, 160, 162 |
| spread-d160-s1 | 71/270 | 156 | 85/90 | 199 | 78 | 0/350, 1/350, 1/350 | 163, 161, 160 |
| spread-d40-s0 | 72/270 | 169 | 88/90 | 198 | 52 | 0/350, 1/350, 0/350 | 53, 41, 51 |
| spread-d40-s1 | 66/270 | 141 | 84/90 | 204 | 79 | 0/350, 3/350, 1/350 | 46, 49, 45 |
| spread-d40-s2 | 92/270 | 139 | 86/90 | 178 | 66 | 0/350, 3/350, 0/350 | 50, 52, 49 |
| spread-d40-s3 | 66/270 | 137 | 88/90 | 204 | 61 | 0/350, 1/350, 0/350 | 47, 46, 46 |
| spread-d40-s4 | 55/270 | 136 | 84/90 | 215 | 135 | 0/350, 0/350, 1/350 | 49, 52, 53 |
| spread-d40-s5 | 62/270 | 130 | 78/90 | 208 | 83 | 1/350, 0/350, 12/350 | 50, 48, 55 |
| spread-d40-s6 | 12/270 | 133 | 84/90 | 258 | 202 | 4/350, 0/350, 2/350 | 49, 46, 45 |
| spread-d40-s7 | 86/270 | 161 | 86/90 | 184 | 43 | 0/350, 0/350, 1/350 | 47, 49, 47 |
| zero-d0-s0 | 0/270 | 110 | 86/90 | 270 | 264 | 0/350, 0/350, 0/350 | 0, 0, 0 |
| zero-d0-s1 | 0/270 | 108 | 82/90 | 270 | 251 | 0/350, 0/350, 0/350 | 0, 0, 0 |
| zero-d0-s2 | 0/270 | 116 | 85/90 | 270 | 268 | 0/350, 0/350, 0/350 | 0, 0, 0 |
| zero-d0-s3 | 0/270 | 114 | 85/90 | 270 | 260 | 0/350, 0/350, 0/350 | 0, 0, 0 |

## Unseen test items where dropping the operator leaves the file set unchanged

- or: 8 of 90
- no tests: 81 of 90
- language: 90 of 90

## Gates

```
{
 "gate1_old_shapes": {
  "k": 86,
  "n": 90,
  "p": 0.9556,
  "pass_mark": 0.8,
  "passed": true
 },
 "gate2_operator_unknown": {
  "or": {
   "operator_clause_right": 0.0,
   "exact": 0.0,
   "pass_mark": 0.3,
   "passed": true
  },
  "notest": {
   "operator_clause_right": 0.0,
   "exact": 0.0,
   "pass_mark": 0.3,
   "passed": true
  },
  "lang": {
   "operator_clause_right": 0.0,
   "exact": 0.0,
   "pass_mark": 0.3,
   "passed": true
  }
 },
 "gate3_old_shapes_kept": {
  "one-12": {
   "change": -0.05,
   "passed": true
  },
  "spread-12": {
   "change": -0.0278,
   "passed": true
  },
  "one-40": {
   "change": -0.0097,
   "passed": true
  },
  "spread-40": {
   "change": 0.0028,
   "passed": true
  },
  "one-160": {
   "change": -0.0056,
   "passed": true
  },
  "spread-160": {
   "change": 0.0167,
   "passed": true
  }
 }
}
```
