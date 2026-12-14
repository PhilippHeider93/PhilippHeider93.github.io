---
title: Why more retries did not fix my rate limits
rank: 17
area: operations
group: production
date: 2026-12-14
summary: When a model provider answers "too many requests", the first idea is to retry more. I built a retry layer, measured it, and deleted it. The fix was less load, not more patience.
takeaways: Measure what your client library already does before you add a layer. Mine already retried and respected the server's wait time. | Retries on top of retries multiply requests: three tries in each of two layers already send nine requests for one call. | Limit the calls in flight for each tenant, in a store that every process can read. | Give the limit one key. Two pools with different keys repeat the original problem one layer up.
related: stop-buttons-and-background-workers, prompt-caching
---

A busy AI application sends many model calls at the same time. At some point, the provider answers with HTTP [429](https://www.rfc-editor.org/rfc/rfc6585#section-4): too many requests. Jobs fail, and in my system, failed jobs went to a dead-letter queue.

The first idea is obvious: retry more, and wait longer between the retries. I built exactly that, and then I deleted it.

## Observation 1: the library already did it

Before I connected my retry layer, I measured what the provider SDKs did without it. The result: they already retried a rate-limited request, and they respected the [`Retry-After`](https://www.rfc-editor.org/rfc/rfc9110#field.retry-after) header, the time that the server asks you to wait. With the default settings, a rate-limited test request was retried and then succeeded. With retries switched off, it failed at once.

So my layer multiplied the requests instead of adding patience. My retries wrapped the retries of the library, and the attempts of the two layers multiply. A simple example shows the size. If my layer tries a call 3 times and the library tries each of those 3 times, one call sends 9 requests to a provider that is already overloaded. The extra attempts also used up the time limit of each call, which made dead letters more likely.

This effect is well known in site reliability engineering. The [chapter on cascading failures](https://sre.google/sre-book/addressing-cascading-failures/) of Google's SRE book warns against retries at several layers, because the attempts multiply. The rule is easy to break when one of the layers is a library default that nobody looks at.

## How to find out what your client already does

The check takes less than an hour, and it needs no real provider:

1. Start a local stub that answers the first request with 429 and a `Retry-After` of one second, and every later request with 200.
2. Point the client library at the stub with its default settings. Count the requests that arrive, and measure the time between them.
3. Repeat with the retries of the library switched off, and then with your own layer switched on.

The count tells you how many layers retry. The time between the requests tells you whether the client respects the wait that the server asks for. Run the check again when you update the library, because defaults change between versions.

!figure[retry-layers] Before: two retry layers multiply the requests for one call. After: one shared limit for each tenant controls how many calls run, and the library alone does the retries.

## Observation 2: the fix was less load

A rate limit means that too many calls run at the same time, so the fix is to send fewer at once. I added a limit for each tenant: only a small number of model calls can run at once, for example 3. Other calls wait for a free slot.

The limit lives in a shared store, because my calls run in several processes. A limit in the memory of one process limits nothing in the others. It is the same trap as [the Stop button in another post](/posts/stop-buttons-and-background-workers/).

## Observation 3: the key of the limit is the design

My first version had two pools. One limited the calls from the screen, for each model deployment. The other limited the calls from background jobs, for each job queue. The two pools never saw each other, so together they could still send too many calls. That repeated the original problem one layer higher.

The correct design has one key: the tenant. All calls of a tenant share one pool, wherever they start. The name of the queue is only a label in the log and never part of the key.

## Observation 4: each failure needs a direction

A limit can also fail. For each case, I chose a direction and wrote it down:

- **The wait is too long:** the call runs anyway, and the log records a warning.
- **The shared store does not answer:** the call runs without a slot. This limit protects cost and stability, not the correctness of a document, so open is the better direction.
- **A worker makes no model call:** it must not take a slot. I list these workers explicitly. If a new worker is not on the list, the limit applies to it. This wastes a slot, but it never sends too many calls.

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

## Observation 5: a limit is not an outage

All of this helps when the provider is busy. It does not help when the provider is down. Then retries only add load, and a single provider is a single point of failure. Decide in advance what happens in that case: a second route, a clear error for the user, or a queue that waits. Then test that path. For a bank, this is part of operational resilience, for example under DORA in the EU.

Source: [Regulation (EU) 2022/2554 (DORA)](https://eur-lex.europa.eu/eli/reg/2022/2554/oj).

## Less load first

When a provider limits your requests, find out first what your client already does. Then reduce the load at the source, with one shared limit for each tenant. More retries hide the problem for a short time, and then they make it worse.
