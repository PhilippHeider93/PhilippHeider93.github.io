---
title: Why "no status" is not a pass: CI and deploys on my own machine
rank: 7
area: delivery
date: 2026-12-14
summary: My CI runs on a runner on my own machine, and a deploy goes out only for a commit that it verified. The rule that matters most covers the result that is easiest to overlook: no result at all.
takeaways: A check has four outcomes: success, failure (the change), error (the runner) and no status. No status means "not checked", never "passed". | Merge does not deploy. A deploy goes out only for the exact commit that CI verified. | A deploy is done when the running system reports the new commit with an uptime that climbs, not when the deploy hook answers. | A shared machine needs one lock that every run asks. If the lock cannot be read, the machine counts as busy.
related: test-that-can-fail, ai-software-factory
---

In autumn 2026, I moved the CI of my platform from a hosted service to a runner on my own machine. The runner takes a pull request and merges it into its target branch. Then it runs the test suites and writes the result back to the code host as a commit status.

This post covers the rules that make such a set-up safe. Most of them are about results that are easy to misread.

## Four outcomes of a check

A check can end in four ways:

- **success:** the change passed.
- **failure:** the change broke something. Fix the change.
- **error:** the runner itself had a problem. Fix the runner, not the change.
- **no status:** nothing ran.

**No status means "not checked". It is never a pass.** This matters because a missing result looks calm. A run can be lost when the runner is down or busy, and then the pull request shows no red mark at all. Draft pull requests are similar: my runner does not test them, and their status says "not run". A reviewer who sees no red mark and merges may be merging untested code.

## One shared machine, one lock

All runs share one machine, so every run, every poll and every manual push asks one lock first. If the lock file cannot be read, the machine counts as busy. A lock that fails open lets two heavy runs start at the same time, and both give unreliable results.

## Merge does not deploy

A merge changes the main branch. It does not change production. A separate script fires the deploy, and it refuses unless two things are true:

1. The commit is the current head of the main branch on the code host.
2. CI verified exactly this commit as deployable.

The script also writes the commit ID into the environment of the deployment. Once, this step was skipped in a manual deploy. The new release ran but reported the old ID, so nobody could prove which code ran.

## A deploy is done when production says so

The deploy hook answers "200 OK", which means only "queued". The build can still fail, or the new container can restart in a loop.

So a deploy is done only when the health endpoint of production reports the new commit ID, with an uptime that climbs. A container in a restart loop shows the new ID too, but its uptime starts at zero again and again. Each verified deploy is then recorded on the code host against the verified commit. Nothing new merges until the restart is verified.

!figure[delivery] From pull request to production: each gate checks one thing, and "no status" stops the line like a failure.

## Two rules that protect the signal

- **Never rerun a run to get green.** If a run fails, name the cause first. A rerun that passes hides a flaky test or a race.
- **Tests run offline.** A test that needs the network fails for reasons that have nothing to do with the change.

## A chain of checkable claims

A pipeline is a chain of claims: "this change passed", "this commit is deployable", "this code runs in production". I make each claim checkable and treat a missing answer as a "no". The riskiest result in my CI is a missing result that somebody reads as green.
