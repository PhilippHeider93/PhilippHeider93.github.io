---
title: Why I measure prompt-following and precision separately when I change models
rank: 3
area: models
group: trust
date: 2026-12-14
summary: When I moved my writer to a newer model, it followed my instructions less literally. It was also right more often. These are two different properties, and a model change can move them in opposite directions.
takeaways: Prompt-following and precision are two properties. Measure both before you change models. | A newer model can apply its own reading to a rule that the old model followed word for word. Read its misses before you rewrite the prompt. | Every block of text that you add to a prompt has side effects. Measure the properties that you did not ask to change. | Decide by the cost of each error: a wrong source is worse than a missing mark.
related: test-ai-judge-on-unseen-data, reasoning-effort
---

My system writes sections of regulated documents, and each sentence must trace back to a source. I wrote and tuned the writer's instructions on one model. Then the vendor released its successor, and I had to decide which model writes.

The usual question is "Which model is better?" I found that this question has no single answer here. The newer model followed my instructions less literally. It was also right more often. These are two different properties, and the model change moved them in opposite directions.

## Two properties, not one

- **Prompt-following:** does the model do what the instructions say?
- **Precision:** when the model makes a claim and names a source, does that source support the claim?

One quality score that mixes the two hides the trade. So I measured them apart, on the same sections, with both models.

## Experiment 1: mark every claim with its source

One instruction asks the writer to mark each factual sentence with the passage that it comes from. A reviewer can then open the passage next to the sentence and check it.

I generated the same fresh sections with both models, in German and in English, with and without this instruction. Then I counted two things:

1. the share of claims that carry a mark
2. for a sample of sentences with a source, the verdict of a judge: fully supported, partly supported or not supported

I ran this twice, on two sets of fresh sections, so that the second set could confirm the first.

> **Note:** The values below are illustrative. They keep the direction of my measurement, not its exact figures.

| Model | Claims with a source mark | Sentences fully supported | Sentences not supported at all |
|---|---|---|---|
| Older model | nearly all | about 7 of 10 | about 1 of 12 |
| Newer model | about 3 of 4 | about 9 of 10 | almost none |

!figure[follow-vs-right] Prompt-following and precision for one model and its successor, with illustrative values: each model wins one measure

The older model marked almost every claim. The newer model skipped some. But the sources of the newer model were right more often.

The size of that gap was not stable. On the first set, it was large. On the second set, it was small, and in one of ten comparisons the older model was ahead. One result held on both sets: the older model wrote sentences that their source did not support at all, and the newer model almost never did.

Those errors had a pattern. Sometimes the older model linked the right regulation, but the paragraph next to the one that holds the statement. The sentence looked traced, and the trace was wrong.

Not every error was the writer's fault. Some of the older model's German errors rested on one source document where the parser had lost the labels of a table. So part of the German gap is an input defect. Without that document, the gap stayed on the first set. On the second set, the cells went both ways.

## Why the newer model skipped marks

I read every unmarked claim of the newer model. They were not random. All of them were prose sentences with a figure. In English, nearly all came right after a sentence with a citation from the same source: the model marked the cited sentence and left the next ones without a mark. It treated the citation as enough. In German, most of the unmarked claims were regulatory background, where no mark can be the right answer.

For a human author, "the citation covers the paragraph" is a reasonable reading. It is not what my instruction said. The older model followed the instruction word for word. The newer model applied its own reading of it.

So I reworded the instruction: a citation does not replace a mark, and each sentence carries its own. I wrote the pass criteria before the run and used fresh sections that I had not used before. The reason is in [an earlier post](/posts/test-ai-judge-on-unseen-data/): a score on the set that you tuned on shows fit, not quality.

The new wording failed its criteria. It raised the precision of the newer model, but its coverage stayed below my bar, and the older model got worse in German. I kept the old wording and reported the result as a failure. I did not try a third wording on the same sections, because that is tuning on the test set.

## Experiment 2: the older model's style

The older model wrote longer sentences with fewer paragraph breaks. I preferred that rhythm, especially in German. So I tried to give the newer model the habits of the older one, with a short style block in the prompt. The block gave a range for sentence length and some concrete habits, for example semicolons and the words that start a sentence.

Again, I wrote the criteria first and tested on a held-out set. The result was null.

- **The numeric line had no effect.** The median sentence length did not move, in either language.
- **The concrete, word-level lines worked.** In German, the newer model used more semicolons and changed how it started its sentences.
- **The block had a side effect that I did not ask for.** It more than doubled words such as "therefore" and "thus". In German, a neutral block of the same length raised them just as much. This suggests that the cause was not what the block said, but that there was a block. I did not run the test that would separate the two.

The side effect matters more than the null result. "Therefore" states a conclusion. In a regulated document, a conclusion that the source does not state is an error. A style instruction made the text claim more.

## What I take from this

1. **Measure prompt-following and precision separately.** One score hides the trade between them.
2. **Expect a new model to interpret, not only obey.** The instructions were tuned on the old model. Before you add capital letters to the prompt, read the misses of the new model. They often show a rule of its own that you can see in the data.
3. **Write instructions that the model can act on.** A numeric target such as "sentences of 18 to 25 words" did nothing. A concrete habit such as a semicolon between two related statements did.
4. **Watch what you did not ask to change.** An added block of text can change the output somewhere else. In this study, I kept a short list of properties that must not move, for example figures, scope and the strength of claims. I measured each of them.
5. **Decide by the cost of each error.** A missing mark is a visible gap: a reviewer sees it and can add the source. A wrong source looks like evidence. It is false assurance, and that is worse than a gap. So I chose the newer model for both languages, also for German, where I preferred the older prose.

## The limits of this measurement

This is one vendor, one model and its successor, and one writing task. The samples were small: a few sections for each language and model, and ten to twenty judged sentences for each cell.

The judge was the newer model itself, the model that wins the precision measure. It did not know which model wrote a sentence: it saw only the sentence, its paragraph and the quoted passage. But a judge can share blind spots with a writer from its own family. A second reading by a model from another vendor is still open.

The style test used synthetic prompts on a text-only path, without the writer's tools. Its two models ran with different default thinking effort, and its side effect is a description, not part of the verdict that I fixed in advance. Finally, I first wrote my prompts for the older model, which favours it on prompt-following.

So I do not claim that newer models follow prompts less in general. My claim is smaller: a model change can move prompt-following and precision in opposite directions, and only a measurement of both shows it.
