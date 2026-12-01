# Pointer-versus-zero invariants: why UAutomizer refutes and ESBMC accepts them

All paths are relative to `/home/arelyx/cse216-project/experiments/nov23/x_pointer/`.
Every tool call is logged with its verdict and seconds in `runs.jsonl` (one JSON line per run).
`runs_failed_relative_path.jsonl` holds six first-attempt UAutomizer runs that failed in 0.05 s
because my wrapper passed a relative path. They are not results.

## Short answer

The 23 invariants are not valid C, so each tool answers under its own memory model. Neither
verdict says anything about the program as C defines it.

- C11 does not allow `<`, `>`, `<=` or `>=` between a pointer and the integer 0 (6.5.8p2 is a
  constraint, quoted below). gcc reports it with `-pedantic` and rejects it with `-pedantic-errors`.
- UAutomizer stores a pointer as a pair (base, offset). With the shipped setting
  "If two pointers are subtracted or compared they have the same base address = IGNORE", it
  translates `0 < p` as `0 == p.base && 0 < p.offset` (seen in the Boogie program it produces).
  A malloc'ed block always has a nonzero base, so `0 < p` is false for every non-null pointer.
  The failing paths show this: the pointer is non-null (base -1, -2 or -3, offset 0).
- ESBMC (with our flags `--no-pointer-check --force-malloc-success`) treats a heap pointer as a
  nonzero address and compares addresses, so `0 < p` is true. Without `--no-pointer-check`,
  ESBMC flags the comparison itself: "Relational comparison between pointers is only valid for
  pointers to the same object".
- If you switch UAutomizer's setting to ASSERTandASSUME, it also flags the comparison itself
  ("comparison of incompatible pointers") on all 17 distinct (loop, invariant) pairs. Switching
  it to ASSUME turns all six tested programs into TRUE, but only because nothing gets past the
  comparison: it proves both `p > 0` and `!(0 < p)` on the same tiny program.

If the 23 are set aside, the bound-10 count of wrong invariants that ESBMC accepted becomes
4 of 1,993 (0.20%), down from 27 of 2,016 (1.3%). All 4 are on `nested_delay_notd2_1.c`.

## Step 1. Identifying the 23, and all pointer relational comparisons

Script: `find_pointer_cmp.py` (output `step1_output.txt`; data `the23.jsonl`,
`pointer_cmp_all.jsonl`, table `pointer_cmp_all_table.txt`). It loads the files the same way
`src/analyze.py` does. To find pointers it parses each original program with Wonda's
`AstProgram` (the repo's `queries.build_program`) and collects identifiers and struct fields
declared with pointer type. Then it parses each invariant and flags any `<`, `>`, `<=`, `>=`
where one operand is such an identifier, a `->` field of pointer type, a pointer cast, `&x`, or
pointer arithmetic. My first attempt used plain pycparser, which failed on 218 of 219 programs
and found nothing, so I switched to `AstProgram`, which parsed all 219.

Cross-check (`crosscheck_listprograms.txt`): I listed every valid invariant on the 19 programs
that call malloc and contain `<` or `>` (364, counting `->`). All 49 flagged ones are in the
list. I read the unflagged ones on the linked-list programs, and each one compares an int
(`len`, `status`, `cond`, `rand()`) or uses `->` only. Name clashes (one name used for a pointer
in one scope and an int in another) are possible in principle, but I saw none in these programs.

Join: 3,935 valid candidates, all graded by both tools. 2,016 are UAutomizer FALSE. 27 of those
are ESBMC ACCEPT at k=10, and 23 of the 27 contain a pointer relational comparison. These are the 23:

| program | loop | invariant | copies | ESBMC k=1,2,5,10,20,50 |
|---|---|---|---|---|
| dll-queue-1_4.c | MARKER_1 | `0 < head` | 1 | A A A A A A |
| dll-queue-1_4.c | MARKER_2 | `0 < head` | 3 | A A A A A A |
| dll-queue-1_4.c | MARKER_3 | `0 < head` | 1 | A A A A A A |
| dll-rb-cnstr_1-2_4.c | MARKER_3 | `0 <= list` | 1 | A A A A T T |
| dll-simple-white-blue-2_2.c | MARKER_1 | `0 < x` | 2 | A A A A A A |
| dll-simple-white-blue-2_2.c | MARKER_1 | `0 <= x` | 1 | A A A A A A |
| dll-simple-white-blue-2_2.c | MARKER_4 | `0 < x` | 2 | A A A A A T |
| dll-simple-white-blue-2_2.c | MARKER_4 | `0 < x \|\| x == NULL` | 1 | A A A A A T |
| dll-simple-white-blue-2_2.c | MARKER_5 | `0 < x \|\| x == NULL` | 1 | A A A A A T |
| sll-01-1_8.c | MARKER_1 | `0 < end` | 1 | A A A A A A |
| sll-01-2_9.c | MARKER_1 | `0 < end` | 1 | A A A A A A |
| sll-buckets-2_3.c | MARKER_1 | `0 < bcki` | 3 | A A A A A T |
| sll-buckets-2_3.c | MARKER_2 | `0 < bcki` | 1 | A A A A A T |
| sll-buckets-2_3.c | MARKER_2 | `0 <= bcki` | 1 | A A A A A T |
| sll-buckets-2_3.c | MARKER_2 | `0 <= bcki && 0 <= item` | 1 | A A A A A T |
| sll-buckets-2_3.c | MARKER_4 | `0 < bcki` | 1 | A A A A A T |
| sll-buckets-2_3.c | MARKER_5 | `0 <= bcki` | 1 | A A A A A T |

(A = ACCEPT, T = TIMEOUT.) That is 23 candidates, 17 distinct (loop, invariant) pairs, and six
programs. Note that 5 of the 23 use `<=`, not `<`. ESBMC never rejects any of them, and from
k=20 on some of its runs time out.

Over all 3,935 valid candidates, 49 contain a relational comparison with a pointer operand, on
7 programs. Each comparison falls into one of three kinds: pointer vs literal 0 (30
occurrences), pointer vs another integer such as `1 <= x` (20), and pointer vs pointer such as
`end >= list` (5). Here is what each tool said about the 49:

| UAutomizer \ ESBMC k=10 | ACCEPT | REJECT |
|---|---|---|
| FALSE | 23 (the 23) | 6 (`end >= list` x5, `0 < end->next` x1) |
| ERROR | 17 | 3 |

UAutomizer gave TRUE on none of the 49. All 20 ERRORs are invariants comparing a pointer with a
nonzero integer (`1 <= x`, `1 <= bcki`, `1 <= head`, `0 <= bcki && bcki < 3`). I re-ran one
(`sll-queue-1_13.c` MARKER_3, `1 <= head`, `ua_default/sllqueue_m3_1le/`). It ends in
`ExceptionOrErrorResult: UnsupportedOperationException: unsupported INT, *~SLL~0` in the C
translator, so UAutomizer refuses to translate it, and these fall in the "no answer" pile.
I checked 1 of the 20.

## Step 2. UAutomizer's failing paths

Queries: `queries/*.c` (one per program, built with the repo's `correctness_query`) and
`queries23/p00..p16.c` (all 17 distinct pairs, index in `queries23/index.json`). The call is the
one from `src/full_grader.py` with `--full-output`, except that the working directory is kept
(`run_tools.py ua`). Outputs are `ua_default/<name>/` and `ua23_default/<pNN>/`, each with
`stdout.txt`, `Ultimate.log`, `UltimateCounterExample.errorpath`, `w.graphml` and `w.yml`.
Summary: `ua23_summary.txt`.

Result: 17 of 17 FALSE, which reproduces the stored verdicts (9.6 to 31.9 s each). In every
case the result is "a call to reach_error is reachable" from the integer-mode run. No bit-precise
retry happened. In the error path, the pointer has the value `{base:offset}` shown below at the
step where the assertion fails. In all 17 the pointer is non-null:

```
dll-queue-1_4 M1:  VAL [head={-1:0}, item={-1:0}, status=0]  ->  CALL assert(0 < head) -> reach_error()
dll-rb-cnstr  M3:  [L57] COND TRUE NULL != list; VAL [list={-1:0}] -> CALL assert(0 <= list)
sll-buckets   M1:  VAL [bcki={-1:0}, bucket={-3:0}] -> CALL assert(0 < bcki)
dll-simple-wb M5:  [L76] COND TRUE x != NULL; VAL [x={-2:0}] -> CALL assert(0 < x || x == NULL)
```

Null is `{0:0}` in this notation, as the path for dll-queue M3 shows (`item={0:0}` after
`item = head->next`). So UAutomizer does not claim the pointer is null. It refutes because, in
its model, a non-null pointer is "not greater than 0".

The Boogie translation shows why. I made a config copy (`configs/boogiedump/`) that adds the
Boogie Printer plugin to the toolchain and leaves every setting as shipped. Dumps are in
`boogie_dump/*.bpl`. Under the shipped setting (IGNORE):

```
0 <= p  ->  if {base:0,offset:0}!base == ~p~0!base && {base:0,offset:0}!offset <= ~p~0!offset then 1 else 0
0 < p   ->  if {base:0,offset:0}!base == ~p~0!base && {base:0,offset:0}!offset <  ~p~0!offset then 1 else 0
p < q   ->  if ~p~0!base == ~q~0!base && ~p~0!offset < ~q~0!offset then 1 else 0
malloc: ensures 0 != #res!base; ensures 0 == #res!offset;
```

(`dllqueue_m1.bpl` line 66 and `dllrb_m3.bpl` line 132 show the same form in the real queries.)
So any relational comparison between pointers with different bases is false, and the literal 0
is turned into the null pointer, whose base is 0.

## Step 3. The same-base setting

The allowed values come from the enum `CACSLPreferenceInitializer$CheckMode` in
`plugins/...cacsl2boogietranslator_0.3.0.jar`: `IGNORE`, `ASSUME`, `ASSERTandASSUME`
(`jar_strings/checkmode_strings.txt`). Among the shipped configs, 20 .epf files use IGNORE and 4
use ASSUME. Copies: `configs/samebase_ASSUME/` and `configs/samebase_ASSERTandASSUME/`. Each is a
full copy of `config/` with the setting changed in both `svcomp-Reach-32bit-Automizer_Default.epf`
and `..._Bitvector.epf` (the retry file), plus the Boogie printer. I passed the copies with
`Ultimate.py --config <dir>`, which keeps the wrapper's own logic, including the bit-precise
retry. Runner: `run_samebase.sh`, `run23.sh`.

| setting | 6 queries (`ua_samebase_*`) | 17 pairs (`ua23_*`) | reason given |
|---|---|---|---|
| IGNORE (shipped) | 6 FALSE | 17 FALSE | reach_error is reachable |
| ASSUME | 6 TRUE | not run | All specifications hold |
| ASSERTandASSUME | 6 FALSE | 17 FALSE | "comparison of incompatible pointers" at the invariant's line |

With ASSERTandASSUME the Boogie gains `assert {base:0,offset:0}!base == ~head~0!base;` before
the offset comparison. The FALSE now means that the comparison is invalid, not that reach_error
is reachable: the reach_error location is reported UNKNOWN (`stdout.txt` lines 176-177 in
`ua_samebase_ASSERTandASSUME/dllqueue_m1`). The repo's `RESULT_RE` would still count this as FALSE.
With ASSUME it becomes `assume {base:0,offset:0}!base == ~head~0!base;`, which is never
satisfiable for a malloc'ed pointer. Every path through the comparison is cut off, so the
TRUE is vacuous. The tiny tests confirm this: under ASSUME both `p > 0` and `!(0 < p)` are
proved TRUE. I re-ran the ASSUME run on dll-queue M1 and got TRUE again (`audit_rerun/`).

## Step 4. Tiny programs

Files: `tiny/t*.c` (two malloc'ed nodes `p`, `q`, then one assertion). Outputs:
`tiny/esbmc_out/`, `tiny/ua_default/`, `ua_samebase_*/t*`. In ESBMC "repo flags" means our
bounded check at k=10. "+ptr check" means the same flags minus `--no-pointer-check`.

| assertion | ESBMC repo flags | ESBMC +ptr check | UA IGNORE | UA ASSUME | UA ASSERTandASSUME |
|---|---|---|---|---|---|
| `p > 0` | ACCEPT | REJECT: same-object `SAME-OBJECT(p, 0)` | FALSE | TRUE | FALSE (incompatible pointers) |
| `0 < p` | ACCEPT | REJECT: same-object | FALSE | TRUE | FALSE (incompatible) |
| `p != 0` | ACCEPT | ACCEPT | TRUE | TRUE | TRUE |
| `0 <= p` | ACCEPT | REJECT: same-object | FALSE | TRUE | FALSE (incompatible) |
| `p < q` | ACCEPT | REJECT: same-object `SAME-OBJECT(p, q)` | FALSE | TRUE | FALSE (incompatible) |
| `q < p` | ACCEPT | REJECT: same-object | FALSE | TRUE | FALSE (incompatible) |
| `p < q \|\| q < p` | ACCEPT | REJECT: same-object | FALSE | TRUE | FALSE (incompatible) |
| `!(0 < p)` | REJECT | REJECT | TRUE | TRUE | FALSE (incompatible) |
| `(char*)p < (char*)p + 1` | ACCEPT | ACCEPT | TRUE | TRUE | TRUE |
| `(unsigned int)p > 0` | ACCEPT | ACCEPT | FALSE | FALSE | FALSE (reach_error) |

The two models can be read straight off this table. ESBMC places distinct objects at distinct
nonzero addresses and orders them: `0 < p` is always true, `p < q || q < p` is always true, and
`!(0 < p)` fails. UAutomizer makes every ordered comparison across different objects false: it
proves `!(0 < p)` but refutes `0 <= p`, which no single numbering of addresses could produce.
Both tools agree when the comparison stays inside one object (`(char*)p < (char*)p + 1`) and on
`p != 0`, which is valid C. Without `--force-malloc-success`, ESBMC rejects `0 < p` because
malloc may return NULL (`tiny/esbmc_out/t2_0_lt_p__no_force_malloc.txt`). The cast case
`(unsigned int)p > 0` is a side finding. UAutomizer translates it as
`(p.base + p.offset) % 4294967296 > 0` with an unbounded base, so a base of 2^32 makes it 0.
I did not pursue this further.

On the six real queries, ESBMC with the pointer check (`esbmc_real/`) gives REJECT on all six.
Three report the same-object violation at the invariant as the first failure. The other three
(dll-rb-cnstr, sll-01-1, sll-01-2) first hit an unrelated dereference failure. With
`--multi-property`, sll-01-1 and sll-01-2 list `same-object-violation.1` at line 19 (the
invariant), and dll-rb-cnstr lists it at line 62 (the invariant) when run at k=2. The k=10
multi-property run on dll-rb-cnstr timed out at 120 s. With our flags, all six are ACCEPT at
k=10 (0.3 to 3.9 s).

## Step 5. What the language says

`gcc 15.2.0 -std=c11 -pedantic -Wall -Wextra -c lang/cmp_zero.c` (`lang/gcc_output.txt`):

```
warning: ordered comparison of pointer with integer zero [-Wpedantic]     (0 < p, p > 0, 0 <= p)
warning: comparison between pointer and integer                           (1 <= p)
```

The same holds for gnu11 and c17. With `-pedantic-errors` these become errors
(`lang/gcc_pedantic_errors.txt`). `p != 0` gets no diagnostic.

N1570 (C11 draft; local copy and excerpts in `lang/n1570/`, `lang/n1570_excerpts.txt`):

- 6.5.8 Relational operators, Constraints, paragraph 2: "One of the following shall hold:
  both operands have real type; or both operands are pointers to qualified or unqualified
  versions of compatible object types." A pointer with the integer constant 0 matches neither
  case. Compare 6.5.9p2 for `==` and `!=`, which adds "one operand is a pointer and the other
  is a null pointer constant". 6.5.8 has no such case.
- 6.5.8 paragraph 5: "When two pointers are compared, the result depends on the relative
  locations in the address space of the objects pointed to. [...] In all other cases, the
  behavior is undefined." So comparing a pointer with a null pointer, or with a pointer into
  a different malloc'ed block, is undefined even when written in a form the constraint allows,
  for example `(SLL*)0 < p`, or `end >= list` across nodes.
- 5.1.1.3p1: "A conforming implementation shall produce at least one diagnostic message [...]
  if a preprocessing translation unit or translation unit contains a violation of any syntax
  rule or constraint". This is the warning gcc gives.

For reference, a native gcc build on x86-64 prints `0<p=1 0<=p=1` for a malloc'ed p
(`lang/run_cmp_output.txt`, -O0 and -O2). That is ESBMC's answer, but it is the behaviour of one
compiler on one machine, not a C guarantee.

## Step 6. Conclusion

These 23 are "not valid C, so each tool answers under its own memory model". The evidence:

1. The expression breaks a constraint of C11 6.5.8p2, and gcc reports it.
2. The failing paths show UAutomizer refuting with a non-null pointer. The Boogie shows its
   rule: an ordered comparison is true only when both pointers share a base. ESBMC instead
   compares flat nonzero addresses. The tiny tests show the two rules disagreeing on exactly
   this construct and agreeing on valid neighbours (`p != 0`, comparisons within one object).
3. When either tool is asked to check whether the comparison is meaningful, it reports the
   comparison itself as the error (ESBMC "same object", UAutomizer "comparison of incompatible
   pointers"). In neither tool is the error a counterexample to the invariant.

So the bounded check did not wrongly accept a false invariant, and UAutomizer did not wrongly
refute a true one. The 23 tell us nothing about the bounded-unwinding gap.

Bound curve, wrong invariants that ESBMC accepted (`other_pointer_ops.py`, `step6_output.txt`):

| k | as reported (of 2,016) | without the 23 (of 1,993) | without all 29 pointer-relational FALSE (of 1,987) |
|---|---|---|---|
| 1 | 737 (36.6%) | 714 (35.8%) | 709 (35.7%) |
| 2 | 119 (5.9%) | 96 (4.8%) | 96 (4.8%) |
| 5 | 27 (1.3%) | 4 (0.20%) | 4 (0.20%) |
| 10 | 27 (1.3%) | 4 (0.20%) | 4 (0.20%) |
| 20 | 26 (1.3%) | 4 (0.20%) | 4 (0.20%) |
| 50 | 10 (0.5%) | 0 | 0 |

The 4 left at k=5, 10 and 20 are all on `nested_delay_notd2_1.c` (`st == 0`, the long
disjunction, `a % 2 == 0 && b % 2 == 0`, `0 <= c && c < SIZE`). At k=50 none remain: all 10
accepted ones there were pointer comparisons.

Other "wrong" verdicts that rest on the same kind of comparison: 6 more of the 2,016 contain a
pointer relational comparison: `end >= list` (5, dll-rb-cnstr, pointers into different nodes,
undefined by 6.5.8p5) and `0 < end->next` (1, sll-01-1). ESBMC also rejects all six, so they
do not change any accepted-but-wrong count. They should still not be counted as "wrong
invariants" in a clean denominator. I also scanned all 3,935 valid candidates for other pointer
operations whose meaning depends on the memory model: pointer subtraction, pointer cast to an
integer, and pointer `==`/`!=` a nonzero constant. The scan found one, `x != 1`
(dll-simple-white-blue), with UAutomizer TIMEOUT, so it is not among the 2,016. Separately, the
20 pointer-vs-nonzero-integer invariants (`1 <= x`, ...) sit in the 291 "no answer" pile
because UAutomizer's translator throws on them. ESBMC accepts 17 of them at k=10.

## What is incomplete or unverified

- I ran the ASSUME setting only on the 6 queries and 10 tiny tests, not on all 17 pairs.
  ASSERTandASSUME and IGNORE were run on all 17.
- I checked the reason for UAutomizer ERROR on 1 of the 20 pointer-vs-nonzero-integer invariants.
- Pointer detection is a static scan of declarations by name. I cross-checked it by hand on the
  malloc programs but did not prove it complete.
- The ESBMC k=10 multi-property run on dll-rb-cnstr timed out at 120 s. I showed its
  same-object violation at k=2 instead.
- Audit re-runs: UA `0 <= p` under IGNORE (FALSE again), UA dll-queue M1 under ASSUME (TRUE
  again), ESBMC `!(0 < p)`, `0 < p` and `p < q || q < p` (same verdicts). All 6 per-program
  default UA runs were also repeated inside the 17-pair batch, with the same verdicts.

## Next step I would take

Add a syntactic filter to the candidate checker that rejects ordered comparisons involving a
pointer, as gcc `-pedantic-errors` already does. Report such candidates as "invalid" rather
than "wrong", and recompute the summary tables with them removed from both denominators.
