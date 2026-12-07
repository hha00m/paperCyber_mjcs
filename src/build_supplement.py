# -*- coding: utf-8 -*-
"""Supplementary Material for the revised manuscript (anonymised)."""
import os, sys, json
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import numpy as np
from docx.shared import Pt, Inches
from docx.enum.section import WD_ORIENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx_helpers import *
from build_revised import fill, NUM, TAB, P

ROOT = os.path.abspath(os.path.join(HERE, ".."))
FIG = os.path.join(ROOT, "figures")
M = json.load(open(os.path.join(ROOT, "results", "rev_metrics.json")))
R, C = M["metrics"], M["cost"]
PAIR = json.load(open(os.path.join(ROOT, "results", "paired_base.json")))
LAB = {"EdgeBank": "EdgeBank", "IsoForest": "Isolation Forest", "LogReg": "LogReg (sup.)",
       "full": "Full TGN", "light": "ID+R", "id_only": "ID-only", "no_memory": "− GRU memory",
       "mean_pool": "− attention → mean", "no_graph": "− neighbour aggregation",
       "no_id": "− identity (retrained)", "knockout_noid": "− identity (zeroed at test)"}


def g(e, key):
    for p in key.split("."):
        e = e[p]
    return e


def build(out):
    doc = new_doc(anonymous=True); page_numbers(doc)
    p = doc.add_paragraph(); add_rich(p, "Supplementary Material", 15, bold=True)
    para(doc, P.TITLE, size=11, italic=True, indent=0, after=2)
    para(doc, "Mesopotamian Journal of CyberSecurity — revised submission (anonymised for double-blind review). "
              "All data are synthetic. Every number below is regenerated from the stored per-edge scores by "
              "src/analyze.py and src/paper_numbers_rev.py in the reproduction package.", size=9, indent=0, after=10)

    heading(doc, "Streaming procedure")
    image(doc, os.path.join(FIG, "algoS1.png"), 6.2)
    caption(doc, "Algorithm S1.", "Streaming training and causal anomaly scoring (moved from the main text). Memory is "
            "applied from strictly earlier events, so each edge is scored before its own update. Equation numbers "
            "refer to the main text.")

    # ---- S1 ----
    heading(doc, "S1. Per-seed operating points at 0.1% false-positive rate (base enterprise)")
    para(doc, fill("For each method and seed: the threshold b_{α} (the ⌊0.001·n₀⌋-th largest benign test score), "
                   "the tie-flagging probability q_{α} of Eq. (11) (1 when the scores are distinct), expected "
                   "true and false positives, the realised benign false-positive rate, campaigns detected out of "
                   "test-window campaigns, and alerts per day (true + false positives over 14 days). The last "
                   "three columns repeat the counts under the conservative rule, which never flags a tie block "
                   "that would exceed the false-positive budget. Fractional counts are expectations under the "
                   "randomized rule. n₁ / n₀ are the numbers of malicious and benign test edges. EdgeBank's "
                   "threshold equals its maximum score, 1, in every seed: the {eb_novel_benign_pct_min}–"
                   "{eb_novel_benign_pct_max}% of benign test edges that are novel all tie there."),
         size=9, indent=0)
    SHORT = {"EdgeBank (memorization)": "EdgeBank", "Logistic regression (supervised)": "LogReg (sup.)",
             "ID+R (identity + recency)": "ID+R", "Isolation Forest": "Isol. Forest"}
    rows = [[SHORT.get(r[0], r[0])] + list(r[1:12]) + [f"{r[12]} / {r[13]}"] for r in TAB["per_seed"]]
    table(doc, ["Method", "Seed", "b_{α}", "q_{α}", "TP", "FP", "FPR %", "Campaigns", "Alerts/day",
                "TP^{cons}", "FP^{cons}", "Camp.^{cons}", "n₁ / n₀"], rows,
          [0.82, 0.3, 0.6, 0.45, 0.42, 0.42, 0.42, 0.55, 0.45, 0.38, 0.38, 0.42, 0.78],
          "Table S1.", "Per-seed thresholds, counts and campaign detection at 0.1% FPR.", size=6.8)

    # ---- S2 ----
    heading(doc, "S2. Reconciliation with the submitted version")
    N = NUM
    for t in [
        "Two defects produced the alert figures in the submitted manuscript. Both are reproduced exactly by the "
        "released code (scenario 'legacy'; the regenerated EdgeBank and TGN scores match the submitted run "
        "bit-for-bit).",
        "(i) Simulator timestamps. Regular-user logon times were clipped to [day·86400, (day+1)·86400] before the "
        "day offset was added, so every regular-user event of simulated day d ≥ 1 received the timestamp 2d·86400. "
        "The submitted corpus therefore had timestamps running to day {legacy_daymax}, {legacy_beyond27} edges lay beyond "
        "day 27, and the day-14 split placed {legacy_tr} edges in training and {legacy_te} in testing rather than "
        "two equal halves of 28 days.",
        "(ii) Alert accounting. Alerts per day divided all flagged test edges by the number of timestamp-days after "
        "the split ({legacy_ndays_denominator}, a consequence of (i)) instead of 14. The threshold was the 99.9th "
        "percentile of benign scores with flagging rule score ≥ threshold. For EdgeBank that percentile equals 1, "
        "so every novel pair was flagged and the realised benign false-positive rate was {leg_eb_fpr_min}–"
        "{leg_eb_fpr_max}%, not 0.1%. The submitted 'TPR at 0.1%' of {sub_eb_tpr01} and '{sub_eb_apd} alerts/day' "
        "were therefore read at a roughly 10% false-positive rate and with the wrong denominator. Alerts did include "
        "true positives. Table S2 reconciles each seed.",
        "For the submitted TGN the same denominator applies: its reported {sub_tgn_apd} alerts/day correspond to "
        "{sub_tgn_true_apd_mean} alerts per test day (seed 0: {leg_tgn_s0_alerts} alerts, {leg_tgn_s0_true_apd} per day, "
        "reported as {sub_tgn_s0_apd}). Its ranking metrics (AUROC, AUPRC) were computed correctly on the defective "
        "corpus; they change in this revision because the corpus changes."]:
        para(doc, fill(t), size=9.5, indent=0)
    rows = []
    for r in TAB["legacy_eb"]:
        rows.append([str(r["seed"]), f"{r['sub_reported']:.2f}", f"{r['alerts']:.0f}", str(r["denom"]),
                     f"{r['tp']:.0f} / {r['fp']:.0f}", f"{100*r['fpr']:.2f}", f"{r['true_apd']:.1f}",
                     f"{r['rand_tpr']:.3f}", f"{r['rand_apd']:.2f}"])
    table(doc, ["Seed", "Submitted alerts/day", "Flagged edges", "Denominator used", "TP / FP",
                "Realised FPR %", "Alerts per test day", "TPR at true 0.1% (rand.)", "Alerts/day at true 0.1%"],
          rows, [0.4, 0.75, 0.6, 0.7, 0.75, 0.6, 0.7, 0.8, 0.8], "Table S2.",
          "EdgeBank on the submitted (defective) corpus: what the reported numbers measured.", size=7.5)

    # ---- S3 ----
    heading(doc, "S3. Deployable thresholds")
    para(doc, "Table 2 sets thresholds on benign test scores, which defines an operating point but uses test "
              "labels. Here each detector's threshold is the 99.9th percentile of all edges (unlabelled) observed "
              "on days 11–13 of the training window and is applied unchanged to the test window; for EdgeBank, "
              "whose percentile is a tied value, the conservative rule applies. Realised rates are means ± "
              "standard deviations over the 5 base seeds.", size=9.5, indent=0)
    rows = []
    for m in ["EdgeBank", "IsoForest", "LogReg", "full", "light", "id_only"]:
        v = {k: np.array([g(R["base"][m][s], k) for s in sorted(R["base"][m])]) for k in
             ["deploy_01.fpr", "deploy_01.tpr", "deploy_01.camp_det", "deploy_01.alerts_per_day", "deploy_01.fp_per_day"]}
        rows.append([LAB[m], f"{100*v['deploy_01.fpr'].mean():.3f} ± {100*v['deploy_01.fpr'].std():.3f}",
                     f"{v['deploy_01.tpr'].mean():.3f} ± {v['deploy_01.tpr'].std():.3f}",
                     f"{v['deploy_01.camp_det'].mean():.2f}", f"{v['deploy_01.fp_per_day'].mean():.2f}",
                     f"{v['deploy_01.alerts_per_day'].mean():.2f} ± {v['deploy_01.alerts_per_day'].std():.2f}"])
    table(doc, ["Method", "Realised FPR %", "TPR", "Camp.", "FP/day", "Alerts/day"], rows,
          [1.6, 1.15, 1.0, 0.6, 0.7, 1.0], "Table S3.", "Base enterprise with thresholds calibrated on "
          "unlabelled days 11–13 (target 0.1%).", size=8)

    # ---- S4 ----
    heading(doc, "S4. Per-seed ablation and paired statistics")
    order = ["full", "mean_pool", "no_graph", "no_memory", "no_id", "knockout_noid", "light", "id_only"]
    rows = []
    for m in order:
        ap = [g(R["base"][m][str(s)], "auprc") for s in range(5)]
        t1 = [g(R["base"][m][str(s)], "rand_01.tpr") for s in range(5)]
        rows.append([LAB[m]] + [f"{a:.3f} / {b:.3f}" for a, b in zip(ap, t1)])
    table(doc, ["Variant", "Seed 0", "Seed 1", "Seed 2", "Seed 3", "Seed 4"], rows,
          [1.7, 0.95, 0.95, 0.95, 0.95, 0.95], "Table S4a.",
          "AUPRC / TPR at 0.1% FPR for every seed of the base enterprise.", size=8)
    rows = []
    MET = [("auprc", "AUPRC"), ("tpr1", "TPR@1%"), ("tpr01", "TPR@0.1%"), ("camp", "Camp.@0.1%"),
           ("auroc", "AUROC"), ("p50", "P@50")]
    for m in order[1:]:
        for kt, lab in MET:
            q = PAIR[m][kt]
            eq = ("yes" if (q["ci90"][0] > -0.05 and q["ci90"][1] < 0.05) else "no") if kt == "auprc" else "—"
            cl = lambda v: max(-1.0, min(1.0, v))
            rows.append([LAB[m] if kt == "auprc" else "", lab, f"{q['mean']:+.3f}",
                         f"[{cl(q['ci95'][0]):+.3f}, {cl(q['ci95'][1]):+.3f}]", f"[{cl(q['ci90'][0]):+.3f}, {cl(q['ci90'][1]):+.3f}]",
                         f"{q['wins']}/{q['losses']}", f"{q['wilcoxon_p']:.4f}", eq])
    rows = [[fill(c) for c in r] for r in rows]
    table(doc, ["Variant", "Metric", "Mean Δ", "95% CI", "90% CI", "Higher / lower", "Wilcoxon p",
                "Within ±0.05"], rows, [1.55, 0.75, 0.55, 1.0, 1.0, 0.65, 0.6, 0.6], "Table S4b.",
          "Paired differences (variant − full TGN) over the 5 base seeds. 'Within ±0.05' marks equivalence at "
          "that AUPRC margin (90% CI inside it; the margin is defined for AUPRC only); 'no' means either a "
          "difference or an inconclusive comparison. Intervals are clipped to the attainable range [−1, 1].", size=7.2)

    # ---- S5 ----
    heading(doc, "S5. Full scope results")
    if TAB["scope"]:
        SM = ["EdgeBank", "IsoForest", "LogReg", "full", "light", "id_only"]
        for key, lab, cap in [("auprc", "AUPRC", "AUPRC (mean ± s.d., 5 seeds)"),
                              ("tpr01", "TPR@0.1%", "True-positive rate at 0.1% FPR (randomized tie rule, mean of 5 seeds)"),
                              ("camp", "Camp.", "Fraction of test-window campaigns detected at 0.1% FPR (mean of 5 seeds)")]:
            rows = []
            for r in TAB["scope"]:
                if key == "auprc":
                    rows.append([r["disp"]] + [f"{r['auprc'][m][0]:.3f} ± {r['auprc'][m][1]:.3f}" for m in SM])
                else:
                    rows.append([r["disp"]] + [f"{r[key][m]:.3f}" if key == "tpr01" else f"{r[key][m]:.2f}" for m in SM])
            table(doc, ["Scenario"] + [LAB[m] for m in SM], rows, [1.9] + [0.78] * 6,
                  f"Table S5{'abc'[['auprc','tpr01','camp'].index(key)]}.", cap + ".", size=7.2)
        rows = []
        for r in TAB["scope"]:
            sc = r["sc"]
            def cst(m):
                I = C[sc][m]; return np.mean([I[s]["train_s"] for s in I]), np.mean([I[s]["us_per_edge_score"] for s in I])
            f_, l_, i_ = cst("full"), cst("light"), cst("id_only")
            rows.append([r["disp"], f"{r['n_edges']:,}", f"{f_[0]:.0f} / {f_[1]:.0f}", f"{l_[0]:.0f} / {l_[1]:.0f}",
                         f"{i_[0]:.0f} / {i_[1]:.0f}"])
        table(doc, ["Scenario", "Edges per seed", "Full TGN: train s / μs per edge", "ID+R", "ID-only"], rows,
              [2.1, 0.9, 1.4, 1.0, 1.0], "Table S5d.", "Corpus size and cost per scenario (mean of 5 seeds).",
              size=7.5)
        rows = []
        for r in TAB["scope"]:
            row = [r["disp"]]
            for key in ("d_light", "d_idonly", "d_tgn_eb"):
                p = r[key]; row.append(f"{p['mean']:+.3f} [{p['ci95'][0]:+.3f}, {p['ci95'][1]:+.3f}] ({p['wins']}/5)")
            rows.append([fill(c) for c in row])
        table(doc, ["Scenario", "ID+R − full TGN", "ID-only − full TGN", "Full TGN − EdgeBank"], rows,
              [1.9, 1.5, 1.5, 1.5], "Table S5e.", "Paired AUPRC differences per scenario: mean, 95% t-interval over "
              "5 seeds, and seeds with a positive difference.", size=7.5)
        image(doc, os.path.join(FIG, "figS1_scope_tpr.png"), 6.3)
        caption(doc, "Figure S1.", "True-positive rate at 0.1% FPR per scope scenario (mean of 5 seeds) for the "
                "label-free detectors.")

    # ---- S6 ----
    heading(doc, "S6. Scenario parameters")
    rows = [["Base", "180 accounts, 260 hosts, 25 servers, 12 admins, 8 service accounts; 28 days; 5 logons/user/day; "
                     "server-touch probability 0.45; onboarding ≤ 1 one-off logon/day (rate 3/week); 8 campaigns, "
                     "styles stealthy/spray/smash, admin escalation with probability 0.3 per late hop"],
            ["Hosts: small", "100 accounts, 150 hosts, 15 servers, 7 admins, 5 service accounts"],
            ["Hosts: large", "360 accounts, 520 hosts, 50 servers, 24 admins, 16 service accounts"],
            ["Onboarding: none", "onboarding rate 0"],
            ["Onboarding: high", "Poisson(5/day) new user→host grants; the new host joins the user's work set"],
            ["Traffic: drift", "every 7 days, 15% of regular users have their work set redrawn"],
            ["Traffic: bursty", "per-user activity multiplier ~ Gamma(0.6, 1/0.6); weekends at 20% volume; "
                                "20% of users on a night shift (logons centred at 20:24)"],
            ["Attack: single style", "every campaign uses only stealthy, only spray, or only smash-and-grab"],
            ["Attack: mimicry", "stealthy hops only; targets drawn from the 25 servers and the 40 hosts most "
                                "common in other users' work sets; no administrator escalation"]]
    table(doc, ["Scenario", "Change relative to base (SimConfig fields in src/run_job.py)"], rows, [1.4, 5.0],
          "Table S6.", "Simulator settings of the scope scenarios.", size=8)
    doc.save(out); print("saved", out)


if __name__ == "__main__":
    build(sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "out", "Supplementary_Material_anonymised.docx"))
