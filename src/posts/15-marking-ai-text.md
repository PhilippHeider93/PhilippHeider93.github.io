---
title: How to mark AI-generated text when the origin is unknown
rank: 15
area: compliance
date: 2026-12-14
summary: The EU AI Act asks for a machine-readable mark on AI-generated text. The difficult case is not "AI" or "human". It is the document whose origin the system cannot prove.
takeaways: Use more than two values: generated, mixed, assisted, none and unknown. | Never write "none" for a document that the system cannot settle. Write "unknown". | If the system cannot write the mark, it must say so: ship the file, and report that the mark is not there.
related: unknown-is-not-zero, audit-trail-reads
---

Article 50(2) of the EU AI Act asks providers of AI systems that generate text to mark the output in a machine-readable format. Each document that my platform exports now carries such a mark. The visible text does not change. The mark goes into the metadata of the file.

## Five values, not two

A document is rarely "AI" or "human". So the mark has five values:

- **generated:** AI wrote the content.
- **mixed:** some sections are AI text, some are not.
- **assisted:** AI helped with text that a person wrote, for example with a rephrase.
- **none:** the records show no AI use, and the system can prove it.
- **unknown:** the system cannot decide.

Article 50 exempts AI that only assists with standard editing. I still mark such text as "assisted", so that the reader can decide.

**The value that matters most is the last one.** A section without a recorded origin, a read that failed or a document with no content is "unknown", never "none". "None" is a claim, and the system makes it only when its records support it (see [why "unknown" is not zero](/posts/unknown-is-not-zero/)).

## One mark, each file format

The same values go into each export format, in the place that the format provides for them:

- **Word:** custom document properties. A long list of sections goes into a custom XML part, because a Word property holds only 255 characters.
- **PDF:** document information keys and an XMP packet with the IPTC "digital source type", for example `trainedAlgorithmicMedia` when all content is AI-generated.
- **Markdown:** a front matter block at the top of the file.

## A mark that fails must be loud

Sometimes the system cannot write the mark. Then the file still ships, because the user needs it, and the export response says that the mark is not in the file. A file that lacks its mark but looks marked would be the silent failure from [the first post](/posts/ai-safeguard-fails-loud/).

## The same rule for the human statement

Many teams also add a sentence about AI use to the document. The same rule applies there. The statement says that a named person is responsible for the review of the document. It never says that a review took place, because the system holds no record of one.

Sources: [Regulation (EU) 2024/1689 (AI Act), Article 50](https://eur-lex.europa.eu/eli/reg/2024/1689/oj) · [IPTC digital source type vocabulary](https://cv.iptc.org/newscodes/digitalsourcetype/).

This post describes an engineering approach. It is not legal advice.
