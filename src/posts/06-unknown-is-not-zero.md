---
title: Why "unknown" is not zero
rank: 6
area: honesty
date: 2026-12-14
summary: Zero is a measurement. Unknown is the absence of a measurement. When software stores both as 0, people make decisions on numbers that nobody measured. This post names four kinds of unknown and shows how to keep them apart.
takeaways: A 0 says "we measured, and the result is zero". Use it only when that is true. | Name the kind of unknown: not measured, not set, not loaded or not checked. Each kind needs its own words on the screen. | Put the unknown into the type, so the compiler finds every place that ignores it. A total over partly unknown values is partly unknown. | Test each number on a screen with the case "the value does not exist".
related: ai-safeguard-fails-loud, numbers-are-harder-than-words
---

Software often stores "no value" as 0. It is convenient: the column needs no null, the chart needs a number, and the sum works.

But a 0 makes a statement. It says: "We measured, and the result is zero." When nobody measured, the 0 is a false statement. It is also a statement that nobody will question, because it looks like data.

I call this an *unmeasured zero*. It can appear in any sector. Two examples are a claim amount stored as 0 when it is not known, and a failed screening stored as "no hit". The central idea is simple. Every number in a record needs a state beside it, and "unknown" has several kinds that must not share one symbol.

## Four kinds of unknown

"Unknown" is not one thing. Each kind has a different cause, and a reader needs different words for each.

| Kind | Meaning | Example | Words on screen |
|---|---|---|---|
| Not measured | The value could exist, but nobody recorded it | A column added later, so older rows hold nothing | "not measured" |
| Not set | Nobody decided the value | A limit or an allowance that no administrator has entered | "not set" |
| Not loaded | A measurement exists, but this read failed | A dashboard request that timed out | "not loaded" |
| Not checked | A check was due, but it did not run | A screening that was skipped because a service was down | "not checked" |

A measured zero is the fifth state, and it is the only one that may show a 0. A related case is a value that is still open. For example, the origin of a text can be unsettled. A record should then say "unknown", and never "none", because "none" claims that the origin was checked.

## Four places where an unmeasured zero hides

### Cost records

My usage records store the tokens of each AI call, also the tokens that the provider read from its prompt cache. An older version of the code did not record that number. It stored 0. So for that period, a 0 means "never measured", not "no cache hits". Nobody can repair the old rows, because the counts never existed. A query over a period that includes the fix mixes the old zeros with real values.

The opposite case also happened. A model that runs on your own hardware costs $0.00 for each call, and that zero is a real measurement. In the records, it looked the same as a model that somebody forgot to price. Now the record also stores why the cost is zero.

### Check results

A document check has three results, not two:

- checked, and no problems found
- checked, and problems found
- not checked

A screen that shows a green tick for "no findings" also shows one when the check never ran. These states need different words and different shapes. Colour alone is not enough, because some readers cannot see the difference, and a printout loses it.

### Dashboards

A dashboard tile reads a number from the server. When the request fails, the tile must show "not loaded", not 0. **A 0 on a dashboard starts a discussion about a fact that does not exist**, for example "Why did nobody use this feature last week?"

### Limits

A plan can have a limit that is "not set". If the code reads "not set" as "unlimited", a configuration error gives away unlimited use. If the code reads "not set" as 0, a configuration error blocks every customer. Both readings are wrong. "Not set" is its own state, and the code must decide on purpose what it does with it.

!figure[unknown-states] Three results, three shapes, three phrases. "Not checked" never borrows the green of a real pass, and a tile that did not load says so.

## How the zero gets in

Before the fixes, it helps to know the usual routes. In practice, an unmeasured zero rarely comes from one bad decision. It comes from a default that nobody questioned.

- **A schema default.** A column has a default of 0 and allows no null. Every old row and every failed write then becomes a measured zero.
- **A fallback in code.** An expression such as `value ?? 0` turns a missing value into a number at the first place that needs one. Later code cannot tell the difference.
- **An error handler that returns an empty result.** The query fails, the handler returns an empty list, and the screen shows "0 results".
- **An aggregate that skips missing rows.** A database sum ignores null values without a warning, so the total looks complete.
- **A chart that needs a number.** The charting library cannot draw a gap, so the developer fills it with 0.

Each route is a convenience for the developer and a cost for the reader. The rules below close these routes one by one.

## Rules that I use

1. Use null, or an explicit state, for "not measured". Use 0 only for a measured zero.
2. Make the type show the difference. A type like `number | null` forces each caller to handle the unknown case.
3. Never show an unknown value as a number. Use words: "not measured", "not loaded", "not checked".
4. Never show "not checked" in green. Green means "verified".
5. When you add a new field to old records, do not fill the old rows with 0. Leave them null, or mark them "before this feature".

The cost of these rules is more code at each place that shows a value. I accept it, because each new branch replaces a place where the old code reported something that nobody had measured.

## A total that admits what it does not know

The most difficult place is a total. A sum that skips unknown rows looks complete, and nobody sees the gap.

```ts
type Measured<T> =
  | { state: 'measured'; value: T }
  | { state: 'not_measured'; reason: string };

type Total = { known: number; notMeasured: number };

// A sum of partly unknown values is itself partly unknown: return both parts.
function totalCost(costs: Measured<number>[]): Total {
  let known = 0;
  let notMeasured = 0;
  for (const cost of costs) {
    if (cost.state === 'measured') known += cost.value;
    else notMeasured += 1;
  }
  return { known, notMeasured };
}

function formatTotal(total: Total): string {
  const sum = `$${total.known.toFixed(2)}`;
  if (total.notMeasured === 0) return sum;
  return `at least ${sum} (${total.notMeasured} calls not measured)`;
}
```

The screen then shows "at least $12.40 (3 calls not measured)". "At least" is correct, because a cost cannot be negative. The reader sees the gap and can decide whether it matters.

The same idea works for the other kinds. The next sketch gives each kind its own words and treats a limit that is not set as a decision, not as a number. The policy in it is only an example. The point is that the code must choose.

```ts
type UnknownKind = 'notMeasured' | 'notSet' | 'notLoaded' | 'notChecked';

function words(kind: UnknownKind): string {
  switch (kind) {
    case 'notMeasured':
      return 'not measured';
    case 'notSet':
      return 'not set';
    case 'notLoaded':
      return 'not loaded';
    case 'notChecked':
      return 'not checked';
  }
}

type Limit = { kind: 'set'; max: number } | { kind: 'notSet' };

function mayContinue(used: number, limit: Limit): 'yes' | 'no' | 'ask-an-operator' {
  if (limit.kind === 'notSet') return 'ask-an-operator'; // neither unlimited nor zero
  return used < limit.max ? 'yes' : 'no';
}
```

## A test that finds the problem

For each number on a screen, ask one question: "What does the screen show when the value does not exist?" Then write a test for that case. In my experience, this test fails on the first run more often than any other test.

## What this does not show

These rules come from my own platform, and I have not measured how often an unmeasured zero caused a wrong decision there. The rules do not make a measured value correct. They only keep a missing value from posing as one.

Three limits are worth knowing. A null can be misread too, for example by a report tool that treats it as 0 in an export. The word "at least" is valid only for values that cannot be negative. And old rows with a false zero stay false: the fix is forward-only, and I label the period instead of repairing it.

## How to apply this in your own team

A regulated IT department can start with a small review of its reporting data.

1. **Search the schema for defaults.** List every numeric column with a default of 0 and ask for each one: is a zero here a measurement?
2. **Name the kinds of unknown** that your data has, and agree on one phrase for each. The table above is a starting point.
3. **Check each report and each dashboard** for the case "the source is missing". Write the test first, and watch it fail.
4. **State the gap in every total** that an auditor or a manager reads, for example "42 of 45 records included".
5. **Treat a migration as a decision.** When you add a field, decide what the old rows hold, and write the decision in the change record.

Each step is small, and each leaves evidence that a reviewer can read.

## Why an auditor cares

An auditor reads a record and believes it. A record that says "0 findings" is evidence that a check ran. If the check did not run, the record is false evidence. So a record must state what was not measured as plainly as what was.
