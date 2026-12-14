---
title: Operating LLM calls: retries, limits and prompt caching
rank: 15
area: operations
group: production
date: 2026-12-14
summary: Two questions decide whether an agent loop is affordable and stable. What do you do when a provider answers "too many requests"? And how do you build a prompt so that the provider cache can read it? This post gives the options, the choice, the price of each choice, and the measurements behind it.
takeaways: A 429 has two causes. Backoff with jitter handles a spike. A limit on calls in flight handles steady load. | Measure what your client library already retries before you add a layer. Layers multiply. | A cache works on a message prefix. Measure each route, with a history that grows. | Store cache reads with the provider's own counting rule. A missing figure is null, not zero.
related: stop-buttons-and-background-workers
---

An agent loop sends the whole history again at each step. Two things then decide whether it runs well: how you react to a rate limit, and how much of the input the provider reads from its cache. Both are old problems. This post shows what I chose, what it costs, and what I measured.

## Part 1: a 429 has two causes

A provider can answer with HTTP [429](https://www.rfc-editor.org/rfc/rfc6585#section-4): too many requests. There are two causes, and they need different tools.

- **A short spike.** For a moment, too many calls arrive. A wait and a retry solve it.
- **Too much load.** Your own system sends more than the quota allows, all the time. A retry then adds a call to a queue that is already too long.

Providers limit tokens and requests per minute. Those limits are the quota. So the design question is not "how many retries?". It is "which tool handles which cause, and in which layer?".

### The options

| Option | Fits when | Good | Bad |
|---|---|---|---|
| Retry with exponential backoff and jitter, and respect [`Retry-After`](https://www.rfc-editor.org/rfc/rfc9110#field.retry-after) | Short spikes | Simple, usually built into the client library | More load when the cause is load. Retries in two layers multiply |
| Limit the calls in flight per tenant (a bulkhead) | Steady load from your own system | Load stays under the quota. One tenant cannot use all the capacity | Calls wait. The shared store is one more dependency |
| Per-minute budgets (a token bucket) | You must stay under a tokens-per-minute quota | Matches how the provider counts | More code. You must count tokens before the call |
| Circuit breaker | The provider is down | Stops useless retries fast | Needs tuning. I did not build one |
| Send less work, or buy more quota | The same input goes out again and again, or real growth | Cheaper, more capacity | Needs design (see part 2), or money |

My choice: **one retry layer for spikes, and a shared limit per tenant against load.** The price is honest. The limit bounds *concurrency*, not tokens per minute, so it cannot guarantee that I stay under a per-minute quota. Per-minute windows exist in my system only for an embedding provider and for per-user agent turns. A bulkhead only; no circuit breaker.

### Measure what the client already does

I measured the provider libraries and my own retry layer together.

Two of the provider libraries retry a rate-limited request with jitter. A third backs off without jitter. A fourth retries only when you configure it, and I had not. So a layer of my own would not have added patience. It would have multiplied requests: 3 attempts on top of 3 library attempts is 9 requests to a provider that is already overloaded. I deleted my layer after the measurement.

Google's SRE book warns about this in its [chapter on cascading failures](https://sre.google/sre-book/addressing-cascading-failures/). The check takes less than an hour and needs no real provider:

1. Start a local stub. It answers the first request with 429 and a `Retry-After` of one second, and every later request with 200.
2. Point the client library at the stub with default settings. Count the requests and the time between them.
3. Repeat with the library retries switched off.

Run it again after each library update, because defaults change.

!figure[retry-layers] Before: two retry layers multiply the requests for one call. After: one shared limit for each tenant controls how many calls run, and the library alone does the retries.

### One key, and a direction for each failure

The calls run in several processes, so the limit lives in a shared store. A limit in the memory of one process limits nothing in the others. The limit is 4 calls in flight per tenant by default.

The key is the real decision. My first version had two pools: one for calls from the screen, keyed by model deployment, and one for background jobs, keyed by queue. They never saw each other. The right key is the tenant, for all calls, wherever they start.

A limit can fail too, so each case has a written direction:

- **The wait is too long, or the store does not answer:** the call runs anyway and the log records a warning. The limit protects cost and stability, not document content, so failing open is the better direction here.
- **A worker makes no model call:** it takes no slot. I list these workers explicitly.

```ts
// Run one model call inside the tenant's limit. A missing slot is logged, not hidden.
async function withModelSlot<T>(tenantId: string, call: () => Promise<T>): Promise<T> {
  const slot = await slots.acquire(`model-calls:${tenantId}`, { limit: 4, waitMs: 30_000 });
  if (slot === null) log.warn({ tenantId }, 'no slot: call runs outside the limit');
  try {
    return await call();
  } finally {
    if (slot !== null) await slots.release(slot);
  }
}
```

Retries and limits help when the provider is busy. They do not help when it is down. Decide in advance what happens then (a second route, a clear error, or a queue), and test that path. For a bank, this is part of operational resilience, for example under [DORA](https://eur-lex.europa.eu/eli/reg/2022/2554/oj) in the EU.

## Part 2: build the prompt for the provider cache

The best way to send less work is prefix caching. When a request starts with the same text as an earlier one, the provider reads that part from its cache at a lower price. Four points decide whether it works.

### Measure the cache per route

On one model on a cloud route (about 80 steps, mostly one run per setting), I compared three layouts.

> **Note:** The values below are illustrative. They keep the direction of my measurement, not its exact figures.

| Layout | Share read from the cache |
|---|---|
| One implicit message, no breakpoint | about two thirds |
| A breakpoint on the last stable message only | none |
| A breakpoint on every stable message | about three quarters; for a long question about four fifths, and about half the input cost |

My first note said that a message whose end changes is never reused. The data corrected it. A message boundary is necessary, but it is not enough: the breakpoints must sit on the stable messages. On a second vendor's model on the same cloud, each step read back the previous step, and from the second step the input cost was about 70% lower.

The route matters as much as the layout. A third vendor's fast model caches implicitly. An identical large request, repeated after a few seconds and after a minute, came back almost fully cached. A request that grew read nothing from the cache, three times in a row. It added a few history entries each time, shared almost all of its prefix, and was well above every documented minimum size. An agent history grows at every step, so on that route the implicit cache did not help the agent.

Build each request in this order:

1. Parts that never change first: system prompt and tool definitions.
2. Each history entry as its own message. Do not rebuild one large history message.
3. Parts that change at each step last, for example the state and the budget left.
4. When you must trim the history, cut large blocks, so that most messages stay identical for many steps.

!figure[cache-layout] The cache reads a request from the start until the first message that changed. Stable parts first, changing parts last.

Run a control before you claim a gain. I expected more hits after I moved the changing parts of the system prompt to its end. The A/B run showed the same cache share with the switch on and off, because that part was already stable inside a turn. Without the control run, I would have reported a gain that did not exist.

### Record the cache with the provider's counting rule

Providers count differently. Some report input tokens *without* cache reads, and others *with* them. A cost formula that subtracts cache reads for every provider charges too little where the input already leaves them out. A recorder that drops the cache field shows the full price and a false zero for the cache. So the record keeps the provider's own figure, a flag for the counting rule, and `null` for a missing value, as in [why "unknown" is not zero](/posts/unknown-is-not-zero/).

```ts
interface UsageRecord {
  inputTokens: number;                // as the provider reported it
  inputIncludesCacheReads: boolean;   // the provider's counting rule
  cacheReadTokens: number | null;     // null: the provider did not report it
  outputTokens: number;
}

interface Prices { input: number; cacheRead: number; output: number } // per million tokens

// Cost of one step. Cache writes cost extra on some providers; this sketch leaves them out.
function stepCost(r: UsageRecord, p: Prices): number | null {
  if (r.cacheReadTokens === null) return null; // unknown stays unknown
  const fresh = r.inputIncludesCacheReads ? r.inputTokens - r.cacheReadTokens : r.inputTokens;
  return (fresh * p.input + r.cacheReadTokens * p.cacheRead + r.outputTokens * p.output) / 1_000_000;
}
```

With `null`, a report can say "cache share unknown for 12 calls" and not "0% from the cache". In my own database the missing figure is stored as 0 together with an "unreported" marker. The effect is the same: the report can tell the two apart.

A small example shows the size of the effect. A step sends 50,000 input tokens. With illustrative prices of 3 for input and 0.3 for cache reads, and 90% from the cache, the input costs about 0.03 instead of 0.15. Two limits apply. Providers cache only a prefix above a minimum length. And an entry expires after some time without use, so a loop that waits for a person can start cold.

## What I would do again

Measure the client library first, then add a limit with one key, and write down how it fails. For caching, test each provider route with a history that grows, and keep a control run for every claimed gain. Providers change their rules, so repeat the measurement from time to time.
