# -*- coding: utf-8 -*-
import os, re, json, sys
sys.path.insert(0, os.path.dirname(__file__))
from PIL import Image
import docx
from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
import prose, refs as REFS

NUM = json.load(open("results/numbers.json"))
FIGDIR = "figures"

# ---------- number / marker substitution ----------
def fill_tokens(text):
    # protect $...$ math spans (which contain LaTeX braces) from token substitution
    maths = []
    def stash(m):
        maths.append(m.group(0)); return f"\x00{len(maths)-1}\x00"
    text = re.sub(r"\$[^$]*\$", stash, text)
    def repl(m):
        k = m.group(1)
        if k not in NUM:
            raise KeyError(f"unknown numeric token {{{k}}} (define in paper_numbers)")
        return str(NUM[k])
    text = re.sub(r"\{([a-zA-Z0-9_]+)\}", repl, text)
    text = re.sub(r"\x00(\d+)\x00", lambda m: maths[int(m.group(1))], text)
    return text

REFNUM = {}
def assign_refnums():
    order_text = [prose.ABSTRACT] + prose.INTRO
    for d in (prose.RELATED, prose.METHOD, prose.SETUP, prose.RESULTS):
        for v in d.values(): order_text += v
    order_text += prose.DISCUSSION + prose.CONCLUSION
    n = 1
    for para in order_text:
        for grp in re.findall(r"\[([A-Za-z0-9 ,]+)\]", para):
            for key in [k.strip() for k in grp.split(",")]:
                if key in REFS.REFS and key not in REFNUM:
                    REFNUM[key] = n; n += 1
    # any uncited but defined refs (shouldn't happen) appended
    for key in REFS.REFS:
        if key not in REFNUM:
            REFNUM[key] = n; n += 1

def sub_markers(text):
    text = fill_tokens(text)
    text = re.sub(r"\(FIG:(\d+)\)", lambda m: f"Figure {m.group(1)}", text)
    text = re.sub(r"\(TAB:(\d+)\)", lambda m: f"Table {m.group(1)}", text)
    text = re.sub(r"\(ALG:(\d+)\)", lambda m: f"Algorithm {m.group(1)}", text)
    text = re.sub(r"\(EQ:(\d+)\)", lambda m: f"({m.group(1)})", text)
    def refrepl(m):
        keys = [k.strip() for k in m.group(1).split(",")]
        if not all(k in REFNUM for k in keys):
            return m.group(0)
        return "[" + ", ".join(str(REFNUM[k]) for k in keys) + "]"
    text = re.sub(r"\[([A-Za-z0-9 ,]+)\]", refrepl, text)
    return text

# ---------- docx helpers ----------
def set_font(run, size=10, bold=False, italic=False, name="Times New Roman", color=None):
    run.font.size = Pt(size); run.font.bold = bold; run.font.italic = italic
    run.font.name = name
    r = run._element.rPr.rFonts; r.set(qn("w:eastAsia"), name)
    if color: run.font.color.rgb = color


SUP = {"0":"\u2070","1":"\u00b9","2":"\u00b2","3":"\u00b3","4":"\u2074","5":"\u2075",
       "6":"\u2076","7":"\u2077","8":"\u2078","9":"\u2079","-":"\u207b","+":"\u207a",
       "(":"\u207d",")":"\u207e","n":"\u207f","T":"\u1d40","K":"\u1d37","k":"\u1d4f",
       "i":"\u2071","d":"\u1d48"}
SUB = {"0":"\u2080","1":"\u2081","2":"\u2082","3":"\u2083","4":"\u2084","5":"\u2085",
       "6":"\u2086","7":"\u2087","8":"\u2088","9":"\u2089","-":"\u208b","+":"\u208a",
       "i":"\u1d62","j":"\u2c7c","s":"\u209b","h":"\u2095","k":"\u2096","n":"\u2099",
       "t":"\u209c","o":"\u2092","a":"\u2090","(":"\u208d",")":"\u208e"}
GREEK = {"\\eta":"\u03b7","\\phi":"\u03c6","\\tau":"\u03c4","\\alpha":"\u03b1",
         "\\sigma":"\u03c3","\\Delta":"\u0394","\\theta":"\u03b8","\\Theta":"\u0398",
         "\\rho":"\u03c1","\\varnothing":"\u2205"}

def _script(chars, table):
    out=""
    for c in chars:
        out += table.get(c, c)
    return out

def latex_inline(x):
    # replace \mathbb{R}, \mathcal{N} etc first
    x = x.replace("\\mathbb{R}","\u211d").replace("\\mathcal{N}","N")
    x = x.replace("\\mathbb{E}","\U0001d53c").replace("\\mathbb{1}","\U0001d7d9")
    for k,v in GREEK.items(): x = x.replace(k, v)
    x = x.replace("\\in"," \u2208 ").replace("\\cdot","\u00b7").replace("\\times","\u00d7")
    x = x.replace("\\Vert","\u2225").replace("\\top","\u22a4").replace("\\nabla","\u2207")
    x = x.replace("\\,"," ").replace("\\;"," ").replace("\\!","")
    x = x.replace("\\mathrm","").replace("\\big","").replace("\\Big","").replace("\\left","").replace("\\right","")
    # ^{...} and _{...}
    import re as _re
    x = _re.sub(r"\^\{([^}]*)\}", lambda m: _script(m.group(1), SUP), x)
    x = _re.sub(r"_\{([^}]*)\}", lambda m: _script(m.group(1), SUB), x)
    x = _re.sub(r"\^([\w\-+])", lambda m: _script(m.group(1), SUP), x)
    x = _re.sub(r"_(\w)", lambda m: _script(m.group(1), SUB), x)
    x = x.replace("{","").replace("}","")
    return x


def body_para(doc, text, size=10, align=WD_ALIGN_PARAGRAPH.JUSTIFY, first_indent=0.2,
              space_after=6, bold=False, italic=False):
    p = doc.add_paragraph(); p.alignment = align
    pf = p.paragraph_format; pf.space_after = Pt(space_after); pf.space_before = Pt(0)
    pf.line_spacing = 1.15
    if first_indent: pf.first_line_indent = Inches(first_indent)
    # allow simple inline math markers already substituted; render $..$ stripped
    text = re.sub(r"\$([^$]*)\$", lambda m: latex_inline(m.group(1)), text)
    run = p.add_run(text); set_font(run, size, bold=bold, italic=italic)
    return p

def heading(doc, text, level=1):
    p = doc.add_paragraph(); pf = p.paragraph_format
    pf.space_before = Pt(12 if level == 1 else 8); pf.space_after = Pt(4)
    run = p.add_run(text); set_font(run, 12 if level == 1 else 11, bold=True)
    return p

def add_image_scaled(doc, path, max_w_in=6.5, align=WD_ALIGN_PARAGRAPH.CENTER, target_w=None):
    im = Image.open(path); w, h = im.size
    dpi = im.info.get("dpi", (300, 300))[0] or 300
    w_in = target_w if target_w else min(max_w_in, w / dpi)
    p = doc.add_paragraph(); p.alignment = align
    p.paragraph_format.space_before = Pt(4); p.paragraph_format.space_after = Pt(2)
    r = p.add_run(); r.add_picture(path, width=Inches(w_in))
    return p

def caption(doc, text, above=False):
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(8 if not above else 3)
    p.paragraph_format.space_before = Pt(3 if not above else 6)
    # bold the label "Figure N." / "Table N."
    m = re.match(r"(Figure \d+\.|Table \d+\.|Algorithm \d+\.)(.*)", text, re.S)
    if m:
        r1 = p.add_run(m.group(1)); set_font(r1, 9, bold=True)
        r2 = p.add_run(m.group(2)); set_font(r2, 9)
    else:
        set_font(p.add_run(text), 9)
    return p

def set_cell_border(cell, **kw):
    tc = cell._tc; tcPr = tc.get_or_add_tcPr()
    borders = OxmlElement("w:tcBorders")
    for edge in ("top", "bottom", "left", "right"):
        val = kw.get(edge)
        e = OxmlElement(f"w:{edge}")
        if val is None:
            e.set(qn("w:val"), "nil")
        else:
            e.set(qn("w:val"), "single"); e.set(qn("w:sz"), str(val))
            e.set(qn("w:space"), "0"); e.set(qn("w:color"), "000000")
        borders.append(e)
    tcPr.append(borders)

def booktabs_table(doc, headers, rows, col_w, caption_text, bold_best_cols=None,
                   note=None, fontsize=9):
    caption(doc, caption_text, above=True)
    t = doc.add_table(rows=1, cols=len(headers)); t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    for c, w in enumerate(col_w):
        t.columns[c].width = Inches(w)
    hdr = t.rows[0].cells
    for c, htext in enumerate(headers):
        hdr[c].width = Inches(col_w[c])
        p = hdr[c].paragraphs[0]; p.alignment = WD_ALIGN_PARAGRAPH.CENTER if c else WD_ALIGN_PARAGRAPH.LEFT
        set_font(p.add_run(htext), fontsize, bold=True)
        set_cell_border(hdr[c], top=8, bottom=4)
    bold_best_cols = bold_best_cols or {}
    for ri, row in enumerate(rows):
        cells = t.add_row().cells
        last = ri == len(rows) - 1
        for c, val in enumerate(row):
            cells[c].width = Inches(col_w[c])
            p = cells[c].paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER if c else WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.space_after = Pt(1); p.paragraph_format.space_before = Pt(1)
            is_best = (c in bold_best_cols and ri in bold_best_cols[c])
            set_font(p.add_run(str(val)), fontsize, bold=is_best)
            set_cell_border(cells[c], bottom=8 if last else None)
    if note:
        cp = doc.add_paragraph(); cp.alignment = WD_ALIGN_PARAGRAPH.LEFT
        cp.paragraph_format.space_before = Pt(2)
        set_font(cp.add_run(note), 8, italic=True)

def equation_row(doc, img, number):
    """borderless 2-col table: centered equation image | right-aligned (n)."""
    t = doc.add_table(rows=1, cols=2); t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    t.columns[0].width = Inches(5.8); t.columns[1].width = Inches(0.6)
    c0, c1 = t.rows[0].cells
    c0.width = Inches(5.8); c1.width = Inches(0.6)
    im = Image.open(img); w, h = im.size
    w_in = min(5.3, w / 600.0)   # rendered at 600 dpi
    p0 = c0.paragraphs[0]; p0.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p0.add_run().add_picture(img, width=Inches(w_in))
    p1 = c1.paragraphs[0]; p1.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    p1.paragraph_format.space_before = Pt(6)
    set_font(p1.add_run(f"({number})"), 10)
    for c in (c0, c1):
        set_cell_border(c, top=None, bottom=None, left=None, right=None)

def two_col_section(doc):
    """switch body to two columns (MDPI style) for the main content."""
    sect = doc.sections[0]
    cols = sect._sectPr.xpath("./w:cols")[0]
    cols.set(qn("w:num"), "1")   # keep single col for readability of wide tables

def main_results_table(doc):
    S = json.load(open("results/results.json"))["summary"]
    order = ["EdgeBank", "IsoForest", "LogReg-sup", "TGN (ours)"]
    disp = {"EdgeBank": "EdgeBank [memorization]", "IsoForest": "Isolation Forest",
            "LogReg-sup": "Logistic Reg. (sup.)\u2020", "TGN (ours)": "TGN (this work)"}
    headers = ["Method", "AUROC", "AUPRC", "TPR@1%", "TPR@0.1%", "P@50", "Camp.", "Alerts/day"]
    rows = []
    def cell(m, k, pm=True):
        v = m[k]
        return f"{v[0]:.3f}±{v[1]:.3f}" if pm else f"{v[0]:.2f}"
    for name in order:
        m = S[name]
        rows.append([disp[name], cell(m, "auroc"), cell(m, "auprc"),
                     f"{m['tpr_at_1'][0]:.3f}", f"{m['tpr_at_01'][0]:.3f}",
                     f"{m['prec_at_50'][0]:.3f}", f"{m['campaign_det'][0]:.2f}",
                     f"{m['alerts_per_day'][0]:.1f}"])
    # bold best per column (AUPRC, TPR cols higher better; Alerts lower better)
    # bold best only among the UNSUPERVISED detectors (exclude supervised LogReg)
    unsup_idx = [i for i, n in enumerate(order) if n != "LogReg-sup"]
    best = {}
    metric_keys = {1: "auroc", 2: "auprc", 3: "tpr_at_1", 4: "tpr_at_01", 5: "prec_at_50", 6: "campaign_det"}
    for c, mk in metric_keys.items():
        vals = {i: S[order[i]][mk][0] for i in unsup_idx}
        best[c] = {max(vals, key=vals.get)}
    col_w = [1.75, 1.02, 1.06, 0.62, 0.66, 0.5, 0.5, 0.62]
    booktabs_table(doc, headers, rows, col_w,
        "Table 3. Detection performance on the test window, mean ± standard deviation over "
        f"{NUM['n_seeds']} seeds. Best value per column in bold. P@50 is precision among the 50 "
        "highest-scored edges; Camp. is the fraction of test-window campaigns detected at a "
        "0.1% false-positive threshold. Higher is better except Alerts/day.",
        bold_best_cols=best, fontsize=8.5,
        note="\u2020 Supervised reference: trains on the labelled training-window attacks that the "
             "other detectors never see; not directly comparable. Best value among the unsupervised "
             "detectors in bold.")

def ablation_table(doc):
    S = json.load(open("results/results.json"))["summary"]
    order = ["TGN (ours)", "TGN mean-pool", "TGN w/o attention", "TGN w/o memory", "TGN w/o node-id"]
    disp = {"TGN (ours)": "Full TGN", "TGN mean-pool": "  − attention → mean-pool",
            "TGN w/o attention": "  − attention module", "TGN w/o memory": "  − GRU memory",
            "TGN w/o node-id": "  − node identity"}
    headers = ["Variant", "AUROC", "AUPRC", "TPR@1%", "TPR@0.1%", "P@50", "Camp."]
    rows = []
    for name in order:
        if name not in S: continue
        m = S[name]
        rows.append([disp[name], f"{m['auroc'][0]:.3f}", f"{m['auprc'][0]:.3f}±{m['auprc'][1]:.3f}",
                     f"{m['tpr_at_1'][0]:.3f}", f"{m['tpr_at_01'][0]:.3f}",
                     f"{m['prec_at_50'][0]:.3f}", f"{m['campaign_det'][0]:.2f}"])
    col_w = [2.05, 0.72, 1.12, 0.66, 0.74, 0.52, 0.5]
    booktabs_table(doc, headers, rows, col_w,
        "Table 4. Component ablation of the temporal graph network, mean ± std over "
        f"{NUM['n_seeds']} seeds. Removing node identity collapses detection to chance; removing "
        "attention or memory, or replacing attention with a time-decayed mean, does not degrade it.",
        fontsize=8.5)

def dataset_table(doc):
    headers = ["Property", "Value"]
    rows = [
        ["Accounts / hosts", f"{NUM['n_users']} / {NUM['n_hosts']}"],
        ["Duration (days)", f"{NUM['n_days']}"],
        ["Authentication edges (host→host)", f"{NUM['n_events']:,}"],
        ["Injected campaigns", f"{NUM['n_campaigns']} (3 movement styles)"],
        ["Malicious edges", f"{NUM['n_mal']} ({NUM['mal_pct']}% of edges)"],
        ["Train window", f"days 0–{NUM['split_day']-1}, {NUM['train_edges']:,} edges (unlabelled)"],
        ["Test window", f"days {NUM['split_day']}–{NUM['n_days']-1}, {NUM['test_edges']:,} edges, {NUM['test_mal']} malicious"],
        ["Benign hard negatives", "onboarding, admin sweeps, shared-server access"],
        ["Random seeds", f"{NUM['n_seeds']} (independent enterprises)"],
    ]
    booktabs_table(doc, headers, rows, [3.4, 3.3],
        "Table 1. Simulated authentication corpus. All data are synthetic and released with the code.",
        fontsize=9)

def hyperparam_table(doc):
    headers = ["Hyperparameter", "Value", "Hyperparameter", "Value"]
    rows = [
        ["Memory dim d_s", "32", "Neighbours K", "10"],
        ["Identity dim d_η", "16", "Attention hidden d_h", "32"],
        ["Time-encoding dim", "8", "Optimizer", "Adam"],
        ["Learning rate", "8×10⁻³", "Epochs", f"{NUM['epochs']}"],
        ["Batch (events)", "64", "Grad clip (norm)", "5"],
        ["Negative sampling", "uniform", "Hardware", "1 CPU core"],
    ]
    booktabs_table(doc, headers, rows, [1.9, 1.4, 1.9, 1.4],
        "Table 2. Model and training hyperparameters.", fontsize=9)

def build():
    assign_refnums()
    doc = Document()
    sec = doc.sections[0]
    sec.page_width = Inches(8.5); sec.page_height = Inches(11)
    sec.left_margin = sec.right_margin = Inches(0.85)
    sec.top_margin = sec.bottom_margin = Inches(0.9)
    st = doc.styles["Normal"]; st.font.name = "Times New Roman"; st.font.size = Pt(10)

    # Title
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.space_after = Pt(4)
    set_font(p.add_run(prose.TITLE), 17, bold=True)
    # article-type / author placeholder
    pa = doc.add_paragraph(); pa.paragraph_format.space_after = Pt(2)
    set_font(pa.add_run("Article"), 10, italic=True, color=RGBColor(0x88, 0x88, 0x88))
    pau = doc.add_paragraph()
    set_font(pau.add_run("Author Name 1"), 11, bold=True)
    set_font(pau.add_run(" [author block, affiliations, ORCID and CRediT to be completed]"), 9, italic=True, color=RGBColor(0x88,0x88,0x88))
    # Abstract
    pab = doc.add_paragraph(); pab.paragraph_format.space_before = Pt(8)
    set_font(pab.add_run("Abstract: "), 9.5, bold=True)
    set_font(pab.add_run(sub_markers(prose.ABSTRACT)), 9.5)
    pab.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    pk = doc.add_paragraph()
    set_font(pk.add_run("Keywords: "), 9.5, bold=True)
    set_font(pk.add_run(prose.KEYWORDS), 9.5)

    # rule
    hr = doc.add_paragraph(); hr.paragraph_format.space_after = Pt(6)
    pPr = hr._p.get_or_add_pPr(); pbdr = OxmlElement("w:pBdr")
    bot = OxmlElement("w:bottom"); bot.set(qn("w:val"), "single"); bot.set(qn("w:sz"), "6")
    bot.set(qn("w:space"), "1"); bot.set(qn("w:color"), "999999"); pbdr.append(bot); pPr.append(pbdr)

    # 1 Introduction
    heading(doc, "1. Introduction")
    for para in prose.INTRO:
        body_para(doc, sub_markers(para))

    # 2 Related Work
    heading(doc, "2. Related Work")
    for i, (theme, paras) in enumerate(prose.RELATED.items(), 1):
        heading(doc, f"2.{i}. {theme}", level=2)
        for para in paras: body_para(doc, sub_markers(para))

    # 3 Method
    heading(doc, "3. Proposed Method")
    mkeys = list(prose.METHOD.keys())
    for i, theme in enumerate(mkeys, 1):
        heading(doc, f"3.{i}. {theme}", level=2)
        paras = prose.METHOD[theme]
        for j, para in enumerate(paras):
            body_para(doc, sub_markers(para))
            # place floats
            if theme == "Problem formulation" and j == 0:
                add_image_scaled(doc, f"{FIGDIR}/fig1_architecture.png", target_w=6.4)
                caption(doc, "Figure 1. The temporal graph network for authentication-edge anomaly "
                        "scoring. Each host carries a GRU-updated memory and a learned identity "
                        "embedding; temporal attention over recent neighbours yields an embedding "
                        "that the decoder turns into an edge probability, whose complement is the "
                        "anomaly score.")
            if theme == "Time encoding and messages" and j == 1:
                equation_row(doc, f"{FIGDIR}/eq1.png", 1)
                equation_row(doc, f"{FIGDIR}/eq2.png", 2)
            if theme == "Memory update and temporal embedding" and j == 0:
                equation_row(doc, f"{FIGDIR}/eq3.png", 3)
            if theme == "Memory update and temporal embedding" and j == 1:
                equation_row(doc, f"{FIGDIR}/eq4.png", 4)
                equation_row(doc, f"{FIGDIR}/eq5.png", 5)
            if theme == "Scoring, training and inference" and j == 0:
                equation_row(doc, f"{FIGDIR}/eq6.png", 6)
                equation_row(doc, f"{FIGDIR}/eq7.png", 7)
            if theme == "Scoring, training and inference" and j == 1:
                equation_row(doc, f"{FIGDIR}/eq8.png", 8)
                add_image_scaled(doc, f"{FIGDIR}/algo1.png", target_w=6.2)
                caption(doc, "Algorithm 1. Streaming training and anomaly scoring. Memory is applied "
                        "from strictly earlier events, so each edge is scored before its own update.")

    # 4 Experimental Setup
    heading(doc, "4. Experimental Setup")
    skeys = list(prose.SETUP.keys())
    for i, theme in enumerate(skeys, 1):
        heading(doc, f"4.{i}. {theme}", level=2)
        paras = prose.SETUP[theme]
        for j, para in enumerate(paras):
            body_para(doc, sub_markers(para))
            if theme == "Simulated enterprise and threat model" and j == 1:
                dataset_table(doc)
            if theme == "Baselines, metrics and protocol" and j == 3:
                hyperparam_table(doc)

    # 5 Results
    heading(doc, "5. Results and Discussion")
    rkeys = list(prose.RESULTS.keys())
    for i, theme in enumerate(rkeys, 1):
        heading(doc, f"5.{i}. {theme}", level=2)
        paras = prose.RESULTS[theme]
        for j, para in enumerate(paras):
            body_para(doc, sub_markers(para))
            if theme == "Detection quality and the cost of alerts" and j == 0:
                main_results_table(doc)
                add_image_scaled(doc, f"{FIGDIR}/fig2_score_time.png", target_w=6.4)
                caption(doc, "Figure 2. Anomaly scores over the test window for one enterprise "
                        "(seed 0). EdgeBank (left) assigns the maximum score to all novel edges, "
                        "benign and malicious alike; the TGN (right) suppresses benign novelty and "
                        "isolates the campaign edges (red triangles).")
            if theme == "Detection quality and the cost of alerts" and j == 1:
                add_image_scaled(doc, f"{FIGDIR}/fig3_pr.png", target_w=3.2)
                caption(doc, "Figure 3. Precision–recall curves (seed 0).")
                add_image_scaled(doc, f"{FIGDIR}/fig4_roc.png", target_w=3.2)
                caption(doc, "Figure 4. ROC at low false-positive rates (log axis, seed 0).")
                add_image_scaled(doc, f"{FIGDIR}/fig5_auprc_alerts.png", target_w=6.4)
                caption(doc, "Figure 5. AUPRC (bars, mean ± std) and daily alert volume (line) "
                        "across all methods.")
            if theme == "Ablation: which parts of the TGN matter" and j == 0:
                ablation_table(doc)
                add_image_scaled(doc, f"{FIGDIR}/fig6_ablation.png", target_w=3.4)
                caption(doc, "Figure 6. Ablation: TPR@1%FPR and AUPRC for the full model and four "
                        "reduced variants (mean ± std).")

    # 6 Conclusion / limitations merged into discussion + conclusion
    heading(doc, "6. Limitations and Discussion")
    for para in prose.DISCUSSION:
        body_para(doc, sub_markers(para))
    heading(doc, "7. Conclusions")
    for para in prose.CONCLUSION:
        body_para(doc, sub_markers(para))

    # back matter
    heading(doc, "Data and Code Availability", level=2)
    body_para(doc, "The simulator, the NumPy implementation of the model and all baselines, the "
              "evaluation harness, per-seed results and the figure-generation scripts are released at "
              "[repository URL / Zenodo DOI to be inserted]. A loader for the LANL 2015 authentication "
              "corpus is included so the comparison can be reproduced on real logs.", first_indent=0)

    # References
    heading(doc, "References")
    inv = sorted(REFNUM.items(), key=lambda kv: kv[1])
    for key, n in inv:
        p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.space_after = Pt(3); p.paragraph_format.left_indent = Inches(0.3)
        p.paragraph_format.first_line_indent = Inches(-0.3)
        set_font(p.add_run(f"{n}. "), 9, bold=False)
        set_font(p.add_run(REFS.REFS[key]), 9)

    out = "TGN_LateralMovement_manuscript.docx"
    doc.save(out)
    print("saved", out, "| refs", len(REFNUM))

if __name__ == "__main__":
    build()
