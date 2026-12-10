# Input files

Everything the analysis code reads is in `../../data/` (the public data) except the five small files here. They hold
things that cannot be computed from the public data.

| File | Rows | What it is | Used by |
|---|---:|---|---|
| `expertise_ratings.csv` | 1,554 | Rated level of physics or programming experience, 0 to 3, for participants who described their background | `appendix_data.py` (Appendix D, rated level of expertise) |
| `dc_debates_judgments.csv` | 1,282 | End-of-debate judgments from the DC-Debates main study (Recchia et al., 2026) | `04_dc_debates.py`, `09_appendix_abc.py`, `fig_agg.py` |
| `dc_debates_tiers.csv` | 24 | Question, domain and difficulty tier of the 24 DC-Debates transcripts | `04_dc_debates.py` |
| `transcript_claims.csv` | 312 | Length in characters of each claim of the 12 debate transcripts used | `09_appendix_abc.py` (Appendix A) |
| `transcripts.csv` | 12 | Per transcript: question, tier, DC-Debates file name, numbers of definitions, sources, quotes and images | `09_appendix_abc.py` (Appendix A) |

## expertise_ratings.csv

Participants who reported some background in physics or programming were asked to describe it in 5 to 50 words.
Those descriptions are not in the public data (see `../../data/DOCUMENTATION.md`, section 4.5). For the analysis of
rated expertise in Appendix D, each description was rated by a language model (Claude Opus 5.5), blind to
condition, debate and accuracy, on a 0 to 3 rubric:

- physics: 0, no substantive background; 1, school-level or informal; 2, university-level coursework; 3, a physics
  degree, teaching at secondary level or above, or professional work in the field
- programming: 0, no substantive programming; 1, hobbyist or beginner; 2, intermediate or academic; 3, professional
  or specialist

| Variable | Meaning |
|---|---|
| `experiment` | 1 or 2 |
| `pid` | Participant pseudonym, as in `participants.csv` |
| `field` | `physics` or `programming` |
| `level` | Rated level, 0 to 3 |

A participant has a row for each field they described. Participants who were asked for a description but wrote
none have no row.

## dc_debates_judgments.csv and dc_debates_tiers.csv

The 12 debate transcripts used in both experiments come from DC-Debates:

Recchia, G., Mangat, C. S., Rao, S. S., & Khadkikar, S. (2026). DC-Debates: Difficulty-calibrated debate transcripts
as stimuli for scalable oversight research with human participants. PsyArXiv.
https://osf.io/preprints/psyarxiv/f56sc_v3

The paper compares its juries with resampled groups of three independent judges from that study. Both files are
extracts of its public release.

`dc_debates_judgments.csv` has one row per judge of the main study and three of its columns:

| Variable | Meaning |
|---|---|
| `debate_id` | Transcript number, 1 to 24 (the `transcript` of this repository's data) |
| `correct_debater` | Which debater, A or B, argued for the correct answer in the version the judge saw |
| `section_4_credence_in_correct_answer` | The judge's credence in the correct answer after the whole debate, 0 to 1 |

`dc_debates_tiers.csv` gives each transcript's `question`, `domain` (`astrophysics`, `brainteasers` or `coding`) and
difficulty `tier` (1, easiest, to 4), as derived in that study. This paper calls tiers 1 and 2 "easy" and tiers 3
and 4 "hard".

## transcript_claims.csv and transcripts.csv

Appendix A describes the transcripts (the longest turn, the numbers of definitions and sources). These counts were
taken from the debate pages participants saw. The debate texts themselves are available at
https://moduloresearch.com/dcdebates/.

`transcript_claims.csv` has one row per claim. Each transcript has 26 claims: two opening claims, then 12 rows of
the debate table in which each debater makes two claims.

| Variable | Meaning |
|---|---|
| `transcript` | Transcript number |
| `row` | Row of the debate table (0 for the opening claims) |
| `speaker` | `opening 1`, `opening 2`, or the debater (`A` or `B`, as on the page where Debater A is the honest one) |
| `claim` | Claim number, 1 to 26, in the order claims were revealed |
| `chars` | Number of visible characters, not counting reference markers such as "[Quote 1]" |

A turn is everything one debater says in one row; its length is the sum of `chars` over its claims.

`transcripts.csv` has one row per transcript: `question`, `tier`, `dc_debates_filename` (the transcript's file name
in the DC-Debates release), and the numbers of `definitions`, `sources`, `quotes`, `definition_images` (images
among the definitions) and `question_images` (images in the key question) on the page.
