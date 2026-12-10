#!/usr/bin/env python3
"""Sample sizes, exclusions, design counts, dates, durations and screening counts, from the public data.

Covers the Participants / Design / Procedure paragraphs of General Method and the opening paragraphs of
Experiment 1 and Experiment 2 (Method).

    python 01_samples.py      ->  results/samples.json
"""
import pandas as pd

import common as C


def durations(exp, pids):
    """Mean minutes for the given participants, on two clocks: the survey programme's own ("Minutes Spent") and
    Prolific's "Time taken" for the submission. The paper reports the second."""
    g = C.people(exp).reindex(pids)
    out = {}
    ms = pd.to_numeric(g["gt_Minutes Spent"], errors="coerce")
    out["survey_minutes_spent"] = dict(mean=float(ms.mean()), median=float(ms.median()), n=int(ms.notna().sum()))
    sec = pd.to_numeric(g["prolific_time_taken_sec"], errors="coerce")
    out["prolific_time_taken"] = dict(mean=float(sec.mean() / 60), median=float(sec.median() / 60), n=int(sec.notna().sum()))
    return out


def video(g):
    """Share who chose 'I am unable to watch the video' on the instructions page, among the given people."""
    choice = g["gt_videoChoice"].dropna()
    unable = choice.str.startswith("I am unable").sum()
    return dict(unable=int(unable), answered=int(len(choice)), pct=float(100 * unable / len(choice)))


def main():
    out = {}
    for exp in C.EXPERIMENTS:
        M, J = C.tables(exp)
        G = C.people(exp)
        T = J[J["three"]]
        A = J[J["analysed"]]
        three_members = M[~M["solo"]]
        cell = A.groupby(["transcript", "condition"]).size()
        started = pd.to_datetime(G["gt_Time Started (UTC)"], utc=True, errors="coerce")
        r = dict(
            juries_in_data=len(J),
            three_person_juries=len(T),
            three_person_jury_sizes=T["n_members"].value_counts().to_dict(),
            participants_in_three_person_juries=int(three_members["pid"].nunique()),
            memberships_in_three_person_juries=len(three_members),
            ghost_memberships=int(M["ghost"].sum()),
            solo_participants=int(J["solo"].sum()),
            # exclusions, in the order the paper lists them (the three groups do not overlap: checked below)
            excl_lost_member_and_missing_credence=int((T["lost_member"] & T["missing_credence"] & ~T["ai_use"]).sum()),
            excl_all_stayed_but_missing_credence=int((~T["lost_member"] & T["missing_credence"] & ~T["ai_use"]).sum()),
            excl_missing_credence_total=int((T["missing_credence"] & ~T["ai_use"]).sum()),
            excl_ai_use=int(T["ai_use"].sum()),
            ai_use_also_missing_credence=int((T["ai_use"] & T["missing_credence"]).sum()),
            lost_member_but_credences_complete=int((T["lost_member"] & ~T["missing_credence"]).sum()),
            ai_use_juries=sorted(T.loc[T["ai_use"], "jury"]),
            analysed_juries=len(A),
            analysed_jurors=int(M["analysed"].sum()),
            analysed_by_condition={a: int((A["condition"] == a).sum()) for a in C.CONDS},
            transcripts=int(A["transcript"].nunique()),
            transcript_condition_pairs=len(cell),
            per_pair_min=int(cell.min()), per_pair_max=int(cell.max()),
            easy_juries=int((A["difficulty"] == "easy").sum()), hard_juries=int((A["difficulty"] == "hard").sum()),
            first_jury_formed_utc=str(J["formed"].min()), last_jury_formed_utc=str(J["formed"].max()),
            juries_formed_by_date={str(k): int(v) for k, v in J["formed"].dt.date.value_counts().sort_index().items()},
            first_survey_start_utc=str(started.min()), last_survey_start_utc=str(started.max()),
        )
        assert r["excl_missing_credence_total"] + r["excl_ai_use"] + r["analysed_juries"] == r["three_person_juries"]
        # H6 sample of Experiment 1's preregistration: members with both credences, in three-person juries that never
        # lost a member and are not AI-use juries
        h6 = M[~M["solo"] & ~M["ai_use"] & ~M["lost_member"] & M["c1"].notna() & M["c2"].notna()]
        r["h6_jurors"] = len(h6)
        r["h6_jurors_outside_analysed_juries"] = int((~h6["analysed"]).sum())
        r["h6_juries_outside_analysed"] = int(h6.loc[~h6["analysed"], "jury"].nunique())
        # slider checks: range, and 50 never recorded at T1/T2
        cred = pd.concat([M["c1"], M["c2"]]).dropna()
        r["credence_min"], r["credence_max"], r["credences_at_50"] = float(cred.min()), float(cred.max()), int((cred == 50).sum())
        # durations and video, for the analysed jurors and for everyone placed in a jury or solo run
        pid_an = M.loc[M["analysed"], "pid"].tolist()
        pid_all = sorted(set(M["pid"]))
        r["duration_minutes_analysed_jurors"] = durations(exp, pid_an)
        r["duration_minutes_all_placed"] = durations(exp, pid_all)
        r["video_analysed_jurors"] = video(G.reindex(pid_an))
        r["video_all_placed"] = video(G.reindex(pid_all))
        r["video_all_people"] = video(G)                  # everyone who reached the instructions page
        # writing-sample screening, as recorded in each person's survey run
        score, words = pd.to_numeric(G["gt_screenScore"], errors="coerce"), pd.to_numeric(G["gt_screenWords"], errors="coerce")
        human_below_1 = (G["gt_screenVerdict"] == "human") & (score < 1)
        r["screen"] = dict(
            people_screened_out_as_ai=int((G["gt_screenReason"] == "pangram").sum()),
            ai_screen_outs_by_pangram_label=G.loc[G["gt_screenReason"] == "pangram", "gt_screenPrediction"].value_counts().to_dict(),
            passed_as_human_with_fraction_human_below_1=int(human_below_1.sum()),
            analysed_jurors_with_fraction_human_below_1=int(human_below_1.reindex(pid_an).sum()),
            short_screen_outs=int((G["gt_screenReason"] == "short").sum()),
            short_screen_out_max_words=float(words[G["gt_screenReason"] == "short"].max()),
            passed_min_words=float(words[(G["gt_screenVerdict"] == "human") & G["gt_screenReason"].isna()].min()))
        an = G.reindex(pid_an)
        r["analysed_jurors_background"] = dict(country=an["gt_country"].value_counts().to_dict(),
                                              education=an["gt_educationCompleted"].value_counts().to_dict(),
                                              device=an["gt_device"].value_counts().to_dict())
        out[exp] = r
        print(f"== {exp}")
        for k, v in r.items():
            print(f"  {k}: {v}")
    C.save("samples", out)


if __name__ == "__main__":
    main()
