---
title: The audit trail: reads, erasure and the limits of a checksum chain
rank: 14
area: compliance
group: compliance
date: 2026-12-14
summary: An audit trail must keep what happened. GDPR lets people ask for erasure. This post covers four decisions about an audit trail: reading it, keeping secrets out of it, what a checksum chain can and cannot detect, and the conflict with erasure.
takeaways: A read changes nothing, so it does not belong in the change log. If you need to know who read what, keep a separate access log. | Return each audit field on purpose. Never return the whole row. | When two legal duties meet in one record, write the decision, its basis and the rejected option. | State what your integrity check cannot detect, and anchor the chain head outside the database.
related: tenant-isolation, marking-ai-text
---

FDA 21 CFR Part 11 and EU GMP Annex 11 ask for an audit trail: a record of who changed what, and when. Banks and insurers have comparable duties. In this design, each record also carries a checksum of the record before it, so a check can find a broken chain.

This post covers four decisions about that trail. It builds on well-known practice: a change log and an access log are different records, and a record that you must keep can meet the right to erasure.

## 1. Reading the trail must not write to it

A platform operator can look at the audit trail of a customer, for support. A design that writes a new audit record for each look adds a line to the list every time. The trail fills with records about itself, and the real changes become harder to find.

**The change log records changes. A read changes nothing.** So a read does not write to it.

Many rules for personal data also expect a record of access. That is a second log with a different question: who looked at what. There are three designs:

1. **Write each read into the change log.** The trail grows with every look, and the real changes are harder to find.
2. **Write reads into a separate access log.** It needs a written purpose, a retention rule and a rule for which reads it covers. A rule that covers one screen only gives false comfort.
3. **Do not log reads.** This is the simplest design. It is acceptable only when no rule asks for an access record.

A change log records changes only. Whether to add an access log is a decision for each type of data, and it must not depend on one screen. Operator reads of tenant data need such a log. An operator override must be explicit, limited to operators and written to an access log. The [tenant isolation post](/posts/tenant-isolation/) describes the override.

## 2. An audit record can hold secrets

A record about a sign-in can hold technical values, for example a session identifier. A person who may read the trail must not get such values. So each audit view picks, field by field, what the reader's role permits.

```ts
interface AuthEventRow {
  id: string;
  userId: string;
  action: 'login' | 'logout' | 'login_failed';
  timestamp: Date;
  ipAddress: string | null;
  sessionId: string; // secret: never leaves the server
  checksum: string;
}

interface AuthEventView {
  id: string;
  userId: string;
  action: AuthEventRow['action'];
  at: string;
  ipAddress: string | null;
}

function toAuthEventView(row: AuthEventRow): AuthEventView {
  return {
    id: row.id,
    userId: row.userId,
    action: row.action,
    at: row.timestamp.toISOString(),
    ipAddress: row.ipAddress,
  };
}
```

The allow-list works in two layers. The query selects only the safe columns, and the response schema declares only the safe fields. A column that someone adds later stays hidden until a person adds it to the view on purpose.

Access has a rule too. A tenant administrator reads the sign-in history of the own tenant. A platform operator reads any tenant for support. Every other role gets a refusal. The check runs before any lookup, so a request for another tenant gets the same answer whether that tenant exists or not.

## 3. The limit of a checksum chain

A chain can run for each tenant. Each record holds the SHA-256 checksum of the record before it. A check walks the chain and compares each link.

**A checksum chain detects an edited or removed record in the middle of the chain.** It detects two other things only when its head is anchored outside the database:

- **A cut-off tail.** Someone deletes the newest records. The rest of the chain is still correct.
- **A recomputed chain.** Someone with write access rebuilds all checksums after a change. When the hash has no secret key, anyone with write access can recompute it.

The anchor can be a signed daily export, an append-only store or a keyed hash with its head value kept outside the database. Without an anchor, a chain is evidence against accidental damage and clumsy edits. It is not proof against an attacker with database write access.

## 4. Erasure and the audit record

Reviewers write comments on a draft. The audit record of a comment holds its text, because the trail must show what reached the AI writer. A comment can hold personal data: a name, a signature, a phone number. GDPR gives a person the right to erasure. The audit trail must keep its records unchanged.

There were two realistic options for the text:

1. **Keep the text in the audit record.** The record shows exactly what reached the writer. The personal data stays in the trail.
2. **Keep only a hash of the text.** The hash is not readable. But a hash of a short text can still count as personal data, and it cannot show what the writer saw.

Two other patterns exist. A filter can remove personal data before the write, but it misses some and changes what the record says. Or each text can get its own key, destroyed on request, but that costs key management per record and the auditor cannot read the text either.

**I chose the first option.** Article 17(3)(b) GDPR limits erasure where processing is needed to meet a legal obligation. My position is that the duty of a regulated customer to keep records is such an obligation. This is an engineer's position, not a legal opinion. The text stays until the customer leaves the platform. That follows from the storage limitation principle (Article 5(1)(e)): the record is kept as long as the purpose needs it, and no longer.

I am the processor, and each customer is the controller. So I document the default, and each customer decides whether it fits its own duties. The decision, its basis and the rejected option are in my project records and in the security document for customers.

## Keep identity apart, and bound the text

The decision covers the text only. The comment record does not hold the name of the reviewer. For reviewers from a Word file who are not users of the tenant, the names sit in a separate table. An administrator can erase a person by name, and the text keeps its place.

A comment also has a maximum length. A longer one is refused in plain view, never cut silently. Each comment gets its own audit record, so one large import cannot create one huge record.

```ts
const maxCommentChars = 2000; // illustrative

type CommentCheck =
  | { ok: true; text: string }
  | { ok: false; reason: 'too_long' };

function checkComment(text: string): CommentCheck {
  if (Array.from(text).length > maxCommentChars) {
    return { ok: false, reason: 'too_long' };
  }
  return { ok: true, text };
}
```

At the end of a contract, a platform operator first gives the customer the whole tenant as a download, then deletes it for good. The two actions never run as one step. An interrupted download after a fired delete would leave the customer with no copy.

## Questions an auditor asks

- **Can you show that no record was removed?** In the middle of a chain, yes. A cut-off tail only with an anchor outside the database.
- **Who can read the trail?** A short list of roles, tested one role at a time against each endpoint.
- **Which personal data is in the trail?** The text of comments. Names are stored apart and can be erased.
- **Do you log reads?** Not in the change log. An access log is a separate record, decided for each data type.

## Limits

My decision applies to my records and my customers. It does not cover every erasure case. It is not a legal opinion on Article 17(3)(b). The retention period of audit records is for each customer to set against its own rules.

Sources: [21 CFR Part 11](https://www.ecfr.gov/current/title-21/chapter-I/subchapter-A/part-11) · [Regulation (EU) 2016/679 (GDPR)](https://eur-lex.europa.eu/eli/reg/2016/679/oj).

This post describes an engineering decision. It is not legal advice.
