---
title: Why "unknown" is not zero
rank: 6
area: honesty
date: 2026-12-14
summary: Zero is a measurement. Unknown is the absence of a measurement. When software stores both as 0, people make decisions on numbers that nobody measured.
takeaways: A 0 says "we measured, and the result is zero". Use it only when that is true. | Put "not measured" into the type, so the compiler finds every place that ignores it. | Show unknown values in words: "not measured", "not loaded", "not checked". Never as 0, and never in green. | A total over partly unknown values is partly unknown. Show how many values are not there.
related: ai-safeguard-fails-loud, numbers-are-harder-than-words
---

Software often stores "no value" as 0. It is convenient: the column needs no null, the chart needs a number, and the sum works.

But a 0 makes a statement. It says: "We measured, and the result is zero." When nobody measured, the 0 is a false statement. It is also a statement that nobody will question, because it looks like data.

I call this an *unmeasured zero*. It can appear in any sector, for example as a claim amount stored as 0 when it is not known, or a failed screening stored as "no hit". I found it in four different places in my own systems.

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

## A test that finds the problem

For each number on a screen, ask one question: "What does the screen show when the value does not exist?" Then write a test for that case. In my experience, this test fails on the first run more often than any other test.

## Why an auditor cares

An auditor reads a record and believes it. A record that says "0 findings" is evidence that a check ran. If the check did not run, the record is false evidence. So a record must state what was not measured as plainly as what was.
