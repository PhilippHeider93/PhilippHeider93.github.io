---
title: A machine read a figure from a PDF. Do I show it, or wait for a person?
rank: 11
area: compliance
group: compliance
date: 2026-12-14
summary: One governance decision from my product, written as a decision record. Three options for a figure that a machine read from an official table, what each one costs, and the price of my choice.
takeaways: Write a hard governance rule as a short decision record: context, options, choice, price. | A label on a machine-made figure does not travel with the figure. | Judge the option by the harm of a wrong figure, not by the average accuracy of the reader. | Record the price of the choice before an audit finds it.
related: marking-ai-text, tenant-isolation, erasure-and-audit-trail
---

Most governance papers state wishes: "a person stays in control". I find one written decision more useful than a policy. This is one of them.

I write such decisions as short architecture decision records (ADRs, a format from Michael Nygard): context, options, choice, consequences. For the risk, I use the lens of risk-based assurance, as in GAMP 5 and CSA. The effort goes where a failure does the most harm.

> **Note:** This is how I decided for my own product. It is not legal advice.

## The question

My product helps people cite the annual cost of a treatment from an official decision document. The figures sit in tables inside PDF files. The layout changes from one decision to the next. There are ranges, combined parts, footnotes and tables that continue on the next page.

I have two machine readers for these tables. On my test decisions, both are good. Both are also sometimes wrong in a way that the reader cannot see. A range is read as its lower bound. A part is read as the whole. A row on a continuation page is missed.

In a regulated dossier, a wrong cost is worse than no cost. The reader of the document cannot tell a machine reading from a checked one.

So the question is: **when a machine reads a figure, do I show it, or do I wait for a person?**

## The options

| Option | Good | Bad |
|---|---|---|
| Show the figure with a "machine-read" label | Fast. No human work. | A label does not travel. People copy the figure and leave the label behind. A mark cannot make a wrong figure right. |
| Show the figure once the reader's record is good enough | Scales. No human work per figure. | Needs a fair record, and a "good enough" bar that I set. An average hides the rare wrong figure, and the harm sits in that tail. |
| A person confirms, and users see only confirmations | A named person and the exact pages stand behind each figure. | Every new figure waits. Operator time becomes a cost. |
| Let the user who cites the figure confirm it | No queue. | The confirmation is shared by all customers. One customer would confirm for the others. |

## The choice

The third option. A reader only proposes. A platform operator checks the cost pages by hand. Users read only what a person confirmed. Until then, the figure shows as "being checked".

A confirmation is stored with the evidence that the operator saw. It does not change afterwards. Each confirmation also scores every reader version against a person's answer. That gives me a record of each reader on real cases, so I can decide the second option later on evidence, if I want to. The record is information. It does not switch anything on.

A test fails if any path would send a reader's figure to a customer. Changing that rule means changing the decision record first.

## The price

- **Time.** A new figure reads "being checked" until an operator confirms it. I will measure the effort on the first real cases.
- **A person is a bottleneck.** The queue shows the load and the oldest wait.
- **A person also makes mistakes.** The checks make a mistake visible after the fact. They do not prevent it.

The status is: built, not yet switched on.

## What I would change my mind on

If the record of a reader stays clean across a fair sample, I will reconsider the second option. It would also need a second vendor to check the reader, a cost estimate and my own decision. The three-option table stays in the record, so the next decision starts from the old reasons.

More on related topics: [marking AI text](/posts/marking-ai-text/), [tenant isolation](/posts/tenant-isolation/) and [erasure and the audit trail](/posts/erasure-and-audit-trail/).
