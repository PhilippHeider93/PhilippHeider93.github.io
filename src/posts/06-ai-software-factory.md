---
title: How I run a software factory of AI coding agents
rank: 6
area: factory
group: build
date: 2026-12-14
summary: I am one developer, and up to about ten AI coding sessions work for me at the same time. This post is about the rules that keep their work correct, reviewable and under my control.
takeaways: One coordinator session plans and assigns. Only it asks me for decisions, and only it merges and deploys, with my explicit go. | Each change gets a blind review: a reviewer that did not write it and does not see the author's conclusion. | Each session writes a handover file, so a fresh session continues from facts, not from a long conversation. | Most failures came from parallel work on shared resources, for example the same go to two sessions.
related: ci-on-my-own-machine, guards-for-ai-coding-agents
---

Can AI coding agents build production software? In my experience, yes, if the work around them is controlled. The agents write most of the code for my platform. The decisions, the gates and the release stay with me.

By a software factory, I mean a set of roles, gates and written records around AI coding sessions. The sessions produce the code, and a person stays responsible for the result.

## The structure

The factory has three roles:

- **Lanes.** Each lane is one AI coding session with one task, its own branch and its own working copy. Up to about ten lanes run at the same time.
- **One coordinator.** One session plans the work, gives tasks to the lanes, and collects their results. It is the only session that asks me a question.
- **Me.** I decide what to build, I answer the coordinator, and I give the go for each merge and each deploy.

!figure[factory] Lanes do the work, the coordinator collects it, an independent reviewer reads each change, and nothing reaches production without my go.

## Why this structure

Three simpler set-ups are possible, and each has a cost.

- **One long session.** It is easy to follow. But the context fills up, and the session that wrote the code also judges it.
- **Many sessions with no coordinator.** Then I become the coordinator, and each session asks me questions at its own pace.
- **Many sessions in one working copy.** Two sessions in one working copy share one current commit, and they fight over it. So each lane has its own.

The chosen set-up has its own cost. The coordinator is a single point of failure, so it keeps a handover file as well. I accept this, because one session that holds the picture is easier to check than ten.

## The plan comes first

The agents do not start from a chat message. Each larger feature starts from a written specification. It states what the feature must do, what it must not do, and how we will know that it works. A technical plan and a numbered task list follow, and only then the code. When the work is done, a short post-flight report records what changed in the documentation.

Three more documents keep the work consistent over months:

- Architecture decisions are recorded one by one, with the reason and the rejected options.
- Threat models for the security boundaries change in the same pull request as the code that touches the boundary.
- One file of binding rules tells every session how to write code, tests and comments in this project. Each new lesson becomes a rule there, with its reason.

## Five rules that keep the work reviewable

1. **Merge and deploy need my explicit go.** The coordinator asks for it only when all gates are green. The gates are the unit, integration and end-to-end tests, the edge cases and a blind review.
2. **Each change gets a blind review.** A separate reviewer reads only the change. It does not see the author's summary, because a reviewer that reads the conclusion first tends to confirm it.
3. **A fix after a review needs its own review.** A small fix after the review is still new code. It gets a fresh blind read of exactly that fix.
4. **Each verdict names the open high-risk findings.** The verdict has one line: "open HIGH: none", or the list. A high-risk finding blocks the release, even when nobody knows how to trigger it.
5. **Work ships in release trains.** Several finished changes go into one release branch. The full test suite runs once on the combination, and then the train goes to production as one release.

Each lane also keeps a handover file: the current state, the next step and the open risks. When a session ends, a fresh session starts from that file. A new session that reads a short file of facts makes fewer errors than an old session that carries a long conversation.

The factory also uses different models for different work. The strongest model takes the most difficult steps, for example a design decision or a difficult bug. Cheaper models do routine work, for example a search across many files.

## One machine, one queue

All lanes share one machine for builds and tests, and two heavy runs at the same time give unreliable results. So the machine has simple rules:

- A session that needs the machine quiet announces a hold in a file. Every script reads that file before it acts.
- Waiting sessions join a queue that passes the machine on. Before the queue existed, 23 hand-overs were relayed by hand in one day.
- A turn that nobody picks up expires after ten minutes, so a dead session blocks nobody for long.

## The verdict as data

A review verdict is not a free text that the coordinator interprets. It has fixed fields, so the merge rule is mechanical. This sketch shows the idea. The names and the rule are illustrative.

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
  // A high-risk finding that this change introduces blocks, however unlikely its trigger.
  if (v.openHigh.some((h) => h.origin === 'new')) return 'blocked';
  // An older finding may not be waived by the coordinator alone.
  if (v.openHigh.length > 0) return 'ask-owner';
  return 'final';
}
```

The rules behind it came from real misses. One verdict said "final" and listed a new high-risk finding under follow-ups, so the headline read as a go. In another case, a narrowing fix after the blind pass was read only by its author. A fresh reader then found holes in it.

Before a train is assembled, a script also checks that each fix commit carries its test. Draft pull requests never had a run of their own, so the rule would otherwise fail first in the train run.

## What went wrong

The agents rarely failed at the code. **Most failures came from parallel work on shared resources.**

- **The same go reached two sessions.** Both sessions merged at the same time. Now exactly one session executes a go, and the other only confirms.
- **A status command changed the state.** On the shared test machine, one command that looked like a question ("is the machine free?") took the machine for itself. A status command must never change the state.
- **A push cancelled a test run.** A lane pushed a new commit to a branch while its test run was going. The test runner cancelled the old run for the newer commit, and the result was lost. Now a lane keeps its commits local until its run ends.
- **A release branch closed a pull request.** The release branch contained the commit of a separate fix. When the lane pushed the release branch, the code host marked the fix as merged. A later commit for that fix needed a new pull request.

Each of these failures became a written rule in the memory of the factory, with the reason. The next session reads the rule before it starts.

## The limits of one developer's evidence

This is the experience of one developer on one product. I have no controlled comparison with a conventional team, so I make no claim about speed or cost. Failures that nobody noticed are missing from this post. The rules lower the risk of an error reaching production. They do not prove that the software is correct.

## Four steps for a regulated team

You do not need ten agents to use these ideas. A regulated IT team can start with four steps:

1. **Separate the author from the reviewer.** The reviewer reads the change, not the author's conclusion.
2. **Write the verdict in a fixed form.** One line for open high-risk findings makes "none" a statement and not an omission.
3. **Make shared resources visible.** A test environment or a deploy slot needs an owner and a queue.
4. **Keep the human go.** Software prepares the release, and a named person approves it.

Each step leaves a record that an auditor can read.

## Output needs gates

The agents multiply the output of one developer. The gates decide how much of that output I can trust: one coordinator, independent review, written handovers and a human go for each release.
