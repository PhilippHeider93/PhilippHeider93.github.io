---
title: Marking AI-generated text, including text of unknown origin
rank: 12
area: compliance
group: compliance
date: 2026-12-14
summary: The EU AI Act asks for a machine-readable mark on AI-generated text. The hard case is not "AI" or "human". It is the document whose origin the system cannot prove. This post shows a resolver that can return "unknown", and the limits of a metadata mark.
takeaways: Use more than two values: generated, mixed, assisted, none and unknown. | Write "none" only when the records prove it. Otherwise write "unknown". | Record the origin of each section when it is written, and derive the mark from those records at export. | A metadata mark is one layer. It is lost on copy and paste, so keep records and a visible disclosure too.
related: unknown-is-not-zero, erasure-and-audit-trail
---

Article 50(2) of the EU AI Act asks providers of AI systems that generate text to mark the output in a machine-readable format. Each document that my platform exports carries such a mark. The visible text does not change. The mark goes into the file metadata.

The hard part is the honesty of the value, not the file format. A wrong value is worse than a missing one, because tools and readers trust it.

The idea builds on a known one: keep "no value" apart from "the value zero". I wrote about it in [why "unknown" is not zero](/posts/unknown-is-not-zero/). This post applies it to one field.

## Where the mark comes from

The system cannot look at a finished document and tell which parts an AI wrote. It records the origin of each section while the section is written, and derives the mark from those records at export.

One function reads the origin of each section from stored records. The mark and the AI-use disclosure annex both use it, so the two cannot disagree. A translated copy takes the origin of its original. A hand draft that the AI continued counts as "assisted". A section with no usable record is "not determinable", never "hand-written".

## Five values, not two

- **generated:** AI wrote all the content.
- **mixed:** some sections are AI text, some are not.
- **assisted:** AI helped with text that a person wrote, for example with a rephrase.
- **none:** the records show no AI use, and the system can prove it.
- **unknown:** the system cannot decide.

Article 50 exempts AI that only assists with standard editing. I still mark such text "assisted", so the reader can decide.

## A resolver that can say "unknown"

The names are illustrative. The point is the order of the tests: every route to "unknown" comes before any route to "none".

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

## One mark, each file format

The same values go into each export format, in the place that the format provides:

- **Word:** custom document properties. A long list of sections goes into a custom XML part, because a Word property holds only 255 characters.
- **PDF:** document information keys and an XMP packet with the IPTC "digital source type". All content generated maps to `trainedAlgorithmicMedia`. "Mixed" maps to the composite value, `compositeWithTrainedAlgorithmicMedia`.
- **Markdown:** a front matter block at the top of the file.

For "none" and "unknown", the PDF carries no IPTC value, because neither one claims that AI made the content. With the section scope, the file also lists each section with its origin.

If the customer supplies a Word template, the export rewrites only the properties in its own namespace. A template that was itself an earlier export must not keep an old mark.

## A mark that fails must be loud

Sometimes the system cannot write the mark. The file still ships, because the user needs it, and the export response says that the mark is not in the file. A file that lacks its mark but looks marked would be the silent failure from [the first post](/posts/ai-safeguard-fails-loud/). So the result of the write is a value, not a log line:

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

The disclosure sentence follows the same rule. It says that a named person is responsible for the review. It never says that a review took place, because the system holds no record of one.

## Limits

- **Metadata is lost on copy and paste.** Copy the text into an email, and the mark stays behind. So the mark is one layer. The records of origin inside the system are the second layer. A visible disclosure in the document is the third.
- **Metadata can be edited.** The mark is not tamper-proof.
- **Tools differ.** I do not know how each word processor keeps custom properties after a save. Test your tools.
- **Scope.** Article 50 does not fix one format for text, and it needs a lawyer to confirm whether and how it applies to you.

## Questions an auditor asks

- **How do you know that "none" is true?** The system writes "none" only when its records support it. Every doubtful case is "unknown".
- **What if the mark cannot be written?** The file ships, and the response, the dialog and the audit record all say that the mark is missing.
- **Does the mark say that a person reviewed the text?** No. It says only how the text was made.

Sources: [Regulation (EU) 2024/1689 (AI Act), Article 50](https://eur-lex.europa.eu/eli/reg/2024/1689/oj) · [IPTC digital source type vocabulary](https://cv.iptc.org/newscodes/digitalsourcetype/).

This post describes an engineering approach. It is not legal advice.
