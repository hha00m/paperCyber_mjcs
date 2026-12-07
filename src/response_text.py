# -*- coding: utf-8 -*-
"""Response-letter text (tokens filled at build time). Writes results/response_text.json."""
import os, json
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

R = {}
R["OPENING"] = (
 "Thank you for the careful editorial assessment. We have addressed all four points. While reconciling the "
 "alert metrics (Point 1) we found two defects in our own code that affected every number in the submitted "
 "manuscript. We report them in full below, corrected them, reran all experiments, and added the experiments "
 "requested in Points 2 and 3. Several conclusions changed as a result, and the revised manuscript states the "
 "corrected findings. The most important change concerns the lightweight model. The submitted version "
 "described it as matching the full TGN. After the correction it is more precise than the full TGN in the "
 "base enterprise. Because this rests on five paired seeds and one simulator family, we have kept the "
 "practical recommendation conditional.")

R["SUMMARY"] = [
 "Two defects corrected and disclosed: a simulator timestamp bug that stretched the '28-day' corpus to "
 "timestamps running to day {legacy_daymax}, and an alert-accounting error (wrong day denominator; EdgeBank's tied "
 "scores silently read at a ≈10% false-positive rate instead of 0.1%). The code regenerates both the submitted and "
 "the corrected results (Section 4.1; Supplementary Section S2).",
 "Operating points are now defined explicitly: thresholds at stated false-positive rates, a randomized "
 "Neyman–Pearson rule for tied scores (Eq. 11), alerts = true + false positives over 14 test days, and FP/day "
 "reported separately. Per-seed thresholds, TP/FP counts and campaign detection are in Table S1; deployable "
 "thresholds in Table S3.",
 "The identity-and-recency model (attention and GRU memory both removed) is evaluated directly, together "
 "with an identity-only model and an identity ablation that is now retrained rather than zeroed at test "
 "time. We report paired five-seed statistics and cost: training time, scoring time, parameters and memory "
 "(Section 5.2, Table 3, Figure 3).",
 "A scope study over {n_scope} simulator configurations (host population, onboarding rate, traffic pattern, "
 "attack behaviour), with the practical recommendation limited to what these experiments support "
 "(Section 5.3, Table 4, Figure 4, Section 6).",
 "Submission files corrected: anonymised manuscript with a separate title page, abstract reconciled to 28 "
 "days, 4 tables + 4 figures (limit 8) with Algorithm 1 and supporting tables moved to the Supplementary "
 "Material, references converted to the journal's IEEE style and checked.",
]

R["P1"] = (
 "Thank you; this point exposed real errors. The 45.6 alerts per day and the 0.910 'TPR at 0.1%' in the "
 "submitted Table 3 came from the same nominal threshold, but that threshold did not produce a 0.1% "
 "false-positive rate. The reported figures were wrong in three ways.\n\n"
 "(a) Tied scores. EdgeBank's score is binary: every never-seen host pair scores 1. The threshold was the "
 "99.9th percentile of benign test scores, with flagging rule score ≥ threshold. Because about 10% of benign "
 "test edges in the submitted corpus were novel, that percentile was 1, so every novel pair was flagged. The "
 "realised benign false-positive rate was {leg_eb_fpr_min}–{leg_eb_fpr_max}% (mean {leg_eb_fpr}%), not 0.1%. "
 "The TPR and campaign rate reported for EdgeBank were therefore read at roughly a 10% false-positive rate.\n\n"
 "(b) Alert denominator. Alerts per day counted all flagged test edges, true and false positives together. "
 "However, the count was divided by the number of timestamp-days after the split ({legacy_ndays_denominator}) "
 "rather than by the 14 test days. This understated every method's alert volume by a factor of "
 "{legacy_ndays_denominator}/14: EdgeBank actually raised {leg_eb_true_apd} alerts per test day, and the TGN "
 "{sub_tgn_true_apd_mean} rather than {sub_tgn_apd}.\n\n"
 "(c) The denominator was {legacy_ndays_denominator} because of a simulator bug. Regular-user logon times were "
 "clipped before the day offset was added, so each simulated day d ≥ 1 was stamped at day 2d. The submitted corpus "
 "had timestamps running to day {legacy_daymax} rather than day 27, all of a day's user logons shared one timestamp, and "
 "the day-14 split did not divide the 28 simulated days in half. We corrected the simulator and reran "
 "everything. Table R1 shows, per seed, what the submitted EdgeBank figures measured. We regenerated the "
 "submitted corpus and scores bit-for-bit to produce it.")

R["P1b"] = (
 "In the revision (Section 4.3), the threshold at a target rate α is set from benign test scores. Ties at the "
 "threshold value are handled by a randomized rule: each tied edge is flagged with the probability q_{α} that "
 "makes the expected false-positive count exactly ⌊αn₀⌋ (Eq. 11). This rule changes results only for "
 "detectors with tied scores: EdgeBank, and the identity-only model, whose score for a host pair does not vary "
 "over time. For EdgeBank, q_{α} averages {eb_q_mean} at 0.1%. We also report two alternatives: EdgeBank's "
 "only non-randomized operating point (flag every novel pair: {eb_nat_fpr}% FPR, {eb_nat_apd} alerts/day), and a "
 "conservative rule that never flags a tie block exceeding the budget (EdgeBank then flags nothing at 0.1%).\n\n"
 "Alerts per day are defined as true plus false positives divided by the 14 test days, and FP/day is reported "
 "separately. Supplementary Table S1 gives, for every method and seed: the threshold, q_{α}, expected TP and "
 "FP counts, realised FPR, campaigns detected out of test-window campaigns, alerts/day, and the "
 "conservative-rule counts. Supplementary Table S3 adds thresholds calibrated on unlabelled training-window "
 "traffic, which a defender could actually deploy. Table R2 summarises the corrected base results.")

R["P2"] = (
 "We agree, and we thank the editor for pressing this. The identity-and-recency model (ID+R), with both the "
 "attention module and the GRU memory removed, is now trained and evaluated directly (Section 3.5, Eq. 9). We "
 "also added an identity-only model, which removes the neighbourhood as well (Eq. 10). The identity ablation "
 "is now retrained from scratch, and we keep the submitted test-time zeroing alongside it for comparison. "
 "Every comparison is paired by seed. We report the mean difference, a 95% t-interval, the number of seeds "
 "favouring each model and the exact Wilcoxon p-value, and we measure training time, per-edge scoring time, "
 "trained parameters, model state and peak memory (Table 3, Figure 3, Supplementary Table S4).\n\n"
 "On the corrected base enterprise ID+R is not merely equivalent to the full TGN; it is higher in every "
 "paired seed. AUPRC rises by {d_idr_auprc} (95% CI {d_idr_auprc_lo} to {d_idr_auprc_hi}) and TPR at 0.1% "
 "by {d_idr_tpr01} ({d_idr_tpr01_lo} to {d_idr_tpr01_hi}). ID+R trains {idr_train_speedup}× faster, scores "
 "{idr_score_speedup}× faster per edge, and uses {idr_param_frac}% of the parameters. Peak resident memory "
 "is unchanged, at about {tgn_rss} MB, because it is dominated by the runtime and the event stream; we say so "
 "in the paper rather than claim a memory saving.")

R["P2b"] = (
 "Following the editor's request, we have moderated claims of equivalence, and the revised text no longer "
 "asserts equivalence anywhere. With five pairs the smallest attainable Wilcoxon p-value is 0.0625, so we do "
 "not claim significance from the base enterprise alone. We call two models equivalent only if the 90% "
 "interval of their AUPRC difference lies within ±0.05, and no comparison meets that test. Two ablations "
 "replace attention with a time-decayed mean (Δ {d_mean_auprc}, 95% CI {d_mean_auprc_lo} to "
 "{d_mean_auprc_hi}; 90% CI {d_mean_auprc_lo90} to {d_mean_auprc_hi90}) or remove neighbour aggregation (Δ {d_noattn_auprc}, 95% CI {d_noattn_auprc_lo} to "
 "{d_noattn_auprc_hi}; 90% CI {d_noattn_auprc_lo90} to {d_noattn_auprc_hi90}); both are described as inconclusive. ID+R's campaign-detection difference "
 "({d_idr_camp}, CI {d_idr_camp_lo} to {d_idr_camp_hi}) is likewise described as inconclusive. The claims "
 "that identity is necessary and that removing the GRU memory raises AUPRC rest on the five base seeds, where "
 "the direction is the same in all five. The scope study did not rerun those single-component ablations; it "
 "did run the two models without GRU memory (ID+R and ID-only) in every scenario.")

R["P3"] = (
 "We added a scope study (Section 4.2, Section 5.3, Table 4, Figure 4, Supplementary Tables S5–S6). Each "
 "scenario changes one property of the simulator and is run on the same five seeds (0–4) with EdgeBank, the isolation "
 "forest, the supervised reference, the full TGN, ID+R and ID-only. The scenarios cover:\n\n"
 "• Host population: a small enterprise (100 accounts / 150 hosts) and a large one (360 / 520).\n\n"
 "• Onboarding rate: none, and 35 persistent new grants per week.\n\n"
 "• Traffic pattern: 15% weekly work-set drift; bursty, weekend-modulated traffic with a night shift.\n\n"
 "• Attack behaviour: each movement style alone, and a mimicry attacker that moves only to popular "
 "destinations without credential escalation.")

R["P3b"] = (
 "Table R4 shows the findings, which hold only with qualifications. The full TGN and ID-only have a higher mean "
 "AUPRC than EdgeBank in every scenario (pooled difference for the full TGN {pool_tgneb_mean}, 95% CI "
 "{pool_tgneb_lo} to {pool_tgneb_hi}). However, the full TGN's interval against EdgeBank includes zero in "
 "{n_sc_tgneb_ci0} scenarios, and ID+R falls just below EdgeBank under drift. ID-only is the most precise "
 "label-free detector in all {n_scope} scenarios and beats the full TGN in {pool_ido_wins} of {pool_ido_n} "
 "paired seeds. ID+R leads the full TGN on pooled average by {pool_idr_mean} ({pool_idr_lo} to "
 "{pool_idr_hi}); its largest mean loss in any scenario is {min_sc_didr} (drift), but its per-scenario "
 "interval excludes zero in only {n_sc_idr_ci_pos} scenarios and is wide for spraying "
 "({sc_attack_spray_didr_lo} to {sc_attack_spray_didr_hi}). We therefore describe ID+R as ahead in "
 "{n_sc_idr_ci_pos} scenarios and inconclusive in the rest.\n\n"
 "The scope study also found clear limits. Under weekly work-set drift the learned label-free detectors reach "
 "only {sc_traffic_drift_idr_auprc}–{sc_traffic_drift_ido_auprc} AUPRC, against {sc_traffic_drift_eb_auprc} "
 "for EdgeBank. Heavy onboarding and a mimicry attacker cut their precision sharply, and bursty traffic reduces "
 "it. The supervised reference stays high everywhere, but this is because, in our simulator, stealthy and "
 "smash-and-grab hops carry a logon-type signature that no benign regular account produces. We now state this "
 "simulator property and its consequence explicitly (Section 5.3).\n\n"
 "Following the editor's request, we have kept the practical recommendation within the conditions the "
 "experiments support. We removed the submitted statements that a lighter model is 'the better default' and "
 "'preferable' in general. The abstract, Section 6 and the Conclusions now recommend an identity-based model "
 "only as a starting point where working sets are stable and attackers do not mimic common destinations. They "
 "say explicitly that the experiments do not establish the result on real logs, under heavy drift, against "
 "mimicry, or for path-level detection.")

R["P4"] = (
 "All three items are corrected.\n\n"
 "(a) Anonymisation. The revised manuscript and the Supplementary Material contain no author names, "
 "affiliations, e-mail addresses or self-identifying repository links. The code-availability statement "
 "withholds the link during review. The documents' author and last-modified-by metadata are empty. Author "
 "details now appear only on a separate title page.\n\n"
 "(b) 28 versus 30 days. Both the submitted and the revised experiments simulate 28 days (training days 0–13, "
 "test days 14–27). The '30-day' wording in the submission-system abstract came from an earlier draft, whose "
 "text followed the simulator's default setting (days = 30) instead of the value the experiments use. The "
 "revised abstract at the end of this letter describes the 28-day experiment and should replace the one in "
 "the online record. Because of the timestamp defect described under Point 1, the submitted corpus actually "
 "had timestamps running to day {legacy_daymax}; the corrected corpus spans days 0–27.\n\n"
 "(c) Tables and figures. The main text now has four tables and four figures, which is the journal's limit of "
 "eight for Original Articles.\n\n"
 "• Table 1 merges the former corpus and hyperparameter tables.\n\n"
 "• Table 2 holds the main results, now with alert accounting.\n\n"
 "• Table 3 holds the ablation and lightweight models, with their cost.\n\n"
 "• Table 4 covers the scope study.\n\n"
 "• Figure 1 is the architecture diagram.\n\n"
 "• Figure 2 combines the former Figures 2–4: score timelines, precision–recall curves and the low-FPR ROC.\n\n"
 "• Figure 3 replaces the former Figure 6 with the paired per-seed comparison and cost.\n\n"
 "• Figure 4 shows the scope results.\n\n"
 "The former Figure 5 repeated numbers already in the main results table and was removed. Algorithm 1 is now "
 "Supplementary Algorithm S1, alongside Supplementary Tables S1–S6 and Figure S1.\n\n"
 "We also converted the references to the journal's IEEE style and checked them. Two entries were corrected: "
 "the page range of the Kairos paper, and an unverifiable DOI and page range removed from the Argus paper. "
 "The abstract is within the 300-word limit.")

R["REPRO"] = (
 "The reproduction package (Reproduction_Package.zip) contains the corrected simulator, the model and its "
 "variants, the baselines, the job runner and the analysis scripts. It also contains the per-edge scores of "
 "every run (base, legacy and all scope scenarios) and the scripts that regenerate every table, figure and "
 "quoted number. The README gives the commands. `python src/paper_numbers_rev.py` recomputes all metrics "
 "from the stored scores in a few minutes. `python src/jobqueue.py` reruns every experiment, about 13 CPU-hours "
 "single-threaded. The scenario 'legacy' regenerates the submitted corpus, so Table R1 can be checked "
 "independently. A separate script, `src/verify_numbers.py`, recomputes the quoted figures through an "
 "independent code path and compares them with the manuscript.")

R["CLOSING"] = (
 "We are grateful for the editor's attention to the alert metrics in particular; without it we would not "
 "have found the defects. We hope the revised manuscript is now suitable for external review.\n\n"
 "Sincerely,\n\nThe author")

json.dump(R, open(os.path.join(ROOT, "results", "response_text.json"), "w"), indent=1, ensure_ascii=False)
print("ok")
