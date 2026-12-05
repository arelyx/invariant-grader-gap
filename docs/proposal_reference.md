# Revised proposal: how often does a bounded check accept a wrong loop invariant?

CSE 216, Team 10. Reference notes drafted by AI on 11 November 2026. Not for submission. Course policy requires submitted text to be written by the team.

## 1. How we got here

Our proposal of 26 October was to train a small AI model to predict whether an answer would pass an automatic checker. Professor Fremont's feedback on 28 October was that it needed to connect to the class. He was right. The proposal had no formal methods in it.

We dropped that plan and read recent papers that use formal verification tools to train AI models. In each paper we read the limitations section, looking for something the authors said might be a problem and did not measure. We found one, described in section 4.

The new project is a measurement. We do not train a model. That is a change of scope from the proposal.

## 2. The ideas, on one example

Everything in this project can be shown on this loop.

```c
int i = 0;
while (i < 100) {
    i = i + 1;
}
```

The loop goes around 100 times. At the start of the first trip `i` is 0. At the start of the second trip `i` is 1. At the start of the last trip `i` is 99.

### Loop invariant

A loop invariant is a statement about the variables that is true at the start of every trip around the loop.

`i >= 0` is a loop invariant of the example. It is true on all 100 trips.

`i < 50` is not. It is true on the first 50 trips, when `i` is 0 through 49. On trip 51, `i` is 50 and the statement is false.

Loop invariants matter because they are how a verification tool proves things about a loop without following it trip by trip. Finding a good one is the hard part, which is why people now ask AI models to write them.

### Wrong loop invariant

When an AI model is asked for a loop invariant, it sometimes writes a statement that is not true on every trip, like `i < 50`. We call that a wrong loop invariant.

### The full verifier

To find out whether an invariant is wrong, we use a program called UAutomizer. It reasons about every trip the loop could ever make, for every possible input. It gives one of three answers. "True" means the statement holds on every trip. "False" means it found a trip where the statement fails. No answer means it ran out of time.

For `i < 50` it answers false and points to trip 51.

UAutomizer is one of the tools in SV-COMP, the yearly competition for software verification tools. We use the version entered in the 2025 competition. It takes about 7.5 seconds per invariant.

In this project, "wrong" means "UAutomizer answered false".

### The bounded check

A bounded check is a faster and lazier way to test the same thing. You pick a number, called the bound. The checker looks only at that many trips around the loop and ignores everything after them. The technique is called bounded model checking.

We use a program called ESBMC for this. With a bound of 10 on the example, it looks at trips 1 through 10, where `i` is 0 through 9, and nothing else. It takes about 0.4 seconds.

### Accept

"Accept" means the bounded check found no problem in the trips it looked at.

Give ESBMC the wrong invariant `i < 50` with a bound of 10. On trips 1 through 10, `i` is at most 9, so `i < 50` is true on all of them. ESBMC reports success. It has accepted a wrong invariant, because the trip where the invariant breaks, trip 51, is past the bound.

## 3. Why anyone would use the lazier check

One way to train an AI model to write loop invariants works like this. The model writes an invariant. A checker gives it a score. The training process then adjusts the model so that the kind of answer that scored well becomes more likely. This repeats a very large number of times.

Two things follow. The checker has to be fast, because it is called on every answer the model writes. And the checker's mistakes get taught to the model. If the checker accepts a wrong invariant, the model is rewarded for writing it and will write more like it.

A paper called Loop-R1 trains a model this way. Part of its score comes from an ESBMC bounded check with a bound under 10. The authors chose it for speed.

## 4. The open question

The Loop-R1 authors say in their limitations section that the bounded check "may introduce false positives by accepting invariants that hold only under bounded execution". In the words of section 2, it may accept wrong invariants like `i < 50`. They give no number for how often.

Our question:

**When an AI model writes a loop invariant that is false, how often does a checker that only looks at the first few trips around the loop fail to notice?**

We found no earlier paper that reports this number. We have not searched exhaustively.

## 5. What we did

We used a published collection of 219 C programs containing 362 loops, called InvBench. It is the collection used by Wonda, a paper that trains AI models to write loop invariants.

We asked four AI models to write invariants for every loop. All four come from Qwen3, a family of freely downloadable models. Three are the standard models in small, medium and larger sizes. The fourth is the larger one after Wonda's authors trained it further on loop invariants.

A model's output is partly random, so asking it the same question twice can give two different invariants. We asked each standard model once per loop and the Wonda model eight times per loop. That gave 3,982 invariants. Of those, 3,935 were valid C that the tools could read.

To test an invariant, we insert it into the program as a check at the start of each trip around the loop. We then give that program to both tools. UAutomizer gets 30 seconds, or 120 seconds on the loops Wonda's authors mark as hard. ESBMC gets 30 seconds, and we run it six times with bounds of 1, 2, 5, 10, 20 and 50.

## 6. What we found

### How often

UAutomizer answered true on 1,628 invariants and false on 2,016. It gave no answer on 291.

We took the 2,016 wrong invariants and counted how many ESBMC accepted at each bound. The last column shows the price of a larger bound: of the 1,628 correct invariants, the share on which ESBMC ran out of time and gave no answer.

| Bound | Wrong invariants accepted (of 2,016) | Correct invariants with no answer |
|---|---|---|
| 1 | 737 (36.6%) | 1.8% |
| 2 | 119 (5.9%) | 2.8% |
| 5 | 27 (1.3%) | 9.0% |
| 10 | 27 (1.3%) | 12.8% |
| 20 | 26 (1.3%) | 24.6% |
| 50 | 10 (0.5%) | 41.7% |

Two things stand out. Most wrong invariants fail on the first or second trip, so even a bound of 2 catches 94% of them. And a large bound is expensive. At a bound of 50, ESBMC fails to answer on 42% of the correct invariants, and its average time per check is longer than UAutomizer's typical time.

### Why the 27 were accepted

We expected every accepted wrong invariant to look like `i < 50`: true for the first few trips, false later. Only 4 of the 27 are like that. They hold for at least 20 trips and fail before trip 50. All four are on the same program.

The other 23 are a different kind of thing. They all say that a memory address is greater than zero, for example `0 < head` where `head` points to the start of a linked list. UAutomizer says this can be false. ESBMC says it is true at every bound we tried. The two tools disagree about how memory addresses behave in C, and the bound has nothing to do with it. We do not yet know which tool is right.

### Short loops

In 103 of the 362 loops, the program itself contains a counter that stops the loop after a fixed number of trips. In 77 of them that number is 10 or less, so a bound of 10 sees every trip and cannot be fooled. All 27 accepted wrong invariants are in the 259 loops that have no such counter. Counting only those loops, the rate at a bound of 10 is 27 out of 1,408, which is 1.9%.

### A disagreement in the other direction

On 34 invariants, UAutomizer answered true and ESBMC found a trip where the invariant fails.

We looked closely at three of them. In all three the cause is the size of an `int`. In C on ordinary hardware an `int` cannot hold a number above 2,147,483,647. Adding 1 to that value gives -2,147,483,648. ESBMC includes this behaviour and finds a trip where a variable the invariant says is positive wraps around to negative. UAutomizer did not report that trip. When we told ESBMC to treat integers as having no upper limit, it agreed with UAutomizer on all three.

We have not checked the other 31.

### A side result

The bounded check is useful for choosing among several answers. With eight invariants per loop from the Wonda model, taking the first one gives a correct invariant on 168 of the 362 loops (46%). Taking the first one that ESBMC accepts at a bound of 10 gives 253 (70%). The most possible, if we always picked a correct one whenever any of the eight was correct, is 277 (77%).

## 7. What we do not know yet

The effect we set out to measure showed up on 4 invariants from one program. That is too few to give a rate.

We do not know how many trips the 259 loops without a counter make. If most of them finish within 10 trips, this collection of programs cannot show the effect at all, and the low number says more about the programs than about bounded checks.

Loop-R1's code is not public. We rebuilt its bounded check from one sentence in the paper. Its score also includes a second check, done with a different tool, that we did not build.

UAutomizer gave no answer on 291 invariants. ESBMC accepted 109 of them at a bound of 10. Some of those may be wrong.

All four models come from one family.

## 8. What we will do next

1. **Find out which tool is right about `0 < head`.** If ESBMC is wrong about memory addresses, those 23 are a flaw in the tool. If UAutomizer is wrong, they were never wrong invariants.
2. **Rerun the 34 with integers that have no upper limit.** This tells us whether the size of an `int` explains all of them or only the three we checked.
3. **Measure how many trips each of the 259 loops makes.** If they are all short, we add programs with long-running loops and repeat the measurement there.
4. **Give UAutomizer more time on the 291 it could not answer.**
5. **Add a model from a different family,** if time allows.

Dates: second check-in the week of 30 November, final numbers and slides by 4 December, presentation 9 December, report 11 December.

## Sources

- Loop-R1 preprint: https://www.ai2wj.com/data/Loop-R1-preprint.pdf
- Wonda: arXiv 2603.15510
- Quokka / InvBench: arXiv 2509.21629
- ESBMC: https://github.com/esbmc/esbmc
- Code and raw results: https://github.com/arelyx/invariant-grader-gap
