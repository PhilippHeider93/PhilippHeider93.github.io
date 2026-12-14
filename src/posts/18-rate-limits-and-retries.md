---
title: How I handle rate limits from AI providers: retries for spikes, limits for load
rank: 18
area: operations
group: production
date: 2026-12-14
summary: A "too many requests" answer has two different causes: a short spike, or more load than the quota allows. Retries help with the first and make the second worse. This is how I decided which tool handles which case.
takeaways: A 429 has two causes. Retries help with a short spike. With too much load, they add more load. | Measure what your client library already does before you add a layer. Retries in two layers multiply. | Limit the calls in flight for each tenant, in a store that every process can read, with one key. | Decide in advance what happens when the provider is down. A rate limit and an outage need different answers.
related: stop-buttons-and-background-workers, prompt-caching
---

A busy AI application sends many model calls at the same time. Sometimes the provider answers with HTTP [429](https://www.rfc-editor.org/rfc/rfc6585#section-4): too many requests.

That answer has two different causes, and they need different tools:

- **A short spike.** For a moment, too many calls arrive. A short wait and a retry solve it.
- **Too much load.** My own system sends more calls than the quota allows, all the time. A retry then adds one more call to a queue that is already too long.

So the design question is not "how many retries?". It is "which tool handles which cause, and in which layer?".

## The options

| Option | Fits when | Good | Bad |
|---|---|---|---|
| Retry with a growing wait, and respect the server's [`Retry-After`](https://www.rfc-editor.org/rfc/rfc9110#field.retry-after) | Short spikes | Simple, and often built into the client library | Adds load when the cause is too much load, and retries in two layers multiply |
| Limit the calls in flight for each tenant | Steady load from your own system | Load stays under the quota, and one tenant cannot block the others | Calls wait, and the shared store is one more dependency |
| Send less work | The same input goes out again and again | Cheaper and faster | Needs design, for example [prompt caching](/posts/prompt-caching/) |
| More quota, or a second provider | Real growth, or outages | More capacity | Costs money, and a second route needs its own tests |

My choice combines the first two: **one retry layer for spikes, and a shared limit for each tenant against load.** The next sections show how I made sure each one does only its own job.

## Step 1: measure what the client already does

Before I connected a retry layer of my own, I measured the provider SDKs without it. They already retried a rate-limited request, and they respected the `Retry-After` header. So my layer would not have added patience. It would have multiplied the requests. If my layer tries a call 3 times and the library tries each of those 3 times, one call sends 9 requests to a provider that is already overloaded. I did not connect it.

Google's SRE book warns about exactly this in its [chapter on cascading failures](https://sre.google/sre-book/addressing-cascading-failures/). The rule is easy to break when one of the layers is a library default that nobody looks at.

The check takes less than an hour and needs no real provider:

1. Start a local stub that answers the first request with 429 and a `Retry-After` of one second, and every later request with 200.
2. Point the client library at the stub with its default settings. Count the requests that arrive, and measure the time between them.
3. Repeat with the retries of the library switched off.

The count shows how many layers retry. The time between requests shows whether the client respects the wait. Run the check again after each library update, because defaults change.

!figure[retry-layers] Before: two retry layers multiply the requests for one call. After: one shared limit for each tenant controls how many calls run, and the library alone does the retries.

## Step 2: a limit for each tenant, with one key

Against load, I limit how many model calls a tenant can have in flight, for example 3. Other calls wait for a free slot. The limit lives in a shared store, because my calls run in several processes. A limit in the memory of one process limits nothing in the others.

The key of the limit is the real design decision. My first version had two pools: one for calls from the screen, keyed by model deployment, and one for background jobs, keyed by job queue. The two pools never saw each other, so together they could still send too many calls. The correct design has one key, the tenant. All calls of a tenant share one pool, wherever they start.

## Step 3: give each failure a direction

A limit can fail too. For each case, I chose a direction and wrote it down:

- **The wait is too long:** the call runs anyway, and the log records a warning.
- **The shared store does not answer:** the call runs without a slot. This limit protects cost and stability, not the content of a document, so "open" is the better direction.
- **A worker makes no model call:** it must not take a slot. I list these workers explicitly. A new worker that is not on the list gets the limit. That wastes a slot, but it never sends too many calls.

```ts
// Run one model call inside the tenant's limit. A missing slot is logged, never silent.
async function withModelSlot<T>(tenantId: string, call: () => Promise<T>): Promise<T> {
  const slot = await slots.acquire(`model-calls:${tenantId}`, { limit: 3, waitMs: 30_000 });
  if (slot === null) log.warn({ tenantId }, 'no slot: call runs outside the limit');
  try {
    return await call();
  } finally {
    if (slot !== null) await slots.release(slot);
  }
}
```

## A rate limit is not an outage

Retries and limits help when the provider is busy. They do not help when the provider is down. Then retries only add load, and a single provider is a single point of failure. Decide in advance what happens in that case: a second route, a clear error for the user, or a queue that waits. Then test that path. For a bank, this is part of operational resilience, for example under [DORA](https://eur-lex.europa.eu/eli/reg/2022/2554/oj) in the EU.
