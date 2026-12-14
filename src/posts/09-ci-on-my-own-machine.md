---
title: CI and deploys on my own machine: "no status" is not a pass
rank: 9
area: delivery
group: build
date: 2026-12-14
summary: My CI runs on a runner on my own machine, and a deploy goes out only for a commit that it verified. This post covers the rule for a missing result, and the limits of this set-up.
takeaways: A check has four outcomes: success, failure (the change), error (the runner) and no status. No status means "not checked", never "passed". | Merge does not deploy. A deploy script refuses a commit that CI did not verify. | A deploy is done when the running system reports the new commit with a climbing uptime, not when the deploy hook answers. | Know the limits: one runner is a single point of failure. The stronger pattern is to build once and promote the same artifact.
related: test-that-can-fail, ai-software-factory
---

In autumn 2026, I moved the CI of my platform from a hosted service to a runner on my own machine. The runner takes a pull request, merges it into its target branch, runs the test suites and writes the result back to the code host as a commit status.

## Why I moved

Hosted runs were billed by the minute, so pushes to the main branch skipped the test suites. Now every change to the main branch gets the full pipeline. Also, an exhausted budget once blocked the jobs. They ran zero steps and still reported "failure", and people read this as broken code for days. My runner keeps "failure" and "error" apart for this reason.

The cost is real. One machine runs one job at a time, so pull requests wait in a queue. The machine is the single point of failure: when it is down, nothing is verified. A poll every few minutes picks up pushes from anywhere.

## Four outcomes of a check

- **success:** the change passed.
- **failure:** the change broke something. Fix the change.
- **error:** the runner had a problem. Fix the runner, not the change.
- **no status:** nothing ran.

No status means "not checked". It is never a pass. A missing result looks calm. A lost run shows no red mark, and draft pull requests show "not run". A reviewer who merges on silence may merge untested code.

The sketch models the outcomes. The names are illustrative. The compiler forces each caller to handle "no status".

```ts
type Outcome =
  | { kind: 'success' }
  | { kind: 'failure'; gate: string }   // the change is wrong
  | { kind: 'error'; reason: string }   // the runner is wrong
  | { kind: 'none' };                   // nothing ran

function mayMerge(outcome: Outcome): boolean {
  switch (outcome.kind) {
    case 'success':
      return true;
    case 'failure':
    case 'error':
    case 'none':
      return false;
  }
}

declare function fetchHeadOfMain(): Promise<string>;
declare function fetchOutcome(commit: string): Promise<Outcome>;

async function mayDeploy(commit: string): Promise<boolean> {
  if (commit !== (await fetchHeadOfMain())) return false; // only the exact head
  return mayMerge(await fetchOutcome(commit));
}
```

## How one run works

1. **Merge.** The runner merges the pull request into its target in a throwaway clone. The test covers the merge, not the branch alone.
2. **Phases.** Install, static checks, tests, build and advisory checks run in order, each in a fresh container with no secrets inside.
3. **Verdict.** A phase must print a non-empty plan, and every planned gate must report. A suite that ran no test counts as a failure.
4. **Record.** The runner posts the commit status with a reference to an evidence record. A failure deletes the cache entry, so an old green never shows over a newer red.

All runs share one machine, so every run and every poll asks one lock first. If the lock cannot be read, the machine counts as busy. A lock that fails open lets two heavy runs start together.

## Required checks, and a hard gate at deploy

The usual tool is a required status check with branch protection. The host then refuses a merge without a green result. Where that is not enforced, the merge rule is a convention, and a convention is weaker than a rule that the host enforces. The deploy script adds a hard gate where it counts, as the next section shows.

## Merge does not deploy

A merge changes the main branch. It does not change production. A separate script fires the deploy, and it refuses unless the commit is the current head of the main branch and CI verified exactly this commit. It also writes the commit ID into the environment of the deployment. Once, this step was skipped in a manual deploy. The new release ran but reported the old ID, so nobody could prove which code ran.

## A deploy is done when production says so

The deploy hook answers "200 OK", which means only "queued". The build can still fail, or the new container can restart in a loop. So a deploy is done only when the health endpoint of production reports the new commit ID with an uptime that climbs. A restart loop shows the new ID too, but its uptime starts at zero again and again.

!figure[delivery] From pull request to production: each gate checks one thing, and "no status" stops the line like a failure.

## Build once, promote the same artifact

The stronger pattern is to build once and promote the same artifact, so that production runs what the tests ran. A rebuild at deploy time ships an image that CI never saw. The same commit can then give a different build output. The commit check and the health check narrow the risk, but only a promoted artifact removes it.

## What the runner protects, and what it does not

A CI run executes code that nobody on the team wrote, for example the packages of an update. Each phase runs in an isolated container without secrets, with network access only where the phase needs it. The runner also keeps a written list of what it does not protect, for example a flaw in the container runtime. That list tells a reviewer which risks still need a person.

## Two rules that protect the signal

- **Never rerun a run to get green.** Name the cause first. A rerun that passes hides a flaky test or a race.
- **Tests run offline.** A test that needs the network fails for reasons that have nothing to do with the change.

## For your own pipeline

List the outcomes of each gate, and treat "no result" as "no". Keep the verdict and the deploy apart, and let the deploy tool check the exact commit. Define "done" as a fact from the running system. Write down what the set-up does not protect. In a validated setting, one commit linked to one stored result is the traceability that an auditor asks for.
