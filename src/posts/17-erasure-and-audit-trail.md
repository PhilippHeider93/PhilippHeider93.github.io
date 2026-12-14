---
title: Observations of the right to erasure and the audit trail
rank: 17
area: compliance
date: 2026-12-14
summary: GDPR gives people the right to have their data erased. A GxP audit trail must keep what happened. When a reviewer writes a name into a comment, the two rules meet in one record.
takeaways: A conflict between two rules needs a decision, not a default in the code. | Write down the decision, its legal basis and the alternative that you rejected. | Tell your customers in their documentation, so they can tell their own users.
related: audit-trail-reads, marking-ai-text
---

In my platform, reviewers write comments on a draft. The audit record of a comment contains the text of the comment. The reason: the audit trail must be able to show what reached the AI writer.

## Where the two rules meet

A comment can contain personal data: a mention of a colleague, a signature, a phone number. GDPR gives a person the right to have such data erased. A GxP audit trail must keep its records unchanged.

So one record is under two rules that point in opposite directions. The code must not decide this silently, in either direction.

## The options

There were two realistic options:

1. **Keep the text in the audit record.** The record shows exactly what reached the writer. The personal data stays in the audit trail until the customer leaves the platform.
2. **Keep only a hash of the text.** A hash contains no readable text. But a hash of a short text can still count as personal data. It also cannot show what the writer saw. An auditor can only confirm that a text matches, if somebody still has the text.

## The decision

I chose the first option. Article 17(3)(b) GDPR limits the right to erasure. It does not apply when the processing is necessary to meet a legal obligation under EU or national law. My position is that the duty of a regulated customer to keep records is such an obligation. This is the position of an engineer, not a legal opinion. The audit trail must show what reached the writer, and a hash cannot do that.

I wrote the decision down. The decision, its basis and the rejected option are in the project records. The security document for customers describes the same behaviour, so each customer can inform its own users.

As the platform provider, I process this data for my customers, and each customer is the controller. So I document the default, and each customer decides whether it fits its own duties. Banks and insurers meet the same conflict between record-keeping duties and erasure.

Source: [Regulation (EU) 2016/679 (GDPR), Article 17](https://eur-lex.europa.eu/eli/reg/2016/679/oj).

This post describes an engineering decision. It is not legal advice.
