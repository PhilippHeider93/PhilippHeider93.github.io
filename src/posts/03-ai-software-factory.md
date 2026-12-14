---
title: How I run a software factory of AI coding agents
rank: 3
area: factory
date: 2026-12-14
summary: I am one developer, and up to about ten AI coding sessions work for me at the same time. This post is about the rules that keep their work correct, reviewable and under my control.
takeaways: One coordinator session plans and assigns. Only it asks me for decisions, and only it merges and deploys, with my explicit go. | Each change gets a blind review: a reviewer that did not write it and does not see the author's conclusion. | Each session writes a handover file, so a fresh session continues from facts, not from a long conversation. | Most failures came from parallel work on shared resources, for example the same go to two sessions.
related: ci-on-my-own-machine, guards-for-ai-coding-agents
---

Can AI coding agents build production software? In my experience, yes, if the work around them is controlled. The agents write most of the code for my platform. The decisions, the gates and the release stay with me.

## The structure

The factory has three roles:

- **Lanes.** Each lane is one AI coding session with one task, its own branch and its own working copy. Up to about ten lanes run at the same time.
- **One coordinator.** One session plans the work, gives tasks to the lanes, and collects their results. It is the only session that asks me a question.
- **Me.** I decide what to build, I answer the coordinator, and I give the go for each merge and each deploy.

!figure[factory] Lanes do the work, the coordinator collects it, an independent reviewer reads each change, and nothing reaches production without my go.

## The plan comes first

The agents do not start from a chat message. Each larger feature starts from a written specification. It states what the feature must do, what it must not do, and how we will know that it works. A technical plan and a numbered task list follow, and only then the code. When the work is done, a short post-flight report records what changed in the documentation.

Three more documents keep the work consistent over months:

- **Architecture decisions** are recorded one by one, with the reason and the rejected options.
- **Threat models** for the security boundaries change in the same pull request as the code that touches the boundary.
- **One file of binding rules** tells every session how to write code, tests and comments in this project. Each new lesson becomes a rule there, with its reason.

## Five rules that keep the work reviewable

1. **Merge and deploy need my explicit go.** The coordinator asks for it only when all gates are green. The gates are the unit, integration and end-to-end tests, the edge cases and a blind review.
2. **Each change gets a blind review.** A separate reviewer reads only the change. It does not see the author's summary, because a reviewer that reads the conclusion first tends to confirm it.
3. **A fix after a review needs its own review.** A small fix after the review is still new code. It gets a fresh blind read of exactly that fix.
4. **Each verdict names the open high-risk findings.** The verdict has one line: "open HIGH: none", or the list. A high-risk finding blocks the release, also when nobody knows how to trigger it.
5. **Work ships in release trains.** Several finished changes go into one release branch. The full test suite runs one time on the combination, and then the train goes to production as one release.

Each lane also keeps a handover file: the current state, the next step and the open risks. When a session ends, a fresh session starts from that file. A new session that reads a short file of facts makes fewer errors than an old session that carries a long conversation.

The factory also uses different models for different work. The strongest model takes the most difficult steps, for example a design decision or a difficult bug. Cheaper models do routine work, for example a search across many files.

## What went wrong

The agents rarely failed at the code. **Most failures came from parallel work on shared resources.**

- **The same go reached two sessions.** Both sessions merged at the same time. Now exactly one session executes a go, and the other only confirms.
- **A status command changed the state.** On the shared test machine, one command that looked like a question ("is the machine free?") took the machine for itself. A status command must never change the state.
- **A push cancelled a test run.** A lane pushed a new commit to a branch while its test run was going. The test runner cancelled the old run for the newer commit, and the result was lost. Now a lane keeps its commits local until its run ends.
- **A release branch closed a pull request.** The release branch contained the commit of a separate fix. When the lane pushed the release branch, the code host marked the fix as merged. A later commit for that fix needed a new pull request.

Each of these failures became a written rule in the memory of the factory, with the reason. The next session reads the rule before it starts.

## Output needs gates

The agents multiply the output of one developer. The gates decide how much of that output I can trust: one coordinator, independent review, written handovers and a human go for each release.
