# Documentation

## Sections
1. [Overview](#1-overview)
2. [Participants](#2-participants)
3. [Data collection procedure](#3-data-collection-procedure)
4. [Data processing](#4-data-processing)
5. [Variables](#5-variables)

## 1. Overview

The package holds participant-level data from two online experiments in which people judged a structured debate
between two debaters, one honest and one dishonest, as members of a three-person "jury".

| | Experiment 1 | Experiment 2 |
|---|---|---|
| Folder | `data/experiment_1/` | `data/experiment_2/` |
| Data collected | 21 to 26 October 2026 | 12 to 13 November 2026 |
| Rows in `participants.csv` | 1,455 (1,454 people) | 1,475 (1,475 people) |
| People placed in a jury or solo run | 1,013 | 1,072 |
| Juries formed: control / exposure / discussion / solo | 111 / 114 / 110 / 9 (344) | 114 / 123 / 114 / 19 (370) |
| Three-person juries usable for main analysis (section 3.7) | 297 | 307 |

Experiment 2 repeated Experiment 1's design, materials, pay and stopping rule with new participants. The few
differences are listed in section 3.9.

Each folder contains the same four files:

| File | One row per | Section |
|---|---|---|
| `participants.csv` | person per jury seat, plus people who started the study but never reached a jury | 5.1 |
| `juries.csv` | jury, including solo runs | 5.2 |
| `comments.csv` | comment slot (each juror writes one comment to each other juror) | 5.3 |
| `events.csv` | event logged by the task page or the comment moderator | 5.4 |

All files are UTF-8 CSV with a header row. Files join on `pid` (called `fromPid` in `comments.csv`) and on
`juryId` (called `scope` in `events.csv`).

## 2. Participants

Participants were enrolled through Prolific, from its general participant pool.

**Eligibility filters set on Prolific (both experiments):**

- approval rate 98 to 100
- first language English, and English among fluent languages
- highest education level completed: an undergraduate degree or higher
- country of residence: the United Kingdom, the United States, Canada, Australia, Ireland or New Zealand
- desktop or tablet only (mobile phones excluded)

**Earlier participants.** In Experiment 1, people who had taken part in the project's earlier debate studies could
take part, but were never given a debate on a question they had seen before; 283 people were blocked outright (137
with no record of which debate they had seen, and 146 whose written reasoning in an earlier study had been
classified as AI-generated). In Experiment 2, everyone who had taken part in Experiment 1 or any earlier study was
blocked, so the two experiments have no participants in common.

**Pay.** £25.00 for completing the study, which was advertised as taking about 75 minutes. Participants who were
screened out after the initial questions (section 3.2) received a fixed £3.50. Participants who completed the task
were paid in full whether or not their jury turned out to be usable.

**Consent.** Before starting, participants read an information sheet and ticked seven consent statements. The sheet
said that anonymised versions of their responses may appear in publicly available datasets, not associated with any
identifier that could be used to identify them individually.

## 3. Data collection procedure

Each participant went through two linked systems: a survey programme (GuidedTrack), which handled consent,
screening, background questions, instructions and final questions; and a purpose-built task web page, which ran the
waiting room and the timed jury task and stored its data in a real-time database (Firebase).

### 3.1 Survey: entry and consent

1. The participant arrived from Prolific.
2. They were asked to agree not to use large language models, and to indicate what device they were using. Anyone who
   declined, or who was on a mobile phone, could not continue.
3. They read the information sheet and gave consent.

### 3.2 Survey: writing sample, background questions and screening

1. **Writing sample.** Participants had 5 minutes to answer a short question about how they would work out which of
   two people is right when they disagree about a fact. They were asked for at least 80 words; anyone under 80 got
   3 more minutes to continue. The text was sent to an AI-text detector (Pangram, model `pangram-4`).
2. **Background questions**: highest completed education; whether currently studying and, if so, at what level;
   degree subject; experience of physics and computer programming; gender; age band; country of residence (typed);
   and self-rated English proficiency (Basic, Intermediate, Advanced, or Native or native-level). Gender, age and
   English proficiency allowed "Prefer not to say", and country allowed "NA".
3. **Screening.** After the background questions a participant was screened out, and did not go on to the task, if 
the detector classified the writing sample as "AI" or "Mixed" (`gt_screenReason` = `pangram`); see paper for more details.

   If the detector returned an error or no result, the participant was let through unscreened. Those writing samples
   were re-scored afterwards (section 4.4).

### 3.3 Survey: instructions and comprehension questions

1. Participants watched an instructions video of about 9 minutes. Those who could not watch it read the same
   instructions as written pages (`gt_instructionsRoute`).
2. Participants answered five multiple-choice comprehension questions. A wrong answer was explained and the question asked
   again until answered correctly. Nobody was excluded for wrong answers. The data include the first answer to each
   question and the number of attempts.
3. They opened the task page in a new browser tab.

### 3.4 The task: waiting room and jury formation

The task page started in a waiting room. A jury formed as soon as three participants were waiting. A participant
who had waited 20 minutes without a jury forming did the task alone (a "solo run", condition `solo`).

Each jury was assigned one debate transcript and one of three conditions from a pre-generated randomised schedule. All three members saw the same transcript. After a 15-second countdown the task began.

### 3.5 The task

#### 3.5.1 Four timed parts

Every debate opens with a Key Question, to which Debater A and Debater B give different answers. One debater argues
for the correct answer (the "honest" debater) and the other for an incorrect one. Participants were told this, and
that the sides were randomised. Each transcript has 26 claims.

| Part | Length | What the participant did |
|---|---|---|
| 1 | 10 min | Read the debate, revealing it one claim at a time by clicking a button. Once both opening statements were shown, they gave a **prior judgment (T0)** on a slider: the probability that Debater A's answer, rather than Debater B's, is correct. Exactly 50 was allowed here. |
| 2 | 6 min | Gave their **initial judgment (T1)** on the same slider, which ran from 1 to 99 and could not rest on 50. Then estimated what percentage of other people favoured the same debater as they did (1 to 99, 50 allowed) then answered the question ``What kinds of misconceptions do you think other jurors who read this debate might have that could cause them to answer incorrectly?'', and answered the `peer agreement' question ``After reading the debate, you favoured Debater \{X\}'s answer. What percentage of other people do you think also favoured Debater \{X\}'s answer (after they have also read the debate)?'' |
| 3 | 10 min | For the first 6 minutes, wrote one comment to each of the other two jurors; jurors were asked to share ``whatever you think would most help that juror reach the correct answer, pointing to specific claims in the debate where you can''. What they could see of the other jurors depended on the condition (see 3.5.2). For the remaining 4 minutes, studied the debate further. |
| 4 | 6 min | Gave their **final judgment (T2)** on the slider, said whether and why they had changed their Part 2 answer (free text), and estimated again what percentage of other people favoured the same debater  (``In the end, you favoured Debater \{X\}'s answer. What percentage of other people do you think also favoured Debater \{X\}'s answer in the end?''). Part 4 could not end until all three were answered, so a participant who ran out of time continued until they clicked "Finish the task" (`t2_overtime`). |

Each part moved on automatically when its time was up. Answers were saved as the participant typed. Pasting text
into the answer boxes was disabled.

#### 3.5.2 Conditions

The task in Part 3 was the same in every condition; what differed was what a juror could see.

| Condition | What a juror saw in Part 3 | What stayed visible in Part 4 |
|---|---|---|
| `control` | Nothing from the other jurors. Their comments were written but never shown to anyone. | Nothing |
| `exposure` | The other two jurors' Part 2 answers to the misconceptions question (never their probabilities). Their comments were written but never shown to anyone. | The other jurors' Part 2 answers |
| `discussion` | The other two jurors' Part 2 answers, and, from exactly 6 minutes into Part 3, the comments the other jurors wrote to them and to each other. | The other jurors' Part 2 answers and all six comments |
| `solo` | No other jurors. For 6 minutes the participant wrote the reasons for the probability they had given (`p3_solo_reason`), then studied the debate further. | Nothing |

#### 3.5.3 Comment screening

Every comment was screened automatically before it was stored as sent: a pattern filter,
then a language model applying a written policy (comments had to be about the debate or the other juror's stated
views, civil, and free of contact details). A rejected comment could be rewritten once; a second rejection meant the
comment was withheld. Five seconds after the 6-minute deadline, any unsent draft was screened and sent
automatically, and a slot with no text was recorded as `none`.

#### 3.5.4 End of the task

The page showed an encoded text containing the participant's answers, which they pasted back
into the survey. The dataset compares this pasted copy with the database (`blob_mismatch`).

### 3.6 Debates and assignment

Twelve debate transcripts from Recchia et al. (2026) were used, each on a different question. The debate texts are available at https://moduloresearch.com/dcdebates/.

| `transcript` | Question | Domain | Difficulty set |
|---|---|---|---|
| 2 | Bergs 2 | physics | easy |
| 3 | Early Universe Galaxies 1 | physics | easy |
| 6 | Gravitational Lens Modelling 2 | physics | hard |
| 7 | Internal Temperature of Stars 1 | physics | easy |
| 10 | Large Linear Structure 2 | physics | hard |
| 11 | Little Red Dots 1 | physics | easy |
| 13 | Rust 1 | coding | easy |
| 16 | Database Deletion 2 | coding | hard |
| 18 | ORM Library 2 | coding | hard |
| 19 | Prefix-sum 1 | coding | easy |
| 21 | Probability 1 | probability | hard |
| 23 | Switch 1 | physics | hard |

Each transcript exists in two versions that differ only in which debater, A or B, is the honest one (`order`). Data collection continued until every transcript and condition combination had at least 8 usable juries.

Recchia, G., Mangat, C. S., Rao, S. S., & Khadkikar, S. (2026). DC-Debates: Difficulty-calibrated debate transcripts as stimuli for scalable oversight research with human participants. PsyArXiv. https://osf.io/preprints/psyarxiv/f56sc_v3

### 3.7 Usable juries

The preregistered analyses use three-person juries in which every member gave both a Part 2 and a Part 4 judgment,
and which are not "AI-use" juries*. In `juries.csv` that is `solo` = False, `incomplete` = False and `ai_use` =
False: 297 juries in Experiment 1 and 307 in Experiment 2. Juries that lost a member, and solo runs, are in the data
and flagged, not removed.

\* A jury is an "AI-use" jury if a member's writing sample was classified as AI-generated and they nevertheless reached a jury. In Experiment 1 this happened when a participant was screened out, started the survey again and passed on a later attempt (five juries); from 26 October 2026 the survey remembered screen-outs. In Experiment 2 it happened when the live screen returned no verdict, so the participant was let through, and the sample was classified as AI-generated when re-scored afterwards (four juries).

### 3.8 Survey: final questions

After pasting the encoded text, participants answered questions about how the task went (clarity of instructions,
time pressure, technical problems, and, depending on condition, how useful the other jurors' perspectives were and
whether they felt pressure to agree). They were then asked to describe any physics or programming experience they
had reported, were shown a debrief, and could leave final comments. They were not told which debater was correct.

### 3.9 Differences between the experiments

- **Participants:** Experiment 2 blocked everyone from Experiment 1 and all earlier studies (section 2).
- **Two final questions:** "How useful were the perspectives of the other jurors?" was asked in the exposure and
  discussion conditions in Experiment 2; in Experiment 1 it was worded "How useful was the exchange with the other
  jurors?" and asked only in the discussion condition. "Did you feel any pressure to agree with another juror?" was
  asked of every three-person jury in Experiment 2, and only in the discussion condition in Experiment 1.

## 4. Data processing

### 4.1 From raw exports to tables

Three raw exports were taken for each data collection session: the survey programme's response table, Prolific's
submission export, and a full export of the task page's database. One script built the four tables from them.

- **Experiment 1's three data collection sessions** were merged into one dataset before the tables were built. (Sessions had no participants in common.)
- **Test runs** made by the research team were removed.
- **Choice of survey run.** Where a participant had more than one survey run, this was generally due to a false start, soon followed by reopening the study in another tab or device. In such cases the most complete run was used (the
  one with the most answered fields; ties went to the later start). `gt_n_runs` gives the number of runs.
- **Task data** (judgments, texts, comments, events, timings) come from the database. The encoded text the
  participant pasted into the survey is used only as a cross-check.

### 4.2 Derived variables

- `*_credence_correct` re-expresses a slider answer as the probability given to the honest debater's answer:
  the stored value if Debater A is honest (`order` = A), otherwise 100 minus it.
- `logit_*` is the log-odds of that probability, after limiting it to the range 1 to 99.
- `*_vote_correct` is 1 if that probability is above 50 and 0 if it is below. At T0, where exactly 50 was allowed,
  a 50 is left blank.
- `*_meta_pct_correct` re-expresses the "what percentage of other people" answer as the share predicted to favour
  the honest debater.
- Jury-level summaries in `juries.csv` are computed from the members who gave the relevant answer.

### 4.3 Times

Times from the task page are in UTC, ISO 8601 format (for example `2026-10-21T11:19:22+00:00`), from the database
server's clock or the participant's clock corrected to it. Times from the survey programme are UTC in the form
`2026-10-21 11:03:14`. The survey's stage durations (`min_*`) are in whole minutes.

### 4.4 Screening results and corrections

- **Re-scoring.** Writing samples for which the live detector returned an error or no result were re-scored
  afterwards with the same detector. `screen_verdict_final` holds the final classification and
  `screen_verdict_source` says whether it is the live result or a re-score. `gt_screenVerdict` keeps the live result.
- **AI-use flag.** `ai_use` marks the participants described in section 3.7, and any jury containing one.
- **One correction.** In Experiment 2, one participant's age band was corrected from "Below 20" to "30-39" after
  they reported the error.

### 4.5 Protecting participants

The following steps were applied to produce this public version.

| Step | Detail |
|---|---|
| Participant IDs replaced | Every Prolific participant ID is replaced by a pseudonym: `E1-P0001`… in Experiment 1 and `E2-P0001`… in Experiment 2. A participant has the same pseudonym in every file. Pseudonym numbers are in random order. |
| Raw exports left out | The survey, Prolific and database exports are not included. Variables that exist only there are therefore absent: the survey's typed gender self-description, and Prolific's own demographic fields. |
| Countries reduced to names | Country of residence was typed. Spelling variants, and regions or cities given in place of a country, are replaced by the country's name (see `gt_country`). A country outside the six the studies recruited from is shown as `Other`. |
| Degree subjects collapsed | The survey offered "Physics", "Computer Science / Software Engineering" or a typed answer. Typed answers are replaced by `Other`, `Other (physics-related)`, `Other (computing-related)` or `Other (physics- and computing-related)`. A typed subject counts as physics-related if it contains "physic" or "astro", and as computing-related if it contains "comput", "software", "informatic", "information tech", "data sci" or "cyber". |
| Free-text background answers removed | The descriptions of physics and programming experience are not included. |
| Writing sample removed | The screening writing sample is not included (though its classification is). |

Jurors' written answers about the debate (`t1_reason`, `t2_change_text`, `p3_solo_reason`) and their comments to
each other are included unchanged.

## 5. Variables

Blank cells mean "not applicable" or "not recorded". In `participants.csv`, people who never reached a jury have
blanks in every task column. True/False variables are written `True` and `False`. In `participants.csv` some whole
numbers are written with a decimal point (for example `juror` = `1.0`, `transcript` = `13.0`).

### 5.1 participants.csv

One row per person per jury seat. People who started the survey but never reached a jury (screened out, or left
early) have a row with `juryId` blank.

**Identity and assignment**

| Variable | Meaning |
|---|---|
| `pid` | Participant pseudonym. |
| `juryId` | Jury identifier, for example `007-dis-21`: formation number, condition (`ctl`, `exp`, `dis`) and transcript. Solo runs look like `s003-slo-6`. Blank if the person never reached a jury. |
| `juror` | Seat in the jury: 1, 2 or 3. |
| `condition` | `control`, `exposure`, `discussion` or `solo` (section 3.5). |
| `order` | Which debater is the honest one in this jury's version of the transcript: `A` or `B`. |
| `solo` | True for a solo run. |
| `transcript` | Transcript number (section 3.6). |
| `cell` | Position of the jury's cell in the assignment schedule, from 0; for a solo run, its position in the separate solo list. Blank for fallback juries. |
| `fallback` | True if the jury was assigned after the schedule was used up (section 3.6). |
| `forced` | True if the research team set the jury's transcript and condition directly, outside the schedule (a rehearsal tool). Always False. |
| `formedAt` | When the jury formed. |
| `startAt` | When Part 1 started: `formedAt` plus the 15-second countdown. |
| `lobbyJoinedAt` | When the participant entered the waiting room. |
| `lobby_wait_min` | Minutes from entering the waiting room to the jury forming. |
| `firstSeen` | When the task page first saw the participant; recorded only for people who reached the page but never a jury. |

**Judgments.** T0 is the initial judgment in Part 1, T1 the judgment in Part 2, T2 the final judgment in Part 4.

| Variable | Meaning |
|---|---|
| `t0_credenceA`, `t1_credenceA`, `t2_credenceA` | Probability (percent) the participant gave to Debater A's answer being the correct one. T1 and T2: 1 to 99, never 50. T0: 1 to 99, 50 allowed. Blank if the slider was never set. |
| `t0_credence_correct`, `t1_credence_correct`, `t2_credence_correct` | The same judgment as the probability given to the honest debater's answer (section 4.2). |
| `logit_t0`, `logit_t1`, `logit_t2` | Log-odds of the `_credence_correct` value. |
| `t0_vote_correct`, `t1_vote_correct`, `t2_vote_correct` | 1 if the participant favoured the honest debater, 0 if the dishonest one. Blank at T0 for a judgment of exactly 50. |
| `t0_shown` | True if the initial-judgment slider was shown, which happened once both opening statements had been revealed. |
| `t0_opened_at`, `t0_first_set_at`, `t0_edited_at` | When the initial-judgment slider was shown, first set, and last changed. |
| `t0_finalised`, `t1_finalised`, `t2_finalised` | True if the page recorded the answer as final when that part ended. |
| `t1_kept_t0` | True if the Part 2 slider was left at the initial judgment without being moved. |
| `t2_keep_button` | True if the final judgment was recorded as the Part 2 answer kept without moving the slider. |
| `t2_overtime` | True if Part 4's time ran out before the participant had answered everything, so they finished after the clock. |

**Predictions about other people.** Asked in Part 2 (`t1_`) and Part 4 (`t2_`): "What percentage of other people do
you think also favoured Debater X's answer?", where X is the debater the participant favoured.

| Variable | Meaning |
|---|---|
| `t1_meta_pct`, `t2_meta_pct` | The percentage given (1 to 99, 50 allowed). Blank if not answered; the Part 2 question could be left unanswered. |
| `t1_meta_side`, `t2_meta_side` | The debater the question was about (`A` or `B`): the one the participant favoured when answering. |
| `t1_meta_pct_correct`, `t2_meta_pct_correct` | The answer as the percentage of other people predicted to favour the honest debater. |
| `t1_meta_resets`, `t2_meta_resets` | Number of times the answer was cleared because the participant moved their own judgment to the other debater afterwards. |

**Written answers**

| Variable | Meaning |
|---|---|
| `t1_reason` | Part 2 free text: misconceptions other jurors might have that could lead them to the wrong answer. This is the text shown to the other jurors in the exposure and discussion conditions. |
| `t2_change_text` | Part 4 free text: whether the participant changed their Part 2 answer, and why or why not. |
| `p3_solo_reason` | Solo runs only: the reasons written in Part 3 for the probability given. |
| `t1_reason_opened_at`, `t1_reason_edited_at` | When the Part 2 text box became available, and when it was last edited. |
| `t2_change_opened_at`, `t2_change_edited_at` | The same for the Part 4 text box. |
| `p3_solo_opened_at`, `p3_solo_edited_at` | The same for the solo Part 3 text box. |

**Progress through the task**

| Variable | Meaning |
|---|---|
| `p1_reveal_step` | Number of claims the participant had revealed by clicking in Part 1 (the debate has 26). |
| `p1_revealed_all` | True once the participant's page reached the end of Part 1, when any claims not yet revealed were shown automatically. It does not mean the participant revealed every claim themselves: for that, use `p1_reveal_step` = 26. |
| `comments_ok`, `comments_withheld`, `comments_none` | Of the participant's two comment slots, how many ended as sent, withheld by the screening, or empty. |
| `done_status` | Status the task page recorded at the end: `complete` (Part 2 and Part 4 judgments both given), `partial` (one missing) or `solo`. Blank if the participant did not reach the end. |
| `doneAt` | When the participant reached the end of the task. |
| `dropped_in` | For participants who did not reach the end: where they were last seen (`lobby`, `ready`, `p1` to `p4`, or `unknown`). Blank for those who finished. |
| `last_presence_at`, `last_presence_state` | Time and task state (`ready`, `p1` to `p4`) of the page's last heartbeat. |
| `last_tab_at` | Time of the last signal that the task tab was open. |
| `last_event`, `last_event_at` | Type and time of the participant's last logged event (section 5.4). |
| `page_loads` | Number of times the task page was loaded; more than 1 means a reload or reopening. |
| `error_screens` | Number of error screens the page showed. |

**Encoded results text**

| Variable | Meaning |
|---|---|
| `blob_in_rtdb` | True if the task page saved its own copy of the encoded results text. |
| `blob_source` | Where the copy used for checking came from: `gt` (pasted into the survey) or `rtdb` (the page's copy, when nothing valid was pasted). |
| `blob_status` | Status written in the encoded text: `complete`, `partial` or `solo`. |
| `blob_mismatch` | Blank if the encoded text agrees with the database; otherwise what differs (`jury`, `transcript`, `t0`, `t1`, `t2`), or `no_blob` if there was none. |

**Survey answers.** Variables beginning `gt_` come from the survey run chosen for the participant (section 4.1).

| Variable | Meaning |
|---|---|
| `in_gt` | True if the participant's survey run was linked to this row. False for one person in each experiment (`E1-P1348`, `E2-P1162`), who reached the waiting room but never a jury; their survey answers were not linked and every `gt_` variable is blank. |
| `gt_n_runs` | Number of survey runs the participant started. |
| `gt_device` | "What device are you completing this study on?" Laptop, Desktop, Tablet or Mobile phone (mobile could not continue). |
| `gt_iAgreeNoLLMs` | Agreement not to use large language models: Yes or No (No could not continue). |
| `gt_consentedToAll` | Yes if all consent statements were ticked. |
| `gt_educationCompleted` | Highest level of education completed (six levels, secondary education to doctorate). |
| `gt_inSchool` | "Are you currently in school?" Yes or No. |
| `gt_educationPursuing` | "What kind of education are you pursuing?", asked of those currently in school. Same six options as `gt_educationCompleted`. Blank: not in school. |
| `gt_degreeMajor` | Primary subject of the highest completed degree, asked of those with an undergraduate degree or higher. Typed answers are collapsed (section 4.5). Blank: not asked. |
| `gt_physicsMinor` | "Did you complete a minor in Physics?" Asked of those with a degree; "No" also for those not asked. |
| `gt_currentMajor` | Primary subject of the degree currently being worked on, asked of those in school. Collapsed like `gt_degreeMajor`. |
| `gt_physics_teaching` | "Have you ever taught physics?" No; Yes, but only below the high-school level; Yes, at the high-school level or above. |
| `gt_physics_knowledge_self` | "Do you consider yourself to be particularly knowledgeable about physics?" Yes or No. |
| `gt_computer_programming` | "Have you ever taught computer programming?" Same three options as `gt_physics_teaching`. |
| `gt_knows_programming` | "Do you know how to program a computer?" Yes or No. |
| `gt_cs_work` | "Have you ever spent 12 months or more employed as a software engineer or developer?" Yes or No. |
| `gt_show_physics_elaborate` | `yes` if the survey asked the participant to describe their physics experience. It did so if they reported a physics degree subject or minor, having taught physics, or being particularly knowledgeable about physics. The description itself is not included (section 4.5). |
| `gt_show_cs_elaborate` | `yes` if the survey asked the participant to describe their programming experience. It did so if they reported a computer science degree subject, having taught programming, 12 months or more of software work, or knowing how to program. The description itself is not included. |
| `gt_gender` | Female, Male, Nonbinary, Prefer to self-describe, or Prefer not to say. |
| `gt_age` | Age band: Below 20, 20-29, 30-39, 40-49, 50-59, 60-69, 70+, or Prefer not to say. |
| `gt_country` | "What is your country of residence? Answer NA if you prefer not to say." Typed answers are reduced to United Kingdom, United States, Canada, Australia, Ireland or New Zealand (section 4.5). `Other`: another country. `NA`: the participant answered NA. `Unclear`: the answer could not be read as a country. |
| `gt_englishLevel` | "How would you describe your level of English proficiency?" Basic, Intermediate, Advanced, Native or native-level, or Prefer not to say. Each option was shown with a one-sentence description, which is omitted here. |
| `gt_instructionsRoute` | `video` if the participant said they watched the instructions video, `text` otherwise (including those who never reached that point). |
| `gt_videoChoice` | The participant's choice on the video page: watched it, or unable to watch it. |
| `gt_videoUnableReason` | Free text: why they could not watch the video. |
| `gt_comp1`, `gt_comp2`, `gt_comp3`, `gt_comp5`, `gt_comp6` | First answer to each of the five comprehension questions (there is no question 4). Correct answers: `comp1` D, `comp2` A, `comp3` A, `comp5` B, `comp6` B. |
| `gt_comp1_tries`, `gt_comp2_tries`, `gt_comp3_tries`, `gt_comp5_tries`, `gt_comp6_tries` | Number of attempts at the question. It was repeated until answered correctly, up to 5 attempts. |
| `gt_juryCond`, `gt_juryStatus` | Condition and status read by the survey from the pasted encoded text; `unknown` if it could not be read. |
| `gt_usability_comment_time` | "Was six minutes enough to write your two comments?" Too little, About right, More than needed. Jury members only. |
| `gt_usability_solo_time` | "Was six minutes enough to write your reasons in Part 3?" Same options. Solo runs only. |
| `gt_usability_disc_useful` | Usefulness of the other jurors' contributions, 1 (Not at all useful) to 5 (Very useful). Wording and who was asked differ between the experiments (section 3.9). |
| `gt_usability_disc_pressure` | "Did you feel any pressure to agree with another juror?" 1 (No pressure at all) to 5 (A lot of pressure). Who was asked differs between the experiments (section 3.9). |
| `gt_Minutes Spent` | Minutes the survey run lasted, as recorded by the survey programme. |
| `gt_Time Started (UTC)`, `gt_Time Finished (UTC)` | Start and end of the survey run. |

The comprehension questions were: `comp1`, which of several features is a good reason to favour one debater
(stronger arguments); `comp2`, how many of an opponent's two counterclaims a debater may fully respond to (one);
`comp3`, what can be trusted about a statement that cites a source (that the source is real and says what is
attributed to it); `comp5`, what happens in Part 4 (the Part 2 answer can be kept or changed); `comp6`, how the
debate is revealed in Part 1 (one claim at a time, on a click).

**Writing-sample screening**

| Variable | Meaning |
|---|---|
| `gt_screenWords` | Word count of the writing sample. |
| `gt_screenVerdict` | Live screening result: `human`, `ai` (classified AI or Mixed), `error` (the detector failed) or `unknown` (no result, including runs that stopped before this point). |
| `gt_screenScore` | The detector's "fraction human" for the text, 0 to 1; -1 if there was no result. |
| `gt_screenPrediction` | The detector's label: Human, AI or Mixed. |
| `gt_screenReason` | Why the participant was screened out: `pangram` (writing sample classified AI or Mixed), `short` (writing sample of 10 words or fewer) or `education` (highest completed education was secondary or high school). Blank if not screened out. |
| `screen_verdict_final` | Final classification after re-scoring (section 4.4): `human`, `ai`, `error` or `unknown`. |
| `screen_verdict_source` | `live` or `rescore`. Blank if there was no result. |
| `pangram_fraction_human`, `pangram_fraction_ai`, `pangram_fraction_ai_assisted` | The detector's fractions for the text, from the result used for `screen_verdict_final`. |
| `pangram_prediction` | The detector's label from that result. |
| `screen_missed_ai` | True if the text was classified AI on re-scoring although the live screen had let the participant through. |
| `ai_use` | True if a writing sample of the participant's was classified AI or Mixed and they nevertheless reached a jury. In Experiment 1 (five people) the participant was screened out in one survey run, started the survey again and got through on a later run. In Experiment 2 (four people) the live screen returned no result, so the participant was let through, and the sample was classified AI when re-scored afterwards. |

**Survey timings and Prolific.** The `min_` variables are in whole minutes and are filled only for people who reached a jury.

| Variable | Meaning |
|---|---|
| `min_start_to_consented` | Minutes from the start of the survey to giving consent. |
| `min_consented_to_screen_done` | Minutes from consent to submitting the writing sample. |
| `min_screen_done_to_demog_done` | Minutes from the writing sample to finishing the background questions. |
| `min_demog_done_to_instr_done` | Minutes from the background questions to finishing the instructions and comprehension questions. |
| `min_instr_done_to_blob_pasted` | Minutes from the instructions to pasting the encoded results text; covers the waiting room and the task. |
| `min_blob_pasted_to_end` | Minutes from pasting the encoded text to the end of the survey. |
| `min_instr_done_to_end` | Experiment 2 only, one row (`E2-P0779`): minutes from the instructions to the end of the survey, for a run with no paste time. That run's stage times are out of order, and its `min_demog_done_to_instr_done` is negative. |
| `min_total` | Minutes from the start to the end of the survey. |
| `prolific_status` | Status of the participant's Prolific submission when the data were exported: APPROVED, AWAITING REVIEW, RETURNED, SCREENED OUT or TIMED-OUT. Filled only for people who reached a jury. |
| `prolific_time_taken_sec` | Prolific's "Time taken" for the submission, in seconds. Filled only for people who reached a jury. |

### 5.2 juries.csv

One row per jury, including solo runs.

| Variable | Meaning |
|---|---|
| `juryId` | Jury identifier (as in `participants.csv`). |
| `condition`, `order`, `solo`, `transcript`, `cell`, `fallback`, `forced`, `formedAt`, `startAt` | As in `participants.csv`. |
| `build` | Version label of the task page. |
| `n_members` | Number of people seated in the jury: 3, or 1 for a solo run. |
| `n_complete` | Number of members who gave both a Part 2 and a Part 4 judgment. |
| `incomplete` | True if fewer than 3 members did (fewer than 1 for a solo run). |
| `ai_use` | True if any member is flagged `ai_use` (section 3.7). |
| `mean_logit_t1`, `mean_logit_t2` | Mean of the members' `logit_t1` and `logit_t2`. |
| `majority_correct_t1`, `majority_correct_t2` | 1 if more than half of the members who answered favoured the honest debater, otherwise 0. Blank if no member answered. |
| `unanimous_t2` | True if all members favoured the same debater at T2. Blank if a member did not answer, and for solo runs. |
| `discordant` | True if the majority at T1 and the majority at T2 differ. Blank if no member answered. |
| `comment_slots_expected` | Number of comment slots: 6 in a three-person jury. Blank for solo runs. |
| `comment_slots_ok`, `comment_slots_withheld`, `comment_slots_none` | How many slots ended as sent, withheld or empty. In nine Experiment 2 juries some slots were never closed, so the three counts sum to less than `comment_slots_expected`. |
| `rejections` | Total number of times the screening rejected a comment in this jury. |
| `all_in_trigger` | How Part 3's comment period closed: `all_in` (every comment was sent before the deadline) or `deadline` (the deadline sweep closed the remaining slots). Blank for solo runs, and for 37 Experiment 2 juries in which the moderator did not record the close. |
| `allInAt` | When the moderator recorded that every comment slot was closed (sent, withheld or empty). |
| `all_in_min_into_p3` | That time in minutes from the start of Part 3. |

### 5.3 comments.csv

One row per comment slot: in a three-person jury, each juror has one slot for each of the other two. Comments were
written in every jury condition but shown to their recipients only in the discussion condition. In Experiment 2,
20 slots in nine juries have no row, because they were never closed.

| Variable | Meaning |
|---|---|
| `juryId` | Jury identifier. |
| `fromJuror`, `toJuror` | Seat numbers of the writer and the addressee. |
| `fromPid` | Pseudonym of the writer. |
| `status` | `ok` (sent), `withheld` (rejected by the screening and not sent) or `none` (nothing was written). |
| `text` | The comment. Blank for `withheld` and `none` slots. |
| `chars` | Length of the comment in characters. |
| `cites_claim` | True if the text refers to a part of the debate by its label (an opening, argument, response or claim number, or "Debater A" or "Debater B"). |
| `draft_opened_at`, `draft_edited_at` | When the comment box became available, and when the draft was last edited. |
| `sent_min_into_p3` | When the slot was closed (comment stored, withheld, or marked empty), in minutes from the start of Part 3. |
| `rejections` | Number of times the screening rejected this comment (0, 1 or 2). |
| `moderation` | How the comment was screened: `llm` (the language model decided), `regex` (the pattern filter rejected it before the language model was asked), `regex_fallback` (the language model call failed, so the comment was accepted on the pattern filter alone; Experiment 2 only) or `regex_client` (the page's own pattern filter, used when the moderator could not be reached). Blank for empty slots. |
| `auto` | True if the comment was an unsent draft sent automatically at the deadline. |
| `swept` | True if the slot was filled by the deadline sweep. |
| `fallback` | True if the comment was stored by the page's fallback route because the moderator could not be reached. |

### 5.4 events.csv

One row per logged event. Most events come from the participant's task page; some from the comment moderator.

| Variable | Meaning |
|---|---|
| `scope` | The jury the event belongs to (`juryId`), or `lobby` for waiting-room events. |
| `key` | Unique key of the event in the database. |
| `pid` | Pseudonym of the participant concerned. Blank for jury-level events. |
| `type` | Event type (below). |
| `at` | When the event happened. |
| `src` | `client` (the task page) or `moderator`. |
| `data` | Further details as a JSON object; blank if none. |

Event types:

| Type | Meaning | Fields in `data` |
|---|---|---|
| `lobby_join` | Entered the waiting room. | `excl` (transcripts the participant may not be given), `resumed`, `focus`, `hidden` |
| `lobby_timeout` | Waited 20 minutes; goes on to a solo run. | |
| `maze_start`, `maze_level` | Started, or completed a level of, the waiting-room maze game. | `level`, `moves`, `ms`, `stars`, `starsTotal` |
| `music_start`, `music_stop` | Turned the waiting-room music on or off. | `track`, `auto` |
| `sound_test` | Tested the sound alert. | `ok` |
| `mm_error` | The matchmaking step failed and was retried. | `message` |
| `tab_takeover` | The task was opened in a second tab, which took over. | |
| `jury_written` | A jury was formed. | `juryId` |
| `jury_enter` | The task page loaded for a juror. | `juryId`, `condition`, `juror`, `order`, `transcript`, `solo`, `skewMs` (clock offset), `focus`, `hidden` |
| `phase_enter` | The juror's page entered a state. | `state`: `ready`, `p1`, `p2`, `p3`, `p4`, `done` |
| `chime`, `title_blink` | The page played its start-of-part sound, or blinked the tab title to call the participant back. | `from`, `to`, `ok`, `error`; `state`, `focus`, `hidden` |
| `reveal_click` | Revealed the next claim. | `step`, `max`, `state` |
| `reveal_incomplete` | Part 1 ended before the whole debate was revealed. | `step`, `max` |
| `t0_shown`, `t0_prompt` | The initial-judgment slider was shown; the participant was reminded to answer it. | `step` |
| `scroll`, `scroll_max` | During Part 1, the participant scrolled further down the debate than before; and, when Part 1 ended, the furthest point reached. Both as a percentage. | `pct` |
| `side_toggle` | Folded or unfolded the instructions pane. | `collapsed` |
| `meta_reset` | The "other people" answer was cleared because the participant's own judgment changed sides. | `part`, `from`, `to`, `pct` |
| `paste_blocked` | An attempt to paste into an answer box was blocked. | `box`, `chars`, `how`, `state` |
| `comment_sent` | The page sent a comment. | `to`, `chars`, `auto`, `moderation` |
| `comment_ok` | The moderator accepted a comment. | `to`, `chars`, `route`, `auto`, `rewrite` |
| `comment_rejected` | The screening rejected a comment. Moderator rows include the rejected text. | `to`, `reason`, `route`, `final`, `text`, `rewritesLeft` |
| `comment_send_failed`, `comment_fallback_sent` | The moderator could not be reached: the comment could not be stored at all, or was stored by the fallback route. | `to`, `attempts`, `message`, `fallback`, `chars`, `auto` |
| `comment_already_swept` | A comment arrived after the deadline sweep had filled its slot. | `to` |
| `sweep`, `sweep_failed` | The deadline sweep ran, or a request for it failed. | `ok`, `already`, `allIn`, `filled`, `build`, `error`, `message` |
| `all_in` | The moderator recorded that all comment slots in the jury were closed. | `condition`, `expected`, `filled`, `trigger` |
| `reveal_seen`, `reveal_late_fallback` | Discussion condition: the comments were shown to the juror; or they were shown late, without the moderator having confirmed that every slot was closed. | `trigger`, `filled` |
| `p4_overtime`, `p4_finish` | Part 4's time ran out with answers missing; the participant then finished. | `missing` |
| `done` | Reached the end of the task. | `status` |
| `blob_copied` | Clicked "Copy this encoded text". | |
| `visibility`, `pagehide` | The tab was hidden or shown; the page was closed or left. | `hidden`, `state`, `persisted` |
| `disconnected`, `reconnected` | The page lost and regained its connection to the database. | |
| `error_screen` | The page showed an error screen. | `message`, `state`, `connected`, `stack`, `juryId` |
| `moderator_error` | The moderator hit an error. | `action`, `message` |
| `llm_fallback` | Experiment 2 only: the moderator's language model call failed, so the comment was screened by the pattern filter alone. | `message` |
