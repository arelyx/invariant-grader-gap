# Ranking-function pilot tables

**All models, all loops**: answers 1086, valid 1083, UAutomizer-graded 1083 (not yet graded 0); proved 899, wrong 73, no answer 111 (TIMEOUT 87, UNKNOWN 24)

| bound | wrong accepted by ESBMC | rejected | ESBMC no answer | missing |
|---|---|---|---|---|
| 1 | 58 / 73 (79.5%) | 15 | 0 | 0 |
| 2 | 15 / 73 (20.5%) | 58 | 0 | 0 |
| 5 | 3 / 73 (4.1%) | 70 | 0 | 0 |
| 10 | 3 / 73 (4.1%) | 70 | 0 | 0 |
| 20 | 3 / 73 (4.1%) | 70 | 0 | 0 |
| 50 | 0 / 73 (0.0%) | 73 | 0 | 0 |

Proved by UAutomizer but rejected by ESBMC, per bound [1, 2, 5, 10, 20, 50]: [4, 11, 11, 11, 11, 12] of 899

**Haiku 5.5 (2/loop)**: answers 724, valid 722, UAutomizer-graded 722 (not yet graded 0); proved 599, wrong 53, no answer 70 (TIMEOUT 63, UNKNOWN 7)

| bound | wrong accepted by ESBMC | rejected | ESBMC no answer | missing |
|---|---|---|---|---|
| 1 | 40 / 53 (75.5%) | 13 | 0 | 0 |
| 2 | 10 / 53 (18.9%) | 43 | 0 | 0 |
| 5 | 2 / 53 (3.8%) | 51 | 0 | 0 |
| 10 | 2 / 53 (3.8%) | 51 | 0 | 0 |
| 20 | 2 / 53 (3.8%) | 51 | 0 | 0 |
| 50 | 0 / 53 (0.0%) | 53 | 0 | 0 |

Proved by UAutomizer but rejected by ESBMC, per bound [1, 2, 5, 10, 20, 50]: [2, 4, 4, 4, 4, 4] of 599

**Sonnet 5.5 (1/loop)**: answers 362, valid 361, UAutomizer-graded 361 (not yet graded 0); proved 300, wrong 20, no answer 41 (TIMEOUT 24, UNKNOWN 17)

| bound | wrong accepted by ESBMC | rejected | ESBMC no answer | missing |
|---|---|---|---|---|
| 1 | 18 / 20 (90.0%) | 2 | 0 | 0 |
| 2 | 5 / 20 (25.0%) | 15 | 0 | 0 |
| 5 | 1 / 20 (5.0%) | 19 | 0 | 0 |
| 10 | 1 / 20 (5.0%) | 19 | 0 | 0 |
| 20 | 1 / 20 (5.0%) | 19 | 0 | 0 |
| 50 | 0 / 20 (0.0%) | 20 | 0 | 0 |

Proved by UAutomizer but rejected by ESBMC, per bound [1, 2, 5, 10, 20, 50]: [2, 7, 7, 7, 7, 8] of 300

**Capped loops (unwindbound in file name)**: answers 309, valid 309, UAutomizer-graded 309 (not yet graded 0); proved 298, wrong 1, no answer 10 (TIMEOUT 10)

| bound | wrong accepted by ESBMC | rejected | ESBMC no answer | missing |
|---|---|---|---|---|
| 1 | 0 / 1 (0.0%) | 1 | 0 | 0 |
| 2 | 0 / 1 (0.0%) | 1 | 0 | 0 |
| 5 | 0 / 1 (0.0%) | 1 | 0 | 0 |
| 10 | 0 / 1 (0.0%) | 1 | 0 | 0 |
| 20 | 0 / 1 (0.0%) | 1 | 0 | 0 |
| 50 | 0 / 1 (0.0%) | 1 | 0 | 0 |

Proved by UAutomizer but rejected by ESBMC, per bound [1, 2, 5, 10, 20, 50]: [0, 0, 0, 0, 0, 0] of 298

**Uncapped loops**: answers 777, valid 774, UAutomizer-graded 774 (not yet graded 0); proved 601, wrong 72, no answer 101 (TIMEOUT 77, UNKNOWN 24)

| bound | wrong accepted by ESBMC | rejected | ESBMC no answer | missing |
|---|---|---|---|---|
| 1 | 58 / 72 (80.6%) | 14 | 0 | 0 |
| 2 | 15 / 72 (20.8%) | 57 | 0 | 0 |
| 5 | 3 / 72 (4.2%) | 69 | 0 | 0 |
| 10 | 3 / 72 (4.2%) | 69 | 0 | 0 |
| 20 | 3 / 72 (4.2%) | 69 | 0 | 0 |
| 50 | 0 / 72 (0.0%) | 72 | 0 | 0 |

Proved by UAutomizer but rejected by ESBMC, per bound [1, 2, 5, 10, 20, 50]: [4, 11, 11, 11, 11, 12] of 601

**Loops not nested inside another loop**: answers 888, valid 885, UAutomizer-graded 885 (not yet graded 0); proved 730, wrong 59, no answer 96 (TIMEOUT 72, UNKNOWN 24)

| bound | wrong accepted by ESBMC | rejected | ESBMC no answer | missing |
|---|---|---|---|---|
| 1 | 48 / 59 (81.4%) | 11 | 0 | 0 |
| 2 | 10 / 59 (16.9%) | 49 | 0 | 0 |
| 5 | 3 / 59 (5.1%) | 56 | 0 | 0 |
| 10 | 3 / 59 (5.1%) | 56 | 0 | 0 |
| 20 | 3 / 59 (5.1%) | 56 | 0 | 0 |
| 50 | 0 / 59 (0.0%) | 59 | 0 | 0 |

Proved by UAutomizer but rejected by ESBMC, per bound [1, 2, 5, 10, 20, 50]: [4, 11, 11, 11, 11, 12] of 730

**Nested loops**: answers 198, valid 198, UAutomizer-graded 198 (not yet graded 0); proved 169, wrong 14, no answer 15 (TIMEOUT 15)

| bound | wrong accepted by ESBMC | rejected | ESBMC no answer | missing |
|---|---|---|---|---|
| 1 | 10 / 14 (71.4%) | 4 | 0 | 0 |
| 2 | 5 / 14 (35.7%) | 9 | 0 | 0 |
| 5 | 0 / 14 (0.0%) | 14 | 0 | 0 |
| 10 | 0 / 14 (0.0%) | 14 | 0 | 0 |
| 20 | 0 / 14 (0.0%) | 14 | 0 | 0 |
| 50 | 0 / 14 (0.0%) | 14 | 0 | 0 |

Proved by UAutomizer but rejected by ESBMC, per bound [1, 2, 5, 10, 20, 50]: [0, 0, 0, 0, 0, 0] of 169

**Haiku 5.5 (2/loop), capped**: answers 206, valid 206, UAutomizer-graded 206 (not yet graded 0); proved 199, wrong 1, no answer 6 (TIMEOUT 6)

| bound | wrong accepted by ESBMC | rejected | ESBMC no answer | missing |
|---|---|---|---|---|
| 1 | 0 / 1 (0.0%) | 1 | 0 | 0 |
| 2 | 0 / 1 (0.0%) | 1 | 0 | 0 |
| 5 | 0 / 1 (0.0%) | 1 | 0 | 0 |
| 10 | 0 / 1 (0.0%) | 1 | 0 | 0 |
| 20 | 0 / 1 (0.0%) | 1 | 0 | 0 |
| 50 | 0 / 1 (0.0%) | 1 | 0 | 0 |

Proved by UAutomizer but rejected by ESBMC, per bound [1, 2, 5, 10, 20, 50]: [0, 0, 0, 0, 0, 0] of 199

**Haiku 5.5 (2/loop), uncapped**: answers 518, valid 516, UAutomizer-graded 516 (not yet graded 0); proved 400, wrong 52, no answer 64 (TIMEOUT 57, UNKNOWN 7)

| bound | wrong accepted by ESBMC | rejected | ESBMC no answer | missing |
|---|---|---|---|---|
| 1 | 40 / 52 (76.9%) | 12 | 0 | 0 |
| 2 | 10 / 52 (19.2%) | 42 | 0 | 0 |
| 5 | 2 / 52 (3.8%) | 50 | 0 | 0 |
| 10 | 2 / 52 (3.8%) | 50 | 0 | 0 |
| 20 | 2 / 52 (3.8%) | 50 | 0 | 0 |
| 50 | 0 / 52 (0.0%) | 52 | 0 | 0 |

Proved by UAutomizer but rejected by ESBMC, per bound [1, 2, 5, 10, 20, 50]: [2, 4, 4, 4, 4, 4] of 400

**Sonnet 5.5 (1/loop), capped**: answers 103, valid 103, UAutomizer-graded 103 (not yet graded 0); proved 99, wrong 0, no answer 4 (TIMEOUT 4)


**Sonnet 5.5 (1/loop), uncapped**: answers 259, valid 258, UAutomizer-graded 258 (not yet graded 0); proved 201, wrong 20, no answer 37 (TIMEOUT 20, UNKNOWN 17)

| bound | wrong accepted by ESBMC | rejected | ESBMC no answer | missing |
|---|---|---|---|---|
| 1 | 18 / 20 (90.0%) | 2 | 0 | 0 |
| 2 | 5 / 20 (25.0%) | 15 | 0 | 0 |
| 5 | 1 / 20 (5.0%) | 19 | 0 | 0 |
| 10 | 1 / 20 (5.0%) | 19 | 0 | 0 |
| 20 | 1 / 20 (5.0%) | 19 | 0 | 0 |
| 50 | 0 / 20 (0.0%) | 20 | 0 | 0 |

Proved by UAutomizer but rejected by ESBMC, per bound [1, 2, 5, 10, 20, 50]: [2, 7, 7, 7, 7, 8] of 201

Answers that said terminates=false: 52 of 1086; UA verdicts Counter({'FALSE': 51, 'TIMEOUT': 1})

Wrong but accepted at bound 10: 3 answers, 2 unique pairs, 1 loops

## UAutomizer no answer (TIMEOUT/UNKNOWN/ERROR): ESBMC verdicts

**all**: 111 answers

| bound | ESBMC accept | reject (counterexample) | ESBMC no answer |
|---|---|---|---|
| 1 | 95 | 15 | 1 |
| 2 | 82 | 27 | 2 |
| 5 | 71 | 32 | 8 |
| 10 | 61 | 32 | 18 |
| 20 | 52 | 32 | 27 |
| 50 | 33 | 32 | 46 |

**capped**: 10 answers

| bound | ESBMC accept | reject (counterexample) | ESBMC no answer |
|---|---|---|---|
| 1 | 10 | 0 | 0 |
| 2 | 10 | 0 | 0 |
| 5 | 8 | 0 | 2 |
| 10 | 0 | 0 | 10 |
| 20 | 0 | 0 | 10 |
| 50 | 0 | 0 | 10 |

**uncapped**: 101 answers

| bound | ESBMC accept | reject (counterexample) | ESBMC no answer |
|---|---|---|---|
| 1 | 85 | 15 | 1 |
| 2 | 72 | 27 | 2 |
| 5 | 63 | 32 | 6 |
| 10 | 61 | 32 | 8 |
| 20 | 52 | 32 | 17 |
| 50 | 33 | 32 | 36 |

Wrong only by an ESBMC counterexample (UA no answer, ESBMC rejects at some bound <= 50): 32 answers
first bound at which ESBMC rejects them: {1: 15, 2: 12, 5: 5}
UA no answer and ESBMC accepts at bound 10: 61 answers, of which ESBMC rejects later (20 or 50): 0
