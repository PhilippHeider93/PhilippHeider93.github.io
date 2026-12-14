---
title: An AI check that cannot run must say so
rank: 1
area: ai
group: trust
date: 2026-12-14
summary: In my document platform, AI checks review AI drafts. A check that fails without a signal looks like a pass. This post shows how I keep "could not check" apart from "nothing found", and how I set the token budget and the reasoning effort.
takeaways: "Not supported" and "no usable answer" mean opposite things. Keep them apart in the result type, not only in the log. | Choose the abstain direction of each check on purpose: open (no alarm) or closed (a person reviews). | Give a reasoning model a large output budget. Thinking and the answer share it, so the range of the length matters more than the mean. | Test each failure path: an empty reply, a cut reply, a wrong format and a provider error.
related: test-ai-judge-on-unseen-data, unknown-is-not-zero
---

In Simplura, the document platform that I build, one AI model writes a draft. Other AI checks compare the claims in the draft with the sources. A person reviews what the checks found.

The weak point is easy to miss: the reviewer also trusts what the checks did *not* find.

## A check can stop and still show "passed"

This is the old rule of fail-safe design, applied to a model call: a safeguard that stops must say that it stopped. An AI check sends a prompt to a model and parses the reply. Four things can go wrong between these steps:

- The model reaches its token limit before it writes the verdict.
- The provider returns an error, or a content filter blocks the reply.
- A configuration value is missing, so the check does not start.
- The reply is not in the format that the parser expects.

A simple parser finds no verdict in any of these replies, so it returns the safe default: "no problem found". The screen shows green. The check did not run, and nobody can see that. In a regulated process this is worse than having no check, because the green result tells people that they do not need to look.

## An example

One verifier asked a model for a one-line verdict. Such a verdict needs about 20 tokens, so the code set a limit of 60 tokens. For the first model, that was fine.

Later, the check moved to a reasoning model. It uses tokens to think before it writes the answer. With a limit of 60 tokens, it used all of them to think. The reply was empty, and the finish reason was "length".

The parser found no verdict and abstained. The abstention looked exactly like a pass. Nothing crashed, and no log line looked wrong. User feedback cannot find this kind of fault, because users see the findings that a check shows and never the findings that it did not show.

!figure[fails-loud] The same empty reply, two parsers. The first parser makes "no answer" look like "no problem". The second parser keeps the cause and the screen says "not checked".

## Make "could not check" a separate result

A verdict needs more than two values. The result type must separate "the claim is not supported" from "the model gave no usable answer". The first is a finding. The second is the absence of one.

```ts
interface ModelReply {
  text: string;
  finishReason: 'stop' | 'length' | 'content_filter';
  error?: unknown;
}

type AbstainCause =
  | 'provider_error' | 'truncated' | 'filtered' | 'empty_reply' | 'unparseable';

type Verdict =
  | { kind: 'supported' }
  | { kind: 'unsupported'; reason: string }
  | { kind: 'abstained'; cause: AbstainCause };

const abstain = (cause: AbstainCause): Verdict => ({ kind: 'abstained', cause });

function readVerdict(reply: ModelReply): Verdict {
  if (reply.error !== undefined) return abstain('provider_error');
  if (reply.finishReason === 'length') return abstain('truncated');
  if (reply.finishReason === 'content_filter') return abstain('filtered');

  const text = reply.text.trim();
  if (text === '') return abstain('empty_reply');

  const match = /^VERDICT: (SUPPORTED|UNSUPPORTED)\b(.*)$/m.exec(text);
  if (match === null) return abstain('unparseable');

  return match[1] === 'SUPPORTED'
    ? { kind: 'supported' }
    : { kind: 'unsupported', reason: (match[2] ?? '').trim() };
}
```

The order of the tests matters. The function reads the error and the finish reason before the text. A cut reply can hold half a verdict, and I do not trust it.

## Choose the abstain direction and write it down

When a check abstains, the system must still continue. The *abstain direction* says how:

- **Open:** keep the text and show no alarm. Use this when a false alarm is expensive and another check covers the same risk.
- **Closed:** send the text to a person. Use this when a missed problem is expensive.

Both are right in different places. The error is to choose by accident, because a parser happens to return `false` for an empty string. I write the direction next to each check, with the reason. Open does not mean hidden: the screen says "not checked", and the log records the cause.

## The token budget and the reasoning effort

Do not tune a token limit to one model. A small limit can cut the verdict of a reasoning model to nothing. A large limit costs almost nothing for a model that stops after its answer, because you pay for the tokens that the model writes. My verifier calls get about 1,000 tokens or more, even for a one-word verdict.

The reason is that thinking and the answer share one output budget. So I looked at the *range* of the output length, not only its mean. I ran one model in four settings: no thinking key, adaptive, adaptive with low effort and adaptive with medium effort. Each setting ran 4 verdict cases, 6 times each, 96 calls in all.

Every setting gave the right verdict on all 24 calls. This is a ceiling effect: the task is too easy to rank the settings by accuracy. The settings differed in length. Low effort gave the narrowest range of output tokens, and the other settings had a longer tail.

!figure[effort-range] Output tokens per verdict for each setting, with illustrative values: the dot is the mean, the line is the range. Every setting was right on every call. Low effort had the narrowest range.

The limits are clear. This is one model and one short task. It has no arm with thinking switched off and no arm with high effort. In one separate, harder multi-step task that I measured, the cheaper settings did not meet my quality bar, so I chose a higher setting there. For short verdicts, I use the low setting, set the budget far above the longest reply that I saw, and measure again when the model changes.

## Test each failure path

A test of the normal path cannot find a check that fails silently. I add one test for each failure:

1. The mock model returns an empty reply.
2. The mock model returns the finish reason "length".
3. The mock model returns a reply in a wrong format.
4. The mock provider throws an error.

Each test asserts two things. The result is "abstained" with the right cause, and the screen does not show "passed". A mock cannot show how a real reasoning model spends its budget. So before a new model replaces an old one, each check runs once on the real model (see [the next post](/posts/test-ai-judge-on-unseen-data/)).

In production, watch the abstain rate of each check. A rise from 1 % to 30 % is the same failure, only slower.

## When a check was silent: handle it as an incident

Detection is half of the work. In a regulated setting, a check that did not run for a period is a deviation, and the usual practice applies: record it, assess the impact and correct it. In general, a team needs to answer four questions:

1. Which check was affected, and from when to when? The abstain records and the deploy history give the window.
2. Which outputs went through it? If each check run leaves a record, it lists the documents and sections.
3. Were any of them released? Those need the most urgent look.
4. Can the check run again on the stored text? A re-check after the fix closes the gap, and its result goes into the record.

I describe the general practice here. A team needs these records before the first incident, not after it.

## Before you trust a green result

A check must be able to return "not checked", and the screen must say so in plain words. A rising abstain rate deserves the same attention as a new finding.
