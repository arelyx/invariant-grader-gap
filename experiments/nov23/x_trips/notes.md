# Trips per loop, first failing trip, capped split (23 Nov, folder x_trips)

All runs used ESBMC 8.6 and UAutomizer from the repo's `third_party`, with the repo's own query
builder (`queries.correctness_query`) and the repo's ESBMC flags (`cheap_grader.FLAGS`, NULL
prelude). Timings were taken on a busy machine until 19:03 (other agents running; up to 4 ESBMC and
2 UAutomizer processes of mine). After 19:03 the session was restarted, every process was stopped,
and the remaining small runs used `taskset -c 8-15,24-31` with at most 2 tool processes.
Every tool call's seconds are in the `.jsonl` rows next to this file.

## Task C: `capped_split.py` (finished)

`python capped_split.py` (63 lines with comments, reads only `data/` and `results/` of the repo).
Output (`capped_split_output.txt`) matches every expected number:

- loops per cap from the file name: 1:13, 2:13, 5:29, 10:22, 20:9, 50:11, 100:6, none:259
- wrong invariants accepted at bound 10: no cap 27 of 1,408; cap <= 10: 0 of 468; cap > 10: 0 of 140
  (total 2,016)

## Task A: how many trips can each loop make

### Method

For loop L and K in 1, 2, 5, 10, 20, 50 the question is "can L's body be entered more than K times
in one run?". The file is the repo's correctness query with candidate `++__trips <= K` and
`int __trips = 0;` put on the first line (`tools.trips_query`). The counter is global and is never
reset, so for a loop nested in another loop, or a loop in a function called several times, it
counts all entries into the body during the run, not the trips of one entry.

1. `trips_esbmc.py`: ESBMC, usual flags, `--unwind K+1`, 60 s. FAILED means more than K trips
   (definite). If SUCCESSFUL, run again with unwinding assertions on (`--no-unwinding-assertions`
   removed). SUCCESSFUL there means never more than K (definite); if an unwinding assertion fails,
   unknown. K ascending; stopped at the first "never"; after a run-1 timeout, larger K were not
   run with ESBMC (left unknown).
2. `trips_ua.py`: UAutomizer, 60 s, on (loop, K) still unknown. TRUE means never, FALSE means more.
3. `trips_wide.py` (added): many unknowns came from ANOTHER loop needing more than K+1 unwindings
   (for example in `condmf_1.c` marker 2, the first loop must run N times before the second loop
   starts, and with `--unwind 2` only N <= 1 gets through). Same two runs with `--unwind 101` for
   all loops. The counter assertion still stops L at trip K+1, so the answers mean the same thing.
4. Answers are spread by monotonicity: more than K implies more than every smaller K; never more
   than K implies never more than every larger K (`trips_analyze.py`; it also checks that no loop
   gets both answers in contradiction: none found; and that ESBMC and UAutomizer never disagree on
   a pair: no CONFLICT lines).

Direct definite answers by source: ESBMC 1,028 more / 230 never; UAutomizer 56 / 27; ESBMC with
unwind 101 17 / 7. ERROR verdicts: 0 from ESBMC, 0 from UAutomizer (UAutomizer gave TIMEOUT on
most of its unknowns).

### Method check on the 103 capped loops

No capped loop was ever found to make more than its cap (0 cases with K >= cap answered "more").
Of the 97 loops with cap <= 50, 88 are proved never to exceed their cap and 9 stay unknown at the
cap (`egcd2-ll_unwindbound50_2` and `_6` markers 1-2, `egcd3-ll_unwindbound50_4` markers 1-3,
`lcm1_unwindbound20_5` markers 2-3: nested loops with caps 20 or 50 where the tools time out).
Many capped loops make fewer trips than their cap, because one `counter` is shared by all loops
of a program (`lcm1_unwindbound2_5.c` marker 3 can never be entered at all: the outer loop and
the second inner loop use up the shared counter of 2 first; read in `audit/`).

### Results (`trips_summary.txt`)

Can the loop make more than K trips? (more / never / unknown)

| K | 259 loops, no cap | 138 of them in `_valuebound` files | 121 in plain files | 103 capped |
|---|---|---|---|---|
| 1 | 250 / 4 / 5 | 136 / 2 / 0 | 114 / 2 / 5 | 86 / 17 / 0 |
| 2 | 202 / 52 / 5 | 88 / 50 / 0 | 114 / 2 / 5 | 67 / 33 / 3 |
| 5 | 153 / 97 / 9 | 46 / 92 / 0 | 107 / 5 / 9 | 39 / 61 / 3 |
| 10 | 130 / 118 / 11 | 26 / 110 / 2 | 104 / 8 / 9 | 25 / 78 / 0 |
| 20 | 101 / 137 / 21 | 14 / 120 / 4 | 87 / 17 / 17 | 12 / 84 / 7 |
| 50 | 58 / 152 / 49 | 7 / 127 / 4 | 51 / 25 / 45 | 2 / 88 / 13 |

A finding the brief did not mention: 138 of the 259 "uncapped" loops are in files named
`..._valuebound N...` (N in 1, 2, 5, 10, 20, 50, 100), where `assume` limits the inputs to
0..N. Those loops are short too: 110 of 138 never exceed 10 trips. In the 121 plain files,
104 loops can exceed 10 trips and only 8 provably cannot.

So, at bound 10: of the 362 loops, 155 can make more than 10 trips (130 uncapped + 25 capped),
196 cannot (118 + 78), 11 unknown. The benchmark is not "nearly all within 10 trips": in the
uncapped set half of the loops (130 of 259) go past 10, and 58 of 259 go past 50.

Nested loops (66 inner loops). With the counter reset right before the inner loop
(`PER_ENTRY=1`, `tools.trips_query_per_entry`, ESBMC phase only, no UAutomizer or wide phase):
at K = 10, 17 can exceed 10 trips in one entry, 36 cannot, 13 unknown. Counting all entries
instead: 27 / 38 / 1. No pair contradicts (no "more per entry" where the total is "never").
This matters because `--unwind 10` limits each entry of an inner loop, not the total.

### Fixed constant or set by an input

For the 155 loops that can exceed 10 trips, `trips_vary.py` asks whether the same loop can also
be left (loop condition false or `break`) after only 1 to 10 trips in some other run: the counter
is incremented at the loop head and `assert(!(1 <= __trips && __trips <= 10))` is put right after
the loop statement (ESBMC, `--unwind 11`, 30 s).

- yes, 128 loops (106 uncapped, 22 capped): the trip count changes from run to run, so it is set
  by an input or a nondeterministic choice.
- no such run found, 22 loops (all in plain files). By reading the code: 14 are the
  `soft_float_*` loops, which are left with `goto while_N_break`, a label after my inserted check,
  so the check is never reached (a flaw of this check, not a property of the loop; their count
  depends on the input `m` by reading). The other 8: `mono-crafted_11`, `functions_1-1`,
  `interleave_bits` (fixed by constants), `nested_delay_notd2` marker 2 (fixed: 20 trips per entry),
  `diamond_1-1` (49 or 99 trips depending on the parity of an input, never 10 or fewer),
  `bh2017-ex-add` and `nested_delay_notd2` marker 1 (`while(1)` with no exit: run forever),
  `tree_del_rec` marker 1 (not read).
- timeout, 5 loops.

Of the 58 + 2 loops that can exceed 50 trips: 45 plain-file loops vary and have no input cap
(the loop can be made as long as wanted by choosing the input; I did not prove "any number",
only "more than 50"); 7 are in `_valuebound` files (inputs capped, so the count is finite);
6 plain loops are fixed or endless (from the list above); 2 are capped at 100.

### Join with the 2,016 wrong invariants (UAutomizer FALSE)

| loop at K = 10 | wrong invariants | accepted by ESBMC at bound 10 |
|---|---|---|
| can make more than 10 trips | 861 (729 uncapped, 132 capped) | 25 of 861 = 2.9% (uncapped only: 25 of 729 = 3.4%) |
| never more than 10 | 1,115 | 0 |
| unknown | 40 | 2 (both `sll-buckets-2_3.c`) |

ESBMC gave no answer at bound 10 on 1 of the 2,016 (on a "never" loop); it is in the
denominators above as not accepted. The 25 accepted: 4 are the `nested_delay_notd2_1.c` ones,
21 are the pointer-compared-with-zero ones on the linked-list programs (the other 2 of the 23 are
the unknown row).

## Task B: first failing trip

### Smallest rejecting bound

`firstfail_prep.py` lists every wrong invariant with the repo bracket; `firstfail_run.py` filled
the skipped bounds (ESBMC, 30 s, ascending from the last accepted bound, stopped at the first
REJECT). 78 distinct (loop, invariant) pairs needed new runs: 81 runs, 77 REJECT, 4 ACCEPT, no
timeout or error. No pair had a timeout or error below its first repo REJECT.

Per distinct pair (n = 1,713) / per sample (n = 2,016):

| smallest rejecting bound | pairs | samples | pairs uncapped (1,183) | pairs capped (530) |
|---|---|---|---|---|
| 1 | 1,134 | 1,278 | 734 | 400 |
| 2 | 483 | 618 | 366 | 117 |
| 3 | 71 | 89 | 60 | 11 |
| 4 | 2 | 2 | 1 | 1 |
| 5 | 1 | 1 | 1 | 0 |
| 6 to 10 | 0 | 0 | 0 | 0 |
| 11 to 20 | 0 | 0 | 0 | 0 |
| 21 to 50 | 4 (all at 21) | 4 | 4 | 0 |
| never up to 50, accepted at 50 | 7 | 10 | 7 | 0 |
| never up to 50, no answer at some bound | 11 | 14 | 10 | 1 |

Per sample, by model: Qwen3-0.6B (210): 1:146, 2:62, 3:1, 21-50:1. Qwen3-1.7B (225): 1:175,
2:47, 3:3. Qwen3-4B (210): 1:151, 2:47, 3:11, 5:1. Wonda-Qwen3-4B (1,371): 1:806, 2:462, 3:74,
4:2, 21-50:3, accepted at 50:10, no answer:14. Per-sample uncapped/capped:
`firstfail_summary.txt`.

### Smallest bound is not the same as the trip

`--unwind s` limits every loop. The 4 pairs at bound 21 all fail on the 2nd trip of the outer loop
of `nested_delay_notd2_1.c`; the inner loop `for (c = 0; c < SIZE; c++)` with `SIZE = 20` needs 21
unwindings before the outer loop can start its 2nd trip. Checked with `--unwindset`: outer 2 and
inner 21 rejects; outer 2 and inner 20, outer 1 and inner 21, outer 50 and inner 20 all accept
(file `audit/nested_delay_st0.c`).

`firsttrip_run.py` measured the trip itself for every pair with s >= 2: candidate
`(++__trips > t) || (inv)` at bound s, t = 1, 2, ..., s-1; the first t rejected is the first
failing trip (635 runs, no timeout or error). For 129 of the 1,695 rejected pairs the trip is
earlier than the bound: 102 pairs need bound 2 but fail on trip 1 (an earlier loop must run
once before the target is reached; checked by hand on `dijkstra-u_valuebound2_1.c` marker 2),
17 need bound 3 and fail on trip 2, 5 on trip 1, 1 needs 5 and fails on trip 1, the 4 above.

First failing trip, per pair (1,713): trip 1: 1,242; trip 2: 402; trip 3: 49; trip 4: 2;
not rejected up to 50: 18. Per sample (2,016): 1,413 / 520 / 57 / 2 / 24. No wrong invariant in
this data fails for the first time after trip 4. The counter counts all entries into the body in
the run, so for inner loops "trip" means the n-th entry overall, and the trip is the earliest
one seen within bound s; a run needing more unwinding could fail even earlier.

## Audits

- Task A, generated C read by hand (copies in `audit/`): `condmf_1.c` marker 1 and 2 (three loops
  in one program), `lcm1_unwindbound2_5.c` markers 2 and 3 (nested, shared counter),
  `egcd2-ll_valuebound50_2.c` marker 2 per entry (reset `__trips = 0;` placed right before the
  inner `while`), `egcd3-ll_valuebound1_5.c` marker 3, `soft_float_1-3a_cil_6.c` marker 2 (loop in
  a function called several times, goto exits), `freire2_valuebound10_6.c` (2 trips at most,
  checked by hand: a <= 10, x - s goes 10-3.25 = 6.75, then s = 12.25). In each the assert sits
  first in the loop body, before the original first statement, and `continue` does not occur in
  any of the 219 programs, so the counter goes up exactly once per entry into the body. The ESBMC
  trace for `condmf_1.c` marker 1, K = 5 (`audit/audit_condmf1_trace.txt`, `--no-slice`) shows
  `__trips` = 1..6 alongside `i` = 0..5 and the failure at 6.
- Task B: re-ran 10 random pairs (seed 0; 7 from the gap-filling set, 3 others), each at s-1
  and s: 20 of 20 gave the same verdict (`firstfail_audit.jsonl`). Raw ESBMC output for a REJECT
  shows the violated property is the `assert` function's `reach_error` (nested_delay rerun).
- Task C: numbers equal the expected ones; joins follow `src/analyze.py`.

## Incomplete or unverified

- 11 uncapped loops are unknown at K = 10 (49 at K = 50; 13 capped unknown at 50). Almost all
  are heap programs (`sll-*`, `dll-*`, `tree_del_rec`) or `egcd2/egcd3` with nested loops where
  ESBMC (unwind K+1 and 101) and UAutomizer (60 s) all timed out. Stopped per the 25-minute rule.
- Per-entry counts for the 66 inner loops: ESBMC phase only; 13 unknown at K = 10.
- The "left after 1-10 trips" check misses loops left by `goto`, `return` or `abort`; the 14
  soft_float results are therefore not evidence of a fixed count.
- The ESBMC timeouts were measured while the machine was busy (before 19:03).
- Tools that would have helped: CBMC or CPAchecker as a third opinion on the heap-program loops.

## What I would do next

Give UAutomizer more time (300 s) on the 11 loops unknown at K = 10; fix the exit check to put
the assertion after the `while_N_break` label; add programs whose loops run many trips and whose
wrong invariants fail late, since in this benchmark no rejected wrong invariant first fails after
trip 4 even though 155 of 362 loops can run past 10 trips.
