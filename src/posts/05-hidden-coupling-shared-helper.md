---
title: How I overcome hidden coupling by fixing the shared helper, not the caller
rank: 5
area: architecture
date: 2026-12-14
summary: When the same assumption lives in many places, a fix in one place makes the system disagree with itself. This is the rule that I use to fix such an assumption one time, in the correct place.
takeaways: A copied assumption is a coupling that the code does not show. | Fix it in the shared primitive, then check every caller again, because someone tuned some callers on the old behaviour. | If you cannot fix all callers now, record the debt by name. Never leave a silent difference. | A small test can stop new copies of the rule.
related: test-ai-judge-on-unseen-data, numbers-are-harder-than-words
---

Some decisions in a code base live in one shared place. Other decisions exist only as copies. From the outside, the two look the same, until somebody changes one copy.

## What a copied assumption looks like

These are typical examples:

- a token budget for model calls
- the decimal mark that a number reader expects
- a list of abbreviations that do not end a sentence, for example "e.g." or "Dr."
- a threshold for "similar enough"

Each copy starts as a good local decision. A developer needs the value, writes it, and the feature works. Months later, the system has five copies of the same idea. They look independent, but they must agree. That is a coupling, and nothing in the code shows it.

## How it breaks

A user reports a problem in one feature. A developer finds the cause: the local copy of the assumption is wrong. The developer fixes that copy, and the ticket closes.

Now the system disagrees with itself. One part splits a sentence after "Dr.", and another part does not. The first part gives a fact one ID, and the second part gives the same fact a different ID. The next bug appears in a feature that nobody changed.

**The fix was correct, and it made the system worse.** This is the classic trap of a legacy system: you touch one thing, and three other things break.

!figure[coupling] Before: three callers with three versions of one list. After: one shared list, and each caller checked again against it.

## My rule: fix the primitive, or name the debt

When I fix an assumption for one caller, I do one of two things:

1. **Fix the primitive.** Move the assumption into one shared place, make every caller use it, and then check each caller again.
2. **Record the debt.** If I cannot fix all callers now, I record a named follow-up with the list of callers.

I never leave a silent difference. The last part of step 1 is the part that people skip. A caller that someone tuned with the old value can become worse with the correct value. For example, somebody chose the threshold of a judge with the old sentence splitter. The new splitter makes some sentences longer, and the old threshold no longer fits. So the threshold needs a new measurement (see [the post about AI judges](/posts/test-ai-judge-on-unseen-data/)).

I call this rule *shared-primitive discipline*. The cost is real: a fix of one line becomes a fix plus a check of five callers. But you can see that cost, and you pay it one time. You cannot see the cost of a hidden coupling, and you pay it again with each new bug.

## How to find the copies

- Search for the literal value: the number, the list item, the regular expression.
- Search for the concept, not only the value. Two copies can have different values for the same idea.
- Read the tests. A test that pins a value often shows a copy that nobody remembers.

## An example

Before the fix, two modules each keep their own list:

```ts
// sentence-split.ts
const NO_BREAK_AFTER = ['e.g.', 'i.e.', 'Dr.'];

// fact-ids.ts: written later, copied from memory
const ABBREVIATIONS = ['e.g.', 'Dr.', 'Fig.'];
```

After the fix, one module owns the list, and both callers import it:

```ts
// text/abbreviations.ts: the only list. Callers import it, never extend it.
export const NO_SENTENCE_END_AFTER: readonly string[] = [
  'e.g.', 'i.e.', 'Dr.', 'Fig.', 'z. B.',
];
```

A small test stops new copies:

```ts
it('declares the abbreviation list in one module only', () => {
  const copies = sourceFiles()
    .filter((file) => file.path !== 'text/abbreviations.ts')
    .filter((file) => file.content.includes("'e.g.'"));
  expect(copies).toEqual([]);
});
```

The test is crude: it only finds copies that look like the original. But it makes the rule visible to the next developer, and that is its main job.

## What this means in practice

Before you close a bug, ask one more question: "Where else does the code make the same assumption?" If the answer is "nowhere", you can close the bug. If the answer is "in four other places", the bug is not one bug. It is a missed shared primitive.
