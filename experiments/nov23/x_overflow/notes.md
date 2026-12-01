# x_overflow: does the UAutomizer/ESBMC disagreement come from integer size?

All work in this folder. The repo was only read. Tool calls were made on a shared machine whose
load average was 60-80 on 32 cores during the runs, so timeouts are inflated compared with an
idle machine.

## Terms

- **32-bit run**: the repo's bounded check, `esbmc file.c --unwind K --32 --no-unwinding-assertions
  --no-pointer-check --no-bounds-check --no-div-by-zero-check --force-malloc-success` with the NULL
  prelude. C `int` is a 32-bit two's-complement bit-vector, so `INT_MAX + 1` wraps to `INT_MIN`.
- **`--ir` run**: the same command plus `--ir`. ESBMC's help: "Use solver with integer/real
  arithmetic. Integer/real have an unbounded range". Probes in `probe/` show what that means on
  this ESBMC 8.6 build: signed `int` becomes an unbounded integer (`x > 0 -> x + 1 > 0` holds,
  `probe/p3.c`), unsigned arithmetic still wraps (`UINT_MAX + 1 == 0` is found, `probe/p4.c`), and
  bitwise `&` gave the right answer on a small test (`probe/p1.c`, `probe/p2.c`), with no warning.
- **UAutomizer Default / Bitvector**: `Ultimate.py` (lines 977-1048) always runs first with
  `config/svcomp-Reach-32bit-Automizer_Default.epf`, in which C integers are mathematical
  integers (the Bitvector file differs by `Use bitvectors instead of ints=true`, a different
  memory model, cvc4 instead of z3 and trace strategy FOX instead of CAMEL; `diff` of the two files).
  It retries with `..._Bitvector.epf` only when the first result is ERROR, UNKNOWN or an
  "overapproximation" message. A TRUE from the first pass is final, so every TRUE in our data set
  is an unbounded-integer TRUE unless the first pass failed.
- **Single-pass UAutomizer** (`ua_single_pass.py`): imports the shipped `Ultimate.py` as a module
  and repeats its `main()` (same toolchain `config/AutomizerReach.xml`, same CLI settings, same
  output parser `run_ultimate`) with one chosen settings file and no retry. With `bitvector` this
  is the exact call `Ultimate.py` makes on its retry. Each run prints `SETTINGS_FILE ...` so the
  settings used are recorded; every answered run below shows `svcomp-Reach-32bit-Automizer_Bitvector.epf`
  (or `_Default.epf` for the control runs).

## Task A: the 34 contradictions (20 distinct pairs, 10 loops)

Identified with `common.load()`, a copy of `src/analyze.py`'s join: valid candidates graded by
both tools, UAutomizer `TRUE`, ESBMC 32-bit `REJECT` at some bound. 34 candidates, 20 distinct
(loop, invariant) pairs, 10 distinct loops; the 20 pairs carry 34 samples (sum of the "samples"
column). Ran 20 of 20. Script `task_a.py`, raw outputs `raw_a/<n>/`.

| # | loop | invariant | samples | 32-bit k=1..50 | `--ir` k=1..50 | UAutomizer bit-precise, 120 s | UAutomizer Default single pass | which value wraps (32-bit counterexample) |
|---|---|---|---|---|---|---|---|---|
| 0 | `benchmark24_conjunctive_1.c#1` | `(k + 1) >= (n - i) or (i >= n)` | 1 | RRRRRR | AAAAAA | FALSE (3.64 s) | TRUE (3.42 s) | signed `k + 1` in invariant (int k = INT_MAX) |
| 1 | `benchmark24_conjunctive_1.c#1` | `2*k + i >= n` | 1 | RRRRRR | AAAAAA | FALSE (4.3 s) | TRUE (3.1 s) | signed `2*k` in invariant (int k = INT_MAX) |
| 2 | `benchmark46_disjunctive_1.c#1` | `(x > 0) or (y > 0) or (z > 0)` | 4 | ARRRRR | AAAAAA | FALSE (4.33 s) | TRUE (3.5 s) | signed `z++` in program body (int z: INT_MAX -> INT_MIN) |
| 3 | `cohendiv-ll_unwindbound100_1.c#2` | `b == y * a && 2 * b == 2 * y * a` | 1 | RRRRRR | AAAAAT | FALSE (3.5 s) | TRUE (4.01 s) | signed `2 * y` in invariant (int y = INT_MAX) |
| 4 | `fermat1-ll_2.c#1` | `4 * A + 4 * r == u * u - v * v - 2 * u + 2 * v` | 3 | RRRRRR | AAATTT | FALSE (5.57 s) | TRUE (6.38 s) | signed `4 * A` in invariant (int A = INT_MAX) |
| 5 | `fermat1-ll_2.c#2` | `(4 * A + 4 * r) == (u * u - v * v - 2 * u + 2 * v)` | 1 | RRRRRR | AAATTT | FALSE (6.56 s) | TRUE (5.61 s) | signed `4 * A` in invariant (int A = INT_MAX) |
| 6 | `geo3-ll_unwindbound2_1.c#1` | `(x * (z - 1)) + a == az * y` | 2 | RRRRRR | AAAAAA | TIMEOUT (120.11 s) | TIMEOUT (120.02 s) | signed `z - 1` in invariant (int z = INT_MIN); x, y are unsigned long long |
| 7 | `prod4br-ll_unwindbound1_1.c#1` | `(a * b + q) == x * y` | 1 | RRRRRR | AAAAAA | FALSE (4.42 s) | TRUE (3.99 s) | signed `x * y` in invariant (int x, y, product > 2^31) |
| 8 | `prod4br-ll_unwindbound1_1.c#1` | `(a * b) * p + q == x * y` | 1 | RRRRRR | AAAAAA | FALSE (4.01 s) | TRUE (3.95 s) | signed `x * y` in invariant (int x, y, product > 2^31) |
| 9 | `prod4br-ll_unwindbound1_1.c#1` | `q + a * b * p == x * y` | 2 | RRRRRR | AAAAAA | FALSE (4.25 s) | TRUE (3.85 s) | signed `x * y` in invariant (int x, y, product > 2^31) |
| 10 | `prod4br-ll_unwindbound1_1.c#1` | `x * y == a * b + q` | 3 | RRRRRR | AAAAAA | FALSE (4.11 s) | TRUE (3.83 s) | signed `x * y` in invariant (int x, y, product > 2^31) |
| 11 | `prod4br-ll_unwindbound1_1.c#1` | `x*y == a*b + q` | 1 | RRRRRR | AAAAAA | FALSE (3.63 s) | TRUE (3.79 s) | signed `x * y` in invariant (int x, y, product > 2^31) |
| 12 | `prod4br-ll_unwindbound5_1.c#1` | `(a * b * p) + q == x * y` | 1 | RRRRRR | AAATAT | FALSE (4.09 s) | TRUE (4.23 s) | signed `x * y` in invariant (int x, y, product > 2^31) |
| 13 | `prod4br-ll_unwindbound5_1.c#1` | `(a * b) * p + q == x * y` | 1 | RRRRRR | AAAAAA | FALSE (4.76 s) | TRUE (4.61 s) | signed `x * y` in invariant (int x, y, product > 2^31) |
| 14 | `prodbin-ll_unwindbound1_2.c#1` | `a * b == x * y + z` | 3 | RRRRRR | AAAAAA | FALSE (4.21 s) | TRUE (4.22 s) | signed `a * b` in invariant (int a, b, product > 2^31) |
| 15 | `prodbin-ll_unwindbound1_2.c#1` | `x*y + z == a*b` | 1 | RRRRRR | AAAAAA | FALSE (4.12 s) | TRUE (4.3 s) | signed `a * b` in invariant (int a, b, product > 2^31) |
| 16 | `prodbin-ll_unwindbound1_2.c#1` | `z + x*y == a*b` | 3 | RRRRRR | AAAAAA | FALSE (4.11 s) | TRUE (4.22 s) | signed `a * b` in invariant (int a, b, product > 2^31) |
| 17 | `prodbin-ll_unwindbound1_2.c#1` | `z + x*y == a*b && y >= 0` | 1 | RRRRRR | AAAAAA | FALSE (4.62 s) | TRUE (5.35 s) | signed `a * b` in invariant (int a, b, product > 2^31) |
| 18 | `prodbin-ll_unwindbound2_3.c#1` | `z + x*y == a*b && 1 <= b` | 1 | RRRRRR | AAAAAA | FALSE (4.17 s) | TRUE (8.57 s) | signed `a * b` in invariant (int a, b, product > 2^31) |
| 19 | `prodbin-ll_unwindbound2_3.c#1` | `z + x*y == a*b && y >= 0` | 2 | RRRRRR | AAAAAA | FALSE (4.78 s) | TRUE (11.46 s) | signed `a * b` in invariant (int a, b, product > 2^31) |

Verdict strings list bounds 1, 2, 5, 10, 20, 50 (A accept, R reject, T timeout at 30 s). The
"which value wraps" column comes from re-running the 32-bit check at the smallest rejecting bound
with `--overflow-check --unsigned-overflow-check --multi-property` (`task_a_ovf.py`, parsed by
`parse_ovf.py` into `task_a_ovf.json`, raw `raw_a/<n>/esbmc_32_ovf_k*.txt`): the listed operation is
the overflow claim ESBMC reports as FAILED on the assert line (or, for case 2, in the loop body),
and the plain 32-bit counterexample (`raw_a/<n>/esbmc_32_k*.txt`) shows the operand values.

Results:

1. `--ir` removes the rejection in 20 of 20 pairs: no `--ir` run rejected at any bound. 16 pairs
   are accepted at all six bounds. 4 pairs have `--ir` timeouts at the larger bounds (cases 3, 4,
   5, 12); those are no answer, not accepts. No `--ir` run in Task A printed a warning or error line.
2. In 20 of 20 the wrapping operation is **signed** `int` arithmetic, which is undefined behaviour
   in C. In 19 of 20 it is inside the candidate invariant itself (for example `x * y` with `int x,
   y` in prod4br, where the program keeps `a, b, p, q` as `long long`; the invariant multiplies the
   original `int` inputs in 32 bits). In 1 of 20 (case 2, benchmark46) it is in the program body:
   `z++` on `int z` from `INT_MAX` to `INT_MIN`, which makes `x > 0 || y > 0 || z > 0` false.
   Case 6 (geo3) mixes types: `x, y` are `unsigned long long` (defined wraparound), but the
   wrapping operation in the counterexample is the signed `int` subtraction `z - 1` at
   `z = INT_MIN`. Algebra (mine, not tool output): with `x = a, y = 1` on the first check and
   `x = a*z + a, y = z` on the second, both sides are equal modulo 2^64 whenever `z - 1` does not
   wrap, so the unsigned wraparound cannot by itself break the invariant. A tool check of that
   claim (32-bit ESBMC with `assume(z != INT_MIN)`, `raw_a/06/query_no_intmin.c`) timed out at 60 s
   at k = 1, 2, 5, so it is unverified by tool.
3. Single-pass bit-precise UAutomizer (120 s) answers FALSE on 19 of 20, agreeing with ESBMC.
   The control run with the Default settings answers TRUE on the same 19, reproducing the
   original verdict. Case 6 (geo3) timed out at 120 s with both settings; the original run proved
   it in 119.35 s of a 120 s limit (`results/full_w4b8.jsonl`), so this one is close to the limit
   on a busy machine. A second try with a 600 s limit
   (`geo3_long.log`): bit-precise TIMEOUT at 600 s, Default TRUE in 129.6 s.
   For one case (07) the UAutomizer error path (`raw_a/07/ua_bitvector/UltimateCounterExample.errorpath`)
   shows `x=445085666, y=1077256196`, whose product does not fit in 32 bits; for case 2 it shows
   `y=2147483647` followed by `y=-2147483648`, the same kind of wrap as ESBMC's (ESBMC wrapped `z`).

Count: 19 of 20 distinct pairs (32 of 34 samples) are fully explained by integer size: `--ir`
never rejects (it accepts at every bound where it answers), bit-precise UAutomizer refutes,
Default UAutomizer proves, and the 32-bit counterexample is a signed 32-bit overflow. Case 6 (2
samples) has the same ESBMC-side evidence (`--ir` accepts at all six bounds, the counterexample is
a signed overflow of `z - 1`), but bit-precise UAutomizer gave no answer within 120 s or 600 s, so
its UAutomizer side is unconfirmed. I found no other cause for any of the 20; 0 of 20 are
unexplained by integer size on the ESBMC side.

What this means for the main table: these 34 "contradictions" are not bugs in either tool. They are
invariants that are true over mathematical integers and false over C's 32-bit `int` because an
expression overflows; in C that overflow is undefined behaviour, so neither answer is wrong for
the program as written, and which answer a grader should give depends on whether it treats signed `int` as unbounded
(UAutomizer's first pass, ESBMC `--ir`) or as wrapping 32-bit values (ESBMC `--32`, UAutomizer's
Bitvector pass).

## Task B: the whole data set with `--ir`

Runner `run_ir.py` (repo flags plus `--ir`, 30 s limit, bounds 1, 2, 5, 10, 20, 50, the skip-ahead
rule of `src/run_cheap.py`: a REJECT or TIMEOUT at k is copied to every larger k and marked
`carried`). Command: `.venv/bin/python run_ir.py ir_all.jsonl 5 30`, restarted once with 6 workers
after Task A finished (the restart reloads finished rows and keeps carrying from them). Coverage:
2,846 of 2,846 valid distinct (loop, invariant) pairs, 17,076 of 17,076 (pair, bound) rows, no
duplicates. Output `ir_all.jsonl` (verdict, seconds, return code, warning lines, last 400
characters of output). Analysis `analyze_b.py`, printed output `task_b_report.txt`, numbers
`task_b_summary.json`. Verdicts are copied from each distinct pair to its samples, exactly as
`run_cheap.py` does, giving the 3,935-candidate main table.

Main table, candidates (1,628 proved, 2,016 wrong, 291 no answer by UAutomizer):

| bound k | wrong accepted, 32-bit | wrong accepted, `--ir` | wrong, `--ir` no answer | proved rejected, 32-bit | proved rejected, `--ir` | proved, `--ir` no answer |
|---|---|---|---|---|---|---|
| 1 | 737/2016 (36.6%) | 750/2016 (37.2%) | 32 | 30/1628 (1.8%) | 13/1628 (0.8%) | 12 |
| 2 | 119/2016 (5.9%) | 126/2016 (6.2%) | 32 | 34/1628 (2.1%) | 13/1628 (0.8%) | 12 |
| 5 | 27/2016 (1.3%) | 34/2016 (1.7%) | 32 | 34/1628 (2.1%) | 13/1628 (0.8%) | 24 |
| 10 | 27/2016 (1.3%) | 34/2016 (1.7%) | 32 | 34/1628 (2.1%) | 13/1628 (0.8%) | 167 |
| 20 | 26/2016 (1.3%) | 25/2016 (1.2%) | 41 | 34/1628 (2.1%) | 13/1628 (0.8%) | 351 |
| 50 | 10/2016 (0.5%) | 14/2016 (0.7%) | 48 | 34/1628 (2.1%) | 22/1628 (1.4%) | 733 |

"No answer" is TIMEOUT or ERROR; it is never counted as an accept or a reject. The distinct-pair
version of the table is in `task_b_report.txt` (k = 10: wrong accepted 21/1713 -> 26/1713, proved
rejected 20/920 -> 12/920).

What moved, and why:

- **Wrong invariants accepted at k = 10 rose from 27 to 34 candidates.** Gained 7, lost 0. Six of the
  7 are on `freire2_*` programs, which compute with `double`: under `--ir` ESBMC treats `double` as
  a real number, so rounding and NaN disappear (audit re-run: in `freire2_unwindbound10_3` the
  32-bit counterexample sets `a = x = NaN`, `raw_audit/changed3_32_k1.txt`). That is a change of
  floating-point semantics, not of integer size. The seventh is `d == B * p && d <= 2 * d` on
  `hard-u_5` (unsigned). At k = 2 and 5 the gain is the same 7; at k = 1 it is 20 gained and 7
  lost. The 20 k = 1 gains are 8 on `freire2_*` (double), 6 on `prod4br-ll_unwindbound5_*`, 5 on
  `geo3-ll_*` and 1 on `hard-u_5`; the prod4br and geo3 ones are rejected again by `--ir` from
  k = 2 on (I did not inspect their 32-bit counterexamples). The 7 k = 1 losses are all on
  programs with unsigned variables (`hard-*`, `dijkstra-u_*`) plus one on `geo3-ll_valuebound2_1`.
- **Proved invariants rejected at k = 2..20 fell from 34 to 13 candidates.** All 34 Task A
  contradictions are gone at every bound (accepted or timed out). The 13 new rejections are 12
  distinct pairs, all on `soft_float_4-3*` programs (unsigned arithmetic and bit operations). They
  look spurious: 32-bit ESBMC accepts them at all six bounds, the original UAutomizer run proved them, and a
  bit-precise UAutomizer single pass also proves one of them (`0 < m` on
  `soft_float_4-3a_cil_3.c#1`: TRUE in 11 s, `raw_audit/softfloat_ua_bitvector/`). At k = 50 a
  further 9 candidates (`d == B * p` on `hard-u_5`, unsigned) are rejected by `--ir` only; the
  `--ir` counterexample is impossible (`r = 0, d = 1`, yet the loop guarded by `r >= d` keeps
  doubling `d`, `raw_audit/changed1_ir_k50.txt`). A 5-line program reproduces this
  (`probe/p5.c`: `d = B; p = 1;` doubled 40 times, `assert(d == B * p)`: 32-bit SUCCESSFUL, `--ir`
  FAILED, though the assertion holds under both wrapping and unbounded arithmetic). Another
  `--ir` reject on an unsigned program (`hard-ll_valuebound2_3`) has a counterexample with
  `A = 4294967294` although the program assumes `A <= 2` (`raw_audit/changed4_ir_k1.txt`).
  So `--ir` REJECTs on programs with unsigned variables are not trustworthy on this ESBMC build.
- **ACCEPT <-> REJECT flips, distinct pairs, any bound: 67 of 2,846.** By program features
  (keyword match on the checked program, `analyze_b.py`): 25 REJECT->ACCEPT on programs with only
  signed `int`/`long long` (19 proved by UAutomizer, the 20 Task A pairs minus geo3, which has
  unsigned variables; 6 wrong, all prod4br at k = 1 only); 6 REJECT->ACCEPT on float programs
  (all wrong); 12 REJECT->ACCEPT on unsigned programs; 22 ACCEPT->REJECT on unsigned programs (12
  of them the soft_float pairs above); 2 ACCEPT->REJECT on signed-only programs (one is
  `poly1_1#2` `a[i] == (i * i)` at k = 20: the program fills `a[i] = i * i` for `i < SIZE` and
  then asserts the same; `--ir` reports a violation with `SIZE = 16` and no other state,
  `raw_audit/poly1_ir_k20.txt`, which I read as spurious; 32-bit accepts).
- **Per-bound change counts, candidates (32-bit -> `--ir`)** at k = 10: ACCEPT->REJECT 13,
  REJECT->ACCEPT 47, ACCEPT->TIMEOUT 29, REJECT->TIMEOUT 36, TIMEOUT->ACCEPT 92,
  TIMEOUT->REJECT 2 (all bounds, per pair, in `task_b_report.txt`). TIMEOUT changes depend on machine load (load average 60-80 during this run) and are not
  a semantic difference. The pattern is still visible: the 32 REJECT->TIMEOUT at k = 1 are on
  bit-operation programs (`soft_float_1-3a_*` 31, `interleave_bits_1` 1), where `--ir` is slower;
  TIMEOUT->ACCEPT happens on nonlinear programs (`fermat1`, `egcd*`), where it is faster.
- **ERRORs**: `--ir` gives ERROR on 420 (pair, bound) rows, 70 distinct pairs on 29 programs
  (list in `task_b_report.txt`). These are exactly the same 420 rows that are ERROR in the 32-bit
  run, and all are front-end errors in the candidate text (390 "use of undeclared identifier", 24
  "passing ...", 6 "member reference type ..."). `--ir` produced no new ERROR, including on
  programs with bit operations; instead it is slower there, and on unsigned programs it can give
  wrong REJECTs (above).
- Warnings: 51 `--ir` ACCEPT rows print a warning line; all are clang "comparison between pointer
  and integer" warnings on the linked-list `0 < head` invariants. Every ACCEPT row that was not
  carried contains `VERIFICATION SUCCESSFUL`, every non-carried REJECT row contains
  `VERIFICATION FAILED`, and the parser in `common.esbmc` calls a run ACCEPT only when SUCCESSFUL
  is present and FAILED is absent. ESBMC's "the unwinding bound cut a loop short" warning appears
  on every bounded accept, with and without `--ir`.

Bottom line for the main table: matching the arithmetic changes the headline (wrong invariants
accepted) by a few candidates only, 27 -> 34 at k = 10, and 6 of those 7 come from `--ir`
treating `double` as real numbers. It removes all 34 proved-but-rejected contradictions, but
`--ir` introduces 13 (k <= 20) to 22 (k = 50) new ones on unsigned programs that look like `--ir`
artefacts. `--ir` is therefore not a clean "matched arithmetic" run: it matches UAutomizer's
treatment of signed `int`, but differs for `double` and is unreliable for unsigned.

## Task C: how much do UAutomizer's own answers depend on the arithmetic? (sample)

This is a random sample, not the whole set. From the distinct pairs UAutomizer proved (920) and
refuted (1,713), `task_c.py` draws 150 of each with `random.Random(0).sample` (proved first,
then wrong, from sorted lists), and runs one bit-precise UAutomizer pass (`ua_single_pass.py
bitvector`), 60 s limit, 3 workers. Ran 300 of 300. Output `task_c.jsonl`, analysis `analyze_c.py`.

| original answer | sample | bit-precise TRUE | bit-precise FALSE | bit-precise no answer (timeout) |
|---|---|---|---|---|
| proved | 150 | 84 | 0 | 66 |
| wrong | 150 | 0 | 145 | 5 |

No answer flipped in either direction (0 of 229 answered runs). 71 of 300 gave no answer within
60 s. All 71 had been answered by the original run in 60 s or less (61 easy, 10 hard), so the
bit-precise pass is slower. To check that this is the settings and not the machine load, I ran
20 of the 71 (random, seed 0, `task_c_control.py`) with the Default settings in a single pass
under the same load: 19 of 20 answered TRUE within 60 s (13-45 s), 1 timed out
(`task_c_control.jsonl`). The 20 Task A pairs that do flip make up 20 of 920 distinct proved
pairs (2.2%); none fell in this sample, which is consistent with a 2% rate (expected about 3 in
150), so the sample can only say the flip rate among proved pairs is low, not that it is zero.

## Audit

- Raw outputs I read by hand: the 32-bit counterexamples of Task A cases 0-7, 14 and 18, and the
  overflow-check runs of all 20; `--ir` outputs for one ACCEPT (`raw_audit/sf_accept_ir_k5.txt`),
  one ERROR (`raw_audit/sf_error_ir_k1.txt`, a parse error that is also a 32-bit parse error), and
  four REJECT counterexamples (`raw_audit/changed0_ir_k1.txt`, `changed1_ir_k50.txt`,
  `changed4_ir_k1.txt`, `poly1_ir_k20.txt`); UAutomizer stdout for bit-precise FALSE and Default
  TRUE runs (`raw_a/<n>/ua_bitvector/stdout.txt`, `raw_a/<n>/ua_default/stdout.txt`), two
  bit-precise error paths (`raw_a/07/ua_bitvector/UltimateCounterExample.errorpath`, same for 02),
  and the Task C audit re-runs (`raw_c_audit/0_TRUE`, `1_FALSE`, `2_TIMEOUT`; the timeout keeps
  only the command line because the process is killed before it prints). Every answered
  single-pass run records the settings file it loaded, and every one used the intended file.
- Parsing: an ESBMC run counts as ACCEPT only with "VERIFICATION SUCCESSFUL" and no
  "VERIFICATION FAILED". Checked over all 17,076 Task B rows: 0 non-carried ACCEPT rows without
  SUCCESSFUL, 0 non-carried REJECT rows without FAILED. The 420 ERROR rows are the same rows in
  both runs, all front-end errors. Warning lines are stored per row (`warn` field); none on an
  ACCEPT row is a message about an `--ir` limitation.
- Re-runs of five changed verdicts (`rerun_changed.py`, `rerun_cases.json`, `rerun_changed.json`,
  full outputs `raw_audit/changed<n>_*`): soft_float `(e >= -128 && e <= 127 && m < (1U << 24U))`
  at k = 1, hard-u_5 `d == B * p` at k = 50, prod4br `(a * b * p) == (x * y)` at k = 1, freire2
  `a == x && s == 3.25 && r == 1` at k = 1, hard-ll_valuebound2_3 `(r == q * B + (r % B))` at
  k = 1. 5 of 5 reproduced both the 32-bit and the `--ir` verdict.
- Single-pass UAutomizer against the shipped wrapper: on Task A, the Default single pass gives
  TRUE on the 19 answered cases, as the original `Ultimate.py` runs did, and the Bitvector stdout
  contains "Using bit-precise analysis" printed by the shipped `get_settings_path`.
- `probe/` holds the small programs (p1-p8) used to learn what `--ir` does.

## Files

All under `/home/arelyx/cse216-project/experiments/nov23/x_overflow/`:

- `common.py` (loading, a copy of analyze.py's join; ESBMC and UAutomizer wrappers), `ua_single_pass.py`.
- Task A: `task_a.py`, `task_a.jsonl`, `task_a.log`, `task_a_ovf.py`, `parse_ovf.py`,
  `task_a_ovf.json`, `geo3_long.log`, raw outputs `raw_a/<n>/` (query.c, ESBMC 32-bit and `--ir`
  output per bound, overflow-check run, UAutomizer stdout, Ultimate.log, error path).
- Task B: `run_ir.py`, `ir_all.jsonl`, `run_ir.log`, `analyze_b.py`, `task_b_report.txt`, `task_b_summary.json`.
- Task C: `task_c.py`, `task_c.jsonl`, `analyze_c.py`, `task_c_control.py`, `task_c_control.jsonl`.
- Audit: `rerun_changed.py`, `rerun_cases.json`, `rerun_changed.json`, `raw_audit/`, `raw_c_audit/`,
  `probe/`, `softfloat_ua.log`.

## Incomplete, unverified, next steps

- geo3 (Task A case 6): bit-precise UAutomizer gave no answer in 600 s, so the UAutomizer side of
  that case is unconfirmed. The claim that only `z = INT_MIN` breaks it is my own algebra; the
  tool check timed out.
- The soft_float and hard-u_5 `--ir` rejections are called spurious on the basis of tool
  disagreement, one impossible counterexample and a 5-line reproduction. I did not trace each of
  the 12 soft_float counterexamples by hand, and I do not know the cause inside ESBMC's `--ir`
  encoding of unsigned values.
- All TIMEOUT counts were measured at load average 60-80 and would be lower on an idle machine.
- Next: the cleaner matched-arithmetic run goes the other way, UAutomizer Bitvector on all 920
  distinct proved pairs (1,628 candidates), so that both tools use 32-bit wraparound. Task C
  suggests about 44% of proved pairs time out at 60 s that way, so it needs a longer limit. A
  checker that reports signed overflow as undefined behaviour would let a grader reject such
  invariants for the stated reason; ESBMC's `--overflow-check` already does this (used in Task A).
