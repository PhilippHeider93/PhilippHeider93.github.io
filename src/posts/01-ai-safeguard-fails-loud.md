---
title: How to ensure an AI safeguard fails loud
rank: 1
area: ai
date: 2026-12-14
summary: A safeguard that stops work without a signal is worse than no safeguard. This post shows how I make every AI check report the times when it could not do its work.
takeaways: A check that cannot fail loud gives false assurance: people trust the green result and do not look again. | "Not supported" and "no usable answer" mean opposite things. Keep them apart in the type, not only in the log. | Choose the abstain direction of each check on purpose: open (no alarm) or closed (a person reviews). | Test each failure path: an empty reply, a cut reply, a wrong format and a provider error.
related: test-ai-judge-on-unseen-data, unknown-is-not-zero
---

In Simplura, the document platform that I build, an AI model writes a draft. Other AI checks then compare the claims in the draft with the sources. A person reviews what the checks found.

This design has a weak point that is easy to miss. The person also trusts what the checks did *not* find.

## A check can stop and still say "passed"

An AI check sends a prompt to a model and parses the reply. Many things can go wrong between these two steps:

- The model reaches its token limit before it writes the verdict.
- The provider returns an error, or a content filter blocks the reply.
- A configuration value is not there, so the check does not start.
- The reply is not in the format that the parser expects.

A simple parser sees no finding in each of these replies. So it returns the safe default: "no problem found". The screen shows a green result. The check did not run, but nobody can see that.

I call this a *silent no-op*: a safeguard that does nothing and reports success. **In a regulated document, a silent no-op is worse than no check, because the green result tells people that they do not need to look.**

## The failure that taught me

One verifier asked a model for a verdict of one line. A verdict of one line needs about 20 tokens, so the code set a limit of 60 tokens. For the first model, this limit was correct.

Later, the check moved to a reasoning model. A reasoning model uses tokens to think before it writes the answer. With a limit of 60 tokens, it used all of them to think. The reply was empty, and the finish reason was "length".

The parser found no verdict, so it abstained, and the abstention looked exactly like a pass. From that moment, the verifier flagged nothing. Nothing crashed, and no log line looked wrong. I found the problem by accident.

That last sentence is the real lesson. Feedback from users cannot find this type of failure. Users see the findings that a check shows. They never see the findings that it did not show.

!figure[fails-loud] The same empty reply, two parsers. The first parser makes "no answer" look like "no problem". The second parser keeps the cause and the screen says "not checked".

## Rule 1: give the model enough tokens to finish

Do not tune a token limit to one model. A small limit can cut the verdict of a reasoning model to nothing. A larger limit costs almost nothing for a model that stops after its answer. You pay for the tokens that the model writes, not for the limit.

My rule now: a verifier call gets about 1,000 tokens or more, also for a verdict of one word. The cost of this rule is small: a reasoning model sometimes thinks longer, and the check takes some seconds more.

## Rule 2: make "could not check" a separate result

A verdict needs more than two values. The result type must show the difference between "the claim is not supported" and "the model gave no usable answer". These two results mean opposite things. The first result is a finding. The second result is the absence of a finding.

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

The order of the tests in this function is important. The function looks at the error and the finish reason before it reads the text. A cut reply can contain half of a verdict. So I do not trust a cut reply, also when it contains a word that looks like a verdict.

## Rule 3: choose the abstain direction, and write it down

When a check abstains, the system must still continue. I call the choice of what happens next the *abstain direction*. There are two directions:

- **Abstain open:** keep the text and show no alarm. Use this direction when a false alarm is expensive and another check covers the same risk.
- **Abstain closed:** send the text to a person for review. Use this direction when a missed problem is expensive.

Both directions are correct in different places. The error is to choose by accident, because a parser returns `false` for an empty string. I write the direction next to each check in the code, with the reason.

> **Note:** "Abstain open" does not mean "hide". The text stays, but the screen says "not checked", and the log records the cause.

## How to test it

A test of the normal path cannot find a silent no-op. So I add one test for each way that the check can fail:

1. Let the mock model return an empty reply.
2. Let the mock model return a reply with the finish reason "length".
3. Let the mock model return a reply in a wrong format.
4. Let the mock provider throw an error.

For each test, assert two things. First, the result is "abstained" with the correct cause. Second, the screen does not show "passed".

A mock cannot show how a real reasoning model uses its token budget. So the rule is: before a new model replaces an old one, each check runs one time on the real model (see [the next post](/posts/test-ai-judge-on-unseen-data/)).

## What this means in practice

The quality of a safeguard depends on its worst failure mode. If that failure mode is silent, the safeguard gives the opposite of what it promises. Make each check able to say "I did not check this", and make the screen repeat it in plain words.
