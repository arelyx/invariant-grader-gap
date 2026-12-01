# Near-miss mutants of proved invariants: how deep do they fail?

## Question

The models' wrong invariants mostly fail on the first trip or two around the loop, so a
bounded check at k=10 lets through only 27 of 2,016 (1.3%). Would invariants that are almost
right do better against the check? To test this, I took invariants that UAutomizer proved,
made one small change to each, and recorded the first bound at which ESBMC rejects the changed
invariant ("mutant").

## Result in one paragraph

No. Near-miss mutants get past the bounded check about as rarely as the models' own mistakes.
In a seed-0 random sample of 638 of the 2,909 new mutants, 305 are known to be wrong (303 rejected by
ESBMC, 2 more answered FALSE by UAutomizer). ESBMC accepts 2 of those 305 at bound 10 (0.7%,
95% Wilson CI 0.2-2.4%). If every mutant whose status is unknown were wrong, the share would be
5/308 (1.6%). Compare the models: 27/2016 (1.3%), or 4/1993 (0.2%) with the 23 pointer
comparisons left out. When the mutants fail, they fail early: 213 of 303 ESBMC rejections come
at bound 1 (70%) and 292 within bound 2 (96%). For the models the figures are 63% and 94%. Both
deep failures, plus one more found outside the sample, come from the same kind of change. A strict upper bound gets
moved onto the value where a loop counter stops (`n <= 60` to `n < 60`, `n < 61` to `n < 60`,
`counter <= 20` to `counter < 20`). That value is reached only after 60 or 20 trips around the
loop. The change types that gave no failures past bound 5 were swapping one variable for another
(0 of 147 wrong ones) and dropping one side of an `||` (0 of 6). Many changes also left the
invariant true. Of the 300 mutants that ESBMC accepted and UAutomizer then checked, 278 were
still correct (93%), only 2 were wrong, and 20 got no answer. In this sample, a small change to
a correct invariant either breaks it on the first trip or two, or leaves it true. The one
exception is a change that moves a bound onto the exact value where a loop counter stops.

## What was done

### 1. Source invariants
- `sources.py`: joins the repo's candidate, UAutomizer and ESBMC files the same way as
  `src/analyze.py`. Result: 920 distinct proved (loop, invariant) pairs, all with 6 ESBMC
  verdicts. 20 of them have an ESBMC REJECT, and I left those out
  (`excluded_esbmc_reject.json`).
- `mutate.py` also checks for pointers compared with `<`, `>`, `<=` or `>=`. It finds pointer
  variables the same way as `x_pointer/find_pointer_cmp.py`. None of the 900 remaining proved
  invariants has such a comparison, so 900 sources were kept (`sources.jsonl`).

### 2. Mutants (`mutate.py`)
- The script parses each invariant with pycparser, the same wrapper as `queries.check_syntax`,
  lists every single change, and prints the result with pycparser's C generator.
  - a: operator changes, using the map in the task.
  - b: an integer constant plus or minus 1 (decimal, hex and octal; suffixes kept; a negative
    result is written `(-1)`).
  - c: drop the left or the right side of one `||`.
  - d: replace one variable with another variable that appears in the same invariant (function
    names and struct field names are not counted as variables).
- It found 17,981 usable single changes. None of the generated texts failed to parse. 73
  changes would have created a pointer `<`/`>`/`<=`/`>=` comparison (mostly `!= NULL` to
  `< NULL`); these were dropped and counted. 39 sources had no usable change: all of them are
  of the form `p != NULL`.
- At most 4 mutants per source, chosen with seed 0: change types in random order, round-robin,
  random within a type. Then mutants with the same text on the same loop (coming from different
  sources) were merged: 386 merged, leaving 2,948 distinct mutants.
- 39 of the 2,948 are textually equal to a candidate already in the repo for the same loop
  (after normalising both through pycparser). For these I reused the repo's verdicts and report
  them separately: 18 wrong, 0 accepted at bound 10. The other 2,909 are new
  (`candidates_mutants.jsonl`, repo format, batch "mutants").
- Mutants made, all 2,948 (new in brackets): operator 1,057 (1,042), constant 748 (741),
  drop a disjunct 84 (68), variable swap 1,059 (1,058).

### 3. ESBMC
- Command: the repo's `src/run_cheap.py`, unchanged, called through `run_repo_script.py`. The
  wrapper only moves temp files into this folder. Usual flags, bounds 1,2,5,10,20,50, 30 s
  limit, rejects and timeouts carried to higher bounds:
  `taskset -c 8-15,24-31 .venv/bin/python run_repo_script.py run_cheap.py candidates_mutants_ranked.jsonl cheap_mutants.jsonl 1,2,5,10,20,50 1 30`
- History, because of resource limits. It started at 18:43 with 6 workers on a machine at load
  55-130. At 19:01 it was cut to 3 workers (coordinator request). At 19:03 the session restart
  killed it. At 19:12 it restarted with 2 workers, and at 19:30 with 1 worker (2-process share,
  shared with UAutomizer). At that restart I fed the same candidates in a seed-0 random order
  (`candidates_mutants_ranked.jsonl`) so that any finished prefix of that order is a random
  sample. I stopped it at 20:50, once the UAutomizer sample was fixed (below).
- Coverage: 1,310 of 2,948 mutants have all 6 verdicts (7,632 rows). 4,266 ESBMC calls were
  actually run (the rest were carried): median 0.68 s, 90th percentile 3.78 s, max 31 s.
- One row is inconsistent because of the kill and restart. `mut:1180` was REJECT at 2, 5 and 10,
  then TIMEOUT at 20 and 50, because the restarted runner re-ran those bounds instead of
  carrying the REJECT forward. It is counted as an ESBMC reject (first at 2), and it does not
  change the accepted-at-k counts.

### 4. Overflow control (`ir_check.py`)
- I took a random 100 (seed 0) of the ESBMC-rejected mutants in the analysis set and re-ran
  ESBMC with `--ir` (unbounded integers) at the first rejecting bound, with a 60 s limit (not 30).
- Result: 99 still rejected, 1 timeout (`mut:2669`, bound 1, 60 s), 0 accepted. So none of the
  100 rejections depends on 32-bit overflow. Total 80 s.

### 5. UAutomizer (`ua_loop.py`, same call as `src/run_full.py`: correctness query, 30 s easy / 120 s hard)
- The task's 600 cap was lowered to 300 by the coordinator. The queue rule is from the task:
  ESBMC ACCEPT at bounds 1-10 and ACCEPT or TIMEOUT at 20 and 50.
- Sampling rule: the first 300 queue members in the seed-0 random order. While ESBMC was still
  running, UAutomizer was started only on mutants before the "frontier", the first position in
  the random order whose ESBMC verdicts were not all in. This keeps the sample independent of
  timing. The 300th queue member is at position 637.
- **Analysis set = positions 0-637 of the random order: 638 of 2,909 new mutants.** Every queue
  member in it was sent to UAutomizer, and every one of the 300 got a result: TRUE 278,
  FALSE 2, TIMEOUT 19, ERROR 1. 328 UAutomizer runs in total (some early ones fall outside the
  sample), median 6.2 s, 4,870 s in total.
- UAutomizer runs made under the overload (before 19:03) were kept only if they gave TRUE or
  FALSE. TIMEOUT, UNKNOWN and ERROR results from that period were re-run later.

## Results (analysis set, 638 mutants; full tables in `report.md`)

Outcome by change type:

| change | in set | ESBMC reject | UA FALSE | still correct (UA TRUE) | undecided (UA timeout/error) | ESBMC no answer before k=10 | ESBMC error |
|---|---|---|---|---|---|---|---|
| operator | 237 | 38 | 1 | 154 | 17 | 27 | 0 |
| constant ±1 | 172 | 112 | 1 | 56 | 0 | 3 | 0 |
| drop disjunct | 14 | 6 | 0 | 5 | 0 | 3 | 0 |
| variable swap | 215 | 147 | 0 | 63 | 3 | 1 | 1 |
| all | 638 | 303 | 2 | 278 | 20 | 34 | 1 |

First rejecting bound among the 303 ESBMC rejects: k=1 213, k=2 79, k=5 10, k=10 1, k=20 0,
k=50 0.

Main table. The figures are the share of known-wrong mutants that ESBMC accepts at bound k.
"Known wrong" means an ESBMC reject at some bound or a UAutomizer FALSE. The bracket is the
share if all 20 undecided mutants were wrong.

| group | k=1 | k=2 | k=5 | k=10 | k=20 | k=50 |
|---|---|---|---|---|---|---|
| all mutants (n=305) | 92 (30.2%) [34.5%] | 13 (4.3%) [10.2%] | 3 (1.0%) [7.1%] | 2 (0.7%) [6.8%] | 2 (0.7%) [4.9%] | 2 (0.7%) [4.6%] |
| operator (39) | 14 (35.9%) | 5 (12.8%) | 2 (5.1%) | 1 (2.6%) [32.1%] | 1 | 1 |
| constant ±1 (113) | 25 (22.1%) | 5 (4.4%) | 1 (0.9%) | 1 (0.9%) | 1 | 1 |
| drop disjunct (6) | 1 | 0 | 0 | 0 | 0 | 0 |
| variable swap (147) | 52 (35.4%) | 3 (2.0%) | 0 | 0 [2.0%] | 0 | 0 |
| file name has unwindbound (73) | 21 (28.8%) | 0 | 0 | 0 [6.4%] | 0 | 0 |
| file name has valuebound (142) | 41 (28.9%) | 2 (1.4%) | 0 | 0 [8.4%] | 0 | 0 |
| neither (90) | 30 (33.3%) | 11 (12.2%) | 3 (3.3%) | 2 (2.2%) [4.3%] | 2 | 2 |
| models, repo (2016) | 737 (36.6%) | 119 (5.9%) | 27 (1.3%) | 27 (1.3%) | 26 (1.3%) | 10 (0.5%) |

Size of the possible bias. 20 mutants are accepted at every bound and got no UAutomizer answer.
If all of them were wrong, the k=10 share would be 22/325 (6.8%). But 17 of the 20 cannot be wrong. Each one comes from changing an `==` to `<=` or
`>=`, where the `==` is reached from the root only through `&&` and `||` (checked by
`refine.py`). Such a change only weakens the formula, so it holds wherever the proved source
holds. Only 3 undecided mutants could be wrong:
- `dijkstra-u_unwindbound2_6`: `p*p - n*r + q*r == 0`
- `hard-u_valuebound1_4`: `q*A + r == A`
- `s42iff_1`: `sum[0] == 1 && sum >= 0`. This one is ill-formed: it compares an array with 0,
  which my pointer filter missed because `sum` is declared as an array, not a pointer.

With those 3, the k=10 share lies between 2/305 (0.7%) and 5/308 (1.6%) (`refine.txt`). The 34
mutants with no ESBMC answer before bound 10 were never accepted at bound 10, so if any of them
is wrong it can only lower the share. 27 of the 34 are weakenings of the same kind and cannot be
wrong. Many of those ESBMC timeouts came from the overloaded period and were not re-run.

The design of the changes matters here. Of the 278 still-correct mutants, 146 are such
weakenings, which are true by construction: `==` to `<=`/`>=`, `<` to `<=`, `>` to `>=`.
Operator changes produce wrong mutants only through `<=` to `<` (23 wrong of 29), `>=` to `>`
(15 of 17) and `!=` to `<` (1 of 1). A constant ±1 change weakens the invariant in one of the
two directions. Many variable swaps produce tautologies such as `A == A` or `n == n`.

## Examples of wrong mutants accepted at bound 10

The task asked for 15. Only 2 exist in the analysis set. Among all 1,310 mutants with full
ESBMC verdicts there are 3, and here they are (programs in `examples.md`):

1. `bh2017-ex-add_2.c` (easy, operator `<=` to `<`): source `m >= 0 && n >= 0 && n <= 60`,
   mutant `m >= 0 && n >= 0 && n < 60`. ESBMC accepts at all bounds up to 50; UAutomizer only
   (FALSE). The program increments n under nondeterministic choices with `if (n < 60) n++;
   else n = 0;`, so n = 60 needs at least 60 trips around the loop.
2. Same loop, constant `61` to `60`: source `n < 61`, mutant `n < 60`. UAutomizer only (FALSE).
3. Outside the analysis set (position 828, no UAutomizer run needed):
   `cohencu-ll_unwindbound20_7.c`, operator `<=` to `<`. Source `counter >= 0 && counter <= 20`,
   mutant `counter >= 0 && counter < 20`. ESBMC first rejects at bound 20.

## Audit
- Labels: I read 20 random mutants (seed 1) next to their sources, and all 20 changes match their
  labels. Examples: `q -> p` changed exactly one `q`, `2 -> 1` changed `2*v` to `1*v`, `keep right
  of ||` kept the right side.
- Generated C: I hand-checked 5 queries (`audit_c/*.c`). Each has the mutant as
  `assert(...)` at the top of the right loop body, the NULL prelude is present, and the text
  matches the mutant.
- Re-runs: I re-ran 10 random (seed 1) non-carried ESBMC verdicts from the analysis set
  (`rerun10.jsonl`), and 10 of 10 gave the same verdict.
- Parse and type errors are counted separately. No chosen mutant fails to parse (any failure
  would have been recorded as "mutant does not parse" in `mutants_all.jsonl`, and there are 0).
  ESBMC ERROR at every bound: 1 mutant, `(a[i] == 1) || (a[a] != 1)`, which is ill-typed. It is
  listed as "ESBMC error" and is in neither the numerator nor the denominator. There was no
  hidden pile of ERROR verdicts.
- The 2 UAutomizer FALSE cases were checked against the program text: n reaches 60 only after
  60 trips (see above).
- Not done: I did not re-run the 2 FALSE or the 19 TIMEOUT UAutomizer cases with longer limits.

## Files
- Scripts: `common.py`, `sources.py`, `mutate.py`, `run_repo_script.py`, `ua_loop.py`,
  `ir_check.py`, `rerun10.py`, `analyze.py`, `refine.py`. `ua_queue.py` was written for the
  first plan and replaced by `ua_loop.py`; it was not used.
- Data: `sources.jsonl`, `mutants_all.jsonl` (every candidate change and its status),
  `mutants.jsonl` (the 2,948 chosen), `candidates_mutants*.jsonl`, `cheap_mutants.jsonl`,
  `candidates_ua.jsonl` (the 300), `full_mutants.jsonl`, `ir_check.jsonl`, `rerun10.jsonl`,
  `per_mutant.jsonl` (analysis set, one row per mutant with its status).
- Outputs: `report.md`, `refine.txt`, `examples.md`. Logs: `cheap_mutants.log`, `ua_loop.log`.

## Incomplete / next
- ESBMC covered 1,310 of 2,948 mutants, and the analysis set is 638 of the 2,909 new ones. The
  set is a random sample, but it is small. With 305 wrong mutants the k=10 share has a 95% CI of
  0.2-2.4%. Running the rest of the random order at 2 processes would take roughly 5 more hours
  of ESBMC plus UAutomizer.
- A different mutation design would test the question more sharply. One option is to keep only
  strengthening changes (`<=` to `<`, `>=` to `>`, a constant moved toward the tight side), since
  weakenings are true by construction. Another is to target constants that equal a loop cap or
  a value bound, which is where the only deep failures came from.
