# Ranking-function pilot: is the bounded check fooled more often than on invariants?

All work is in `/home/arelyx/cse216-project/experiments/nov23/x_ranking/`. Python is the repo venv
(`/home/arelyx/cse216-project/invariant-grader-gap/.venv/bin/python`). Nothing outside this folder was changed.

## What was measured

A ranking function for a loop is an integer expression over the program's variables that is at
least 0 at the start of every trip around the loop and strictly smaller at the start of each trip
than at the start of the trip before, during one entry into the loop. We asked Claude Haiku 5.5
(2 answers per loop) and Claude Sonnet 5.5 (1 answer per loop) for one on each of the 362 loops in
`data/instances.json`. Each answer was turned into an ordinary assertion and checked by ESBMC at
bounds 1, 2, 5, 10, 20, 50 and by UAutomizer, with the same flags, time limits and carry rule as the
invariant study.

## Instrumentation (`rank_query.py`)

It starts from the same Wonda `AstProgram` as `src/queries.py`: the same PATCH
(`assert` -> `reach_error()`, which UAutomizer's unreach-call property and ESBMC both see), the
target assertion removed, other markers removed. Then:

- the marker statement at the top of the loop body becomes
  `{ long long __r = (EXPR); assert(__r >= 0 && (!__r_seen || __r < __r_prev)); __r_prev = __r; __r_seen = 1; }`
- `__r_seen = 0;` is inserted directly before the loop statement in its parent (if the parent is a
  label or an `if` branch, the loop is wrapped as `{ __r_seen = 0; loop }`), so it runs every time
  control reaches the loop afresh: nested loops, loops in functions called more than once, loops
  reached by `goto` through a label;
- globals `long long __r_prev; int __r_seen = 0;` go right after the PATCH.

If the assertion can never fail, the values of EXPR at successive trip starts within one entry form
a strictly decreasing sequence of non-negative integers, so every entry of the loop ends. Because the
reset handles nesting, I did not need to restrict the pilot: all 362 loops are used. 296 of them are
not nested inside another loop and 66 are (`loop_stats.json`); the tables are also split that way.
Loop parents: 359 compound statements, 2 labels (trex01-1_1), 1 `if` branch (tree_del_rec_3).

### Hand check on five programs (`handcheck/`, generated C and every raw output kept)

ESBMC at bounds 1, 2, 5, 10, 20, 21, 50; UAutomizer 120 s.

| case | loop | expression | expected | ESBMC 1..20 | 21 | 50 | UAutomizer |
|---|---|---|---|---|---|---|---|
| 0 | sqrt1-ll_unwindbound50_5 M1 | `50 - counter` | correct | accept | accept | accept | TRUE |
| 1 | same | `20 - counter` (I wrote it to fail on trip 21) | wrong late | accept | **reject** | reject | FALSE |
| 2 | condmf_1 M1 | `N - i` | correct | accept | accept | accept | TRUE |
| 3 | nested_delay_notd2_1 M2 (inner `for`) | `SIZE - c` | correct, needs the reset | accept | accept | accept | TRUE |
| 3' | same, reset statement deleted by hand | `SIZE - c` | must fail on 2nd entry | accept | reject | reject | FALSE |
| 4 | nested_delay_notd2_1 M1 (outer `while(1)`, no exit) | `100 - a` | wrong, no ranking exists | accept | reject | reject | TIMEOUT |
| 5 | sqrt1-ll_valuebound50_5 M1 | `n - a + 1` (I wrote it) | correct | accept | accept | accept | TRUE |
| 6 | same | `n - s` | wrong on the exiting trip | reject | reject | reject | FALSE |

Case 1 shows that `--unwind k` lets ESBMC see exactly k trip starts (accept at 20, reject at 21).
Case 3' shows the reset matters. Case 4 shows a second way the bound is fooled: with `--unwind k`
the inner loop is also cut at k trips, and one outer trip needs 20 inner trips, so for k <= 20 ESBMC
never reaches a second outer trip.

## Prompt and models

`prompt_system.txt`, `prompt_user.txt` (template), `prompt_example.txt` (filled in for the first
loop). The program shown is the instance's `llm_code` (Wonda's model-facing text with the markers).
Answer format: `{"ranking_function": "<C expression>"}`, optionally `"terminates": false`.
Calls: `claude -p --model haiku|sonnet --system-prompt ... --tools "" --strict-mcp-config
--setting-sources "" --no-session-persistence --output-format json`, from the empty directory
`empty_cwd/`, 4 in flight (`gen.py`). The JSON output names the models `claude-haiku-5-5` and
`claude-sonnet-5-5`. The CLI has no temperature setting, so Haiku's two samples are two independent
default calls. Valid = a JSON object with a string that pycparser parses as a C expression and that
the instrumentation accepts.

- Haiku: 724 answers, 722 valid (1 no JSON: a refusal saying list length cannot be written; 1 had a C comment inside).
- Sonnet: 362 answers, 361 valid (1 reply was prose, no JSON).
- 1,083 valid answers, 595 distinct (loop, expression) pairs; each pair was checked once.

Raw answers: `answers_haiku.jsonl`, `answers_sonnet.jsonl` (field `raw`).

## Grading

`grade.py` (ESBMC through `tools.esbmc`, same flags and prelude as `cheap_grader.bounded_check`;
UAutomizer through `tools.uautomizer`, same command as `full_grader.run_uautomizer`). ESBMC 30 s, a
REJECT or TIMEOUT carries to larger bounds. UAutomizer 30 s easy / 120 s hard. Outputs:
`esbmc.jsonl` (3,570 rows = 595 pairs x 6 bounds), `ua.jsonl` (595 rows), UAutomizer raw outputs
in `ua_out/<hash>.txt`.

Timing caveat: most first-pass runs happened while the machine was overloaded (load average up to
~80 on 32 cores). After the restart every pair whose first UAutomizer verdict was TIMEOUT (140 pairs)
was re-run once on a quieter machine (`rerun_timeouts.py`, `ua_rerun.jsonl`, `ua_out_rerun/`): 62 TRUE,
7 FALSE, 7 UNKNOWN, 64 TIMEOUT again. Both results are kept; the main tables use the re-run verdict
for these 140 (`tables.md`); first-pass-only tables are in `tables_firstpass.md`. ESBMC timeouts
(170 pairs had a fresh ESBMC timeout at some bound) were NOT re-run; none of them is among the wrong
answers, so the main table has no ESBMC no-answer cells.

Concurrency: up to 3 ESBMC + 2 UAutomizer at first, then 4 + 6 on the coordinator's word, then 3
processes in total under `taskset -c 8-15,24-31` after the restart.

## Main table (`tables.md`, from `analyze.py`)

All 1,083 valid answers: UAutomizer proved 899, wrong (FALSE) 73, no answer 111 (TIMEOUT 87, UNKNOWN 24).

Wrong (UAutomizer FALSE) answers that ESBMC accepts:

| bound | ranking functions, all | Haiku | Sonnet | uncapped | capped | invariants (study) |
|---|---|---|---|---|---|---|
| 1 | 58 / 73 (79.5%) | 40 / 53 | 18 / 20 | 58 / 72 | 0 / 1 | 737 / 2,016 (36.6%) |
| 2 | 15 / 73 (20.5%) | 10 / 53 | 5 / 20 | 15 / 72 | 0 / 1 | 119 / 2,016 (5.9%) |
| 5 | 3 / 73 (4.1%) | 2 / 53 | 1 / 20 | 3 / 72 | 0 / 1 | 27 / 2,016 (1.3%) |
| 10 | 3 / 73 (4.1%) | 2 / 53 | 1 / 20 | 3 / 72 | 0 / 1 | 27 / 2,016 (1.3%) |
| 20 | 3 / 73 (4.1%) | 2 / 53 | 1 / 20 | 3 / 72 | 0 / 1 | 26 / 2,016 (1.3%) |
| 50 | 0 / 73 (0%) | 0 / 53 | 0 / 20 | 0 / 72 | 0 / 1 | 10 / 2,016 (0.5%) |

No ESBMC timeout or error among these 73 at any bound. Per model: Haiku 722 valid, 599 proved, 53
wrong, 70 no answer; Sonnet 361 valid, 300 proved, 20 wrong, 41 no answer. Capped loops (`unwindbound`
in the file name): 309 valid answers, 298 proved, 1 wrong, 10 no answer. Uncapped: 774 valid, 601
proved, 72 wrong, 101 no answer. Not nested: 59 wrong, accepted at bound 10: 3/59; nested: 14 wrong,
accepted at bound 10: 0/14 (the 3 are on an outer loop that contains a nested loop).

First pass only (before the TIMEOUT re-run): 65 wrong; accepted at bound 1: 52, 2: 9, 5 to 50: 0. The
3 bound-10 acceptances appeared only once UAutomizer answered FALSE on the re-run.

### Which answers are wrong by which tool

The 73 above are wrong by a UAutomizer counterexample. A further 32 answers have no UAutomizer answer
but an ESBMC counterexample (bounded check rejects at bound 1: 15, 2: 12, 5: 5). These are "wrong only
by ESBMC", in ESBMC's 32-bit semantics. Counting both kinds (105), accepted: bound 1 75, 2 20, 5 to 20
3, 50 0. That combined table is biased toward early rejection by construction, so the UAutomizer-only
table is the main one. Full per-answer status: `final_status.json` (`settle.py`).

To settle more of the 111 no-answer cases I ran ESBMC once as a complete check
(`complete_check.py`: `--unwind 60` with unwinding assertions, which are on by default when
`--no-unwinding-assertions` is absent; 60 s). Over 87 no-answer pairs: 15 PROVED (no execution exceeds
60 trips and the assertion holds; 22 answers), 1 VIOLATION, 22 unwinding assertion failed
(inconclusive), 48 TIMEOUT, 1 ERROR. Classified from the "Violated property" line of each saved output
(`complete_out/`, `complete_classified.json`). Final status of the 1,083 valid answers: 899 correct
(UAutomizer), 22 correct (complete ESBMC run only), 73 wrong (UAutomizer), 32 wrong (ESBMC
counterexample only), 57 unsettled. Of the 57 unsettled, 39 are accepted by ESBMC at bound 10; 24
of the 57 are statement-expression answers (below). So up to 39 more wrong-but-accepted cases could
be hiding there; I could not decide them with the tools on this machine.

## Wrong but accepted at bound 10 (step 5)

There are 3 (`wrong_accepted_k10.jsonl`): 2 distinct expressions on 1 loop,
nested_delay_notd2_1 M1 (`last` from Haiku; `SIZE - d` from Haiku and Sonnet; all three answers
said `"terminates": false`). Kind: **a loop that really can run forever, so no ranking function
exists**. The outer `while (1)` has no exit (see `handcheck/case3.c`). ESBMC accepts up to bound 20
and rejects at 50 for the bound reason shown in hand-check case 4: every outer trip contains a
20-trip inner `for` loop, and `--unwind k` also cuts that inner loop, so for k <= 20 ESBMC never sees
a second outer trip, and only the >= 0 half of the check is tested. Re-run in the audit (cases 5,
6): UAutomizer FALSE in 15 s and 11 s; ESBMC accept 1-20, reject 50. None of the 3 is the
"decreases early, then stops" kind and none is an integer size effect.

At bound 2 there are 12 more, rejected at bound 5. 10 are "decreases for the first trips, then
stops": `3 - status` (5 answers on dll-queue-1_4 M1 and sll-queue-1_13 M1) and `2 - len` or
`(inner != NULL) ? 2 - len : 0` (5 answers on sll-01-* M3), where the variable cycles or resets after 2
trips. The other 2 are pointer expressions on list loops: `(int)((char *)end - (char *)list)` and
`(int)(list != NULL)`. All are list loops under `while (__VERIFIER_nondet_int())` or similar that
can run forever.

At bound 1, most acceptances are trivial: with one trip only `__r >= 0` is tested, so any
non-negative expression passes. 28 of the 58 are the constant `0`.

## Known traps (step 6)

- **Non-terminating loops.** 51 of the 73 wrong answers came with `"terminates": false`; overall 52
  answers on 19 loops said so, and UAutomizer answered FALSE on 51 of them (1 TIMEOUT). These are
  mostly `while (__VERIFIER_nondet_int())` list builders (10 of the 12 loops whose condition is
  nondet). For them every answer is wrong, and ESBMC notices at bound 2 (a constant cannot decrease),
  except when an inner loop delays the second trip (the 3 cases above).
- **Does a ranking function exist for most loops?** Yes in this set: for 309 of 362 loops at least one
  answer was proved by UAutomizer (101 of 103 capped loops, 208 of 259 uncapped). For 25 uncapped
  loops no answer was proved and at least one was refuted; for 28 loops (2 capped, 26 uncapped)
  UAutomizer never gave TRUE or FALSE. Capped loops always have one (`N - counter`, since every trip
  of every loop in the file increments the shared global `counter` and the loop exits once
  `counter++ < N` fails); 298 of the 309 capped answers were proved and only 1 was refuted. So the
  benchmark is not dominated by loops that can run forever. The termination side check with
  UAutomizer's termination property (`term_check.py`) was written but **not run** for lack of
  process slots.
- **Integer size.** UAutomizer proved 12 answers that ESBMC rejects at some bound
  (`proved_but_rejected.jsonl`, 899 proved in total). Two were checked in the ESBMC counterexample
  (audit cases 7, 8, `audit/`): cohencu_4 `(a - n + 1 > 0) ? (a - n + 1) : 0` with `a = 2147483647`,
  where `a - n + 1` overflows in 32-bit int on trip 1 (clamped to 0) and is 2147483647 on trip 2, so
  it increases; hard2_4 `(r >= d) ? (r - d + 1) : 0`, where `d = 2 * d` reaches -2147483648 after ~31
  doublings and the expression goes negative (that is why only bound 50 rejects). Both are 32-bit
  wraparound that UAutomizer's first configuration (unbounded integers, see the brief) does not
  model. The `long long` temporary does not help, because the arithmetic happens in `int` before the
  conversion. The other 10 have the same shape (`a - n + 1` on cohencu, `2*x + y` on trex01,
  `n - s + t + 1` on sqrt1) but I did not open their counterexamples.
- **Unsigned / long long.** 123 valid answers use a variable declared unsigned (UA: 112 TRUE, 4 FALSE,
  7 TIMEOUT) and 370 use a `long long` variable (346 TRUE, 6 FALSE, 18 TIMEOUT); none of them is a tool
  disagreement (`traps.py`). Detected by a regex over the declarations in `llm_code`, so this is approximate.
- **Answers that are not plain expressions over program variables.** 26 valid answers call helper
  functions that do not exist (`length(list)` and similar); UAutomizer answers UNKNOWN and ESBMC
  treats the call as an unknown value and rejects. 25 are GCC statement expressions containing a loop
  that walks the list (`({ int n = 0; SLL *p = list; while (p) {...} n; })`). The parse check accepts
  them, UAutomizer timed out on all 25, and ESBMC's bound also cuts the inner counting loop. These are
  the list loops where no integer expression over the variables in scope can express a ranking
  function. A stricter validity rule (no calls, no statement expressions) would remove them. 1 answer
  (`m - i`, tree_del_rec_3 M1, 4 answers) uses a variable not in scope: ESBMC ERROR, UAutomizer UNKNOWN.

## Audit

- 20 raw Haiku answers read (random, seed 0) plus all invalid ones: parsing matches the raw text; all
  were bare JSON objects.
- Generated C read by hand for 5 graded cases: `handcheck/case3.c` (nested inner loop: reset before
  the `for`), `audit/handc/trex01_M2_x.c` (loop under a label: wrapped as `L2: { __r_seen = 0; while ... }`),
  `audit/handc/tree_del_rec_M1.c` (loop as an `if` branch, wrapped in braces), `audit/a7.c`,
  `audit/a8.c`. In each, the check block is the first statement of the loop body, the reset runs
  before every entry, and the only assertion left is the ranking one.
- 9 cases re-run with both tools, all outputs kept in `audit/` (`summary.jsonl`): 5 UA-wrong cases
  accepted at bound 1 or 2, the 2 distinct bound-10 cases, and 2 proved-but-rejected cases. Every
  verdict reproduced, except sll-01-2_9 `2 - len` at bound 50 (TIMEOUT now, carried REJECT from bound 5
  before). The two bound-10 cases were TIMEOUT in the first UAutomizer pass and FALSE now.
- ESBMC ERROR rows: 6, all from the out-of-scope `m - i`; none hidden as accept or reject.
- One grading job failed with a pycparser ParseError when two threads shared a parser object; fixed
  (a parser per call in `rank_query._block`) and the pair was re-run. All 595 pairs have 6 ESBMC rows
  and one UAutomizer row.

## Answer

The bounded check was fooled more often on ranking functions than on invariants at every bound up to
20: at bound 10, 3 of 73 wrong ranking functions (4.1%) against 27 of 2,016 wrong invariants (1.3%),
and at bound 2, 20.5% against 5.9%. The bound-10 result is weak. The 3 cases are 2 expressions on a
single loop, so it is one example, not a rate. It also depends on 111 answers UAutomizer could not
decide, 39 of which ESBMC accepts at bound 10. Much of the gap at bounds 1 and 2 has a structural
cause rather than a model-quality one: a ranking check needs two trips before its "decreases" half
says anything, so bound 1 tests only `>= 0`, and an outer loop is effectively bounded by the inner
loop's trip count as well. Turning this into a real result would take a benchmark of loops known to
terminate (or known not to), each with a reference ranking function, many more wrong answers, a
termination prover or a stronger unbounded checker to settle the timeouts, a rule against helper
calls and statement expressions, and verdicts in both 32-bit and unbounded-integer semantics so that
wraparound cases are counted separately.

## Not done / next

- The termination check (`term_check.py`) was not run.
- 57 answers are unsettled (64 pairs still TIMEOUT after the UAutomizer re-run).
- ESBMC timeouts from the overloaded period were not re-run.
- Only 2 of the 12 proved-but-rejected cases were checked in the counterexample.
