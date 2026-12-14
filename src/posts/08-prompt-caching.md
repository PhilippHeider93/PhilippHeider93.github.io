---
title: Observations of prompt caching in agent loops
rank: 8
area: cost
date: 2026-12-14
summary: In an agent loop, each call sends the whole history again, so input tokens decide the bill. A prompt cache can remove most of that cost, but only when the prompt is built for it and the measurement counts it.
takeaways: Measure cache reads, not only tokens. My first records showed the cost without the cache, and a confident zero for the cache. | After the fix, more than 90 % of the input tokens of the agent were cache reads. | On the routes that I tested, the cache worked on whole messages. A message whose end changes was never reused, so put what stays the same first. | An automatic cache can read back an identical request and still never read a request that grew. Test your own route.
related: unknown-is-not-zero, rate-limits-and-retries
---

An agent works in a loop. It calls the model, runs a tool, adds the result to the history and calls the model again. Each call sends the whole history again. So after some steps, the input tokens are most of the bill.

Most providers offer a prompt cache. When a request starts with the same text as an earlier request, the provider reads that part from its cache. That part costs less. In theory, this makes a long agent loop much cheaper. In practice, I found four things that decide whether it works.

## Observation 1: my first measurement was wrong

My usage records stored the tokens of each call. The provider reported how many input tokens came from the cache, but my recorder did not keep that number. So each record showed the full price, as if no token came from the cache, and the cache value was a confident zero.

After the fix, I measured again on three runs of 23 test cases each. Between 91 and 92 % of the input tokens of the agent were cache reads. On a second provider, where the old records said 0, the new value was 93.8 %. The zero came from a defect in my recorder and said nothing about the provider (see [why "unknown" is not zero](/posts/unknown-is-not-zero/)).

## Observation 2: my own improvement did not exist

I expected more cache hits if I moved the changing parts of the system prompt to its end. I built that change behind a switch and ran an A/B test.

The result: 79.5 % of the input tokens came from the cache, with the switch on and with the switch off. The code built the changing part once for each turn, so inside a turn the prompt was already stable. The change could only help from one turn to the next. **A report without the control run would show an improvement that did not exist.**

## Observation 3: the cache works on whole messages

On the provider routes that I tested, the cache compared a request with earlier requests from the start, message by message. A message whose end changes is a new message, and nothing after it comes from the cache. This gives a clear order for each request:

1. Put the parts that never change first: the system prompt and the tool definitions.
2. Add each history entry as its own message. Do not rebuild one large history message for each step.
3. Put the parts that change at each step last, for example the current state and the budget that is left.
4. When the history gets too long, cut it in large blocks, not one message at a time. Then most messages stay identical for many steps.

Some providers need explicit cache markers. On one provider, a single marker on the last stable message read nothing from the cache. A marker on each stable message worked. On another provider, with markers on the system prompt and on stable history messages, each step after the first one was 71 to 74 % cheaper.

!figure[cache-layout] The cache reads a request from the start until the first message that changed. Stable parts first, the parts that change last: most of the request comes from the cache.

## Observation 4: an automatic cache did not help a growing history

One provider caches automatically, without markers. In my test, it read an identical request back from the cache: 92 % of the input tokens, even 5 seconds later. But it read nothing when the request grew by one more step: 0 % in each of three runs.

An agent history grows at each step. So on that route, the automatic cache did not help the agent at all.

## Before you trust a cost estimate

Do not trust a cost estimate for an agent until the records show the cache reads for each call. Build each request with the stable parts first, and test the cache on each provider route that you use. Providers change their cache rules, so measure again from time to time, and run each change against a control. Without a run with the switch off, a cache improvement is only an expectation.
