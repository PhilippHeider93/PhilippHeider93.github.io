---
title: How I test an AI judge on data it has not seen
rank: 2
area: evals
group: trust
date: 2026-12-14
summary: Machine learning teams split data into training, validation and test sets. The same discipline applies to a prompt. This post shows how I apply it to AI judges, and what I add for a regulated setting.
takeaways: A score on the set that you tuned on shows fit, not quality. | Write the pass criteria before the run, and use each held-out set for one decision only. | Count an abstention on a real problem as a miss, and let a different vendor write the expected answers. | A pure model swap needs a qualification run on a frozen set. A frozen set that you reuse wears out, so refresh it.
related: ai-safeguard-fails-loud, hidden-coupling-shared-helper
---

An LLM judge reads a text and gives a verdict. For example: "Does this sentence agree with its source?" In a regulated document, this verdict decides which sentences a person must review.

So a judge is a measurement instrument, and I calibrate an instrument before I use it. I must know two numbers: how often the judge misses a real problem, and how often it gives a false alarm.

Machine learning teams know the rule: split the data into a training, a validation and a test set, and touch the test set once. A prompt is tuned like a model, so the same rule applies. For a judge in a regulated setting, I add three things. Abstentions count as misses. The expected answers come from another vendor. A frozen set has a limited life.

## The trap: tune, then report

The usual procedure has five steps:

1. Collect examples with known answers.
2. Run the judge on the examples.
3. Read the errors.
4. Change the prompt to fix the errors.
5. Run the examples again and report the new score.

The problem is step 5. After step 4, the prompt contains knowledge about these examples. **The new score shows how well the prompt fits these examples, not how well the judge works on the next document.**

In one case, I fitted a threshold on a first set, and it gave good results there. On a fresh set, it failed. The fitted value described the first set, not the problem.

## A held-out set is for one decision

This is the procedure that I use now:

1. Write the pass criteria before the run: a minimum recall and a maximum false-alarm rate. Do not change them after you see the results.
2. Split the examples into a tuning set and a held-out set. Do not read the held-out set.
3. Tune only on the tuning set.
4. Run the held-out set one time, and report that score.
5. After a change to the prompt or the threshold, use a new held-out set.

> **Caution:** A held-out set is *spent* when its result causes a change. After that, it is tuning data. A report that uses a spent set measures fit again.

!figure[unseen-data] A held-out set counts once | How often each set is run while the judge is tuned. Each mark is one run | The number of tuning runs is an example.

This rule has a real cost. Fresh examples with known answers take time to collect, and some ideas fail on the fresh set after a week of work. I accept that, because the alternative is a number that I cannot trust.

## Abstentions count as misses

A judge can abstain, for example when the model gives no usable answer (see [the first post](/posts/ai-safeguard-fails-loud/)). In a recall measurement, I count an abstention on a real problem as a miss.

An illustrative example shows why. Take a held-out set that has 40 real problems and 160 clean claims. The judge finds 34 problems, abstains on 4 and misses 2. It also gives 6 false alarms on the clean claims.

- Recall with abstentions as misses: 34 / 40 = 0.85.
- Recall without the abstentions: 34 / 36 = 0.94.
- False-alarm rate: 6 / 160 = 0.0375.

The second recall looks better, but it hides 4 problems that nobody checked. A judge must not get a better score because it abstains often.

Also look at the size of the set. With only 40 real problems, a recall of 0.85 carries wide uncertainty, so the set must be large enough for the decision that depends on it.

```ts
interface Case {
  expected: 'problem' | 'clean';
  verdict: 'problem' | 'clean' | 'abstained';
}

function score(cases: Case[]) {
  const problems = cases.filter((c) => c.expected === 'problem');
  const clean = cases.filter((c) => c.expected === 'clean');

  // An abstention on a real problem is a miss, never a hit.
  const found = problems.filter((c) => c.verdict === 'problem').length;
  const falseAlarms = clean.filter((c) => c.verdict === 'problem').length;

  return {
    recall: problems.length > 0 ? found / problems.length : null,
    falseAlarmRate: clean.length > 0 ? falseAlarms / clean.length : null,
    // Reported on its own, never hidden inside another number.
    abstained: cases.filter((c) => c.verdict === 'abstained').length,
  };
}
```

The function returns `null` when a set has no cases of one kind. An empty set has no recall, and 0 would be a false statement (see [why "unknown" is not zero](/posts/unknown-is-not-zero/)).

## Three conditions that change the result

### Calibrate on the model that runs in production

A prompt that works well on one model can fail on another. So the rule is: calibrate with the model that will run the judge for the customer, and then confirm the result on models from at least two vendors. I do not always meet the second part yet. When I do not, I record the gap, and the result names the models that it covers.

### Let a different model write the expected answers

When the same model writes the expected answers and also acts as the judge, the two share blind spots, and errors that both make look like agreement. So the expected answers come from a model of a different vendor than the judge, and a person must check at least a sample of them.

### Measure only the component that you test

A pipeline has many parts. For example, a retriever finds a source passage, and then the judge compares the claim with that passage. When the retriever finds no passage, the judge cannot be correct. If I count these cases as judge errors, the judge looks worse than it is. If I remove them without a note, the pipeline looks better than it is. So I report each component with its own metric.

## A new model needs a qualification, not a new calibration

Model vendors release new versions often. A pure model swap changes neither the prompt nor the threshold, so it tunes nothing and needs no fresh set. It needs a *qualification run*:

1. Send one request to check that the model accepts the request format.
2. Run the frozen held-out set on the new model, with the same pass criteria.
3. If the model passes, let it replace the old model. If it fails, keep the old model.

This reuse is safe only while nothing changes because of the result. If a model fails and you change the prompt until it passes, the frozen set is spent.

Step 1 looks trivial and is not. New models reject parameters that older models accepted, for example a temperature value or a setting for the thinking budget. Such errors reach production easily, because every test with a mock model passes.

## The limit: a frozen set wears out

A qualification run reuses one frozen set for many model swaps. Choosing between models by pass or fail on the same set is also a form of adaptive reuse. Each decision leaks a little of the set into the choice, and over many swaps the set measures fit again. I treat a frozen set as a consumable. I count how often it decided something, and I refresh it from new examples on a schedule, or sooner when a prompt changes.

## What a score can claim

A calibration claims that on the next document, the judge will miss about this many problems. Only data that the judge never saw can support that claim. So fix the pass criteria before the run, leave the held-out set unread, and use it for one decision.
