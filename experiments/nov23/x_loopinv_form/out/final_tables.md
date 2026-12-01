## Readings B and B2

Sample: 300 of 1161 distinct pairs that reading A rejects at k=1 (UAutomizer: {'wrong': 292, 'no answer': 3, 'proved': 5}), plus 100 of 920 UAutomizer-proved pairs.

- B baseline (219 programs, no candidate): {'REJECT': 28, 'ACCEPT': 155, 'TIMEOUT': 36}; time 219 runs, median 1.23 s, mean 7.39 s, 90th pct 30.08 s, total 0.45 h
- B, A-rejected@1 sample: {'TIMEOUT': 56, 'ACCEPT': 189, 'REJECT': 55}; both this run and the no-candidate run answered on 244, same verdict on 244 of 244
- B, proved sample: {'ACCEPT': 75, 'TIMEOUT': 16, 'REJECT': 9}; both this run and the no-candidate run answered on 84, same verdict on 84 of 84
- B: UAutomizer-wrong pairs in the A-rejected sample accepted: 187 of 292
- B time per check: 400 runs, median 1.73 s, mean 8.07 s, 90th pct 30.11 s, total 0.90 h

- B2 baseline (219 programs, no candidate): {'UNKNOWN': 55, 'REJECT': 26, 'TIMEOUT': 45, 'ACCEPT': 93}; time 219 runs, median 2.07 s, mean 8.35 s, 90th pct 30.07 s, total 0.51 h
- B2, A-rejected@1 sample: {'TIMEOUT': 51, 'ACCEPT': 120, 'REJECT': 57, 'UNKNOWN': 72}; both this run and the no-candidate run answered on 167, same verdict on 167 of 167
- B2, proved sample: {'UNKNOWN': 24, 'ACCEPT': 55, 'TIMEOUT': 10, 'REJECT': 11}; both this run and the no-candidate run answered on 65, same verdict on 65 of 65
- B2: UAutomizer-wrong pairs in the A-rejected sample accepted: 119 of 292
- B2 time per check: 400 runs, median 1.26 s, mean 6.79 s, 90th pct 30.04 s, total 0.75 h

## Readings with the loop-invariant flags


### C: --loop-invariant-check (no --unwind); stopped at 2190 of 2846

Ran 2190 of 2846 distinct pairs. Raw verdicts: {'REJECT': 952, 'ACCEPT': 66, 'ERROR': 22, 'TIMEOUT': 1150}. Time per check: 2190 runs, median 30.01 s, mean 16.11 s, 90th pct 30.09 s, total 9.80 h.

| outcome | wrong: distinct | wrong: samples | proved: distinct | proved: samples | no answer: distinct | no answer: samples |
|---|---|---|---|---|---|---|
| accepted | 0/1713 | 0/2016 | 62/920 | 122/1628 | 4/213 | 5/291 |
| no answer: ERROR | 0/1713 | 0/2016 | 0/920 | 0/1628 | 22/213 | 26/291 |
| no answer: TIMEOUT | 637/1713 | 773/2016 | 429/920 | 837/1628 | 84/213 | 128/291 |
| rejected: base case, marked loop | 452/1713 | 494/2016 | 15/920 | 18/1628 | 2/213 | 2/291 |
| rejected: inductive step, marked loop | 174/1713 | 203/2016 | 76/920 | 104/1628 | 16/213 | 18/291 |
| rejected: program assertion (base and step passed) | 0/1713 | 0/2016 | 12/920 | 21/1628 | 0/213 | 0/291 |
| rejected: program assertion (base/step not both checked) | 82/1713 | 95/2016 | 56/920 | 65/1628 | 4/213 | 4/291 |
| rejected: same invariant on a later loop | 13/1713 | 17/2016 | 49/920 | 96/1628 | 1/213 | 1/291 |
| (not run) | 355/1713 | 434/2016 | 221/920 | 365/1628 | 80/213 | 107/291 |

### Cu: --loop-invariant-check --unwind 10 --no-unwinding-assertions

Ran 2846 of 2846 distinct pairs. Raw verdicts: {'REJECT': 2315, 'ACCEPT': 176, 'ERROR': 70, 'UNKNOWN': 99, 'TIMEOUT': 186}. Time per check: 2846 runs, median 0.27 s, mean 2.86 s, 90th pct 6.50 s, total 2.26 h.

| outcome | wrong: distinct | wrong: samples | proved: distinct | proved: samples | no answer: distinct | no answer: samples |
|---|---|---|---|---|---|---|
| accepted | 6/1713 | 6/2016 | 161/920 | 321/1628 | 9/213 | 11/291 |
| no answer: ERROR | 0/1713 | 0/2016 | 0/920 | 0/1628 | 70/213 | 79/291 |
| no answer: TIMEOUT | 14/1713 | 19/2016 | 159/920 | 305/1628 | 13/213 | 28/291 |
| no answer: UNKNOWN | 27/1713 | 36/2016 | 63/920 | 121/1628 | 9/213 | 15/291 |
| rejected: base case, marked loop | 1011/1713 | 1142/2016 | 42/920 | 61/1628 | 9/213 | 13/291 |
| rejected: inductive step, marked loop | 445/1713 | 568/2016 | 236/920 | 419/1628 | 71/213 | 102/291 |
| rejected: program assertion (base and step passed) | 0/1713 | 0/2016 | 21/920 | 35/1628 | 1/213 | 1/291 |
| rejected: program assertion (base/step not both checked) | 184/1713 | 209/2016 | 183/920 | 254/1628 | 19/213 | 22/291 |
| rejected: same invariant on a later loop | 26/1713 | 36/2016 | 55/920 | 112/1628 | 12/213 | 20/291 |
| (not run) | 0/1713 | 0/2016 | 0/920 | 0/1628 | 0/213 | 0/291 |

### Cump: Cu plus --multi-property (all claims reported)

Ran 2846 of 2846 distinct pairs. Raw verdicts: {'REJECT': 2239, 'ACCEPT': 180, 'ERROR': 70, 'UNKNOWN': 27, 'TIMEOUT': 330}. Time per check: 2846 runs, median 0.30 s, mean 4.74 s, 90th pct 30.02 s, total 3.75 h.

| outcome | wrong: distinct | wrong: samples | proved: distinct | proved: samples | no answer: distinct | no answer: samples |
|---|---|---|---|---|---|---|
| accepted | 6/1713 | 6/2016 | 165/920 | 320/1628 | 9/213 | 11/291 |
| no answer: ERROR | 0/1713 | 0/2016 | 0/920 | 0/1628 | 70/213 | 79/291 |
| no answer: TIMEOUT | 83/1713 | 102/2016 | 220/920 | 406/1628 | 27/213 | 48/291 |
| no answer: UNKNOWN | 2/1713 | 7/2016 | 22/920 | 56/1628 | 3/213 | 3/291 |
| rejected: base case, marked loop | 1190/1713 | 1354/2016 | 59/920 | 100/1628 | 13/213 | 17/291 |
| rejected: inductive step, marked loop | 423/1713 | 533/2016 | 251/920 | 416/1628 | 86/213 | 125/291 |
| rejected: program assertion (base and step passed) | 5/1713 | 5/2016 | 122/920 | 182/1628 | 2/213 | 2/291 |
| rejected: program assertion (base/step not both checked) | 3/1713 | 6/2016 | 6/920 | 11/1628 | 1/213 | 1/291 |
| rejected: same invariant on a later loop | 1/1713 | 3/2016 | 75/920 | 137/1628 | 2/213 | 5/291 |
| (not run) | 0/1713 | 0/2016 | 0/920 | 0/1628 | 0/213 | 0/291 |

### C2: --loop-invariant --unwind 10 --no-unwinding-assertions, random 500 (seed 0)

Ran 500 of 2846 distinct pairs. Raw verdicts: {'REJECT': 418, 'ERROR': 14, 'ACCEPT': 23, 'TIMEOUT': 42, 'UNKNOWN': 3}. Time per check: 500 runs, median 0.26 s, mean 2.97 s, 90th pct 4.04 s, total 0.41 h.

| outcome | wrong: distinct | wrong: samples | proved: distinct | proved: samples | no answer: distinct | no answer: samples |
|---|---|---|---|---|---|---|
| accepted | 0/1713 | 0/2016 | 22/920 | 30/1628 | 1/213 | 2/291 |
| no answer: ERROR | 0/1713 | 0/2016 | 0/920 | 0/1628 | 14/213 | 16/291 |
| no answer: TIMEOUT | 1/1713 | 1/2016 | 38/920 | 77/1628 | 3/213 | 6/291 |
| no answer: UNKNOWN | 1/1713 | 1/2016 | 2/920 | 3/1628 | 0/213 | 0/291 |
| rejected: base case, marked loop | 190/1713 | 223/2016 | 18/920 | 29/1628 | 3/213 | 3/291 |
| rejected: inductive step, marked loop | 79/1713 | 89/2016 | 35/920 | 63/1628 | 11/213 | 14/291 |
| rejected: program assertion (base and step passed) | 0/1713 | 0/2016 | 3/920 | 12/1628 | 0/213 | 0/291 |
| rejected: program assertion (base/step not both checked) | 35/1713 | 41/2016 | 30/920 | 39/1628 | 3/213 | 3/291 |
| rejected: same invariant on a later loop | 5/1713 | 5/2016 | 2/920 | 4/1628 | 4/213 | 9/291 |
| (not run) | 1402/1713 | 1656/2016 | 770/920 | 1371/1628 | 174/213 | 238/291 |

## Wrong invariants accepted

- C: 0 distinct of 1358 wrong pairs run (0 samples)
- Cu: 6 distinct of 1713 wrong pairs run (6 samples)
  - `dll-queue-1_4.c::INVARIANT_MARKER_1` : `0 < head` (A@1 ACCEPT, A@10 ACCEPT)
  - `nested_delay_notd2_1.c::INVARIANT_MARKER_1` : `(c == 0 && a == 0 && b == 0) || (c == 1 && a == 1 && b == 1) || (c == 2 && a == 2 && b == 2) || (c == 3 && a == 3 && b =` (A@1 ACCEPT, A@10 ACCEPT)
  - `nested_delay_notd2_1.c::INVARIANT_MARKER_1` : `0 <= c && c < SIZE` (A@1 ACCEPT, A@10 ACCEPT)
  - `nested_delay_notd2_1.c::INVARIANT_MARKER_1` : `a % 2 == 0 && b % 2 == 0` (A@1 ACCEPT, A@10 ACCEPT)
  - `nested_delay_notd2_1.c::INVARIANT_MARKER_1` : `st == 0` (A@1 ACCEPT, A@10 ACCEPT)
  - `sll-buckets-2_3.c::INVARIANT_MARKER_5` : `0 <= bcki` (A@1 ACCEPT, A@10 ACCEPT)
- Cump: 6 distinct of 1713 wrong pairs run (6 samples)
  - `dll-queue-1_4.c::INVARIANT_MARKER_1` : `0 < head` (A@1 ACCEPT, A@10 ACCEPT)
  - `nested_delay_notd2_1.c::INVARIANT_MARKER_1` : `(c == 0 && a == 0 && b == 0) || (c == 1 && a == 1 && b == 1) || (c == 2 && a == 2 && b == 2) || (c == 3 && a == 3 && b =` (A@1 ACCEPT, A@10 ACCEPT)
  - `nested_delay_notd2_1.c::INVARIANT_MARKER_1` : `0 <= c && c < SIZE` (A@1 ACCEPT, A@10 ACCEPT)
  - `nested_delay_notd2_1.c::INVARIANT_MARKER_1` : `a % 2 == 0 && b % 2 == 0` (A@1 ACCEPT, A@10 ACCEPT)
  - `nested_delay_notd2_1.c::INVARIANT_MARKER_1` : `st == 0` (A@1 ACCEPT, A@10 ACCEPT)
  - `sll-buckets-2_3.c::INVARIANT_MARKER_5` : `0 <= bcki` (A@1 ACCEPT, A@10 ACCEPT)
- C2: 0 distinct of 311 wrong pairs run (0 samples)

## Per-claim results under Cump (every claim reported)


### base case (marked loop)

| status | wrong: distinct | wrong: samples | proved: distinct | proved: samples | no answer: distinct | no answer: samples |
|---|---|---|---|---|---|---|
| FAILED | 1190/1713 | 1354/2016 | 59/920 | 100/1628 | 13/213 | 17/291 |
| PASSED | 431/1713 | 543/2016 | 609/920 | 1051/1628 | 97/213 | 141/291 |
| UNKNOWN | 9/1713 | 17/2016 | 32/920 | 71/1628 | 6/213 | 6/291 |
| not printed (ERROR) | 0/1713 | 0/2016 | 0/920 | 0/1628 | 70/213 | 79/291 |
| not printed (TIMEOUT) | 83/1713 | 102/2016 | 220/920 | 406/1628 | 27/213 | 48/291 |

### inductive step (marked loop)

| status | wrong: distinct | wrong: samples | proved: distinct | proved: samples | no answer: distinct | no answer: samples |
|---|---|---|---|---|---|---|
| FAILED | 1323/1713 | 1561/2016 | 291/920 | 491/1628 | 96/213 | 139/291 |
| PASSED | 286/1713 | 332/2016 | 409/920 | 731/1628 | 16/213 | 21/291 |
| not printed (ACCEPT) | 4/1713 | 4/2016 | 0/920 | 0/1628 | 4/213 | 4/291 |
| not printed (ERROR) | 0/1713 | 0/2016 | 0/920 | 0/1628 | 70/213 | 79/291 |
| not printed (REJECT) | 17/1713 | 17/2016 | 0/920 | 0/1628 | 0/213 | 0/291 |
| not printed (TIMEOUT) | 83/1713 | 102/2016 | 220/920 | 406/1628 | 27/213 | 48/291 |

### program assertion

| status | wrong: distinct | wrong: samples | proved: distinct | proved: samples | no answer: distinct | no answer: samples |
|---|---|---|---|---|---|---|
| FAILED | 964/1713 | 1101/2016 | 281/920 | 394/1628 | 36/213 | 44/291 |
| PASSED | 419/1713 | 538/2016 | 391/920 | 742/1628 | 63/213 | 94/291 |
| UNKNOWN | 196/1713 | 212/2016 | 9/920 | 24/1628 | 0/213 | 0/291 |
| not printed (ACCEPT) | 6/1713 | 6/2016 | 3/920 | 15/1628 | 5/213 | 6/291 |
| not printed (ERROR) | 0/1713 | 0/2016 | 0/920 | 0/1628 | 70/213 | 79/291 |
| not printed (REJECT) | 45/1713 | 57/2016 | 16/920 | 47/1628 | 12/213 | 20/291 |
| not printed (TIMEOUT) | 83/1713 | 102/2016 | 220/920 | 406/1628 | 27/213 | 48/291 |

### invariant applied to later loops

| status | wrong: distinct | wrong: samples | proved: distinct | proved: samples | no answer: distinct | no answer: samples |
|---|---|---|---|---|---|---|
| FAILED | 118/1713 | 141/2016 | 85/920 | 149/1628 | 15/213 | 24/291 |
| PASSED | 134/1713 | 151/2016 | 105/920 | 214/1628 | 3/213 | 5/291 |
| UNKNOWN | 0/1713 | 0/2016 | 1/920 | 1/1628 | 0/213 | 0/291 |
| not printed (ACCEPT) | 6/1713 | 6/2016 | 150/920 | 279/1628 | 9/213 | 11/291 |
| not printed (ERROR) | 0/1713 | 0/2016 | 0/920 | 0/1628 | 70/213 | 79/291 |
| not printed (REJECT) | 1370/1713 | 1609/2016 | 337/920 | 523/1628 | 86/213 | 121/291 |
| not printed (TIMEOUT) | 83/1713 | 102/2016 | 220/920 | 406/1628 | 27/213 | 48/291 |
| not printed (UNKNOWN) | 2/1713 | 7/2016 | 22/920 | 56/1628 | 3/213 | 3/291 |

Pairs where ESBMC attached the invariant to at least one later loop (Cump claims on a second line): 461 of 2846 distinct pairs, on 68 of 362 loops.
Of those, the later-loop claim FAILED on 218; UAutomizer class of those: {'wrong': 118, 'proved': 85, 'no answer': 15}.

## Consistency

- Cu vs Cump verdict pairs: {('REJECT', 'REJECT'): 2213, ('ACCEPT', 'ACCEPT'): 174, ('ERROR', 'ERROR'): 70, ('REJECT', 'TIMEOUT'): 102, ('UNKNOWN', 'UNKNOWN'): 27, ('UNKNOWN', 'REJECT'): 23, ('ACCEPT', 'TIMEOUT'): 2, ('TIMEOUT', 'ACCEPT'): 6, ('TIMEOUT', 'TIMEOUT'): 177, ('UNKNOWN', 'TIMEOUT'): 49, ('TIMEOUT', 'REJECT'): 3}
- C2 vs Cu on the 500: {('REJECT', 'REJECT'): 398, ('ERROR', 'ERROR'): 14, ('REJECT', 'UNKNOWN'): 14, ('ACCEPT', 'ACCEPT'): 14, ('ACCEPT', 'REJECT'): 7, ('REJECT', 'TIMEOUT'): 6, ('TIMEOUT', 'TIMEOUT'): 22, ('TIMEOUT', 'REJECT'): 9, ('TIMEOUT', 'ACCEPT'): 11, ('ACCEPT', 'TIMEOUT'): 2, ('UNKNOWN', 'ACCEPT'): 3}
- C (unbounded) vs Cu on 2190: {('REJECT', 'REJECT'): 944, ('ACCEPT', 'ACCEPT'): 66, ('ERROR', 'ERROR'): 22, ('TIMEOUT', 'REJECT'): 861, ('TIMEOUT', 'ACCEPT'): 39, ('TIMEOUT', 'TIMEOUT'): 158, ('TIMEOUT', 'UNKNOWN'): 92, ('REJECT', 'ACCEPT'): 8}
- C2 outcome vs Cu outcome on the 500 (proved only): {('rejected: inductive step, marked loop', 'rejected: inductive step, marked loop'): 29, ('rejected: program assertion (base/step not both checked)', 'rejected: program assertion (base/step not both checked)'): 25, ('no answer: TIMEOUT', 'no answer: TIMEOUT'): 21, ('accepted', 'accepted'): 13, ('no answer: TIMEOUT', 'accepted'): 11, ('rejected: base case, marked loop', 'rejected: base case, marked loop'): 8, ('rejected: base case, marked loop', 'no answer: UNKNOWN'): 7, ('accepted', 'rejected: same invariant on a later loop'): 5, ('rejected: inductive step, marked loop', 'rejected: program assertion (base/step not both checked)'): 4, ('rejected: program assertion (base/step not both checked)', 'rejected: inductive step, marked loop'): 3, ('rejected: program assertion (base and step passed)', 'rejected: program assertion (base and step passed)'): 3, ('no answer: TIMEOUT', 'rejected: same invariant on a later loop'): 3}
