---
title: How to mark AI-generated text when the origin is unknown
rank: 11
area: compliance
group: compliance
date: 2026-12-14
summary: The EU AI Act asks for a machine-readable mark on AI-generated text. The difficult case is not "AI" or "human". It is the document whose origin the system cannot prove. This post shows the data model, a resolver that returns "unknown", and the questions an auditor asks.
takeaways: Use more than two values: generated, mixed, assisted, none and unknown. | Never write "none" for a document that the system cannot settle. Write "unknown". | Record the origin of each section when it is written, and derive the mark from those records at export. | If the system cannot write the mark, it must say so: ship the file, and report that the mark is not there.
related: unknown-is-not-zero, audit-trail-reads
---

Article 50(2) of the EU AI Act asks providers of AI systems that generate text to mark the output in a machine-readable format. Each document that my platform exports now carries such a mark. The visible text does not change. The mark goes into the metadata of the file.

The hard part is the honesty of the value, not the file format. A wrong value is worse than a missing one, because tools and readers will trust it.

An "origin mark" is a value in the file metadata that states how the text was made. The system derives it from stored records and never guesses it.

## Where the mark comes from

A mark is only as good as the records behind it. The system cannot look at a finished document and tell which parts an AI wrote. It has to record the origin of each section while the section is written, and derive the mark from those records at export.

In my platform, one function reads the origin of each section from stored records. The mark and the AI-use disclosure annex both use this function, so the two cannot disagree. A translated copy takes the origin of its original, and a hand draft that the AI continued counts as "assisted".

A section with no usable record is "not determinable". The system never reads that as "hand-written".

## Five values, not two

A document is rarely "AI" or "human". So the mark has five values:

- **generated:** AI wrote the content.
- **mixed:** some sections are AI text, some are not.
- **assisted:** AI helped with text that a person wrote, for example with a rephrase.
- **none:** the records show no AI use, and the system can prove it.
- **unknown:** the system cannot decide.

Article 50 exempts AI that only assists with standard editing. I still mark such text as "assisted", so that the reader can decide.

**The value that matters most is the last one.** A section without a recorded origin, a read that failed or a document with no content is "unknown", never "none". "None" is a claim, and the system makes it only when its records support it (see [why "unknown" is not zero](/posts/unknown-is-not-zero/)).

## A resolver that can say "unknown"

The sketch below shows the core of such a resolver. The names are illustrative. The point is the order of the tests: every route to "unknown" comes before any route to "none".

```ts
type SectionOrigin = 'ai_generated' | 'ai_assisted' | 'human' | 'not_determinable';
type AiContent = 'generated' | 'mixed' | 'assisted' | 'none' | 'unknown';

interface SectionRecord {
  id: string;
  origin: SectionOrigin;
  isEmpty: boolean;
}

function resolveMark(sections: readonly SectionRecord[], readFailed: boolean): AiContent {
  if (readFailed) return 'unknown';

  const content = sections.filter((s) => !s.isEmpty);
  if (content.length === 0) return 'unknown';
  if (content.some((s) => s.origin === 'not_determinable')) return 'unknown';

  const generated = content.filter((s) => s.origin === 'ai_generated').length;
  const assisted = content.filter((s) => s.origin === 'ai_assisted').length;

  if (generated === content.length) return 'generated';
  if (generated > 0) return 'mixed';
  if (assisted > 0) return 'assisted';
  return 'none';
}
```

A document with no content at all is also "unknown", because "none" would be a claim without support.

The mark can be set per document or per section. With the section scope, the file also lists each section with its origin.

## One mark, each file format

The same values go into each export format, in the place that the format provides for them:

- **Word:** custom document properties. A long list of sections goes into a custom XML part, because a Word property holds only 255 characters.
- **PDF:** document information keys and an XMP packet with the IPTC "digital source type", for example `trainedAlgorithmicMedia` when all content is AI-generated.
- **Markdown:** a front matter block at the top of the file.

For "none" and "unknown", the PDF carries no IPTC value, because neither one claims that AI made the content.

If the customer supplies a Word template, the export rewrites only the properties in its own namespace. A template that was itself an earlier export must not keep an old mark. All other properties of the template stay byte for byte as they were.

## A mark that fails must be loud

Sometimes the system cannot write the mark. Then the file still ships, because the user needs it, and the export response says that the mark is not in the file. A file that lacks its mark but looks marked would be the silent failure from [the first post](/posts/ai-safeguard-fails-loud/).

The result of the write is a value, not a log line:

```ts
type MarkResult =
  | { written: true; value: AiContent }
  | { written: false; reason: string };

declare function writeMark(file: Uint8Array, value: AiContent): Uint8Array;

function exportWithMark(
  file: Uint8Array,
  value: AiContent,
): { file: Uint8Array; mark: MarkResult } {
  try {
    return { file: writeMark(file, value), mark: { written: true, value } };
  } catch (err: unknown) {
    const reason = err instanceof Error ? err.message : 'unknown error';
    return { file, mark: { written: false, reason } };
  }
}
```

The export response carries this value, the download dialog says it in one sentence, and the audit record of the export keeps it.

## The same rule for the human statement

Many teams also add a sentence about AI use to the document. The same rule applies there. The statement says that a named person is responsible for the review of the document. It never says that a review took place, because the system holds no record of one.

## Questions an auditor asks about the mark

- **How do you know that "none" is true?** The answer is the rule above: the system writes "none" only when its records support it, and every doubtful case is "unknown".
- **What happens when the mark cannot be written?** The file ships, and the response, the dialog and the audit record all say that the mark is missing.
- **Does the mark also say that a person reviewed the text?** No. It says only how the text was made.

## Marking text in your own exports

1. Record the origin of each piece of text at the moment it is created. Do not try to infer it later.
2. Define one function that turns origins into a mark, and test every route to "unknown".
3. Use the standard place that each file format offers. Do not invent a new field if a standard one exists.
4. Treat a failed write of the mark as an event that a person can see.

Article 50 does not fix one format for text. Metadata is one technically feasible technique, and a lawyer must confirm the scope for your case.

## What the mark cannot do

- It does not decide whether your AI use falls under Article 50. The scope, the exemptions and the dates need a lawyer.
- It does not make a mark tamper-proof. Metadata can be edited.
- It does not say how any given tool, for example a word processor, keeps custom properties after a save. Test that for your tools.

Sources: [Regulation (EU) 2024/1689 (AI Act), Article 50](https://eur-lex.europa.eu/eli/reg/2024/1689/oj) · [IPTC digital source type vocabulary](https://cv.iptc.org/newscodes/digitalsourcetype/).

This post describes an engineering approach. It is not legal advice.
