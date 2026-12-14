---
title: Running many AI coding sessions with review gates
rank: 6
area: factory
group: build
date: 2026-12-14
summary: I am one developer, and up to about ten AI coding sessions work for me at the same time. This post describes the roles, the review gates and the limits of that set-up, including the review I cannot get.
takeaways: One coordinator session plans and collects. Only it asks me for decisions, and a merge or deploy needs my explicit approval. | Each change gets a blind review from a fresh AI session that does not see the author's conclusion. | Tests, a walk through the changed flows and a short summary support my approval. No second human reads the code. | The reviewers come from one vendor, so they can share blind spots. I accept this as a known risk.
related: ci-on-my-own-machine, guards-for-ai-coding-agents, test-ai-judge-on-unseen-data
---

AI coding agents write most of the code for my platform. This post describes how I control that work, what the controls are worth, and where they stop.

By a software factory, I mean roles, gates and written records around AI coding sessions. The sessions produce the code, and a person stays responsible for the result.

## The set-up

There are three roles:

- **Worker sessions.** Each is one AI coding session with one task, its own branch and its own working copy. Up to about ten run at the same time.
- **One coordinator.** One session plans the work, gives tasks to the workers and collects their results. It is the only session that asks me a question.
- **Me.** I decide what to build, and I approve each merge and each deploy.

!figure[factory] Worker sessions do the work, the coordinator collects it, a fresh reviewer reads each change, and nothing reaches production without my approval.

## The options I weighed

The realistic alternative is an ordinary pull-request flow with human review. A team of people reviews each change, and the author explains it. This is the established practice, and it has real strengths. A human reviewer knows the product and the customers, and does not share the blind spots of a model. But I am one person. Human review of ten parallel streams would be the bottleneck, or it would become a quick look.

Other set-ups also have costs:

- **One long session.** It is easy to follow. But the context fills up, and the session that wrote the code also judges it.
- **Many sessions with no coordinator.** Then I become the coordinator, and each session asks me questions at its own pace.
- **Many sessions in one working copy.** They share one current commit and fight over it.

My choice is a coordinator, separate working copies and AI review. The price is one point of failure, and a review that is weaker than a team of people. The coordinator keeps a handover file, so a fresh session can take over.

## Who reviews what

I say this plainly, because it is the weakest part:

- **AI review.** A fresh AI session reads each change without the author's summary. A stronger model reviews the hard changes. A reviewer that reads the conclusion first tends to confirm it.
- **Automated tests.** Unit, integration and end-to-end tests run on every change, as [my own CI](/posts/ci-on-my-own-machine/) reports.
- **A walk of the changed flows.** Before I approve, the changed flows are exercised in the running application.
- **My approval.** It rests on a short summary: the CI result, the review verdicts, the result of the walk, the known limits and the rollback target.

No human reads the code besides me. All authors and reviewers are models from one vendor. They can share blind spots, the same weakness that [post 2](/posts/test-ai-judge-on-unseen-data/) describes for AI judges. I accept this as a known risk. It is a reason to keep the tests strong and the approval human.

## Plan first

The agents do not start from a chat message. Each larger feature starts from a written specification: what it must do, what it must not do, and how we will know that it works. A technical plan and a numbered task list follow, and only then the code. This is spec-first work, and it gives a reviewer something to check the code against.

Two more records keep the work consistent over months:

- **Architecture decision records.** Each decision is written down with its reason and the rejected options, in the form that Michael Nygard described.
- **One file of binding rules** for code, tests and comments. Each new lesson becomes a rule there, with its reason.

## Rules for review

1. **Merge and deploy need my explicit approval.** The coordinator asks only when the gates are green.
2. **A fix after a review needs its own review.** A small fix is still new code. A fresh reviewer reads exactly that fix.
3. **Each verdict names the open high-risk findings.** The line reads "open HIGH: none", or it lists them. A high-risk finding that the change introduces blocks the release, even when nobody knows how to trigger it.
4. **Finished changes go out in batches.** Several changes join one release branch, in the way a merge queue batches changes. The full test suite runs once on the combination, and the batch goes to production as one release.

Each session also writes a handover file: the current state, the next step and the open risks. A fresh session that reads a short file of facts makes fewer errors than an old session with a long conversation.

## The verdict as data

A review verdict is not free text that the coordinator interprets. It has fixed fields, so the merge rule is mechanical. This sketch shows the idea. The names and the rule are illustrative.

```ts
type Origin = 'new' | 'pre-existing';

interface OpenHigh {
  summary: string;
  origin: Origin;
}

interface Verdict {
  reviewedHead: string;   // the commit that the reviewer read
  currentHead: string;    // the commit that would merge
  openHigh: OpenHigh[];   // an empty list is written as "open HIGH: none"
}

type Gate = 'final' | 'blocked' | 'ask-owner';

function gate(v: Verdict): Gate {
  // A fix after the review is new code: it needs its own blind read.
  if (v.reviewedHead !== v.currentHead) return 'blocked';
  // A high-risk finding that this change introduces blocks.
  if (v.openHigh.some((h) => h.origin === 'new')) return 'blocked';
  // An older finding is not waived by the coordinator alone.
  if (v.openHigh.length > 0) return 'ask-owner';
  return 'final';
}
```

The rule came from real misses. One verdict said "final" and listed a new high-risk finding under follow-ups, so the headline read as approval. In another case, a narrowing fix after the review was read only by its author. A fresh reader then found holes in it.

## What went wrong

The agents rarely failed at the code. Most failures came from parallel work on shared resources:

- **The same approval reached two sessions.** Both merged at once. Now exactly one session acts on an approval.
- **A status command changed the state.** One command that looked like a question ("is the machine free?") took the shared test machine for itself.
- **A push cancelled a test run.** The runner cancelled the old run for the newer commit. Now a session keeps its commits local until its run ends.

Each failure became a written rule with its reason. The next session reads the rule before it starts.

## Limits of the evidence

This is one developer on one product. I have no controlled comparison with a conventional team, so I make no claim about speed or cost. Failures that nobody noticed are missing here. The gates lower the risk of an error reaching production. They do not show that the software is right.

## What a regulated team can take from it

You do not need ten agents. Separate the author from the reviewer. Write the verdict in a fixed form. Give each shared resource an owner and a queue. Keep a named person who approves each release. In a validated environment, the written verdicts and approvals support change control, but they do not replace it. GxP change control needs an approver who is independent of the author, usually from quality assurance, and AI reviewers plus a sole developer do not meet that.
