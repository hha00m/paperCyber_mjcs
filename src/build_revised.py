# -*- coding: utf-8 -*-
"""Build the anonymised revised manuscript (.docx) from prose_rev.py,
results/numbers_rev.json and results/tables_rev.json."""
import os, re, json, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Pt, Inches
import prose_rev as P
import refs_ieee as REFS
from docx_helpers import *

ROOT = os.path.abspath(os.path.join(HERE, ".."))
FIG = os.path.join(ROOT, "figures")
NUM = json.load(open(os.path.join(ROOT, "results", "numbers_rev.json")))
TAB = json.load(open(os.path.join(ROOT, "results", "tables_rev.json")))
SCOPE_TXT = json.load(open(os.path.join(ROOT, "results", "scope_text.json"))) \
    if os.path.exists(os.path.join(ROOT, "results", "scope_text.json")) else {}
USED = set()


def fill(text):
    for k, v in SCOPE_TXT.items():
        text = text.replace(k, v)
    def repl(m):
        k = m.group(1)
        if k not in NUM:
            raise KeyError(f"unknown token {{{k}}}")
        USED.add(k)
        return str(NUM[k])
    text = re.sub(r"(?<![_^])\{([a-zA-Z0-9_]+)\}", repl, text)
    text = text.replace("+-", "−").replace("--", "−")
    # typographic minus for signed numbers produced by format(+.3f)
    text = re.sub(r"(?<![\w.])-(\d)", "−\\1", text)
    return text


REFNUM = {}


def order_refs():
    texts = [P.ABSTRACT] + P.INTRO
    for d in (P.RELATED, P.METHOD, P.SETUP):
        for v in d.values():
            texts += v
    for v in P.RESULTS.values():
        texts += v if isinstance(v, list) else [v]
    texts += P.DISCUSSION + P.CONCLUSION
    texts = [fill(t) for t in texts]
    n = 1
    for t in texts:
        for grp in re.findall(r"\[([A-Za-z0-9 ,]+)\]", t):
            for k in [x.strip() for x in grp.split(",")]:
                if k in REFS.REFS and k not in REFNUM:
                    REFNUM[k] = n; n += 1
    missing = [k for k in REFS.REFS if k not in REFNUM]
    if missing:
        raise ValueError(f"uncited references: {missing}")


def cite(text):
    def r(m):
        keys = [k.strip() for k in m.group(1).split(",")]
        if not all(k in REFNUM for k in keys):
            return m.group(0)
        nums = sorted(REFNUM[k] for k in keys)
        return "[" + "], [".join(str(x) for x in nums) + "]"
    return re.sub(r"\[([A-Za-z0-9 ,]+)\]", r, text)


def T(text):
    return cite(fill(text))


def body(doc, text, **kw):
    return para(doc, T(text), **kw)


# ---------------- tables ----------------
def table1(doc):
    N = NUM
    rows = [["Base corpus (all synthetic; 5 independent seeds)", ""],
            ["Accounts / hosts / shared servers", "180 / 260 / 25"],
            ["Administrators / service accounts", "12 / 8"],
            ["Duration; train / test windows", "28 days; days 0–13 / days 14–27"],
            ["Host-to-host edges per seed", f"{N['corp_E_mean']} (range {N['corp_E_min']}–{N['corp_E_max']})"],
            ["Malicious edges per seed", f"{N['corp_mal_mean']} ({N['corp_mal_min']}–{N['corp_mal_max']}); {N['corp_malpct']}% of edges"],
            ["Malicious edges in test window", f"{N['corp_te_mal_mean']} ({N['corp_te_mal_min']}–{N['corp_te_mal_max']})"],
            ["Campaigns", f"8 per seed, 3 styles; {N['corp_te_camp_min']}–{N['corp_te_camp_max']} per seed in test window ({N['corp_te_camp_total']} total)"],
            ["Novel host pairs among benign test edges", f"{N['eb_novel_benign_pct_min']}–{N['eb_novel_benign_pct_max']}%"],
            ["Model and training (all TGN variants)", ""],
            ["Memory / identity / time-encoding dim.", "32 / 16 / 8"],
            ["Neighbours K; attention width; recency τ_{r}", "10; 32; 24 h"],
            ["Optimiser; learning rate; epochs", "Adam; 8×10^{−3}; 7"],
            ["Batch (events); gradient clip; negatives", "64; norm 5; uniform"],
            ["Hardware", "single CPU thread, NumPy implementation"]]
    table(doc, ["Property", "Value"], rows, [3.0, 3.45], "Table 1.",
          "Simulated corpus and model settings. Ranges are over the five seeds of the base enterprise.",
          size=8.5, group_rows={0, 9})


def table2(doc):
    rows = [list(r) for r in TAB["main"]]
    N = NUM
    rows.insert(1, ["   EdgeBank, every novel pair flagged", "—", "—", "—", "—",
                    f"{float(N['eb_nat_camp']):.2f}", N["eb_nat_fpd"], N["eb_nat_apd"]])
    # bold best among unsupervised rows (exclude supervised LR, index 3 after insert)
    unsup = [0, 2, 4, 5, 6]
    bold = set()
    for c in (1, 2, 3, 4, 5):
        vals = {}
        for r in unsup:
            try:
                vals[r] = float(rows[r][c].split(" ")[0])
            except ValueError:
                pass
        best = max(vals.values())
        bold |= {(r, c) for r, v in vals.items() if abs(v - best) < 1e-12}
    table(doc, ["Method", "AUROC", "AUPRC", "TPR at 1%", "TPR at 0.1%", "Camp. at 0.1%", "FP/day", "Alerts/day"],
          rows, [1.95, 0.78, 0.78, 0.55, 0.62, 0.68, 0.5, 0.62], "Table 2.",
          "Detection on the test window of the base enterprise, mean (± standard deviation for the ranking "
          "metrics) over 5 seeds. TPR, campaign detection (Camp.), false positives per day (FP/day) and alerts "
          "per day are read at a benign false-positive rate of 1% or 0.1% using the randomized tie rule of "
          "Eq. (11); alerts count true and false positives over the 14 test days. Per-seed thresholds, counts "
          "and campaigns are in Supplementary Table S1.",
          note=f"† Supervised reference trained on labelled training-window attacks; not comparable with the "
               f"label-free detectors. Bold: best label-free detector per column. The indented EdgeBank row is its "
               f"only non-randomized operating point, at a benign false-positive rate of {N['eb_nat_fpr']}% "
               f"(true-positive rate {N['eb_nat_tpr']}). Under the conservative rule, which never flags a tie "
               f"block that exceeds the budget, EdgeBank flags nothing at 0.1%.",
          bold_cells=bold, size=8)


def table3(doc):
    rows = [[fill(str(c)) for c in r] for r in TAB["ablation"]]
    table(doc, ["Variant", "AUPRC", "TPR at 0.1%", "Camp.", "ΔAUPRC vs full [95% CI] (seeds higher)",
                "Train (s)", "μs/edge", "Params", "State (KB)"],
          rows, [1.55, 0.62, 0.55, 0.45, 1.35, 0.45, 0.45, 0.5, 0.5], "Table 3.",
          "Component ablation and lightweight models on the base enterprise (5 paired seeds). Every variant is "
          "retrained from scratch except the zeroed-identity row, which reuses the trained full model. Δ is the "
          "mean paired difference from the full TGN. Cost columns: training time per enterprise (7 epochs), "
          "causal scoring time per edge, trained parameters and analytical streaming state for 260 hosts; "
          "single CPU thread.", size=7.5,
          note="TPR and Camp. at 0.1% benign false-positive rate. With five pairs the smallest attainable "
               "two-sided Wilcoxon p-value is 0.0625; intervals are paired t-intervals.")


def table4(doc):
    rows = []
    for r in TAB["scope"]:
        a = r["auprc"]
        dl, di = r["d_light"], r["d_idonly"]
        rows.append([r["disp"], f"{a['EdgeBank'][0]:.3f}", f"{a['IsoForest'][0]:.3f}", f"{a['full'][0]:.3f}",
                     f"{a['light'][0]:.3f}", f"{a['id_only'][0]:.3f}",
                     f"{dl['mean']:+.3f} [{dl['ci95'][0]:+.3f}, {dl['ci95'][1]:+.3f}] ({dl['wins']}/5)",
                     f"{di['mean']:+.3f} ({di['wins']}/5)"])
    rows = [[fill(c) for c in r] for r in rows]
    N = NUM
    rows.append([f"Pooled over {N['n_scope']} scenarios", "", "", "", "", "",
                 fill(f"{N['pool_idr_mean']} [{N['pool_idr_lo']}, {N['pool_idr_hi']}] ({N['pool_idr_wins']}/{N['pool_idr_n']})"),
                 fill(f"{N['pool_ido_mean']} ({N['pool_ido_wins']}/{N['pool_ido_n']})")])
    table(doc, ["Scenario", "EdgeBank", "IsoF.", "Full TGN", "ID+R", "ID-only",
                "Δ ID+R − full [95% CI] (seeds)", "Δ ID-only − full"],
          rows, [1.9, 0.62, 0.42, 0.52, 0.45, 0.52, 1.35, 0.65], "Table 4.",
          "Scope of the findings: AUPRC (mean of 5 seeds) when one property of the simulator is changed at a "
          "time, and paired differences from the full TGN. The pooled interval is a two-level bootstrap over "
          "scenarios and seeds. Supplementary Table S5 gives true-positive and campaign-detection rates at 0.1% "
          "and the supervised reference for every scenario.", size=7.5)


# ---------------- document ----------------
def build(out):
    # claims written as "in all of them" in the abstract / conclusions
    assert NUM["n_sc_ido_best"] == NUM["n_scope"], "abstract claim 'in all of them' no longer true"
    assert NUM["n_sc_tgneb_pos"] == NUM["n_scope"], "claim 'more precise than memorization in every scenario' false"
    order_refs()
    doc = new_doc(anonymous=True)
    line_numbers(doc); page_numbers(doc)
    p = doc.add_paragraph(); p.paragraph_format.space_after = Pt(6)
    add_rich(p, P.TITLE, 16, bold=True)
    para(doc, "Manuscript prepared for double-blind review: author names, affiliations and contact details "
              "appear only on the separate title page.", size=9, italic=True, indent=0, after=8)
    pab = doc.add_paragraph(); pab.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    add_rich(pab, "Abstract: ", 9.5, bold=True); add_rich(pab, fill(P.ABSTRACT), 9.5)
    pk = doc.add_paragraph(); add_rich(pk, "Keywords: ", 9.5, bold=True); add_rich(pk, P.KEYWORDS, 9.5)
    rule(doc)

    heading(doc, "1. Introduction")
    for t in P.INTRO:
        body(doc, t)
    heading(doc, "2. Related Work")
    for i, (k, ps) in enumerate(P.RELATED.items(), 1):
        heading(doc, f"2.{i}. {k}", 2)
        for t in ps:
            body(doc, t)
    heading(doc, "3. Method")
    for i, (k, ps) in enumerate(P.METHOD.items(), 1):
        heading(doc, f"3.{i}. {k}", 2)
        for j, t in enumerate(ps):
            body(doc, t)
            if k == "Problem formulation" and j == 0:
                image(doc, os.path.join(FIG, "fig1_architecture.png"), 6.3)
                caption(doc, "Figure 1.", "The temporal graph network for authentication-edge anomaly scoring. "
                        "Each host carries a GRU-updated memory and a learned identity embedding; temporal "
                        "attention over recent neighbours yields an embedding that the decoder turns into an edge "
                        "probability, whose complement is the anomaly score. Dashed red boxes mark the components "
                        "removed (GRU memory) or simplified (attention replaced by a time-decayed mean) in the "
                        "identity-and-recency (ID+R) model.")
            if k == "Time encoding and messages" and j == 0:
                equation(doc, os.path.join(FIG, "eq1.png"), 1); equation(doc, os.path.join(FIG, "eq2.png"), 2)
            if k == "Memory update and temporal embedding" and j == 0:
                equation(doc, os.path.join(FIG, "eq3.png"), 3)
            if k == "Memory update and temporal embedding" and j == 1:
                equation(doc, os.path.join(FIG, "eq4.png"), 4); equation(doc, os.path.join(FIG, "eq5.png"), 5)
            if k == "Scoring, training and inference" and j == 0:
                equation(doc, os.path.join(FIG, "eq6.png"), 6); equation(doc, os.path.join(FIG, "eq7.png"), 7)
            if k == "Scoring, training and inference" and j == 1:
                equation(doc, os.path.join(FIG, "eq8.png"), 8)
            if k == "Reduced variants" and j == 1:
                equation(doc, os.path.join(FIG, "eq9.png"), 9); equation(doc, os.path.join(FIG, "eq10.png"), 10)
    heading(doc, "4. Experimental Setup")
    for i, (k, ps) in enumerate(P.SETUP.items(), 1):
        heading(doc, f"4.{i}. {k}", 2)
        for j, t in enumerate(ps):
            body(doc, t)
            if k == "Simulated enterprise and threat model" and j == 1:
                table1(doc)
            if k == "Baselines, metrics and protocol" and j == 1:
                equation(doc, os.path.join(FIG, "eq11.png"), 11)
    heading(doc, "5. Results")
    for i, (k, ps) in enumerate(P.RESULTS.items(), 1):
        heading(doc, f"5.{i}. {k}", 2)
        ps = ps if isinstance(ps, list) else [ps]
        ps = sum([fill(t).split("\n\n") for t in ps], [])
        for j, t in enumerate(ps):
            body(doc, t)
            if k.startswith("Detection") and j == 0:
                table2(doc)
            if k.startswith("Detection") and j == 1:
                image(doc, os.path.join(FIG, "fig2_scores_pr.png"), 6.4)
                caption(doc, "Figure 2.", "Base enterprise, seed 0, test window. (a–c) Anomaly score of every edge "
                        "over time; dashed lines mark the 0.1%-FPR threshold. EdgeBank's scores (jittered for "
                        "visibility) are 0 or 1, so the threshold falls inside the block of novel pairs. "
                        "(d) Precision–recall curves. (e) ROC on a logarithmic false-positive axis; dotted lines "
                        "mark 0.1% and 1%. EdgeBank's curves in (d, e) are the expected curves with its tied scores "
                        "broken at random, consistent with Eq. (11).")
            if k.startswith("Ablation") and j == 0:
                table3(doc)
            if k.startswith("Ablation") and j == 2:
                image(doc, os.path.join(FIG, "fig3_paired_cost.png"), 6.4)
                caption(doc, "Figure 3.", "Full TGN against the identity-and-recency (ID+R) and identity-only "
                        "models on the base enterprise. (a, b) Each grey line is one seed (one enterprise); red "
                        "is the mean. (c) Training time and causal scoring time per edge relative to the full TGN.")
            if k.startswith("Scope") and j == 0:
                table4(doc)
                image(doc, os.path.join(FIG, "fig4_scope.png"), 6.4)
                caption(doc, "Figure 4.", "Scope scenarios. Left: AUPRC of the label-free detectors (mean of 5 "
                        "seeds). Right: paired difference from the full TGN with 95% t-intervals over 5 seeds; "
                        "points right of zero favour the lighter model.")
    heading(doc, "6. Discussion and Limitations")
    for t in P.DISCUSSION:
        body(doc, t)
    heading(doc, "7. Conclusions")
    for t in P.CONCLUSION:
        body(doc, t)
    heading(doc, "Data and Code Availability", 2)
    body(doc, P.DATA_AVAIL, indent=0)
    heading(doc, "Supplementary Material", 2)
    body(doc, "Supplementary Algorithm S1, Tables S1–S6 and Figure S1 (pseudo-code of the streaming procedure, per-seed operating points, reconciliation with the "
              "submitted version, deployable thresholds, per-seed ablation, full scope results, and scenario "
              "parameters) accompany this article.", indent=0)
    heading(doc, "References")
    for k, n in sorted(REFNUM.items(), key=lambda kv: kv[1]):
        p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.space_after = Pt(2); p.paragraph_format.left_indent = Inches(0.35)
        p.paragraph_format.first_line_indent = Inches(-0.35)
        add_rich(p, f"[{n}]\t", 8.5); add_rich(p, REFS.REFS[k], 8.5)
    doc.save(out)
    json.dump(sorted(USED), open(os.path.join(ROOT, "results", "tokens_used_manuscript.json"), "w"))
    print("saved", out, "refs", len(REFNUM))


if __name__ == "__main__":
    build(sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "out", "TGN_LateralMovement_revised_anonymised.docx"))
