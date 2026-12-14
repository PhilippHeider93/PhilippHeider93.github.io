---
title: Observations of reasoning effort: on short verdicts, more thinking bought no accuracy
rank: 5
area: models
date: 2026-12-14
summary: More reasoning effort is often assumed to give better answers. On short verdicts, my measurement found no gain: every setting was correct, and more effort only made the length of the reply harder to predict.
takeaways: On a short verdict task, all four effort settings were correct on all 24 calls. The extra thinking bought nothing. | There was no clear staircase: "medium" used as many tokens as no setting at all. | The range of the output length matters more than its mean, because thinking tokens and the answer share one budget. | For short verdicts, use the lowest effort that the model supports, and measure the range on your own prompts.
related: ai-safeguard-fails-loud, test-ai-judge-on-unseen-data
---

A reasoning model thinks before it answers. Most APIs let you set how much it thinks: no setting, an automatic mode, or an effort level such as "low" or "medium". The common assumption is that more effort gives better answers.

For long analysis, that can be true. For a short verdict, for example "is this claim supported, yes or no", I wanted data. A verifier in my system asks for exactly this type of verdict, many times for each document.

## The experiment

I used one current reasoning model and four settings:

1. no thinking setting (the model's default)
2. automatic thinking
3. automatic thinking with low effort
4. automatic thinking with medium effort

Each setting got 4 verifier cases with a known correct answer, and each case ran 6 times. That gives 24 calls for each setting and 96 calls in total.

| Setting | Correct | Output tokens, mean | Output tokens, range |
|---|---|---|---|
| No setting | 24 of 24 | 62 | 32 to 133 |
| Automatic | 24 of 24 | 52 | 32 to 102 |
| Automatic, low effort | 24 of 24 | 40 | 37 to 44 |
| Automatic, medium effort | 24 of 24 | 62 | 35 to 115 |

!figure[effort-range] Output tokens per verdict for each setting: the dot is the mean, the line is the range. All four settings were correct on all 24 calls. Low effort was the shortest and the most predictable.

## Observation 1: the extra thinking bought nothing

All four settings gave the correct verdict on all 24 calls. **On this task, more effort did not buy a single extra correct answer.** It changed only the cost and the length of the reply.

The low setting was also faster. Its mean time for each call was 1.46 seconds, against 1.86 seconds with no setting.

## Observation 2: no clear staircase

I expected a staircase: more effort, more tokens. The data did not show that. "Medium" used 62 tokens on average, the same as no setting at all. "Low" used the fewest.

So I do not pick an effort level by feel. My rule is the lowest effort that the model supports, measured again when the model changes.

## Observation 3: the range matters more than the mean

Look at the ranges in the table. With no setting, one reply used 133 tokens, four times the shortest reply. With low effort, all replies were between 37 and 44 tokens.

This matters because the thinking tokens and the answer share one output budget. A long thinking phase uses the budget that the answer needs. Then the answer is cut or empty, and the verifier cannot read a verdict. I described that failure in [the first post](/posts/ai-safeguard-fails-loud/). A narrow range protects against it better than a low mean.

## What this result does not show

This is one model, one type of task and four cases. All four settings reached 24 of 24, so this task had no room to show a quality gain, and a more difficult task can show one. The result holds for short verdicts and says nothing about long reasoning work. It also depends on the prompt: with these prompts, the low setting produced no visible thinking at all, and other prompts can change that. Treat the numbers as a reason to measure on your own prompts.

## How to choose a setting

If your application asks a model for short, structured answers, do not assume that more effort is safer. Run each effort setting on your own prompts a few dozen times and compare three numbers: how many answers were correct, the mean length and the longest reply. Choose the setting that is correct with the narrowest range.
