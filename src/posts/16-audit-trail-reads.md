---
title: Why reading the audit trail must never write to it
rank: 16
area: compliance
date: 2026-12-14
summary: In regulated software, the audit trail records each change. In my system, the screen that shows the audit trail also wrote to it, one record for each time an operator opened it.
takeaways: The change log records changes. A read changes nothing, so it does not belong in the change log. | If you must know who read what, keep a separate access log with its own purpose. Apply it to every read of that type. | An audit record can contain secrets. Return each field on purpose, never the whole row.
related: tenant-isolation, erasure-and-audit-trail
---

FDA 21 CFR Part 11 and EU GMP Annex 11 ask for an audit trail: a record of who changed what, and when. Banks and insurers have comparable duties for the integrity of their records. In my platform, each record also carries a checksum of the record before it. A changed or deleted record then breaks the chain, and a check can find it.

## The defect

A platform operator can look at the audit trail of a customer, for support. The code that served this view wrote a new audit record for each request: "an operator read the audit trail". It wrote that record into the operator's own tenant.

So each look at the list added a line to the list. The trail filled with records about itself, and the real changes became harder to find.

## Why this was wrong, and what I changed

**The change log records changes. A read changes nothing.** I removed the write.

Many rules for sensitive personal data also expect a record of access. That is a second log with a different question: who looked at what.

The defect also hid a question of consistency. A record of reads on one screen says nothing about reads on all the other screens. A reader of the trail can think that the system records every read, when it records only one type of read.

Knowing who read what is a valid requirement. It needs its own access log, with a written purpose, and it must apply to every read of the same type. A rule that applies to one screen only gives false assurance.

## An audit record can contain secrets

There is a second lesson. A record about a sign-in can contain technical values, for example the identifier of a session. A person who can read the audit trail must not get such values. So each audit view selects, field by field, what the role of the reader permits, and never returns the whole database row.

Source: [21 CFR Part 11](https://www.ecfr.gov/current/title-21/chapter-I/subchapter-A/part-11).

This post describes an engineering approach. It is not legal advice.
