---
title: Observations of Stop buttons and background workers
rank: 6
area: operations
date: 2026-12-14
summary: A Stop button is easy in a demo and difficult in production. These are three lessons from the time when long AI jobs moved into separate worker processes.
takeaways: An in-memory list of jobs only stops jobs in the same process. Send the stop signal through shared state. | The answer to Stop is "stop requested". Only the process that runs the job knows when it stopped. | Reset only work whose owner is gone. Use a lease with a heartbeat, not a sweep at startup. | Commit AI output as one unit. A stopped job must leave the document as it was.
related: ai-safeguard-fails-loud, tenant-isolation
---

A long AI task can run for minutes, for example the draft of a document section. The user must be able to stop it. In a demo, this is easy: the task and the button live in the same process.

In production, the task runs in a worker process that takes jobs from a queue. The web request that started the task is gone. The Stop button sends a new request, and that request can arrive at a different process.

This post describes three things that I learned when long jobs moved out of the web process. Each lesson came from a real error.

## Lesson 1: a stop that only the web process knows stops nothing

The first version of Stop closed the connection to the browser and marked the section as stopped. But the model call ran in a worker process, and nothing told that process. The section continued to generate until the end, and the cost continued to grow.

The obvious repair does not work either. A map of abort controllers in memory lives in one process. The web process receives the Stop request, finds nothing in its map, and the job continues in the worker.

**The screen said "stopped", and nothing stopped.** This is the silent no-op from [the first post](/posts/ai-safeguard-fails-loud/) again, in a different place.

The fix has two parts:

- The web process writes the stop request to a shared store that every process can read.
- The worker reads that store between the steps of the job, and stops at the next safe point.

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

Two details are important. First, the web process must answer "stop requested", not "stopped". Only the worker knows when the job ended, and it reports that through the job status. Second, the worker can still use a local abort controller for the model call that runs at that moment. In the worker, a local controller is correct, because the worker owns the call.

!figure[stop-flow] Before: the stop request reaches a process that does not run the job. After: the request goes through shared state, and the worker that owns the job reads it.

## Lesson 2: a restart must not reset work that another process owns

At startup, the web process looked for sections with the status "generating" and set them back to "pending". For a system with one process, this rule was correct: after a crash, a job in that process is a dead job.

With separate processes, the rule was wrong. The worker saw the changed status, read it as a Stop, and ended a job that ran without a problem. On my development system, one series of restarts stopped 14 of 67 jobs that ran in other processes. In production, a deploy that restarts the web process first does the same to every job in the workers.

The fix is ownership with a *lease*:

- Each job that runs records the process that owns it, and the time of the last heartbeat.
- The owner renews the heartbeat at a regular interval, for example every 10 seconds.
- Another process can reset the job only after the lease expires, for example after 60 seconds without a heartbeat.

The numbers in this example are illustrative, but the rule is not: reset only work whose owner is gone. The cost of a lease is a short delay after a real crash, because a dead job waits until its lease expires. I accept that delay, because a false failure is worse.

## Lesson 3: partial text must never land

When a job stops in the middle, it has partial output. In a document editor, it looks like a good idea to save that text. The user sees what the model wrote before the stop. My first version did exactly that, and later I reversed it.

In a regulated document, partial text is dangerous. A paragraph can end before the important qualification. For example, the text says "the effect was significant" and stops before "in one subgroup only". A reader cannot see that the paragraph is incomplete.

So my rule is: AI output lands as one unit, after it is complete. A stopped or failed job leaves the section exactly as it was before. The user sees why the job ended and can start it again.

## What this means in practice

A Stop button makes a promise to the user and to the budget. In a system with more than one process, keep that promise with shared state, honest status words and clear ownership. Then the button does what it says, also on the day when the processes run on different machines.
