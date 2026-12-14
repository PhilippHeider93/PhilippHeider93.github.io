---
title: Why numbers are harder than words
rank: 4
area: numbers
date: 2026-12-14
summary: An AI model can paraphrase a sentence and keep its meaning. A number has no paraphrase. These are my lessons about numbers in real documents, in more than one language.
takeaways: The same value has many written forms, and one written form can have two values. | "Ambiguous" is a valid result. A guess is a silent error. | An ambiguous number must not confirm a claim, and it must not contradict a claim. | Compare values on their written digits, not on binary floating-point numbers, and compare a range end by end.
related: unknown-is-not-zero, hidden-coupling-shared-helper
---

Many claims in a regulated document contain a number: a dose, a rate, a sample size, a confidence interval. To check such a claim against its source, software must read the number in both texts. Then it must decide if the two numbers are the same.

This sounds like the easiest part of the job. In my experience, it is one of the most difficult parts. Words have synonyms, and a model can judge if two sentences mean the same. A number has no synonym: it is correct or it is wrong. But the same number can look different on each page.

## One value, many forms

The table shows written forms that I found in real documents.

| Written form | Possible values | Why |
|---|---|---|
| `1,250` | 1250 or 1.25 | English groups thousands with a comma. German uses the comma as the decimal mark. |
| `1.250` | 1.25 or 1250 | The same conflict, in the other direction. |
| `1'250` | 1250 | Swiss style: the apostrophe groups thousands. |
| `1 250` | 1250 | A thin space groups thousands in many style guides. |
| `0·55` | 0.55 | Some medical journals use a middle dot as the decimal mark. |
| `5–10` | 5 to 10 | An en dash makes a range. |
| `−1.7` | minus 1.7 | A true minus sign, which looks almost like a dash. |
| `1 Billion` | 10¹² or 10⁹ | In German, a Billion is 10¹². In English, a billion is 10⁹. |

## Three observations

### The document language is not enough

The first idea is easy: find the language of the document, then choose the decimal mark. This idea fails often. A German report quotes an English study. A table comes from a spreadsheet export with a different locale. A Swiss author writes in English and groups thousands with an apostrophe.

### Some forms have no correct reading

Without more context, `1,250` has two readings. No rule can decide between them. **A tool that guesses will be wrong in some documents, and it will be wrong without a signal.** That is the worst type of error in a check (see [the first post](/posts/ai-safeguard-fails-loud/)).

So I treat "ambiguous" as a valid result. An ambiguous number does not confirm a claim, and it does not contradict a claim. It tells a person to look. I call this rule *honest ambiguity*.

```ts
type ParsedNumber =
  | { kind: 'exact'; value: number }
  | { kind: 'ambiguous'; readings: { value: number; because: string }[] };

// One separator and exactly three digits after it: "1,250" or "1.250".
function readOneSeparator(written: string): ParsedNumber | null {
  const m = /^(\d{1,3})[.,](\d{3})$/.exec(written);
  if (m === null) return null;
  const head = m[1] ?? '';
  const tail = m[2] ?? '';
  return {
    kind: 'ambiguous',
    readings: [
      { value: Number(head + tail), because: 'it groups thousands' },
      { value: Number(`${head}.${tail}`), because: 'it is a decimal mark' },
    ],
  };
}
```

This function does not decide. It reports both readings. A later step can use context. For example, if the same table writes `0,5` in another cell, the comma is a decimal mark in that table. When no context decides, the result stays ambiguous.

The cost of this rule is more "please look" signals for the reviewer. In my experience, reviewers accept this cost when the signal says exactly why it appears.

### Small characters change the meaning

A hyphen, an en dash and a minus sign look almost the same, but they have different meanings. In the interval `(−4.2, −0.8)`, both ends are negative. A reader that drops the minus signs reads an interval from 0.8 to 4.2, which is a different result.

So the number reader must keep each character as it is. It must not "clean" the text before it reads it. For the same reason, I compare a range end by end, and I report which end differs.

!figure[number-readings] One written form, two readings. An honest reader returns both, and the result stays "ambiguous" until context decides.

## Rounding: the trap is in the computer, not on the page

A source says 2.675. The draft says 2.68. Is this a correct rounding? On paper, yes: you round half up, and 2.675 becomes 2.68.

In JavaScript, `(2.675).toFixed(2)` returns `"2.67"`. The reason is the binary format of floating-point numbers. The computer cannot store 2.675 exactly. It stores the nearest binary value, which is a little smaller than 2.675. A check that uses this function reports "the numbers differ". That is a false alarm on a correct number.

My solution is to round on the written digits, not on the binary number.

```ts
// Round a written decimal half up, on its digits, not on a binary float.
// Positive values only, to keep the example short.
function roundWritten(written: string, decimals: number): string {
  const [intPart = '0', fracPart = ''] = written.split('.');
  const kept = fracPart.padEnd(decimals + 1, '0').slice(0, decimals + 1);
  // Keep one digit more than needed, add 5 to it, then drop it: half up.
  const scaled = (BigInt(intPart + kept) + 5n) / 10n;
  const digits = scaled.toString().padStart(decimals + 1, '0');
  if (decimals === 0) return digits;
  return `${digits.slice(0, -decimals)}.${digits.slice(-decimals)}`;
}

roundWritten('2.675', 2); // '2.68', but (2.675).toFixed(2) === '2.67'
```

## What this means in practice

Readers trust numbers more than words. So a number check must be strict, and it must also say "I cannot decide" when the text does not decide. Read each number in its context, keep every character, compare on digits, and let a person decide what the text leaves open.
