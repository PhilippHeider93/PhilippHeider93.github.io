---
title: Unknown is not zero: keeping missing values out of the data
rank: 5
area: honesty
group: trust
date: 2026-12-14
summary: Zero is a measurement. Unknown is the absence of one. Databases know this as NULL, and typed languages as an Option. This post shows how I keep the two apart in a product, with four kinds of unknown.
takeaways: A 0 says "we measured, and the result is zero". Use it only when that is true. | Name the kind of unknown: not measured, not set, not loaded or not checked. Each kind needs its own words on the screen. | Put the unknown into the type, so the compiler finds every place that ignores it. A total over partly unknown values is partly unknown. | Test each number on a screen with the case "the value does not exist".
related: ai-safeguard-fails-loud, numbers-are-harder-than-words
---

Software often stores "no value" as 0. It is convenient: the column needs no null, the chart needs a number, and the sum works.

But a 0 makes a statement: "We measured, and the result is zero." When nobody measured, the 0 is false, and nobody questions it, because it looks like data.

This is not new. SQL has NULL for it, Rust and Haskell have `Option` and `Maybe`, and TypeScript has `number | null`. The practice is to use them. This post adds a short list of the kinds of unknown that I needed, the places where a zero slips in, and the way a screen should show each.

## Four kinds of unknown

"Unknown" is not one thing. Each kind has a different cause, and a reader needs different words for each.

| Kind | Meaning | Example | Words on screen |
|---|---|---|---|
| Not measured | The value could exist, but nobody recorded it | A column added later, so older rows hold nothing | "not measured" |
| Not set | Nobody decided the value | A limit that no administrator has entered | "not set" |
| Not loaded | A measurement exists, but this read failed | A dashboard request that timed out | "not loaded" |
| Not checked | A check was due, but it did not run | A screening that was skipped because a service was down | "not checked" |

A measured zero is a fifth state, and it is the only one that may show a 0. A value that is still open also needs care. If the origin of a text is unsettled, the record says "unknown", not "none". "None" claims that someone checked.

## Where the zero gets in

A missing value rarely becomes a zero by one bad decision. It comes from a default that nobody questioned.

- **A schema default.** A column has a default of 0 and allows no null. Old rows and failed writes then become measured zeros.
- **A fallback in code.** An expression such as `value ?? 0` turns a missing value into a number at the first place that needs one. Later code cannot see the difference.
- **An error handler that returns an empty result.** The query fails, the handler returns an empty list, and the screen shows "0 results". A dashboard tile that shows 0 when its request fails starts a discussion about a fact that does not exist.
- **An aggregate that skips missing rows.** A database sum ignores null values without a warning, so the total looks complete.
- **A check result.** A green tick for "no findings" also appears when the check never ran. A check has three results, not two: checked with no problems, checked with problems, and not checked. They need different words and shapes, because some readers cannot see colour and a printout loses it.
- **A limit that is not set.** If the code reads it as "unlimited", a configuration error gives away unlimited use. If it reads it as 0, the error blocks every customer. The code must decide on purpose.

!figure[unknown-states] Three results, three shapes, three phrases. "Not checked" does not borrow the green of a real pass, and a tile that did not load says so.

My own cost records show a case. An older version of the code did not record the tokens that a provider read from its prompt cache, and it stored 0. For that period, a 0 means "never measured". Nobody can repair those rows, because the counts never existed. Today, a missing figure is stored with an explicit marker, such as "unreported", so that it does not pass as a measured zero.

## Rules that I use

1. Use null, or an explicit state, for "not measured". Use 0 only for a measured zero.
2. Make the type show the difference. A `number | null` forces each caller to handle the unknown case.
3. Show an unknown value in words: "not measured", "not loaded", "not checked". Never show "not checked" in green, because green means "verified".
4. When you add a field to old records, leave the old rows null or mark them "before this feature". Do not fill them with 0.

The cost is more code at each place that shows a value. Each new branch replaces a place where the old code reported something that nobody had measured.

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

The screen then shows "at least $12.40 (3 calls not measured)". "At least" is valid here because a cost cannot be negative. For a limit that is not set, the sketch below makes the decision explicit. The policy is only an example. The point is that the code must choose.

```ts
type Limit = { kind: 'set'; max: number } | { kind: 'notSet' };

function mayContinue(used: number, limit: Limit): 'yes' | 'no' | 'ask-an-operator' {
  if (limit.kind === 'notSet') return 'ask-an-operator'; // neither unlimited nor zero
  return used < limit.max ? 'yes' : 'no';
}
```

## Check it in your own data

For each number on a screen, ask: "What does the screen show when the value does not exist?" Write a test for that case, and watch it fail before you fix the screen. Then list every numeric column with a default of 0, and ask for each one if a zero is a measurement. State the gap in every total that a manager or an auditor reads, for example "42 of 45 records included". Treat a migration as a decision, and write what the old rows hold in the change record.

## Where the rule stops

These rules come from my own platform. I have not measured how often a false zero caused a wrong decision there. A null can also be misread, for example by an export tool that treats it as 0. And old rows with a false zero stay false: the fix is forward-only, so I label the period and do not repair it.

An auditor reads a record and believes it. A record that says "0 findings" is evidence that a check ran. If the check did not run, the record is false evidence. So a record must state what was not measured as plainly as what was.
