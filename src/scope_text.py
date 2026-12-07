# -*- coding: utf-8 -*-
"""Scope-dependent passages (tokens filled at build time) -> results/scope_text.json"""
import os, json
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
S = {}
S["ABS_SCOPE"] = (
 "The identity-only model is the most precise label-free detector in {n_sc_ido_best} of {n_scope} "
 "configurations, but every label-free detector falls close to memorization when users' working sets drift "
 "weekly, and well below its base level under heavy onboarding or an attacker who moves only to popular hosts.")
S["SCOPE_RESULTS"] = (
 "Table 4 and Figure 4 repeat the comparison in {n_scope} configurations: the base enterprise and ten "
 "single-property changes. Two findings of the base enterprise hold, with qualifications. First, the full TGN and ID-only have a higher "
 "mean AUPRC than EdgeBank in every scenario, and ID+R in {n_sc_idr_gt_eb} of {n_scope} (it falls just below "
 "EdgeBank under drift); but the paired interval of the full TGN against EdgeBank includes zero in "
 "{n_sc_tgneb_ci0} scenarios ({sc_tgneb_ci0_names}). Pooled over scenarios, the full TGN exceeds EdgeBank by {pool_tgneb_mean} AUPRC (95% CI {pool_tgneb_lo} to "
 "{pool_tgneb_hi}). The margin shrinks to {sc_hosts_small_dtgneb} in the small enterprise, where few benign "
 "pairs are novel and EdgeBank's AUPRC rises to {sc_hosts_small_eb_auprc}, and to {sc_traffic_drift_dtgneb} "
 "under work-set drift. Second, removing the temporal machinery did not cost much and usually helped. ID-only "
 "has the highest AUPRC among label-free detectors in all {n_scope} scenarios and exceeds the "
 "full TGN in {pool_ido_wins} of {pool_ido_n} paired seeds (pooled Δ {pool_ido_mean}, 95% CI {pool_ido_lo} "
 "to {pool_ido_hi}). ID+R exceeds the full TGN on average in {n_sc_idr_pos} of {n_scope} scenarios, with "
 "pooled Δ {pool_idr_mean} ({pool_idr_lo} to {pool_idr_hi}). Its per-scenario differences range from "
 "{min_sc_didr} to {max_sc_didr}, and the 95% interval excludes zero in only {n_sc_idr_ci_pos} scenarios. "
 "The largest mean loss of ID+R relative to the full TGN is {min_sc_didr} (drift), but single-scenario "
 "intervals can be wide (spraying only: {sc_attack_spray_didr_lo} to {sc_attack_spray_didr_hi}). Scenario by "
 "scenario, then, ID+R is ahead of the full TGN in {n_sc_idr_ci_pos} scenarios and the comparison is "
 "inconclusive in the rest; it is not demonstrably better everywhere."
 "\n\n"
 "What does not hold is the absolute level of detection. Under weekly work-set drift the full TGN, ID+R and "
 "ID-only reach {sc_traffic_drift_tgn_auprc}, {sc_traffic_drift_idr_auprc} and {sc_traffic_drift_ido_auprc} "
 "AUPRC, close to EdgeBank's {sc_traffic_drift_eb_auprc} (ID+R is slightly below it). At 0.1% they detect {sc_traffic_drift_tgn_camp}, "
 "{sc_traffic_drift_idr_camp} and {sc_traffic_drift_ido_camp} of campaigns. By construction of the simulator, a "
 "user's legitimate first logon to a newly assigned host has the same form as a campaign hop: a regular "
 "account's first logon from its home host to a host outside its usual set. Heavy onboarding has a similar effect: ID-only falls to {sc_onboard_high_ido_auprc} and the full TGN "
 "to {sc_onboard_high_tgn_auprc}. The mimicry attacker, who moves only to popular destinations, lowers ID-only "
 "to {sc_attack_mimicry_ido_auprc} and the full TGN to {sc_attack_mimicry_tgn_auprc}. Bursty, "
 "weekend-modulated traffic lowers ID-only to {sc_traffic_bursty_ido_auprc}. Host population and the "
 "individual movement styles leave the base picture intact. The supervised reference keeps a high AUPRC in "
 "every scenario ({sc_lr_min}–{sc_lr_max}). This reflects a property of the simulator rather than robustness: "
 "stealthy and smash-and-grab hops by a regular account use a RemoteInteractive logon, which no benign regular "
 "account produces, so a model trained on labelled campaigns learns this feature combination. Against the "
 "mimicry attacker, whose hops all carry it, the supervised reference is perfect. The label-free models do "
 "not see the scored edge's own logon type, so they cannot exploit this signature, and real environments are "
 "unlikely to offer one so clean.")
S["DISC_SCOPE"] = (
 "The scope study marks the limits of that explanation. Identity works when the hosts a user legitimately "
 "reaches are stable and the attacker reaches other hosts. When this premise fails, the learned label-free "
 "detectors lose most of their precision, with or without temporal components. That happens when working sets "
 "change weekly, when many new access grants are issued, or when the attacker keeps to destinations that many "
 "users visit. The temporal models do not recover what identity loses. The GRU memory and attention of the "
 "full TGN might be expected to help most under drift, by tracking recent change. They do not: under drift "
 "the full TGN exceeds EdgeBank by only {sc_traffic_drift_dtgneb} AUPRC, and ID-only by "
 "{sc_traffic_drift_dido} beyond that. We therefore read the advantage of the lighter models as conditional on "
 "a stable environment and an attacker who does not mimic common destinations. We do not claim that any "
 "detector studied here is adequate under heavy drift or mimicry.")
S["CONC_SCOPE"] = (
 "Across {n_scope} simulator configurations the ordering mostly holds. The identity-only model is the most "
 "precise label-free detector in all of them, and ID+R leads the full TGN on pooled average, "
 "though not in every scenario. However, the learned label-free detectors lose most of their precision when "
 "legitimate working sets drift, when onboarding is heavy, or when the attacker moves only to popular "
 "destinations.")
json.dump(S, open(os.path.join(ROOT, "results", "scope_text.json"), "w"), indent=1, ensure_ascii=False)
print("ok")
