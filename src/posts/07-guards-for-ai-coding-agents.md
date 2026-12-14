---
title: Guards for AI coding agents: a default in code, the real limits outside it
rank: 7
area: harness
group: build
date: 2026-12-14
summary: AI coding agents run tests, scripts and AI calls on my development machine all day. A guard in code is a strong default against unapproved paid calls. The real locks sit outside the repository, and a development machine should hold no production credentials.
takeaways: An instruction to an agent is a request. A guard in code is a strong default, but agents can edit the repository that holds it. | The stronger layer is outside the agents' reach: provider spend caps, prepaid credit, and no production credentials on the development machine, so that no agent can reach them. | Test the guard itself: a deny rule can block four spellings of a command and miss a fifth.
related: ai-software-factory, tenant-isolation
---

In my set-up of [AI coding agents](/posts/ai-software-factory/), many sessions run code on one development machine. They run tests, start scripts and call AI models. Each call can cost money. A call that uses the wrong credentials could reach a customer's resources.

I first wrote my rules as instructions for the agents. Then I moved the important ones into code. An instruction is a request. A guard in code decides before the action leaves the process, and it refuses when it is unsure.

## What kind of lock is a code guard

I must be honest about its strength. The guard lives in the repository, and the agents can edit that repository. An override variable also exists for me. So the guard is a strong default that stops mistakes. It is not a lock against an agent that sets out to remove it.

The options, from weak to strong:

- **Instructions only.** They cost nothing. An agent that misreads them, or never loaded them, is not stopped.
- **A guard in the code.** It sees each request before it leaves, it names the reason, and it needs no new machine. It covers only the paths that it knows, and the agents can edit it.
- **Provider-side limits.** Prepaid credit, a monthly cap and a project spend cap work at the provider. No change in my repository can lift them. They are the stronger layer, and some of my development accounts have them. They do not tell an agent why a call failed, and not every provider offers every kind of cap.
- **Separate credentials per agent, or a separate machine.** These limit the damage best, and they cost more effort to set up and to share work across.

I use the guard for fast, clear refusals, and provider limits as the backstop where they exist.

## The lock outside the repository

The real lock sits outside the repository. Provider-side spending caps, prepaid credit and separate low-limit credentials do not depend on any file that an agent can edit. The same holds for customer data: a development machine should hold no production credentials. Then an agent that works on the machine has nothing to reach.

## Guard 1: no paid call without an approved estimate

In each development process, the guard looks at every outgoing AI call:

- A chat call goes to a local proxy, which costs nothing for each call.
- Every other paid call, for example embeddings or document parsing, is refused.
- A refused call can pass only when an allowance is open. The allowance has a time limit and a count limit. I open it after I approve a cost estimate, and I close it after the job.

This sketch shows the shape of the decision. The names and values are illustrative.

```ts
interface Allowance {
  requestsLeft: number;
  expiresAt: number;   // milliseconds since the epoch
}

type Decision =
  | { action: 'route-to-proxy' }
  | { action: 'allow' }
  | { action: 'refuse'; reason: string; remedy: string };

function decide(kind: 'chat' | 'other', allowance: Allowance | null, now: number): Decision {
  if (kind === 'chat') return { action: 'route-to-proxy' };
  if (allowance === null || allowance.expiresAt <= now || allowance.requestsLeft <= 0) {
    return {
      action: 'refuse',
      reason: 'Paid call without an open allowance.',
      remedy: 'Ask for an estimate approval, then open an allowance.',
    };
  }
  return { action: 'allow' };
}
```

Three details keep this guard honest. A refusal always names its remedy. A request that the guard does not recognise is refused. And when a measurement allowance runs out, chat is refused and does not fall back to the proxy, because a measurement on a stand-in would look like a real result. A proxy reply carries its own marker so that I can tell it from a real one.

One incident showed a gap. An allowance was valid for the whole machine. While one session had it open for an approved job, a second session ran a test that was meant to cost nothing. That run used the allowance too. The cost was small. Now each session checks the allowance status before a run that must cost nothing.

## Guard 2: development does not use a customer's account

Some customers bring their own AI accounts. Outside production, the guard refuses to read those credentials and refuses to queue a job for such an account. The two production services mark themselves at start. Every other process counts as development.

## Guard 3: the harness around the agents

A pre-commit hook scans for secrets and runs lint on the changed files. A pre-push hook refuses a direct push to the main branch. Deny rules block dangerous commands, for example the one that ends processes by name.

Test these rules too. The deny rule for process names blocked four spellings of the command. A different command that finds the processes and ends them one by one did the same thing, and no rule stopped it. A deny rule blocks spellings, not the capability. Also, the installer copies the hooks. After I edit a hook in the repository, the running hook stays the old one until I install it again.

## A cost trap in scripted agent calls

A scripted agent call that starts inside a project folder loads the instructions of that project each time. In my case, that cost about ten times as much as the same call from an empty folder. Scripted calls now start in an empty folder.

## Where the guards stop

The guards cover the paths that they know, and refuse the rest. That is the safe side, but each new path needs work. Chat calls to some providers are refused and not proxied, and the proxy is not the real provider. So I use its output to build, not to calibrate. The guards protect my development work. They do not replace review of the production system.

## For your own agents

List the actions that cost money or touch regulated data. Decide in code, before the action leaves the process, and make "refuse" the default. Then move the limit that matters most to a place the agent cannot edit: a provider cap, or an account without production access. Record each such control, so that a reviewer can check it.
