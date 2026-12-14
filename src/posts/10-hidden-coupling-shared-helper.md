---
title: A rule copied into many places: fix the shared helper, not one caller
rank: 10
area: architecture
group: build
date: 2026-12-14
summary: When the same assumption lives in many places, a fix in one place makes the system disagree with itself. This post describes my rule for such fixes, four examples to look for, and what the rule costs.
takeaways: A copied assumption is a coupling that the code does not show. This is the old problem that DRY and single source of truth address. | Fix it in the shared place, then check every caller again, because someone tuned some callers on the old behaviour. | If you cannot fix all callers now, record the debt by name, with an owner and a review date. | A small test can stop new copies, but a search for callers cannot find a private copy.
related: test-ai-judge-on-unseen-data, numbers-are-harder-than-words
---

Some decisions in a code base live in one shared place. Others exist only as copies. From the outside they look the same, until somebody changes one copy.

This is the known problem behind the DRY principle ("do not repeat yourself") and the idea of a single source of truth. The symptom has a name too: shotgun surgery, where one change needs edits in many places. The practice of listing what a change touches is impact analysis. This post adds a small rule on top: when I fix a copied assumption, I either fix the shared place and check every caller, or I write the debt down.

## What a copied assumption looks like

Each copy starts as a good local decision. A developer needs a value, writes it, and the feature works. Months later, the system has five copies of one idea. They look independent, but they must agree. Nothing in the code shows that.

## Four examples

These are four examples from my platform, not a full taxonomy.

- **A budget.** An output size cap was tuned on one model. A reasoning model can spend a small cap on thinking and return an empty reply, so the check does nothing. [Post 1](/posts/ai-safeguard-fails-loud/) covers this. The fix was one generous floor for all verifier calls.
- **A notation.** A grouped number such as "2 000" or "1'250" must be one number in every reader. When one reader splits it, a figure check compares the wrong values. I moved several readers onto one shared list of group marks.
- **A rule.** A comparison had its own rounding rule. A test over generated number pairs showed that it refused pairs that the shared rule accepts, all of them exact ties such as 10.25 against 10.2. I replaced the copy with a call to the shared rule.
- **A wording.** The text that tells a model its role was rendered in several places. One function now renders it for all writing paths, so they cannot drift apart.

## How it breaks

A user reports a problem in one feature. A developer finds that the local copy of the assumption is wrong, fixes that copy, and the ticket closes. Now the system disagrees with itself. One part splits a sentence after "Dr.", and another part does not. The next bug appears in a feature that nobody changed.

The fix was right, and it made the system worse.

!figure[coupling] One shared list instead of three copies | Where a sentence ends after an abbreviation, before and after the fix | The list entries are examples.

## My rule

When I fix an assumption for one caller, I do one of two things:

1. **Fix the shared place.** Move the assumption into one module, make every caller use it, and check each caller again.
2. **Record the debt.** If I cannot fix all callers now, I write a named follow-up with the list of callers, an owner and a review date.

The last part of step 1 is the one that people skip. A caller that someone tuned on the old value can get worse with the right value. For example, a judge threshold was chosen with the old sentence splitter. The new splitter makes some sentences longer, so the threshold needs a new measurement (see [the post about AI judges](/posts/test-ai-judge-on-unseen-data/)).

The cost is real: a fix of one line becomes a fix plus a check of five callers. You see that cost once. A hidden coupling costs you again with each new bug.

## How to find the copies

- Search for the literal value: the number, the list item, the regular expression.
- Search for the concept, not only the value. Two copies can have different values for one idea.
- Read the tests. A test that pins a value often shows a copy that nobody remembers.
- Do not trust a search for callers. A private reimplementation has no caller to find.

## An example

Before the fix, two modules each keep their own list:

```ts
// sentence-split.ts
const noBreakAfter = ['e.g.', 'i.e.', 'Dr.'];

// fact-ids.ts: written later, copied from memory
const abbreviations = ['e.g.', 'Dr.', 'Fig.'];
```

After the fix, one module owns the list, and both callers import it:

```ts
// text/abbreviations.ts: the only list. Callers import it, never extend it.
export const noSentenceEndAfter: readonly string[] = [
  'e.g.', 'i.e.', 'Dr.', 'Fig.', 'z. B.',
];
```

A small test stops new copies:

```ts
interface SourceFile {
  path: string;
  content: string;
}

declare function sourceFiles(): SourceFile[];
declare function it(name: string, body: () => void): void;
declare function expect(value: unknown): { toEqual(expected: unknown): void };

it('declares the abbreviation list in one module only', () => {
  const copies = sourceFiles()
    .filter((file) => file.path !== 'text/abbreviations.ts')
    .filter((file) => file.content.includes("'e.g.'"));
  expect(copies).toEqual([]);
});
```

The test is crude. It finds only copies that look like the original. But it makes the rule visible to the next developer.

## What the rule cannot catch

This is one developer's practice on one code base, and I have not counted the bugs that it prevented. A shared module has a cost of its own: it couples all callers to one decision, and a mistake in it reaches all of them. That is the reason for the second look at each caller.

Not every duplication is a problem. Two pieces of code that only look alike, but change for different reasons, are better left apart. Merging them gives a wrong abstraction.

## In a regulated team

Use the rule as part of change control. Keep a short register of shared conventions with an owning module for each: number formats, rounding, abbreviations, limits, standard wording. Attach an impact list to each change of a shared module, with every caller ticked off. Record which version of a shared module a calibration or validation used, so that a change makes the dependent validations visible. An auditor can then ask where a rule is defined and who checked its users.
