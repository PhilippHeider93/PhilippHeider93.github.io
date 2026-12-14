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

A pipeline is only as good as the way people read its result. My central rule has two parts: a missing result counts as a "no", and a deploy is done only when the running system says so.

## Why not stay on the hosted service

The hosted service had one clear advantage: nobody had to look after the runner. Two facts made the change worth it.

First, hosted runs were billed by the minute, so pushes to the main branch skipped the test suites. Now every change to the main branch gets the full pipeline.

Second, an exhausted budget once blocked the jobs. They ran zero steps and still reported "failure", and people read this as broken code for days. This is why my runner keeps "failure" and "error" apart.

The cost is real. One machine runs one job at a time, so pull requests wait in a queue. The machine is not always on, so I use no fixed schedule. A poll every few minutes covers pushes from anywhere instead.

## Four outcomes of a check

A check can end in four ways:

- **success:** the change passed.
- **failure:** the change broke something. Fix the change.
- **error:** the runner itself had a problem. Fix the runner, not the change.
- **no status:** nothing ran.

**No status means "not checked". It is never a pass.** This matters because a missing result looks calm. A run can be lost when the runner is down or busy, and then the pull request shows no red mark at all. Draft pull requests are similar: my runner does not test them, and their status says "not run". A reviewer who sees no red mark and merges may be merging untested code.

## How one run works

A run has five steps:

1. **Merge.** The runner merges the pull request into its target branch in a throwaway clone. The test covers the merge, not the branch alone.
2. **Cache.** A green result for exactly the same file tree is valid for 24 hours. The commit-range checks still run on a cache hit. A tree cannot vouch for a range, because someone can add a secret in one commit and delete it in the next.
3. **Phases.** Install, static checks, tests, build and advisory checks run in order, each in a fresh container.
4. **Verdict.** The host decides from the gate reports. A phase must print a non-empty plan, and every planned gate must report. A suite that ran no test counts as a failure.
5. **Record.** The runner posts the commit status with a reference to an evidence record. A failure deletes the cache entry, so an old green never shows over a newer red.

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

## What protects the machine

A CI run executes untrusted code. The realistic risk is a compromised package in a routine update that tries to send out tokens. Four layers answer that risk, and I measured each one:

- The container sees no host paths, no secrets and no container socket.
- Every phase runs on an internal network, with no route to the development databases or the internet.
- A logging proxy admits outbound connections only during the install phase, and only to the two hosts that an install needs. It is removed when the install ends.
- Only the host holds a credential for the code host.

## What this does not protect

The runner documents its limits. A flaw in the kernel or the container runtime is not covered, because the containers share the kernel. A malicious dependency can still read the repository that it tests. Code in the test process can forge its own results. The host takes the worst of any duplicate report, and a person must still review each dependency update. I prefer a written list of limits to a claim of full safety.

## Failure modes and how I detect them

| Failure | How it shows | What the rule does |
|---|---|---|
| The machine was off | The status stays pending | The next poll re-runs it |
| The runner died | No status, and an alert is written | A silent runner must not look like a quiet one |
| The lock file is unreadable | Counted as held | Fail closed |
| A push during a run | "Superseded by a newer push" | Error, not failure. Keep commits local until the run ends |

## Two rules that protect the signal

- **Never rerun a run to get green.** If a run fails, name the cause first. A rerun that passes hides a flaky test or a race.
- **Tests run offline.** A test that needs the network fails for reasons that have nothing to do with the change.

## Evidence for an auditor

Each finished run writes a verification record, and the status ends with its identifier. A deploy is allowed only when the record exists and is unaltered. For customers who audit their suppliers, this links one commit to one stored result. A rollback is a revert that goes through the same gate.

## How to apply this in your own team

In a regulated IT department, check four points:

1. List the outcomes of each gate, and treat "no result" as "no".
2. Keep the verdict and the deploy apart. The deploy tool checks the exact commit.
3. Define "done" as a fact from the running system, such as the version and a climbing uptime.
4. Write down what the set-up does not protect.

## A chain of checkable claims

A pipeline is a chain of claims: "this change passed", "this commit is deployable", "this code runs in production". I make each claim checkable and treat a missing answer as a "no". The riskiest result in my CI is a missing result that somebody reads as green.
