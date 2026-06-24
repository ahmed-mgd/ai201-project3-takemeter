# TakeMeter Planning

## Community

I picked r/anime for this project. Anime episode discussion threads are basically text-only opinion factories. Every week thousands of people pile into the same thread to react to the latest episode, and the quality of what they post varies a lot. Some people drop detailed breakdowns of the animation or the source material changes, some people post a confident ranking with zero justification, and some people just spam keysmash because they liked the fight scene. That spread is exactly what I need for a classification task. If the discourse were uniform, there would be nothing to classify.

The community also has well-known internal norms about what counts as a "good" comment. Posts that reference specific shot composition, director credits, or comparisons to the manga get upvoted as "good discussion." One-line hype gets upvoted too but for different reasons. People in the sub regularly complain about low-effort takes during airing season, which tells me the quality axis I care about is something readers actually notice and care about.

## Labels

I went with three labels that reflect a quality spectrum, going from most substantive to most surface-level. The labels are mutually exclusive in most cases, and each one captures a different mode of how people respond in episode threads.

### 1. analysis
The post argues a specific claim using concrete evidence from the show. Evidence might be a referenced scene, a comparison to the source material, a production detail (animator, director, studio), or a thematic reading tied to specific moments. The key thing is that you could not remove the evidence and still have the same post. The argument depends on the evidence being there.

Example 1: "The director used the same overhead framing in episode 7 that they did in episode 2 right before the betrayal scene, which feels intentional given how the arc is mirroring itself."

Example 2: "Reading the manga, the anime actually condensed two chapters into this episode, and I think that's why the pacing in the second half felt rushed. The flashback in the manga had three pages of buildup that got cut."

### 2. hot_take
The post states a confident opinion or judgment but does not back it up with specific evidence. The claim might be a ranking, a value judgment, a prediction, or a comparison. There might be a vague gesture at a reason, but it would not survive being asked "why exactly."

Example 1: "This is easily the worst arc in the entire series and I think people are just coping."

Example 2: "Mark my words, this is going to end up being a top 10 anime of the decade."

### 3. reaction
The post is an emotional response to what happened in the episode. There is no argument or claim being made. It could be hype, disappointment, a joke, or just a one-line expression of feeling. Memes and shitposts fall here too, because they prioritize tone over content.

Example 1: "BROOOO that ending shot had me on the floor"

Example 2: "not me crying at 2am over a cartoon again"

## Hard Edge Cases

The hardest case is the **opinion with a token piece of evidence**. Imagine a comment like, "This episode was mid, the pacing in the second half was off." That mentions pacing, which sounds analytical, but the evidence is doing decoration work, not argument work. The poster did not actually explain what was wrong with the pacing or compare it to anything specific.

My decision rule: if I remove the evidence sentence and the post still makes the same point with the same confidence, it is a hot_take. Analysis requires the evidence to be load-bearing, meaning the argument falls apart without it. A single buzzword like "pacing" or "animation" without elaboration counts as decoration, not as load-bearing reasoning.

The second tricky case is the **reaction with an embedded micro-observation**. Something like, "THE WAY THEY CUT TO HIS EYES BEFORE THE PUNCH I'M SCREAMING." There is a real animation observation in there, but the post is overwhelmingly emotional and the observation is more of a callout than an argument. I will label these as reaction unless the observation expands into an actual point about the show.

A third tricky case is the **prediction that references something specific**. "Based on the foreshadowing with the locket in episode 3, I think she's going to betray him by the finale." The locket reference is specific evidence, and the prediction is built directly on top of it. I will lean analysis for these because the claim is built on the evidence rather than just decorated by it.

## Data Collection Plan

I am collecting from MyAnimeList forums, focusing on episode discussion threads under the "Anime Series" subboard. I originally planned to use r/anime, but Reddit has been blocking unauthenticated requests pretty aggressively since the 2023 API changes, and the script-app approval process turned out to be more of a hassle than I wanted to deal with for a 200-example pull. MAL is a great substitute: the episode discussion thread format is almost identical, the community has the same kind of "good take vs hot take vs hype" mix, and the pages are scrapeable with plain requests plus BeautifulSoup, no auth needed.

Plan:
- Pull comments from 6 to 10 episode discussion threads across at least 3 different shows. Mixing shows protects me from accidentally training on the vocabulary of one specific anime.
- Target around 70 examples per label, for a total of around 210. Splitting roughly 70/20/10 for train/val/test gives me around 49 train, 14 val, and 7 test per class, which is small but workable for a fine-tuning exercise.
- I will scrape MAL forum thread HTML directly. Each post lives inside a `div` with an id like `msg<number>`, and the actual comment body is under `.content table.body`, which makes the parse pretty clean. The scraper walks each thread's pagination, filters posts by length (between 50 and 1200 characters), strips quote blocks and spoilers, and writes everything to a candidates CSV that I then label by hand.
- I expect analysis to be the rarest label since reactions dominate episode threads. If I'm short on analysis examples after my initial pull, I will go fish in threads for shows known for denser discussion (Frieren, Vinland Saga, Monogatari) which all have active MAL threads too.
- If a label is still underrepresented after that effort, I will document the imbalance in the README, use macro F1 in evaluation so the rare class still counts equally, and avoid oversampling techniques that would make the train/test split misleading.

I will store everything in a single CSV with columns for the comment text, the label, the show, the source thread URL, and a notes column for cases where I had to think hard about my call.

## Evaluation Metrics

Accuracy alone is not enough here for two reasons. First, the classes will probably be imbalanced, so a model that just predicts the majority class would still look okay on raw accuracy. Second, the cost of confusing certain pairs of classes is not symmetric. Mixing up analysis and hot_take is a more interesting failure than mixing up hot_take and reaction, and a single accuracy number hides that completely.

What I will report:
- **Overall accuracy** on the test set, as a sanity check and as the headline comparison against the Groq baseline.
- **Per-class precision, recall, and F1**, because each class describes a different thing and I want to know specifically how well each one is being learned. Recall on analysis matters most to me, since the whole point of a tool like this is identifying substantive comments inside a sea of reactions.
- **Macro F1**, because it averages across classes equally and is robust to class imbalance.
- **Confusion matrix**, because the interesting question is not just whether the model got it right but which class it confused with which. The pattern of confusion is more diagnostic than the raw count of mistakes.

I will report all of these for both the fine-tuned model and the Groq zero-shot baseline, so the comparison is apples to apples.

## Definition of Success

Honest baseline expectations for a subjective 3-way task on around 200 examples: random guessing would land at 33%, predicting the majority class would land at roughly 40 to 50% depending on imbalance, and a strong fine-tuned model on a task this small and this subjective probably tops out somewhere in the 65 to 75% range.

What I am defining as success:
- **Floor**: fine-tuned model beats the Groq zero-shot baseline by at least 10 percentage points on overall accuracy and on macro F1. If fine-tuning does not beat zero-shot by a clear margin, the project did not work, period.
- **Target**: 65% or higher accuracy on the test set, with per-class F1 of at least 0.5 for every class. No class can be effectively ignored by the model.
- **Stretch**: 75% accuracy or higher, per-class F1 above 0.6 across the board, and a confusion matrix where the model's mistakes mostly make sense (for example, confusing analysis with hot_take is more forgivable than confusing analysis with reaction).

For real deployment in something like a Reddit bot that surfaces substantive comments, I would want at least 80% accuracy and analysis recall of 0.7 or higher, since the entire point of the tool is to not miss the good comments. I do not expect to hit that with this dataset size, but defining the bar is useful because it tells me how far my floor is from being production-ready.

## AI Tool Plan

### Label stress-testing
Before I annotate anything, I will paste my label definitions and edge case rules into Claude and ask it to generate 5 to 10 fake r/anime style comments that sit right at the boundary between analysis and hot_take, and another batch sitting between hot_take and reaction. If I cannot classify the generated examples cleanly using my own rules, that means my definitions still have gaps and I need to tighten them before committing to 200 annotations. This is the cheapest version of doing the labeling work twice.

### Annotation assistance
I am using Claude to pre-label the full candidate pool, and then I review and correct every label by hand before treating any of them as ground truth.

### Failure analysis
After evaluation, I will give Claude the list of examples the model got wrong, along with the true label and predicted label, and ask it to identify patterns. I am looking for things like "the model confuses analysis and hot_take when the comment is short" or "the model misses sarcastic reactions." Whatever patterns it suggests, I will verify by going back to the actual examples myself before writing it up. The AI is useful for hypothesis generation, but the patterns are only real if I can confirm them by reading the actual posts.
