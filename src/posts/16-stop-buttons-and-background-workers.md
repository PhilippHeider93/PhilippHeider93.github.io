---
title: A Stop button for AI jobs that run in background workers
rank: 16
area: operations
group: production
date: 2026-12-14
summary: A Stop button is easy in a demo and difficult in production. When long AI jobs run in separate worker processes, four rules apply. This post gives the rules and a list of what a stopped job can leave behind.
takeaways: An in-memory list of jobs only stops jobs in the same process. Send the stop signal through shared state. | The answer to Stop is "stop requested". Only the process that runs the job knows when it stopped. | Reset only work whose owner is gone. Use a lease with a heartbeat, not a sweep at startup. | Commit AI output as one unit, and treat a closed tab as different from Stop.
related: ai-safeguard-fails-loud, operating-llm-calls
---

A long AI task can run for minutes, for example the draft of a document section. The user must be able to stop it. In a demo, this is easy: the task and the button live in the same process.

In production, the task runs in a worker process that takes jobs from a queue. The web request that started the task is gone. The Stop button sends a new request, and that request can arrive at a different process.

The problem is that the process that hears "stop" is not the process that holds the job. The central idea is that Stop is a request that travels through shared state, and a job counts as stopped only when its own process says so. A good job-queue library already gives you locks and stall detection. This post covers what it does not: how a stop reaches the job.

## What a stopped job can leave behind

Before the lessons, it helps to list what can go wrong after a stop. I check four things.

| Residue | How it goes wrong | Rule |
|---|---|---|
| Running work | The screen says "stopped", but the job continues and the cost grows | Stop reaches the process that owns the job |
| A stale status | The row says "running", but no process owns it, or a restart resets a live job | Status follows a lease, not a guess |
| Partial output | Half a result lands in a document that people rely on | Output lands as one unit |
| A record | The stop leaves no trace, or the cost of the model call vanishes | A stop is recorded, and its cost stays |

## Lesson 1: a stop that only the web process knows stops nothing

The first version of Stop closed the connection to the browser and marked the section as stopped. But the model call ran in a worker process, and nothing told that process. The section continued to generate until the end, and the cost continued to grow.

The obvious repair does not work either. A map of abort controllers in memory lives in one process. The web process receives the Stop request, finds nothing in its map, and the job continues in the worker.

**The screen said "stopped", and nothing stopped.** This is the same failure as in [the first post](/posts/ai-safeguard-fails-loud/): a control that looks active and does nothing.

The fix has two parts:

- The web process writes the stop request to a shared store that every process can read.
- The worker reads that store between the steps of the job and stops at the next safe point.

In my system, the worker checks the shared state with a database poll every 1.5 seconds. A found request aborts the local abort controller of the model call that runs at that moment. A failed poll never aborts a job. The sketch below shows the idea with a check between steps.

```ts
interface SharedStore {
  set(key: string, value: string, ttlSeconds: number): Promise<void>;
  get(key: string): Promise<string | null>;
}

// Web process: record the request. The answer is "stop requested", not "stopped".
async function requestStop(store: SharedStore, jobId: string) {
  await store.set(`stop:${jobId}`, '1', 3600);
  return 'stop_requested' as const;
}

// Worker process: look for a stop request between the steps.
type Step = () => Promise<void>;

async function runJob(store: SharedStore, jobId: string, steps: Step[]) {
  for (const step of steps) {
    if ((await store.get(`stop:${jobId}`)) !== null) return 'stopped';
    await step();
  }
  return 'completed';
}
```

Two details matter. First, the web process must answer "stop requested", not "stopped". Only the worker knows when the job ended, and it reports that through the job status. Second, the worker can still use a local abort controller for the model call that runs at that moment. In the worker, a local controller is correct, because the worker owns the call.

!figure[stop-flow] Before: the stop request reaches a process that does not run the job. After: the request goes through shared state, and the worker that owns the job reads it.

## Lesson 2: a restart must not reset work that another process owns

The queue's own lock and stall handling is on, with its defaults. I added a lease of my own on top. The queue knows whether a worker holds a job. It does not know whether a section is still generating.

At startup, the web process looked for sections with the status "generating" and set them back to "pending". For a system with one process, this rule was correct: after a crash, a job in that process is a dead job.

With separate processes, the rule was wrong. The worker saw the changed status, read it as a Stop, and ended a job that ran without a problem. On my development system, one series of restarts stopped 14 of 67 jobs that ran in other processes. I measured only that case. By the same reasoning, a deploy that restarts the web process first would do the same to every job in the workers.

The fix is ownership with a *lease*. In my system the lease expires after 60 seconds, and the owner renews it every 15 seconds. The general rule:

- Each job that runs records the process that owns it, and the time of the last heartbeat.
- The owner renews the heartbeat at a regular interval, for example every 15 seconds.
- Another process can reset the job only after the lease expires, for example after 60 seconds without a heartbeat.

The rule is the point: reset only work whose owner is gone. The cost of a lease is a short delay after a real crash, because a dead job waits until its lease expires. I accept that delay, because a false failure is worse.

```ts
interface Lease {
  owner: string;
  renewedAtMs: number;
}

declare function nowMs(): number;

const leaseTtlMs = 60_000; // illustrative

// A restart may reset a job only when nobody owns it any more.
function mayReset(lease: Lease | null): boolean {
  if (lease === null) return true;
  return nowMs() - lease.renewedAtMs > leaseTtlMs;
}
```

## Lesson 3: partial text does not land

When a job stops in the middle, it has partial output. In a document editor, it looks like a good idea to save that text. The user sees what the model wrote before the stop. My first version did exactly that, and later I reversed it.

For regulated text, I treat this as a product decision, not a law of nature.

There are two reasons. The first is about safeguards. The checks that run after a section is complete may not have run on a fragment, so the fragment would enter the document without them. The second is about meaning. A paragraph can end before the important qualification. For example, the text says "revenue grew" and stops before "outside the largest region". A reader cannot see that the paragraph is incomplete.

So AI output now lands as one unit, after it is complete. A stopped or failed job leaves the section exactly as it was before. The user sees why the job ended and can start it again.

```ts
type Ending = 'completed' | 'stopped' | 'failed';

interface Section {
  text: string;
}

// Only a complete result replaces the section. Every other ending keeps what was there.
function settle(before: Section, produced: string, ending: Ending): Section {
  return ending === 'completed' ? { text: produced } : before;
}
```

Discarding must not be silent either. Three things stay. The usage record stays, because the model cost is real. An audit entry records that a fragment was discarded and how large it was, without the text. And the user gets a visible signal. This signal needs two channels, because the browser closes its own event stream when the user presses Stop, and then it cannot hear the end of the run.

## Lesson 4: leaving is not stopping

A closed tab and a pressed Stop button look alike to a server: a connection ends. They mean different things. The author who leaves the editor often wants the section to finish. The author who presses Stop wants the work to end.

In my platform, leaving the editor once cancelled the model call, and with the rule from lesson 3 nothing was kept. The section went back to "pending", and the author lost the run. I decided that a started section keeps writing when its author leaves, and that only an explicit Stop ends it. A lost connection says something about the network. A stop is an instruction from a person, and the design must not read the first as the second.

## What this design does not cover

These are observations from one system, and I measured only part of them. The 14 of 67 jobs come from a development system with separate script processes. The case in production follows from the design, and I did not measure it. A lease adds moving parts of its own: a heartbeat can fail while the job runs well, and then the job looks dead. The check between steps also means that a stop acts only at the next safe point, so a long single step delays it.

My design also assumes one shared store that all processes can reach. If your jobs run across several sites, you need to think about the delay of that store as well.

## Questions for your own background jobs

Five questions help you test your own long jobs.

1. **Where does the Stop request go?** If it lands in a process that does not hold the job, write the request to shared state.
2. **Who owns the status "running"?** A status without an owner needs a lease with a heartbeat, or it will be reset wrongly.
3. **What does a restart do?** Restart the web process while a worker job runs. The job must continue.
4. **What lands when a job ends early?** Decide this for each ending (completed, stopped, failed) and write it down.
5. **What does the audit trail say about a stopped job?** The cost of the call and the fact of the stop must both be visible.

Write each answer as a test. Then a validation review can see that the behaviour was checked and not only intended.

## What the button now relies on

In my system, Stop now works through shared state, and each running job has a lease. The same design holds on the day when the processes run on different machines.
