---
title: Why reading the audit trail must never write to it
rank: 16
area: compliance
date: 2026-12-14
summary: In regulated software, the audit trail records each change. In my system, the screen that shows the audit trail also wrote to it, one record for each time an operator opened it.
takeaways: The change log records changes. A read changes nothing, so it does not belong in the change log. | If you must know who read what, keep a separate access log with its own purpose. Apply it to every read of that type. | An audit record can contain secrets. Return each field on purpose, never the whole row. | Decide who may read the trail, and test each role against each endpoint.
related: tenant-isolation, erasure-and-audit-trail
---

FDA 21 CFR Part 11 and EU GMP Annex 11 ask for an audit trail: a record of who changed what, and when. Banks and insurers have comparable duties for the integrity of their records. In my platform, each record also carries a checksum of the record before it. A changed or deleted record then breaks the chain, and a check can find it.

In this post, the "change log" is the record of who changed what, and an "access log" is a second record of who looked at what. The rule that I follow: keep them apart, and never let a read write into the change log.

Regulated customers and their auditors ask for both records, so a system must know which one it keeps and why.

## The defect

A platform operator can look at the audit trail of a customer, for support. The code that served this view wrote a new audit record for each request: "an operator read the audit trail". It wrote that record into the operator's own tenant.

So each look at the list added a line to the list. The trail filled with records about itself, and the real changes became harder to find.

## Why this was wrong, and what I changed

**The change log records changes. A read changes nothing.** I removed the write.

Many rules for sensitive personal data also expect a record of access. That is a second log with a different question: who looked at what.

## Three designs for reads

Three designs are possible:

1. **Write each read into the change log.** This is what the defect did. The trail grows with every look, the checksum chain gets longer for no gain, and the records that matter are harder to find.
2. **Write reads into a separate access log.** This answers "who looked at what". It needs a purpose, a retention rule and a rule for which reads it covers.
3. **Do not log reads.** This is the simplest design. It is acceptable only when no rule asks for an access record.

My change log now records changes only. Whether to add an access log is a decision for each type of data, and it must not depend on one screen.

Knowing who read what is a valid requirement. It needs its own access log, with a written purpose, and it must apply to every read of the same type. A rule that applies to one screen only gives false assurance.

## An audit record can contain secrets

There is a second lesson. A record about a sign-in can contain technical values, for example the identifier of a session. A person who can read the audit trail must not get such values. So each audit view selects, field by field, what the role of the reader permits, and never returns the whole database row.

```ts
interface AuthEventRow {
  id: string;
  tenantId: string;
  userId: string;
  action: 'login' | 'logout' | 'login_failed';
  timestamp: Date;
  ipAddress: string | null;
  sessionId: string;
  metadata: Record<string, unknown>;
  checksum: string;
}

interface AuthEventView {
  id: string;
  userId: string;
  action: AuthEventRow['action'];
  at: string;
  ipAddress: string | null;
}

// The only function that turns a stored row into something a client may see.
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

The allow-list works in two layers. The query selects only the safe columns, and the response schema declares only the safe fields. Either layer alone removes the session identifier. If someone adds a column later, it stays hidden until a person adds it to the view on purpose.

Session identifiers need the same care outside the audit trail. In the operators' list of active sessions, each row shows an opaque handle, and the handle cannot be turned back into the identifier.

## Who may read the trail

An audit trail has its own access rule. A reader role that can see documents does not need to see sign-in history. In my platform, a tenant administrator reads the sign-in history of the own tenant, and a platform operator reads any tenant for support. Every other role gets a refusal.

```ts
type Scope = { kind: 'tenant'; tenantId: string } | { kind: 'denied' };

interface Reader {
  tenantId: string;
  isTenantAdmin: boolean;
  isPlatformOperator: boolean;
}

function authEventScope(reader: Reader, requestedTenant: string | undefined): Scope {
  const target = requestedTenant ?? reader.tenantId;
  if (reader.isPlatformOperator) return { kind: 'tenant', tenantId: target };
  if (reader.isTenantAdmin && target === reader.tenantId) {
    return { kind: 'tenant', tenantId: target };
  }
  return { kind: 'denied' };
}
```

The check runs before any lookup. A request for another tenant then gets the same answer whether that tenant exists or not, so the endpoint does not confirm which tenants exist. This is the tenant rule from [the tenant isolation post](/posts/tenant-isolation/).

## What an auditor or an IT team asks

- **Can I show that no record was removed?** Each tenant has its own chain, and each record includes the checksum of the record before it. A check can walk the chain.
- **Who can read the trail?** The answer is a short list of roles, tested one role at a time against each endpoint.
- **Do you log reads?** A good answer names the scope: which reads, why and for how long. "On some screens" is a weak answer, because it gives false assurance.
- **Does the audit trail hold secrets?** It must not reach a reader who has no need for them.

## What this post does not cover

- It does not say that you need an access log. That depends on the rules for your data.
- It does not describe how to design the checksum chain or its verification.
- It does not cover the retention period of audit records, which each customer must set against its own rules.

## How to apply this in your organisation

1. List the reads that a rule or a customer asks you to record. Give each one a written purpose.
2. Keep the access log apart from the change log, so that each log answers one question.
3. Build one view function for each audit endpoint, and ban a direct return of a database row.
4. Test the roles. For each endpoint, assert that a role without the right gets a refusal and that no data was read.
5. Search the code for a write that sits inside a read route.

Source: [21 CFR Part 11](https://www.ecfr.gov/current/title-21/chapter-I/subchapter-A/part-11).

This post describes an engineering approach. It is not legal advice.
