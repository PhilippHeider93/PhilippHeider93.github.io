---
title: How to ensure a test can fail
rank: 8
area: testing
group: build
date: 2026-12-14
summary: A test that cannot fail gives the same false assurance as a safeguard that cannot fail. These are the rules I use to prove that each test can catch the error that it is for.
takeaways: Red first: see the test fail on the old code before you trust it on the new code. | Add a positive control. An empty comparison passes for nothing at all. | Remove a line on purpose. If every test stays green, the test is weak or the line is not necessary. | Never rerun a test or weaken an assertion to get green. Find the cause.
related: ai-safeguard-fails-loud, ci-on-my-own-machine
---

A green test suite says that nothing we test is broken. It does not say that the tests can find anything. In one review, I found five checks in my own code base that could not fail. Each passed for any input, even the input it was written to catch.

This is the same problem as a [safeguard that fails silently](/posts/ai-safeguard-fails-loud/), one level lower.

**A test is trustworthy only after I have seen it fail for the right reason, on data that is not empty.**

## How a test that cannot fail looks

Four shapes are common. The second and the third were in that review of my own code:

- **The empty comparison.** The check loops over a list, and the list is empty. Nothing is compared, so nothing fails.
- **The test that pins an absence.** One green test asserted that a monitor check runs only when the source reports a value. The check was in no list at all and ran nowhere. The test made the missing check look intended.
- **The wrong place.** A required parameter was added, and the compiler raised no error, because that package excluded its tests from the type check.
- **The suite that ran nothing.** Every test was skipped, and the suite reported green.

In each shape, the check had no power to say "no". The rules below remove that gap.

## Rule 1: red first

Write the test before the fix, and run it on the old code. It must fail, for the reason that you expect. Then fix the code and see it pass.

A test that was never red proves nothing about the fix. My CI enforces a simple form of this rule: a commit that fixes a bug must contain a test.

That check looks at the commit, not at the order of events, so it can be met in a weak way. The rule I follow is stronger. I put the new test and the fix in one commit. I prove the red result by running the new test against the old source. The number of failing cases goes into the pull request. A separate test commit before the fix commit fails the CI check, and it proves nothing extra.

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

A positive control proves that the check can fire. For a check that must raise an alarm, feed it one known-bad case and assert that the alarm comes. The sketch shows both controls as small helpers. The names are illustrative.

```ts
interface Finding {
  id: string;
  message: string;
}

type Check = (input: readonly string[]) => Finding[];

// The comparison must see real data, not an empty list.
function assertSeesData(rows: readonly unknown[], what: string): void {
  if (rows.length === 0) throw new Error(`No ${what} loaded: the comparison would pass for nothing.`);
}

// The check must raise an alarm for an input that is known to be bad.
function assertCanFire(check: Check, knownBad: readonly string[]): void {
  if (check(knownBad).length === 0) throw new Error('The check stayed silent on a known-bad input.');
}
```

My CI applies the same idea to itself. A test phase must print a plan before it runs. Every planned gate must report. A suite that ran no test, even when all tests were skipped, counts as a failure. A committed `.only` fails the run for the same reason.

## Rule 3: remove a line on purpose

Change the code on purpose and run the tests. If they stay green, you have a surviving mutant. The method is short:

1. Pick one behaviour that the change must keep.
2. Break it on purpose: delete the line, invert the condition, or return a constant.
3. Run only the tests that should notice.
4. If a test is red, the mutant is killed. Restore the line.
5. If all tests are green, the mutant survived.

A survivor has two possible causes:

- The test is weak, and it does not see this behaviour.
- The line is not necessary.

My change notes list the mutants that I tried and which test killed each one. A reviewer can then check a claim such as "7 mutants killed" against the tests.

The second cause surprised me more than once. Once, I added a listener to stop a wait loop faster. When I removed it, every test stayed green, because the loop checked the same condition after each short pause. **The surviving mutant was not a missing test. The design was larger than the problem.** I deleted the listener.

Also look at what a test measures. I once had a test that checked the order of two branches in the source text. A mutation changed the behaviour and kept the text order, so the test stayed green. A test of the behaviour replaced it.

## Rule 4: ratchet coverage and skips

Test coverage and the number of skipped tests are a ratchet in my CI. Coverage can go up but not down, and skips can go down but not up. A change that breaks the ratchet fails, even when all tests pass.

## Rule 5: never get green by rerunning or weakening

When a test fails, two shortcuts give green: run it again until it passes, or weaken the assertion. Both hide the cause. I name the cause first. If a test is flaky, the flakiness is the bug.

In practice, this means four habits:

- Read a failed run down to its first failing assertion, and name the cause before any rerun.
- Call a test flaky only with proof: it also fails on the main branch, or it is a recorded flake.
- Treat a script error, such as a wrong database address, as an invalid result. It is neither red nor green.
- Move a test to another harness only when it is red there with the fix reverted.

## Rule 6: extend a test before you add one

More tests do not mean more safety. Before I write a new test, I search for tests of the same module and the same set-up. If one exists, I add a case or a table row to it. A standalone test needs a one-line note that names the closest existing test and says why it could not be extended. Test names describe behaviour, not a review round or a fix number. 

## What a killed mutant cannot prove

These rules do not prove that a suite is complete. A killed mutant shows that the tests see that one change, not every change. A positive control shows that a check can fire on one known input, not on all inputs. A coverage ratchet counts lines that ran, not errors that would be caught. Mutation by hand also covers only a few lines at a time. The rules make false assurance harder to reach. They do not remove the need for review.

## Where a validation team can start

A regulated IT department can start with three changes:

1. **Add the positive control to each validation script.** Qualification and migration checks often compare two sets. Make them fail when a set is empty.
2. **Ask for the red result in each review.** The pull request shows the failing test against the old code, with the count of failing cases.
3. **Run a mutation review on the code that guards the most risk.** Do it by hand for one afternoon. You do not need a tool to start.

## Treat tests as safeguards

I ask each test the two questions that I ask each safeguard: can it fail, and does it see real data? A green result that I cannot explain gets no trust.
