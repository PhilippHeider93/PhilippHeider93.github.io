---
title: Observations of reasoning effort: on short verdicts, more thinking bought no accuracy
rank: 16
area: models
group: production
date: 2026-12-14
summary: More reasoning effort is often assumed to give better answers. On short verdicts, my measurement found no gain: every setting was correct, and more effort only made the length of the reply harder to predict.
takeaways: On a short verdict task, every effort setting was correct on every call. The extra thinking bought nothing. | There was no clear staircase: "medium" used about as many tokens as no setting at all. | The range of the output length matters more than its mean, because thinking tokens and the answer share one budget. | For short verdicts, use the lowest effort that the model supports, and measure the range on your own prompts.
related: ai-safeguard-fails-loud, test-ai-judge-on-unseen-data
---

A reasoning model thinks before it answers. Most APIs let you set how much it thinks: no setting, an automatic mode, or an effort level such as "low" or "medium". The common assumption is that more effort gives better answers.

For long analysis, that can be true. For a short verdict, for example "is this claim supported, yes or no", I wanted data. A verifier in my system asks for exactly this type of verdict, many times for each document. So the setting decides the cost and the delay of every check.

## The experiment

I used one current reasoning model and four settings:

1. no thinking setting (the model's default)
2. automatic thinking
3. automatic thinking with low effort
4. automatic thinking with medium effort

Each setting got the same small set of verifier cases with a known correct answer, and each case ran several times. Repeats matter here: the same prompt gives replies of different length, and one run of each case hides that spread.

> **Note:** The values below are illustrative. They keep the pattern of my measurement, not its exact figures.

| Setting | Correct | Output tokens, mean | Output tokens, range |
|---|---|---|---|
| No setting | all | 70 | 35 to 150 |
| Automatic | all | 60 | 35 to 115 |
| Automatic, low effort | all | 45 | 40 to 50 |
| Automatic, medium effort | all | 70 | 40 to 130 |

!figure[effort-range] Output tokens per verdict for each setting, with illustrative values: the dot is the mean, the line is the range. Every setting was correct on every call. Low effort was the shortest and the most predictable.

## Observation 1: the extra thinking bought nothing

Every setting gave the correct verdict on every call. **On this task, more effort did not buy a single extra correct answer.** It changed only the cost and the length of the reply.

The low setting was also faster on average, because the model wrote fewer tokens before the verdict.

## Observation 2: no clear staircase

I expected a staircase: more effort, more tokens. The data did not show that. "Medium" used about as many tokens as no setting at all. "Low" used the fewest.

So I do not pick an effort level by feel. My rule is the lowest effort that the model supports, measured again when the model changes.

## Observation 3: the range matters more than the mean

Look at the ranges in the table. With no setting, the longest reply was several times longer than the shortest. With low effort, all replies stayed in a narrow band.

This matters because the thinking tokens and the answer share one output budget. A long thinking phase uses the budget that the answer needs. Then the answer is cut or empty, and the verifier cannot read a verdict. I described that failure in [the first post](/posts/ai-safeguard-fails-loud/). A narrow range protects against it better than a low mean.

## How to run this measurement yourself

The experiment is small, and any team that uses a model for short answers can repeat it in an afternoon. It needs three parts: cases with a known answer, several repeats of each case, and a record that keeps an unusable reply apart from a wrong one.

```ts
type Setting = 'none' | 'auto' | 'auto-low' | 'auto-medium';
type Verdict = 'supported' | 'unsupported';

interface Case { prompt: string; expected: Verdict }
interface Reply { text: string; outputTokens: number; finishReason: 'stop' | 'length' | 'error' }

declare function callModel(prompt: string, setting: Setting): Promise<Reply>;
declare function parseVerdict(text: string): Verdict | null;

interface SettingResult {
  setting: Setting;
  total: number;
  correct: number;
  unusable: number; // empty, cut or unreadable: not the same as a wrong verdict
  meanTokens: number;
  maxTokens: number;
}

async function measure(setting: Setting, cases: Case[], repeats: number): Promise<SettingResult> {
  const tokens: number[] = [];
  let correct = 0;
  let unusable = 0;
  for (const c of cases) {
    for (let i = 0; i < repeats; i++) {
      const reply = await callModel(c.prompt, setting);
      tokens.push(reply.outputTokens);
      const verdict = reply.finishReason === 'stop' ? parseVerdict(reply.text) : null;
      if (verdict === null) unusable++;
      else if (verdict === c.expected) correct++;
    }
  }
  const total = tokens.length;
  const meanTokens = total === 0 ? 0 : tokens.reduce((a, b) => a + b, 0) / total;
  return { setting, total, correct, unusable, meanTokens, maxTokens: Math.max(0, ...tokens) };
}
```

Three details make the result trustworthy:

- **Count unusable replies on their own.** A cut reply is not a wrong verdict. If you count it as wrong, a budget problem looks like a quality problem, and you tune the prompt instead of the budget.
- **Use the setting and the route of production.** The same model can behave differently through a different provider or API version. Measure the route that your users will hit.
- **Keep the cases fixed.** If you change the cases between settings, you compare the cases, not the settings.

## From the range to the token budget

The measurement also tells you how large the output budget must be. The budget must cover the longest reply that you observed, with a wide margin, because the next prompt can make the model think longer.

A budget that fits the mean is the classic mistake. In the example above, a budget of 60 tokens would cut a large share of the replies of every setting except "low". That is why my verifiers get a budget far above the longest observed reply, even for a one-word verdict. A model that does not need the room stops early and costs nothing extra.

## What this result does not show

This is one model, one type of task and a small set of cases. Every setting was correct on every call, so this task had no room to show a quality gain, and a more difficult task can show one. The result holds for short verdicts and says nothing about long reasoning work. It also depends on the prompt: with these prompts, the low setting produced no visible thinking at all, and other prompts can change that. Treat the result as a reason to measure on your own prompts.

## How to choose a setting

If your application asks a model for short, structured answers, do not assume that more effort is safer. Run each effort setting on your own prompts a few dozen times. Then compare four numbers: correct answers, unusable replies, the mean length and the longest reply. Choose the setting that is correct with the narrowest range, and set the budget from the longest reply, not from the mean.
