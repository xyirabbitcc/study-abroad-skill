# What does a 15-point drop in accuracy tell us?

Cover the finished drafts. Read the two flawed excerpts and answer one question. How well would the classifier work on the same fan next week? Decide which part of your answer belongs in a research proposal (RP) and which belongs in a CV.

**Fictional PhD project in acoustic monitoring across sessions.** For initial screening the group permits AI drafting and editing with applicant verification and disclosure in a separate field. Submit an English research concept of at most 480 body words, counted by whitespace. The title is excluded and references are optional. Include a one-page English CV using candidate codes only. The group describes a microphone repositioning protocol. Equipment, data and funding remain unconfirmed. All people, records, numbers, titles and conversations are invented for teaching. Check the actual [writing rules](writing.md) before working with real materials and replace every example claim.

## 1 · Reconstruct the evidence

| Record | What it supports |
|---|---|
| E1 Transcript and lab work | Candidate 041, K, expects a BSc in Data Science in June 2027. Coursework includes Statistical Learning and Signal Processing. In November 2025 K tested a table join with duplicate recording IDs and added a check for duplicate keys. |
| E2 Course manifest, February–May 2026 | Each of 40 fans was recorded on one visit, once at low speed and once at high speed. Each recording yielded 5 disjoint clips. Total of 80 recordings and 400 clips. |
| E3 Split files and logs | The original split trained on clips 1–4 of every recording and tested on clip 5. The new split held out eight entire fans. Both runs had 320 training clips and 80 test clips with equal numbers at each speed. Correct counts were 72 and 60 respectively. |
| E4 Code history and project report | A teammate wrote the classifier. K used Python to check recording overlap, rebuilt the split, reran the same configuration and documented the change in test composition. K proposed a common test set in the report. That experiment remains unrun. |
| E5 Receipt | The manuscript listed in the CV was submitted in September 2026 with authors M, K and P in that order. No acceptance is documented. |

**Trace one row.** Clips 1–4 of `F08-low-01` originally went into training and clip 5 into testing. F08 became one of the eight held-out fans, putting all 10 clips across both speeds into testing. The original split had disjoint clips yet exposed the classifier to every test recording during training. Each fan occurs at both speeds, so knowing fan identity alone cannot reveal the label.

## 2 · A supervisor’s first read

> **RP** · I proved that data leakage inflated accuracy by 15%. With guaranteed access to the lab, I will be the first to eliminate leakage in acoustic monitoring.
>
> **CV** · Led classifier development on 400 independent recordings, achieving 90% accuracy. First-author paper forthcoming.

**Simulated decision.** Hold the interview invitation. The most promising sign is K’s recognition that the old test could not answer a deployment question. The draft lost precisely that judgment.

| Reading | Question | Repair |
|---|---|---|
| RP alone | Can you attribute all 12 extra correct predictions to leakage? | The two tests share 16 clips, the fifth clip at each speed from each of eight held-out fans. Clip-level predictions would allow a paired comparison on those 16. The two totals alone cannot explain the gap of 15 percentage points. |
| CV alone | What code could you explain live? | Lead with the audit, split and rerun. Credit the teammate, count clips accurately and restore the author order and submission status from the receipt. |
| Both | How can a single visit establish readiness for work across visits? | The audit is evidence of evaluation skills. Place new recordings, literature review and access requests in the plan. Remove the priority claim until the closest work has been checked. |

**A prediction that can fail.** B and C each use two labelled clips from day one, one per speed. I predict that using the target fan (B) will beat using its matched partner (C) on the same day-two test of the target. An interval for B minus C entirely below zero would contradict that prediction. An interval covering both zero and the break-even gain leaves the choice open. Both options use calibration. To test whether calibration itself helps, add a model trained on the background collection alone.

## 3 · English research concept

The six paragraphs below form a complete 464-word screening response. If the actual brief requires a literature review, verify the closest comparisons and supply citations.

### Does calibrating on the target fan beat calibrating on a matched fan?

With two labelled clips, one per speed, should a team sample the target fan or another unit of the same model? I want to compare these choices for predicting low versus high speed on the target fan at a later visit. Field costs may differ.

In a course project, I tested a teammate’s classifier on recordings from 40 fans. It classified 72 of 80 clips correctly when training and test clips shared recordings, and 60 of 80 when I held out eight fans. The training pool changed, and 16 test clips appeared in both runs. Neither run tested a return visit to the same fan.

I would use your group’s microphone repositioning protocol to reset the setup between visits. I will pair fans by model, randomly designate one target per pair and record both fans at the same marked position. On each of two days I will record each fan once per speed in random order, log background noise and extract five disjoint clips of equal length per recording. The first four clips per speed from the target’s second visit form the common test set for all three conditions. Each condition uses clip five from its designated recordings for calibration.

For each pair and condition I will train a separate logistic regression model on a fixed background collection plus one extra clip per speed. In A, the extra clips come from the same recordings as the test clips. In B, they come from the target’s first visit. In C, they come from its partner’s first visit. Only B and C are available at installation. Background, development and study fans will be disjoint. I will select features and regularization on development fans, then fit each scaling transform on its training data alone.

My primary contrast is B minus C in accuracy, averaged equally over pairs. I predict a positive difference. If only A beats C, I would investigate cues shared within a recording. In the main study, I will report each pair’s difference and bootstrap independent two-day batches with all their pairs, holding the background collection fixed. An interval spanning both losses and useful gains would leave the decision open.

In the first term I will seek access to equipment and separate background and development data, review prior work on calibration across sessions and test the split code on synthetic records. If the main contrast is already established, I will focus on how changing microphone placement affects it. With approval, I will pilot four pairs to estimate recording time and variation. Before testing fresh pairs, I will calculate the accuracy gain needed to cover B’s extra field costs given expected usage and cost per error. If access falls through, I can build a synthetic test suite for detecting shared recordings, leaving the calibration question unanswered.

## 4 · One-page English CV outline

Put the project ahead of the general assignment for this screening question. Preserve denominators and author order. Check pagination after choosing fonts and margins.

**Applicant K** · Candidate 041

Research interests · Acoustic sensing and evaluation across recording sessions

**Education**

BSc in Data Science · Expected June 2027

Selected coursework · Statistical Learning, Signal Processing

**Research experience**

Fan speed recognition · Course project · February–May 2026

- Wrote a Python check linking 400 audio clips to 80 recordings from 40 fans. Found that all 80 test clips in the original split shared a recording with training clips.
- Built a second split holding out eight entire fans and reran a teammate’s classifier. It scored 72/80 (90%) with shared recordings and 60/80 (75%) on the held-out fans.
- Documented the change in test composition in the project report and proposed scoring alternative training sets on identical clips.

**Selected technical work**

Data validation · Laboratory assignment · November 2025

- Tested a metadata join using a fixture with a duplicated recording ID. Added a check that stops the join if the recording table contains duplicate keys.

**Manuscript**

Contributor M, **Applicant K**, Contributor P. *Evaluating Fan Speed Recognition Across Recording Splits*. Submitted September 2026.

## 5 · Test the design on paper

Draw a pair of fans of the same model. Place each fan in turn at the same marked position. Randomize recording order each day, record each fan once per speed and cut each recording into five disjoint clips of equal length. Train separately for each condition using a common background collection plus one clip per speed. Always test on clips 1–4 at each speed from the target on day two. Use separate development fans for model settings. Background, development and study fans must be disjoint.

| Condition | Added training clips | Question |
|---|---|---|
| A | Target, day two, clip 5 at each speed | How well does the classifier do when it shares the recording, conditions and microphone placement? Diagnostic only. Future recordings are unavailable at installation. |
| B | Target, day one, clip 5 at each speed | What happens with advance calibration on the target? |
| C | Partner, day one, clip 5 at each speed | How far does the same labelling budget go on another unit of the same model? |

**Work the comparison by hand.** Suppose B scores 7/8 and C scores 5/8 on pair one, a gain of 25 percentage points. Scores of 5/8 and 6/8 on pair two give a loss of 12.5 points. The equally weighted mean gain is 6.25 points. Two pairs demonstrate the calculation and provide little basis for inference.

**What gain would cover the cost?** B and C have the same labelling budget. Suppose field recording for B costs 20 yuan more per target than for C at deployment. Assume 100 future decisions per target, half at each speed, with each error costing 4 yuan. To break even, B must prevent 20 ÷ 4 = 5 errors relative to C. The required accuracy gain is 20 ÷ (100 × 4) = 0.05, or 5 percentage points. If the mix of speeds differs in practice, reweight the expected gain accordingly. An illustrative mean above the threshold gives little assurance of breaking even. Keep every hypothetical number here out of the CV.

**Which observations stay together?** If several pairs share the same two-day recording conditions and the aim is to generalize to new batches, sample independent batches with replacement. Retain all pairs in each sampled batch and recompute the equally weighted mean across pairs. Keep the background collection fixed. If each pair forms its own independent batch, resample pairs. With a single batch, limit conclusions to that batch.

| Record | RP | CV | Boundary to defend |
|---|---|---|---|
| E1 Preparation | Paragraph 6 proposes synthetic tests | Education and lab assignment | Join check completed, cross-session test suite planned |
| E2–E3 Scores | Paragraph 2 reports two sets of 80 | First two project bullets | The 80 clips came from 80 recordings in one run and 16 in the other. Dependence differs. |
| E4 Personal work | Rerun in paragraph 2, design in 3–4 | Three project bullets | Overlap audit ready to demonstrate, cross-day results unavailable |
| E5 Authorship | Argument independent of acceptance | Manuscript | Receipt confirms submission only |
| Group protocol | Use and conditions in paragraphs 3 and 6 | Omitted from resources | An interview invitation cannot establish equipment access |

## 6 · Follow the interview two questions deep

**Supervisor** · Training shared recordings with testing. Why can’t you attribute the 15 points to leakage?

**K** · The original test covered 40 fans and the second covered eight. The training pool changed too. We could compare predictions on the 16 shared clips, but neither run tested a second visit. To see whether calibrating on the target beats calibrating on its partner, I would score B and C on exactly the same day-two clips.

**Follow-up** · What if only A beats C?

**K** · I would say B has yet to show an advantage over C and check whether the interval for B minus C rules out a gain large enough to break even. A shares a recording, the day’s conditions and microphone placement. If time permits, I would record the target again at each speed on the same day in the same position. I would add one clip per speed to the background training set and keep the test fixed. Comparing this condition with A would help isolate the effect of sharing a recording.

**Follow-up** · Why would B cost more if both options use two labels?

**K** · The extra cost is a hypothetical field recording expense. If B costs 20 yuan more per target than C and each error costs 4 yuan, B must prevent five errors in the next 100 decisions to break even. I would verify costs, expected usage and the mix of speeds before setting the threshold.

**Supervisor** · What could you show me today? What if I renamed all the F08 files?

**K** · I can join the clip table to the original manifest and intersect recording IDs across training and test. The original split has 80 shared recording IDs and the new split has zero. The fan ID intersections contain 40 and zero respectively. I need the manifest to trace renamed files. If the mapping is lost, I would flag unresolved provenance. An empty intersection then proves little.

**Follow-up** · We might have time for at most four pairs this term. Is that enough?

**K** · Enough to rehearse collection and measure time. Planning a larger study requires a target precision, an estimate of variation across pairs, the number of independent recording batches we can schedule and an equipment inventory. I would specify what justifies further collection first.

## 7 · Revise after the meeting

The conversation set a possible ceiling. Keep the first four paragraphs and replace the last two with the following text for a 442-word revision. Requiring three complete pairs sets an operational threshold for this example. Statistical adequacy remains open. Leave the CV unchanged and keep booking status unconfirmed.

My proposed measure is accuracy under B minus accuracy under C for each pair. I predict an advantage for B. If only A beats C, I would investigate cues shared within a recording. I will show every available difference alongside recording time, discarded clips and reasons for exclusion. I will treat these observations as a feasibility check.

In the first term I will review related cross-session studies, seek access to equipment and independent background and development data, and test the split code on synthetic records. With approval I will pilot up to four pairs. I will proceed to planning a larger study only if I can obtain usable clips at both speeds on both days for at least three pairs within the allotted time. Otherwise I will revise the recording schedule and document what failed. If access falls through, I can still test the auditing code, leaving the calibration question unanswered.

**Adapt the exercise.** Replace F08 with one record you can trace to a source file. Write one line naming the test cases you would keep fixed and one naming the condition you want to vary. Ask a peer to challenge the strongest verb in the CV. If all you can demonstrate is preparation of the data, explain which research decision it changed. After a meeting, propagate resource changes into the design, commitments and timeline.

[Proposal revision](rp-polish.md) · [Academic CV](academic-cv.md) · [Joint review](rp-cv-check.md) · [Supervisor review](supervisor-review.md)

[中文指南](../paired-case.md) · [Skill index](../../SKILL.md#english)
