# -*- coding: utf-8 -*-
"""Point-by-point response to the editorial assessment."""
import os, sys, json
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx_helpers import *
from build_revised import fill, NUM, TAB, P, SCOPE_TXT

ROOT = os.path.abspath(os.path.join(HERE, ".."))
RESP = json.load(open(os.path.join(ROOT, "results", "response_text.json"))) \
    if os.path.exists(os.path.join(ROOT, "results", "response_text.json")) else {}
GREY = RGBColor(0x40, 0x40, 0x40)

EDITOR = [
 "Reconcile the alert metrics. Table 3 reports EdgeBank performance at a 0.1% false-positive threshold alongside 45.6 alerts per day. Explain whether these results use the same threshold, define whether alerts per day includes true alerts, and provide per-seed thresholds, true-positive counts, false-positive counts, and campaign detection results. State how tied EdgeBank scores were handled.",
 "Evaluate the recommended lightweight model directly. The ablations remove attention and GRU memory separately. Test the proposed identity-and-recency model with both components removed, and compare its detection performance, inference time, and resource use with the full TGN. Report paired results across the five seeds and moderate claims of equivalence where the evidence is inconclusive.",
 "Clarify the scope of the findings. The evaluation uses synthetic data from one simulator. Test whether the conclusions hold under different host populations, onboarding rates, traffic patterns, and attack behaviours. Keep any practical recommendation within the conditions supported by the experiments.",
 "Correct the submission files. Remove your name, affiliation, and email from the manuscript intended for double-blind review. Reconcile the 30-day description in the submission abstract with the 28-day experiment reported in the manuscript. Consolidate the four tables and six figures to meet the journal's combined limit, or move supporting items to supplementary material.",
]


def comment(doc, n, text):
    p = doc.add_paragraph(); p.paragraph_format.space_before = Pt(10); p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.left_indent = Inches(0.25)
    add_rich(p, f"Editor's point {n}. ", 10, bold=True, color=GREY)
    add_rich(p, text, 10, italic=True, color=GREY)


def resp(doc, text):
    for t in fill(text).split("\n\n"):
        para(doc, t, size=10, indent=0, after=5)


def bullet(doc, text):
    p = para(doc, "•  " + fill(text), size=10, indent=-0.2, left=0.4, after=3)
    return p


def build(out):
    N = NUM
    doc = new_doc(anonymous=True); page_numbers(doc)
    p = doc.add_paragraph(); add_rich(p, "Response to the Editorial Assessment", 15, bold=True)
    para(doc, f"Manuscript ID: [insert manuscript ID] — “{P.TITLE}” — Mesopotamian Journal of CyberSecurity "
              "(revised version submitted under the current manuscript record)", size=10, italic=True, indent=0, after=10)
    para(doc, "Dear Editor,", size=10, indent=0)
    resp(doc, RESP.get("OPENING", "[opening]"))
    heading(doc, "Summary of changes", 2)
    for b in RESP.get("SUMMARY", []):
        bullet(doc, b)

    for i, txt in enumerate(EDITOR, 1):
        heading(doc, f"Point {i}", 2)
        comment(doc, i, txt)
        resp(doc, RESP.get(f"P{i}", "[response]"))
        if i == 1:
            rows = []
            for r in TAB["legacy_eb"]:
                rows.append([str(r["seed"]), f"{r['sub_reported']:.2f}", f"{r['alerts']:.0f} ({r['tp']:.0f} TP + {r['fp']:.0f} FP)",
                             f"{100*r['fpr']:.1f}", f"{r['true_apd']:.1f}", f"{r['rand_tpr']:.3f}"])
            table(doc, ["Seed", "Submitted alerts/day", "Flagged test edges", "Realised FPR %",
                        "Alerts per test day", "TPR at a true 0.1%"], rows,
                  [0.45, 0.95, 1.6, 0.85, 0.95, 0.95], "Table R1.",
                  "What the submitted EdgeBank figures measured (submitted corpus, regenerated bit-for-bit).",
                  size=8.5)
            resp(doc, RESP.get("P1b", ""))
            rows = []
            for r in TAB["main"]:
                rows.append([r[0], r[2], r[4], r[5], r[6], r[7]])
            rows.insert(1, ["   EdgeBank, every novel pair flagged", "—", N["eb_nat_tpr"],
                            f"{float(N['eb_nat_camp']):.2f}", N["eb_nat_fpd"], N["eb_nat_apd"]])
            table(doc, ["Method", "AUPRC", "TPR@0.1%", "Camp.@0.1%", "FP/day", "Alerts/day"], rows,
                  [2.2, 1.0, 0.75, 0.8, 0.6, 0.75], "Table R2.",
                  "Corrected base results (same as manuscript Table 2), mean over 5 seeds; alerts include true "
                  "and false positives.", size=8.5)
        if i == 2:
            rows = [list(r[:5]) + [r[5], r[6], r[7]] for r in TAB["ablation"]]  # minus signs fixed below
            rows = [[fill(c) for c in r] for r in rows]
            table(doc, ["Variant", "AUPRC", "TPR@0.1%", "Camp.", "Δ AUPRC [95% CI] (seeds higher)",
                        "Train (s)", "μs/edge", "Params"], rows,
                  [1.9, 0.75, 0.55, 0.45, 1.5, 0.5, 0.5, 0.55], "Table R3.",
                  "Ablation and lightweight models (manuscript Table 3).", size=7.8)
            resp(doc, RESP.get("P2b", ""))
        if i == 3:
            rows = []
            for r in TAB["scope"]:
                dl = r["d_light"]; a = r["auprc"]
                rows.append([r["disp"], f"{a['EdgeBank'][0]:.3f}", f"{a['full'][0]:.3f}", f"{a['light'][0]:.3f}",
                             f"{a['id_only'][0]:.3f}", fill(f"{dl['mean']:+.3f} ({dl['wins']}/5)")])
            table(doc, ["Scenario", "EdgeBank", "Full TGN", "ID+R", "ID-only", "Δ ID+R − full"], rows,
                  [2.6, 0.7, 0.7, 0.6, 0.65, 0.95], "Table R4.", "Scope scenarios, AUPRC (manuscript Table 4).",
                  size=8)
            resp(doc, RESP.get("P3b", ""))
    heading(doc, "Reproduction materials", 2)
    resp(doc, RESP.get("REPRO", ""))
    heading(doc, "Revised abstract for the submission system", 2)
    para(doc, "Please replace the abstract in the online record with the following (it describes the 28-day "
              "experiment):", size=10, indent=0)
    para(doc, fill(P.ABSTRACT), size=9.5, indent=0, left=0.3)
    resp(doc, RESP.get("CLOSING", ""))
    doc.save(out); print("saved", out)


if __name__ == "__main__":
    build(sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "out", "Response_to_Editor.docx"))
