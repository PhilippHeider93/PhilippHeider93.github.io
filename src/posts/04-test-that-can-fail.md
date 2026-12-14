---
title: How to ensure a test can fail
rank: 4
area: testing
date: 2026-12-14
summary: A test that cannot fail gives the same false assurance as a safeguard that cannot fail. These are the rules I use to prove that each test can catch the error that it is for.
takeaways: Red first: see the test fail on the old code before you trust it on the new code. | Add a positive control. An empty comparison passes for nothing at all. | Remove a line on purpose. If every test stays green, the test is weak or the line is not necessary. | Never rerun a test or weaken an assertion to get green. Find the cause.
related: ai-safeguard-fails-loud, ci-on-my-own-machine
---

A green test suite says that nothing we test is broken. It does not say that the tests can find anything. In one review, I found five checks in my own code base that could not fail. Each passed for any input, even the input it was written to catch.

This is the same problem as a [safeguard that fails silently](/posts/ai-safeguard-fails-loud/), one level lower.

## Rule 1: red first

Write the test before the fix, and run it on the old code. It must fail, for the reason that you expect. Then fix the code and see it pass.

A test that was never red proves nothing about the fix. My CI enforces a simple form of this rule: a commit that fixes a bug must contain a test.

## Rule 2: add a positive control

Many checks compare two lists, and the comparison passes when both lists are empty. So a test can be green because the data did not load.

```ts
// Green also when both tables are empty: this alone proves nothing.
it('every service rate has a baseline rate', () => {
  for (const rate of serviceRates()) expect(baselineRates()).toContainEqual(rate);
});

// The positive control: the comparison must see real rows.
it('compares real rows', () => {
  expect(serviceRates().length).toBeGreaterThan(0);
});
```

A positive control proves that the check can fire. For a check that must raise an alarm, feed it one known-bad case and assert that the alarm comes.

## Rule 3: remove a line on purpose

Change the code on purpose, for example delete a line or invert a condition, and run the tests. If they stay green, you have a surviving mutant. There are two possible causes:

- The test is weak, and it does not see this behaviour.
- The line is not necessary.

The second cause surprised me more than once. Once, I added a listener to stop a wait loop faster. When I removed it, every test stayed green, because the loop checked the same condition after each short pause. **The surviving mutant was not a missing test. The design was larger than the problem.** I deleted the listener.

Also look at what a test measures. I once had a test that checked the order of two branches in the source text. A mutation changed the behaviour and kept the text order, so the test stayed green. A test of the behaviour replaced it.

## Rule 4: ratchet coverage and skips

Test coverage and the number of skipped tests are a ratchet in my CI. Coverage can go up but not down, and skips can go down but not up. A change that breaks the ratchet fails, even when all tests pass.

## Rule 5: never get green by rerunning or weakening

When a test fails, two shortcuts give green: run it again until it passes, or weaken the assertion. Both hide the cause. I name the cause first. If a test is flaky, the flakiness is the bug.

## Treat tests as safeguards

I ask each test the two questions that I ask each safeguard: can it fail, and does it see real data? A green result that I cannot explain gets no trust.
