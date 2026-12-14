---
title: How I overcome hidden coupling by fixing the shared helper, not the caller
rank: 12
area: architecture
date: 2026-12-14
summary: When the same assumption lives in many places, a fix in one place makes the system disagree with itself. This is the rule that I use to fix such an assumption one time, in the correct place, and four kinds of copied assumption to look for.
takeaways: A copied assumption is a coupling that the code does not show. Look for four kinds: a budget, a notation, a rule and a wording. | Fix it in the shared primitive, then check every caller again, because someone tuned some callers on the old behaviour. | If you cannot fix all callers now, record the debt by name, with an owner and a review date. | A small test can stop new copies of the rule, but a search for callers cannot find a private copy.
related: test-ai-judge-on-unseen-data, numbers-are-harder-than-words
---

Some decisions in a code base live in one shared place. Others exist only as copies. From the outside they look the same, until somebody changes one copy.

The problem is easy to state. A convention that many callers share, but that no module owns, is a coupling that nobody can see. The central idea is one rule. When you fix such a convention, fix the shared primitive and check every caller again. If you cannot, write the debt down by name.

## What a copied assumption looks like

These are typical examples:

- a token budget for model calls
- the decimal mark that a number reader expects
- a list of abbreviations that do not end a sentence, for example "e.g." or "Dr."
- a threshold for "similar enough"

Each copy starts as a good local decision. A developer needs the value, writes it, and the feature works. Months later, the system has five copies of the same idea. They look independent, but they must agree. That is a coupling, and nothing in the code shows it.

## Four kinds of copied convention

It helps to know what to look for. I use four kinds. Each has a case from my own platform.

- **A budget.** A size limit that was tuned on one model. A verifier that checks a claim needs room to think before it gives its verdict. With a very small output cap, a reasoning model can use the whole cap on thinking and return an empty reply. The parser then abstains, and the check silently does nothing. The rule I follow for verifier calls is a generous floor for the output size, even when the verdict is one line.
- **A notation.** How a number is written. A grouped number such as "2 000" or "1'250" must be one number in every reader. When one reader splits it into two, a figure check can compare the wrong values. I moved several readers onto one shared list of group marks.
- **A rule.** A calculation that decides "the same". In one feature, a comparison had its own rounding rule. A test over generated number pairs showed that it refused pairs that the shared rule accepts. Every difference was an exact tie, such as 10.25 against 10.2. I replaced the copy by a call to the shared rule.
- **A wording.** Text that tells a model who it is. The main writer once ran with a generic persona and never saw the instructions of its own agent. Later, one function rendered the persona text for the writing paths, so that they cannot drift apart.

A further case shows the same trap in a request option. One request option was copied into the main writer and into each verifier. When a new model generation refused that option, a fix in the writer alone would have broken every verifier on the same model. One rule table now answers for both.

## How it breaks

A user reports a problem in one feature. A developer finds the cause: the local copy of the assumption is wrong. The developer fixes that copy, and the ticket closes.

Now the system disagrees with itself. One part splits a sentence after "Dr.", and another part does not. The first part gives a fact one ID, and the second part gives the same fact a different ID. The next bug appears in a feature that nobody changed.

**The fix was correct, and it made the system worse.** This is how a legacy system breaks: you touch one thing, and three other things fail.

!figure[coupling] Before: three callers with three versions of one list. After: one shared list, and each caller checked again against it.

## My rule: fix the primitive, or name the debt

When I fix an assumption for one caller, I do one of two things:

1. **Fix the primitive.** Move the assumption into one shared place, make every caller use it, and then check each caller again.
2. **Record the debt.** If I cannot fix all callers now, I record a named follow-up with the list of callers.

I never leave a silent difference. The last part of step 1 is the one that people skip: a caller that someone tuned on the old value can become worse with the correct value. For example, somebody chose the threshold of a judge with the old sentence splitter. The new splitter makes some sentences longer, and the old threshold no longer fits. So the threshold needs a new measurement (see [the post about AI judges](/posts/test-ai-judge-on-unseen-data/)).

I call this rule *shared-primitive discipline*. The cost is real: a fix of one line becomes a fix plus a check of five callers. But you can see that cost, and you pay it once. You cannot see the cost of a hidden coupling, and you pay it again with each new bug.

A recorded debt needs a name, an owner and a date. Exceptions to my schema drift check carry an owner and a review date. After that date, the build turns red unless I justify the exception again with a measurement.

## How to find the copies

- Search for the literal value: the number, the list item, the regular expression.
- Search for the concept, not only the value. Two copies can have different values for the same idea.
- Read the tests. A test that pins a value often shows a copy that nobody remembers.
- Do not trust a search for callers. A private reimplementation has no caller to find. In one case, a script broke a safety rule for months. It did not call the shared helper but carried its own local version, so every search for callers came back clean.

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

The test is crude: it only finds copies that look like the original. But it makes the rule visible to the next developer, and that is its main job.

## What this does not show

This is one developer's practice on one code base, and I have not counted how many bugs it prevented. A shared primitive has a cost of its own: it couples all callers to one decision. A mistake in it reaches all of them at once. That is the reason for the second look at each caller.

Not every duplication is a problem. Two small pieces of code that only look alike, but change for different reasons, are better left apart. A merge of such code produces a wrong abstraction. The test in this post also finds only copies that look like the original. It is a reminder, not a proof.

## How to apply this in your own team

A regulated IT team can use the rule as a part of change control.

1. **Keep a short register of shared conventions.** For each one, name the owning module: number formats, rounding, abbreviations, limits, wording of standard texts.
2. **Attach an impact list to a change of a primitive.** The list names every caller, and the reviewer ticks each one off.
3. **Record which version of a primitive a calibration or validation used.** When the primitive changes, the dependent validations become visible.
4. **Write an unfixed difference as a debt.** It has a name, an owner, a review date and a consequence when the date passes.
5. **Add one guard test per primitive.** It does not need to be clever. It needs to fail when somebody adds a new copy.

These steps give an auditor a clear answer to the question: "Where is this rule defined, and who checked everyone who uses it?"

## One more question before you close a bug

Before I close a bug, I ask: "Where else does the code make the same assumption?" If the answer is "nowhere", the bug is closed. If the answer is "in four other places", it was never one bug. It was a missing shared primitive.
