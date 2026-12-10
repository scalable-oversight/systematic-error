# Phase 3 jury experiments: public data package

Participant-level data from two online experiments in which people judged a structured debate between an honest
and a dishonest debater, as members of three-person juries. Experiment 2 repeated Experiment 1 with new
participants.

**Start with `DOCUMENTATION.md`, which describes how the data were
collected, how the files were produced, and variable definitions.

## Contents

```
README.md                       
DOCUMENTATION.md                data collection procedure, data processing steps, variable definitions
data/
  experiment_1/                 Experiment 1, 21 to 26 October 2026
    participants.csv            one row per person per jury seat (also people who never reached a jury)
    juries.csv                  one row per jury (including solo runs)
    comments.csv                the comments jurors wrote to each other in Part 3
    events.csv                  every event logged by the task page
  experiment_2/                 Experiment 2, 12 to 13 November 2026
```

## Participant numbers

| | Experiment 1 | Experiment 2 |
|---|---:|---:|
| Rows in `participants.csv` | 1,455 (1,454 people) | 1,475 |
| People who reached a jury or solo run | 1,013 | 1,072 |
| Juries: control / exposure / discussion / solo | 111 / 114 / 110 / 9 (344) | 114 / 123 / 114 / 19 (370) |
| Three-person juries usable for analysis | 297 | 307 |

The two experiments have no participants in common.
