---
title: Reading numbers in real documents: written forms, ambiguity and rounding
rank: 4
area: numbers
group: trust
date: 2026-12-14
summary: An AI model can paraphrase a sentence and keep its meaning. A number has no paraphrase. These are my lessons about numbers in real documents, in more than one language.
takeaways: The same value has many written forms, and one written form can have two values. | "Ambiguous" is a valid result. A guess is an error that nobody sees. | An ambiguous number must not confirm a claim, and it must not contradict a claim. | Compare values on their written digits with a decimal type, not on binary floats, and match the rounding rule to the document.
related: unknown-is-not-zero, hidden-coupling-shared-helper
---

Many claims in a regulated document contain a number: an amount, a dose, a rate, a count, an interval. To check such a claim against its source, software must read the number in both texts. Then it must decide if the two numbers are the same.

This looks like the easiest part of the job. It is one of the hardest. Words have synonyms, and a model can judge whether two sentences mean the same. A number has no synonym, yet the same number can look different on each page.

Banks know this from payment files: `1.250,00` and `1,250.00` are the same amount, but `1,250` alone is not clear.

## One value, many forms

The table shows written forms that I found in real documents.

| Written form | Possible values | Why |
|---|---|---|
| `1,250` | 1250 or 1.25 | English groups thousands with a comma. German uses the comma as the decimal mark. |
| `1.250` | 1.25 or 1250 | The same conflict, in the other direction. |
| `1'250` | 1250 | Swiss style: the apostrophe groups thousands. |
| `1 250` | 1250 | A thin space groups thousands in many style guides. |
| `0·55` | 0.55 | Some publishers use a middle dot as the decimal mark. |
| `5–10` | 5 to 10 | An en dash makes a range. |
| `−1.7` | minus 1.7 | A true minus sign, which looks almost like a dash. |
| `1 Billion` | 10¹² or 10⁹ | In German, a Billion is 10¹². In English, a billion is 10⁹. |

The Unicode CLDR project publishes the separators of each locale, and ICU and `Intl.NumberFormat` use that data. Use it for the known forms. It tells you what a locale writes. It does not tell you what a given document wrote.

## The document language is not enough

The first idea is to detect the language of the document and then choose the decimal mark. This fails often. A German report quotes an English source. A table comes from a spreadsheet export with a different locale. A Swiss author writes in English and groups thousands with an apostrophe.

## Some forms have no single reading

Without more context, `1,250` has two readings. No rule can decide between them. A tool that guesses is wrong in some documents, and it is wrong without a signal (see [the first post](/posts/ai-safeguard-fails-loud/)).

So "ambiguous" is a valid result. An ambiguous number neither confirms nor contradicts a claim. It tells a person to look.

The sketch is simplified: it handles one separator only, and not forms such as `1,250,000`. It also keeps the value as a decimal string, because a `number` would already round it.

```ts
type ParsedNumber =
  | { kind: 'exact'; value: string }
  | { kind: 'ambiguous'; readings: { value: string; because: string }[] };

// One separator and exactly three digits after it: "1,250" or "1.250".
// A thousands group never starts with 0, so "0.500" is not offered as 500.
function readOneSeparator(written: string): ParsedNumber | null {
  const m = /^([1-9]\d{0,2})[.,](\d{3})$/.exec(written);
  if (m === null) return null;
  const head = m[1] ?? '';
  const tail = m[2] ?? '';
  return {
    kind: 'ambiguous',
    readings: [
      { value: head + tail, because: 'it groups thousands' },
      { value: `${head}.${tail}`, because: 'it is a decimal mark' },
    ],
  };
}
```

This function does not decide. It reports both readings, and a later step can use context. For example, if the same table writes `0,5` in another cell, the comma is a decimal mark in that table. When no context decides, the result stays ambiguous. The cost is more "please look" signals for the reviewer. They accept this when the signal says why it appears.

## Small characters change the meaning

A hyphen, an en dash and a minus sign look almost the same, but they differ in meaning. In the interval `(−4.2, −0.8)`, both ends are negative. A reader that drops the minus signs reads an interval from 0.8 to 4.2, which is a different result.

So a number reader must keep each character as it is and must not clean the text first. A range is two numbers, so I compare it end by end and report which end differs.

!figure[number-readings] One written form, two readings. A reader that reports both keeps the result "ambiguous" until context decides.

## Rounding: the binary number disagrees with the written digits

A source says 2.675. The draft says 2.68. On paper, they agree under the rule "round half up".

In JavaScript, `(2.675).toFixed(2)` returns `"2.67"`. The computer cannot store 2.675 exactly. It stores the nearest binary value, which is a little smaller. A check that rounds with this function reports "the numbers differ", which is a false alarm.

The standard remedy is a decimal type: `BigDecimal` in Java, `Decimal` in Python, or a library in JavaScript. My sketch does the same on the written digits.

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

Half up is one convention. Half to even, also called banker's rounding, rounds 2.675 to 2.68 and 2.665 to 2.66. Some statistical and financial documents use it. The checker must apply the rule that the document states. When the document states none, a result that fits either rule should not raise a finding.

Source: [MDN, Number.prototype.toFixed()](https://developer.mozilla.org/en-US/docs/Web/JavaScript/Reference/Global_Objects/Number/toFixed).

## Strict, and open about its limits

Readers trust numbers more than words, so a number check must be strict. It must also say "I cannot decide" when the text does not decide. Read each number in its context, keep every character, compare on digits and pass the open cases to a person.
