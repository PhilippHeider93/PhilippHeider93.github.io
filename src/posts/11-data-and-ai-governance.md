---
title: Four governance decisions for AI in a regulated product
rank: 11
area: compliance
group: compliance
date: 2026-12-14
summary: A policy says what you want. The system shows what you do. These are four governance questions from my product, the options I compared, and the price of each choice.
takeaways: Write each governance rule as a short decision: the options, what each one costs, and your choice. | An option is rarely wrong in general. It is wrong for a situation. | Write down the price that you accept, before an audit finds it.
related: marking-ai-text, audit-trail-reads, tenant-isolation, erasure-and-audit-trail
---

A governance policy says what a company wants: "we protect data", "a person stays in control". An auditor or a customer's IT team then checks what the system really does.

So I write each governance rule as a short decision: the question, the options, what each option costs, and my choice. Here are four of them.

> **Note:** This is how I decided for my own product. It is not legal advice.

## 1. What may we store from other publishers?

My system reads guidelines, registers and statistics from many publishers. Each publisher has its own terms. Some allow copies, some allow reading only, and some do not allow automated access at all.

| Option | Good | Bad |
|---|---|---|
| Store everything | Fast and simple | Some copies break the publisher's terms |
| Store nothing, always read live | No copies to explain | Slow, and the source can change between two reads |
| Decide for each source | Each source follows its own terms | Someone must keep the list up to date |

**My choice:** each source has a recorded right, with the evidence for it. The right decides one of three things: we may keep a copy, we may only read it live, or we do not use it.

**The price:** the list needs care. When a publisher changes its terms, someone must look again.

## 2. Is every change recorded?

Rules for electronic records, such as 21 CFR Part 11 in the US, ask for an audit trail: a record of who changed what and when.

My first design saved the change first and the record second. Then I found changes that a start-up script had made with no record at all. A script has no one to try again when the record fails.

| Option | Good | Bad |
|---|---|---|
| Save the change, then the record | Simple | A change can exist without its record |
| Save both in one step | No change without its record | A little slower, and more code |

**My choice:** for the data that the platform itself manages, the change and its record are saved in one step. If the record fails, the change is undone. I added the missing old records afterwards and marked them as late.

**The price:** when a script makes a change, the record names the script, not the person who ran it.

## 3. Who vouches for a number that a machine read?

Some numbers that users cite sit in tables in official PDF files. Machine readers get most of them right. When they are wrong, nobody can see it: a range becomes a single value, or a part becomes the whole. In a regulated document, a wrong number is worse than no number.

| Option | Good | Bad |
|---|---|---|
| Show the number with a "machine-read" label | Fast and cheap | People copy the number without the label |
| A machine suggests, a person confirms, users see only confirmed numbers | A person stands behind every number | Users wait until someone checks |

**My choice:** the second option. It is built and not yet switched on. Until a person confirms a number, it shows as "being checked".

**The price:** time. Every number waits for a person.

## 4. May the AI change its own rules?

My system turns people's corrections into suggestions, for example a better instruction for an agent. That is useful. But if a suggestion could also change what the agent is allowed to do, the AI would set its own permissions.

| Option | Good | Bad |
|---|---|---|
| Apply a suggestion when a test score improves | Fast learning | The tests drift with the system, so "better" can hide damage |
| A person approves each suggestion | Clear responsibility | A reviewer can miss a permission change that reads like style |
| Lock the permissions, and let the AI suggest only wording | Permissions stay in human hands | Slower learning |

**My choice:** the third option. What an agent may do, such as its tools, its sources and when a person must approve, is locked in code. A learning suggestion can only change wording. It is checked before a person sees it, and the person decides.

**The price:** the system learns more slowly.

## What I take from this

1. **A short decision record is the cheapest governance tool that I know.** It takes an hour and keeps the reason for later.
2. **Options fit situations.** A "machine-read" label is fine for a rough estimate. It is not fine for a number in a regulated document.
3. **Write down the price.** A known limit that is written down is a decision. A limit that nobody wrote down is a finding in the next audit.

More on related topics: [marking AI text](/posts/marking-ai-text/), [tenant isolation](/posts/tenant-isolation/), [reading the audit trail](/posts/audit-trail-reads/) and [erasure](/posts/erasure-and-audit-trail/).
