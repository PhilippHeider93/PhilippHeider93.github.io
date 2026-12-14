---
title: Tests that can fail: five checks and their limits
rank: 8
area: testing
group: build
date: 2026-12-14
summary: A green suite says that nothing we test is broken. It does not say that the tests can find anything. These are the checks I use to see that a test can catch the error that it is for.
takeaways: Red first: see the test fail on the old code before you trust it on the new code. | Add a positive control. An empty comparison passes for nothing at all. | Break a line on purpose, as a hand-made mutation test. If every test stays green, the test is weak or the line is not needed. | Never rerun a test or weaken an assertion to get green. Find the cause first.
related: ai-safeguard-fails-loud, ci-on-my-own-machine
---

In one review, I found five checks in my own code base that could not fail. Each passed for any input, even the input it was written to catch. The question "can this test fail?" is old. Red-green-refactor, mutation testing and test-suite audits all ask it. This post lists the habits that I use, and says where each one is weak.

This is the same problem as a [safeguard that fails silently](/posts/ai-safeguard-fails-loud/), one level lower. A test is trustworthy only after I have seen it fail for the right reason, on data that is not empty.

## Four ways a test cannot fail

- **The empty comparison.** The check loops over a list, and the list is empty. Nothing is compared, so nothing fails.
- **The test that pins an absence.** One green test asserted that a monitor check runs only when the source reports a value. The check was in no list at all and ran nowhere. The test made the missing check look intended.
- **The wrong place.** A required parameter was added, and the compiler raised no error, because that package excluded its tests from the type check.
- **The suite that ran nothing.** Every test was skipped, and the suite reported green.

## Habit 1: red first

Write the test before the fix, and run it on the old code. It must fail, for the reason that you expect. Then fix the code and see it pass. A test that was never red says nothing about the fix.

My CI has one blocking rule: a commit that fixes a bug must also change a test file. This is weak, because it looks at the commit and not at the order of events.

My house rule is stronger. The new test and the fix go in one commit, and I run the new test against the old source to see it red. I note the result in the pull request. A check for "red without the fix" also exists, but it only advises. Red-then-green in two commits is common practice and is good evidence. My rule is a preference, and it is not the only valid way.

## Habit 2: add a positive control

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

For a check that must raise an alarm, feed it one known-bad case and assert that the alarm comes. The sketch shows both controls as small helpers. The names are illustrative.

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

My CI applies the same idea to itself. A test phase must print a plan before it runs, and every planned gate must report. A suite that ran no test counts as a failure. A committed `.only` fails the run.

## Habit 3: break a line on purpose

This is mutation testing, done by hand. Tools such as Stryker (JavaScript and TypeScript) and PIT (Java) generate many small changes to the code and report which ones no test notices. They are the right choice for broad coverage of a code base.

I used hand-written mutants because my aim was narrow: a few checks that guard the most risk, where I know which behaviour must not change. I have no mutation-testing tool in the pipeline. That is a gap, and a tool would cover more code than I can by hand.

The method:

1. Pick one behaviour that the change must keep.
2. Break it on purpose: delete the line, invert the condition, or return a constant.
3. Run the tests that should notice.
4. If a test is red, the mutant is killed. Restore the line.
5. If all tests are green, the mutant survived.

A survivor has two possible causes: the test is weak, or the line is not needed. My change notes list the mutants that I tried and which test killed each one, so a reviewer can check the claim.

The second cause was a surprise more than once. Once, I added a listener to stop a wait loop faster. When I removed it, every test stayed green, because the loop checked the same condition after each short pause. The design was larger than the problem, and I deleted the listener.

## Habit 4: ratchet coverage and skips

Coverage can go up but not down, and the count of skipped tests can go down but not up. A change that breaks the ratchet fails, even when all tests pass.

## Habit 5: do not rerun or weaken to get green

When a test fails, two shortcuts give green: run it again, or weaken the assertion. Both hide the cause. Quarantining a flaky test and tracking it is normal practice, and I do it. The rule is narrower: I never retry until it passes. I read the failure down to the first failing assertion and name the cause first. I call a test flaky only with proof, such as a failure on the main branch too.

A script error, such as a wrong database address, is an invalid result. It is neither red nor green.

## Extend before you add

Before I write a new test, I search for tests of the same module and set-up. If one exists, I add a case or a table row. A standalone test needs a one-line note that names the closest existing test and why it could not be extended.

## What these checks do not show

A killed mutant shows that the tests see that one change, not every change. A positive control shows that a check can fire on one known input. A coverage ratchet counts lines that ran, not errors that would be caught. Hand-made mutants cover few lines. None of this replaces review.

## For a validation team

Add the positive control to each validation script, because qualification and migration checks often compare two sets. Ask for the red result in each review. Run a mutation review, by hand or with a tool, on the code that guards the most risk. This fits a risk-based assurance approach: spend the effort where a silent failure costs most.
