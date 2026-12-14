---
title: A second model that may only say no
rank: 17
area: models
group: production
date: 2026-12-15
summary: A small chat model finds the sections of an imported Word draft. A cheaper decision model may withdraw a heading, but never add one. The options I compared, the rule I wrote before the test, and the price of the choice.
takeaways: Give a cheap classifier the one job it does well: a closed question with a probability for each answer. | Let the second model only remove, and make each removal visible and easy to undo. | Write the decision rule, with a safety bar, before the first run. | A newer model must pass the same bar. A good average does not excuse one more serious error.
related: prompt-following-and-precision, test-ai-judge-on-unseen-data, operating-llm-calls
---

When an author imports a Word draft, my platform must find its sections. Which lines are headings, and at which level? Rules on heading styles solve this when the author used the styles. Many drafts do not. Their headings are bold text, numbered paragraphs or cells in a table.

A chat model can read such a draft. A large model reads it well, but it is expensive for each document. A small model is cheap, but it calls too many lines a heading. A false heading splits a section in two, and the author has to repair it.

This post is about a third kind of model that I added for this case, and about how I decided where it may act.

## What a decision model is

A decision model is a classifier for closed questions. You send a short context and a question with a fixed set of answers. It returns a probability for each answer and no free text. It cannot chat, and it cannot propose anything that is not on the list.

That makes it cheap and fast. A call costs a small fraction of a cent and usually takes well under a second. It also makes it narrow. It is good at one question: "Is this line a heading or content?" It is not a reliable finder of the headings of a whole draft on its own.

## The options

| Option | Fits when | Upside | Downside |
|---|---|---|---|
| Rules on heading styles | The author used the styles | Free and repeatable | Finds nothing in a draft without styles |
| Large chat model alone | Quality matters more than cost | The best result on templates with styles, and a lower estimated latency | About ten times the cost of the chosen route |
| Small chat model alone | Cost and speed matter most | Cheap and fast | Too many false headings |
| Decision model alone | A cheap first sort of lines is enough | The cheapest | Not robust: it held on one test set and fell apart on another |
| Small model and veto, and the large model decides the lines that the veto is unsure about | Many lines are doubtful | A little better than the veto alone | About twice the cost of the veto. In my test it removed four true headings |
| Small model, and the decision model vetoes | False headings are the main error | Cheap. The second model comes from another vendor, so it may not share the blind spots of the chat models | A veto can remove a true heading. The rate limit of the decision model sets the slowest cases |

"Another vendor" is an argument, not a measurement. I did not test it with a labeller from a third vendor.

The veto has the property that I wanted most: it can only remove. A wrong veto does not invent a section. The author sees the vetoed line joined to the section above it, and one click restores it. So a mistake stays visible, and it costs one click. By design, the veto only removes, so a line the decision model does not answer is never vetoed. The author reviews every section anyway.

!figure[veto-flow] The decision model may only say no | How a proposed heading is checked when a Word draft is imported

## The rule, written before the run

I wrote the decision rule before the first candidate ran on the test set. It had four parts:

1. **Safety.** The veto may remove only a very small, fixed number of true headings, in each template family and in all.
2. **Quality.** The route must reach a fixed floor, on templates with and without heading styles.
3. **Distance.** The large model alone may be better only by a small, fixed margin.
4. **Speed.** The slowest tenth of the documents must finish within a fixed time.

The bar for a veto is a fixed probability in the code. I set it before this test and did not tune it on the test set.

The test set was new: twelve Word templates from eight families that no earlier test had used, in English and French. Two independent runs of a strong model labelled every line, and a line where the runs disagreed left the set. The labelling model came from the same vendor as the two chat models, so it may share their blind spots. The decision model may not. If anything, that makes the test harder for the veto.

Each template ran twice: as it was, and with its heading styles removed. The second arm is the one that matters, because the platform calls the planner only when a draft has no usable styles.

## The result

!figure[veto-results] The veto came close to the large model at about a tenth of the cost | Quality and cost of five routes on twelve templates | Illustrative values. Quality is the F1 score against the labels. The large model ran once without styles and gave no usable reply for one template. Without that template, it scores about 97.

The rule chose the veto route. It removed no true heading, and it came within the margin of the large model on the templates with styles. Without styles, it kept its score. The large model also met the bars on this set. I chose the veto for its cost: about a tenth, by my estimate of the large model's token use.

The variant that sent the doubtful lines to the large model scored a little higher. But it removed four true headings in one family, so the safety bar ruled it out.

I wrote the price down with the choice:

- The margin to the large model held on the average of two runs, not on each run.
- The decision model has a low rate limit. In the test, about half of its calls hit the limit, and its calls set the time of the slowest documents.
- Some true headings scored not far below the veto bar. The repeat noise of the model is of the same size, so a different set could move them across.
- Twelve templates is a small set, and the templates are not real drafts.
- There is no production evidence yet. The route runs only where an operator has set both models.

## The same idea, used twice more

**Two models must agree.** An imported draft can cite a source as typed text, and the platform can try to link it to a reference. A small chat model and the decision model answer the same closed question, and neither sees the answer of the other. A link is set only when both name the same entry and the decision model is sure. In a small test, this linked about a quarter of the cases and made no wrong link. The sample is small, so the upper bound on the error rate is still wide. It is not built into the product yet.

**A newer version must pass the same bar.** When a newer version of the decision model came out, I replayed every frozen test input with only the model changed. On the veto, its average score stayed within the margin. But it removed three true headings, more than the safety bar allows. So the older version stays on this route. [Post 3](/posts/prompt-following-and-precision/) makes the same point for writer models.

## Where it did not help

I tried the decision model in other places, and the tests said no:

- **As a veto on the "supported" verdicts of a verifier.** It withdrew no correct verdict, but every verdict that it rejected, the verifier had already rejected. It added nothing, so I did not build it.
- **As a check that a value in a sentence matches its source.** It accepted wrong values far too often.
- **As the only planner.** On one test set it held. On an earlier set it fell apart once the bold text was removed. Two sets that disagree are no basis for a route.

A decision model is a good veto and a poor finder. Give it the narrow question, let it only remove, and make each removal visible.
