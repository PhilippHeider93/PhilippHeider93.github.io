---
title: Observations of the right to erasure and the audit trail
rank: 15
area: compliance
group: compliance
date: 2026-12-14
summary: GDPR gives people the right to have their data erased. A GxP audit trail must keep what happened. When a reviewer writes a name into a comment, the two rules meet in one record.
takeaways: A conflict between two rules needs a decision, not a default in the code. | Write down the decision, its legal basis and the alternative that you rejected. | Keep identity apart from the record, and bound the free text that enters it. | Tell your customers in their documentation, so they can tell their own users.
related: audit-trail-reads, marking-ai-text
---

Two legal duties can point at the same database row. One says to keep the record. The other says to erase the person. A "retention conflict" is the case where both apply to one record, and the engineer must make the choice visible and not leave it to a default.

In my platform, reviewers write comments on a draft. The audit record of a comment contains the text of the comment. The reason: the audit trail must be able to show what reached the AI writer.

## Where the two rules meet

A comment can contain personal data: a mention of a colleague, a signature, a phone number. GDPR gives a person the right to have such data erased. A GxP audit trail must keep its records unchanged.

So one record is under two rules that point in opposite directions. The code must not decide this silently, in either direction.

## The options

There were two realistic options for the comment text:

1. **Keep the text in the audit record.** The record shows exactly what reached the writer. The personal data stays in the audit trail until the customer leaves the platform.
2. **Keep only a hash of the text.** A hash contains no readable text. But a hash of a short text can still count as personal data. It also cannot show what the writer saw. An auditor can only confirm that a text matches, if somebody still has the text.

Two more patterns exist in general. I list them to show the trade-off, not as steps that I took:

- **Remove personal data before the write.** A filter looks for names and numbers in the text. A filter misses some, and it also changes what the record says about the text that reached the writer.
- **Encrypt each text with its own key and destroy the key on request.** The record and the chain stay, and the text becomes unreadable. This needs key management for each record, and an auditor can no longer read the text either.

## The decision

I chose the first option. Article 17(3)(b) GDPR limits the right to erasure. It does not apply when the processing is necessary to meet a legal obligation under EU or national law. My position is that the duty of a regulated customer to keep records is such an obligation. This is the position of an engineer, not a legal opinion. The audit trail must show what reached the writer, and a hash cannot do that.

I wrote the decision down. The decision, its basis and the rejected option are in the project records. The security document for customers describes the same behaviour, so each customer can inform its own users.

As the platform provider, I process this data for my customers, and each customer is the controller. So I document the default, and each customer decides whether it fits its own duties. Banks and insurers meet the same conflict between record-keeping duties and erasure.

## Keep identity apart from the record

The decision covers the text only. It does not mean that all personal data stays in the trail. The comment record does not hold the name of the reviewer. For reviewers from a Word file who are not users of the tenant, the names are stored apart from the text. An administrator can then erase a person by name, and the text keeps its place in the record.

Two more rules limit the amount of personal data that can enter the record. A comment has a fixed maximum length, and a longer comment is refused with a message in the preview. The system never cuts it silently. And each comment gets its own audit record, so one large import cannot create one huge record.

```ts
const maxCommentChars = 2000; // illustrative limit

interface CommentAuditRecord {
  sessionId: string;
  sectionId: string;
  at: string;
  text: string; // can hold personal data, see the retention decision
  // No author name here. Names live in a separate table that can be erased.
}

type CommentCheck =
  | { ok: true; record: CommentAuditRecord }
  | { ok: false; reason: 'too_long' };

function buildCommentRecord(
  sessionId: string,
  sectionId: string,
  text: string,
  at: string,
): CommentCheck {
  if (Array.from(text).length > maxCommentChars) {
    return { ok: false, reason: 'too_long' };
  }
  return { ok: true, record: { sessionId, sectionId, at, text } };
}
```

The decision itself also fits in a small record. If you cannot fill each field, you have not made the decision yet.

```ts
interface RetentionDecision {
  data: string;
  keptBecause: string;
  rejectedOption: string;
  customerNotice: string;
  decidedOn: string;
}
```

## The end of the contract

Erasure at the end of the relationship is a separate path. A platform operator first gives the leaving customer the complete tenant as a downloadable archive, and then deletes the tenant permanently. These two actions never run as one step. An interrupted download after a fired delete would leave the customer with no copy.

## What a data-protection officer or an auditor asks

- **Which personal data is in the audit trail, and why?** The text of comments, because the trail must show what reached the AI writer. The decision record gives the basis.
- **Who is the controller?** The customer. I am the processor, and I document the default so that the customer can judge it.
- **Can you erase a named person?** The names are stored apart, so an administrator can erase them. The text stays.
- **How long does the text stay?** Until the customer leaves the platform, and the customer security document says so.

## Limits of this decision

- It does not say that my decision is right for your product. It applies to my records and my customers.
- It does not cover every erasure case, for example requests for data outside the audit trail.
- It does not give a legal opinion on Article 17(3)(b). My reading is an engineer's reading.

## Handling a retention conflict in practice

1. List the places where free text can enter a record that you must keep.
2. Keep names and other identifiers in a table that you can erase, and let the record point to it.
3. Bound the size of free text, and refuse an oversize entry in plain view.
4. Write the decision with its basis and the rejected option. Put the same facts in your customer documentation.
5. Ask your lawyer and your data-protection officer to confirm the basis for your case.

Source: [Regulation (EU) 2016/679 (GDPR), Article 17](https://eur-lex.europa.eu/eli/reg/2016/679/oj).

This post describes an engineering decision. It is not legal advice.
