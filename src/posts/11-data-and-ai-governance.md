---
title: How I govern data and AI in a regulated product: four decisions and their trade-offs
rank: 11
area: compliance
group: compliance
date: 2026-12-14
summary: A governance policy states intent. An audit or an incident tests behaviour. These are four decisions from my system, each with the options I compared, where each option fits, and the trade-off I accepted.
takeaways: Write each governance rule as a decision record: context, options, choice, accepted trade-off. | Compare options by the circumstances where each one fits, not by a general "best practice". | Give a decision a forcing function, for example a test that fails when someone breaks the rule. | Keep the decisions that carry risk with a person: which model writes, what a machine reading may show, and what an AI may change about itself.
related: marking-ai-text, audit-trail-reads, tenant-isolation, erasure-and-audit-trail
---

Most governance documents describe intent: "we protect data", "a person stays in control". An auditor, a customer's IT team or an incident then tests something else: what the system actually does.

I build software for regulated documents, alone, with AI coding agents. So I cannot rely on a governance team to catch a gap. I write each governance rule as an architecture decision record (ADR): the context, the options I compared, the decision and the consequences that I accept. Each record also names its **forcing functions**: the things that make the rule hard to break later.

This post shows four of these decisions. For each one, the interesting part is not the answer. It is where each option fits, and what each one costs.

> **Note:** This is how I decided for my system, not legal advice. My setting is one product and one developer, without a certification or an external audit.

## The questions that governance must answer

An IT lead or an auditor asks a short list of questions. This is where my answers live:

| Question | Where the answer is |
|---|---|
| May we keep this source, and on what terms? | Decision 1 below |
| Who changed what, and is the record complete? | Decision 2 below, and [reading the audit trail](/posts/audit-trail-reads/) |
| When a machine reads a figure, who vouches for it? | Decision 3 below |
| Can the AI change its own instructions? | Decision 4 below |
| Can one customer see the data of another? | [Tenant isolation](/posts/tenant-isolation/) |
| Is this text AI-generated? | [Marking AI text](/posts/marking-ai-text/) |
| What happens when a person asks for erasure? | [Erasure and the audit trail](/posts/erasure-and-audit-trail/) |

## Decision 1: What may the system keep from an external source?

**Context.** An AI system reads guidelines, registers and public statistics. Each publisher has its own terms. Some allow reuse, some allow reading but not keeping, and some refuse automated access. A cache or a search index makes a copy whether anyone decided it or not.

| Option | Fits when | Upside | Downside |
|---|---|---|---|
| Keep everything that was fetched | The sources are your own or openly licensed | Simple, fast, and you can reproduce what the writer saw | You keep copies that some terms do not allow |
| Never store, always read live and cache only briefly | All sources are restrictive | No stored copy to explain | Slower, and a source can change or disappear between two reads |
| A recorded rights basis for each source decides | The sources are mixed, which is the normal case | Each source is handled by its recorded basis, with the evidence next to it | One more record for each source, and terms change |

**Decision.** In my data modules, each source carries a recorded rights basis with its evidence. The basis decides what happens: a copy may be kept, the source is read live for one question, with at most a brief cache, or it is not used.

**Accepted trade-off.** The register needs care. Terms change, so each state needs its evidence and a date, and someone must look again when a publisher changes its terms.

## Decision 2: A change and its audit record commit together

**Context.** Regulations for electronic records, such as 21 CFR Part 11 §11.10(e) in the US, ask for computer-generated, time-stamped audit trails. My first design wrote the audit record after the change, with a retry. On a request path, that mostly works. In a review, I found a class of writers with no request around them: start-up steps and scripts that update reference data that the platform owns. A start-up step has no one to retry for it, and a log line does not survive a restart. I wrote the missing records afterwards, marked as retroactive, with their evidence.

| Option | Fits when | Upside | Downside |
|---|---|---|---|
| Record after the change, retry on failure | A request path with a service that retries | Simple, no lock | A change can exist without its record |
| One transaction for a whole batch | Small batches with no other writers | All or nothing | Holds the lock for a long time and blocks other writers |
| Change and record in one transaction, for each change | Changes from scripts, start-up steps and jobs | A change without its record cannot commit | Waits for a lock, and more code on each write path |

**Decision.** For reference data that the platform owns, a change and its audit record commit in one transaction, through one writer of the audit chain. The writer takes a lock, reads the row again, compares, writes and appends the record. When the record fails, the change rolls back. Two instances that start at the same time cannot record one change twice.

**Accepted trade-off.** When a script makes the change, the record names the script, not the person who ran it.

**Forcing function.** This is the weakest of the four. Every new writer of this data must use the one chain writer, and the rule lives in the decision record, the developer guide and the review, not in a test.

## Decision 3: When a machine reads a figure, who vouches for it?

**Context.** Some figures that my users cite sit in tables of official PDF documents. The layout changes from document to document. Two machine readers exist, and on my measurement both are good. Both are also sometimes wrong in ways that the reader itself cannot see: a range read as its lower bound, a part read as the whole. In a regulated dossier, a wrong figure is worse than no figure, and the person who reads it cannot tell a machine reading from a checked one.

| Option | Fits when | Upside | Downside |
|---|---|---|---|
| Show the machine reading, marked "machine-read" | Low stakes, or a reader whose error rate is known and small | Fast and cheap | A figure is easily copied without its mark |
| Show it once the reader has a good record | A reader with a long, measured history | Scales without people | Needs a record that you can trust, and someone must decide the bar |
| Let the user who cites it confirm it | The figure serves only that user's own document | Close to the work, no extra role | Here one confirmation serves every customer, so one customer's user would confirm for all the others |
| A machine proposes, a person confirms, users see only confirmations | High stakes and a manageable volume | Every shown figure has a person, a time and the exact pages behind it | Delay until someone confirms, and operator time |

**Decision.** The last option. It is built and not yet switched on. A confirmation cannot be changed after it is saved. It is bound to what the person was shown and is recorded in the audit chain. Until a person confirms, the figure reads "being checked".

There is also a measurement in the design. On a blind sample, the person enters their own reading before they see any proposal. Each reader version is then scored against these blind confirmations. So the readers build a fair record without risk. Whether a reader may ever show its own figures is a later decision, made on that record, not on hope.

**Forcing function.** A test checks that no proposed value reaches what users are served. Any path that would show a machine reading must change the decision record first, and the test fails until it does.

## Decision 4: Can the AI change its own instructions?

**Context.** My system turns people's corrections into proposals. A proposal can change an agent's guidelines, a template's prompts or a rule library. This is useful, and it is also a governance risk. If a proposal can reach what an agent may do, then the permission scope becomes an output of the learning loop instead of an input. A person who reviews a style change reads a sentence such as "apply small edits directly" as style.

When I audited my own system against this, I found a lesson that I now apply everywhere: **a boundary that is checked by name is not checked.** A rule about what an agent must never do was tested by matching tool names, so a tool with a different name passed the test. I fixed it, and the lesson stays: test what a tool can do, not what it is called.

| Option | Fits when | Upside | Downside |
|---|---|---|---|
| Apply a change when a held-out score improves | Low-risk text, and a test set that does not drift | Fast improvement | The evaluation set drifts with the system, so "better" can hide a regression |
| A person approves each change | Few changes, careful reviewers | Simple accountability | A reviewer reads a permission change as style |
| A fixed layer that no proposal can touch, and approved, versioned proposals for the rest | Agents with tools, sources and approval rules | Permissions stay an input, and changes stay attributable | More structure, and slower learning |

**Decision.** The third option. What an agent may do is a fixed layer: its tools, the sources it may read, when a person must approve, and when a run stops. The fixed layer is enforced in code, never in a prompt, and a model may only make it stricter. A learning proposal can change wording, never that layer, and every proposal passes one gate whose rules carry a version.

**Forcing function.** The fixed layer has one registry in code, and the version of the gate's rules is derived from the rules and pinned by a test. A change to the rules shows up as a new version.

Two rules that I follow come with it:

- **A held-out gate is not a human approval.** A score can say "no worse". Only a person can accept the change.
- **Production signals are signals, not labels.** Dismissed findings, accepted fixes and correction rates show where to look. They never decide what is right. A gate needs a separately labelled set.

## Decisions that stay with a person

Some decisions in my system never happen automatically, because each one carries a risk that a person must own:

- **Which model writes.** For agent runs and section writing, when no model is configured, the task stops with a visible message. It does not fall back to a default. Before a new model takes over a verifier role, it must pass that verifier's frozen test set. Today I run that check by hand (see [the judge post](/posts/test-ai-judge-on-unseen-data/) and [the model-change post](/posts/prompt-following-and-precision/)).
- **Any change to existing documents in bulk.** A backfill touches every document in an environment and can cost money. It runs as a dry run first, with a statement of documents, calls and cost, and then waits for an explicit go for each environment.
- **Turning a feature on.** A new check that is not yet measured ships switched off. A person switches it on for each environment, and the switch also works as an emergency stop.

## What I take from this

1. **A decision record is the cheapest governance tool that I know.** It costs an hour, and it keeps the reasoning for the next person who asks "why is it like this?".
2. **Options fit circumstances.** "Show the machine reading" is not wrong in general. It is wrong where a copied figure without its mark can enter a regulated dossier.
3. **A rule without a forcing function decays.** A test that fails when someone breaks the rule outlives the memory of why the rule exists.
4. **Write down the trade-off that you accept.** "The record names the script, not the person" is a known limit. Without the sentence, it is a finding in the next audit.
