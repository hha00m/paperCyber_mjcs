# -*- coding: utf-8 -*-
"""python-docx helpers shared by the manuscript, supplement, title page and
response-letter builders. Inline markup in text: *italic*, **bold**,
_{subscript}, ^{superscript}."""
import re
from PIL import Image
from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

FONT = "Times New Roman"


def new_doc(anonymous=True):
    doc = Document()
    sec = doc.sections[0]
    sec.page_width = Inches(8.27); sec.page_height = Inches(11.69)   # A4
    sec.left_margin = sec.right_margin = Inches(0.9)
    sec.top_margin = sec.bottom_margin = Inches(0.9)
    st = doc.styles["Normal"]; st.font.name = FONT; st.font.size = Pt(10)
    st.element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
    cp = doc.core_properties
    import datetime as _dt
    now = _dt.datetime.now(_dt.timezone.utc).replace(tzinfo=None, microsecond=0)
    cp.created = now; cp.modified = now; cp.revision = 1; cp.title = ""
    if anonymous:
        cp.author = ""; cp.last_modified_by = ""; cp.comments = ""; cp.keywords = ""
        cp.subject = ""; cp.category = ""
    return doc


def set_font(run, size=10, bold=False, italic=False, color=None, name=FONT):
    run.font.size = Pt(size); run.font.bold = bold; run.font.italic = italic
    run.font.name = name
    run._element.get_or_add_rPr()
    run._element.rPr.rFonts.set(qn("w:eastAsia"), name)
    if color is not None:
        run.font.color.rgb = color


TOK = re.compile(r"(\*\*[^*]+\*\*|\*[^*]+\*|_\{[^}]*\}|\^\{[^}]*\})")


def add_rich(p, text, size=10, bold=False, italic=False, color=None):
    for part in TOK.split(text):
        if not part:
            continue
        b, it, sub, sup = bold, italic, False, False
        if part.startswith("**"):
            part = part[2:-2]; b = True
        elif part.startswith("*"):
            part = part[1:-1]; it = not italic
        elif part.startswith("_{"):
            part = part[2:-1]; sub = True
        elif part.startswith("^{"):
            part = part[2:-1]; sup = True
        r = p.add_run(part); set_font(r, size, b, it, color)
        if sub:
            r.font.subscript = True
        if sup:
            r.font.superscript = True
    return p


def para(doc, text, size=10, align=WD_ALIGN_PARAGRAPH.JUSTIFY, indent=0.25, after=6,
         before=0, bold=False, italic=False, spacing=1.15, left=0.0, color=None):
    p = doc.add_paragraph(); p.alignment = align
    pf = p.paragraph_format; pf.space_after = Pt(after); pf.space_before = Pt(before)
    pf.line_spacing = spacing
    if indent:
        pf.first_line_indent = Inches(indent)
    if left:
        pf.left_indent = Inches(left)
    add_rich(p, text, size, bold, italic, color)
    return p


def heading(doc, text, level=1):
    p = doc.add_paragraph(); pf = p.paragraph_format
    pf.space_before = Pt(12 if level == 1 else 8); pf.space_after = Pt(4)
    pf.keep_with_next = True
    add_rich(p, text, 12 if level == 1 else 10.5, bold=True, italic=(level == 3))
    return p


def image(doc, path, width):
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(4); p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.keep_with_next = True
    p.add_run().add_picture(path, width=Inches(width))
    return p


def caption(doc, label, text, above=False):
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.space_after = Pt(3 if above else 9)
    p.paragraph_format.space_before = Pt(6 if above else 2)
    if above:
        p.paragraph_format.keep_with_next = True
    r = p.add_run(label + " "); set_font(r, 9, bold=True)
    add_rich(p, text, 9)
    return p


def _borders(cell, top=None, bottom=None):
    tcPr = cell._tc.get_or_add_tcPr()
    b = OxmlElement("w:tcBorders")
    for edge, val in (("top", top), ("bottom", bottom), ("left", None), ("right", None)):
        e = OxmlElement(f"w:{edge}")
        if val is None:
            e.set(qn("w:val"), "nil")
        else:
            e.set(qn("w:val"), "single"); e.set(qn("w:sz"), str(val))
            e.set(qn("w:space"), "0"); e.set(qn("w:color"), "000000")
        b.append(e)
    tcPr.append(b)


def table(doc, headers, rows, widths, label, cap, note=None, size=8.5, bold_cells=None,
          group_rows=None, align_first_left=True):
    """Booktabs-style table. bold_cells: set of (r, c). group_rows: row indices that
    are section headers spanning the table (rendered italic, merged)."""
    caption(doc, label, cap, above=True)
    t = doc.add_table(rows=1, cols=len(headers)); t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    bold_cells = bold_cells or set(); group_rows = group_rows or set()
    for c, w in enumerate(widths):
        t.columns[c].width = Inches(w)
    for c, h in enumerate(headers):
        cell = t.rows[0].cells[c]; cell.width = Inches(widths[c])
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT if (c == 0 and align_first_left) else WD_ALIGN_PARAGRAPH.CENTER
        add_rich(p, h, size, bold=True)
        _borders(cell, top=10, bottom=5)
    for ri, row in enumerate(rows):
        cells = t.add_row().cells
        last = ri == len(rows) - 1
        if ri in group_rows:
            m = cells[0].merge(cells[-1])
            p = m.paragraphs[0]; add_rich(p, row[0], size, italic=True)
            p.paragraph_format.space_before = Pt(2)
            _borders(m, top=3, bottom=10 if last else None)
            continue
        for c, val in enumerate(row):
            cells[c].width = Inches(widths[c])
            p = cells[c].paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT if (c == 0 and align_first_left) else WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_after = Pt(1); p.paragraph_format.space_before = Pt(1)
            add_rich(p, str(val), size, bold=(ri, c) in bold_cells)
            _borders(cells[c], bottom=10 if last else None)
    # keep the whole table on one page where possible
    for ri, row in enumerate(t.rows):
        if ri < len(t.rows) - 1:
            for c in row.cells:
                for p in c.paragraphs:
                    p.paragraph_format.keep_with_next = True
    for row in t.rows:
        trPr = row._tr.get_or_add_trPr()
        cs = OxmlElement("w:cantSplit"); trPr.append(cs)
    if note:
        p = doc.add_paragraph(); p.paragraph_format.space_before = Pt(2)
        p.paragraph_format.space_after = Pt(9); p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        add_rich(p, note, 8, italic=False)
    else:
        doc.add_paragraph().paragraph_format.space_after = Pt(4)
    return t


def equation(doc, img, number, max_w=5.6):
    t = doc.add_table(rows=1, cols=2); t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    t.columns[0].width = Inches(5.9); t.columns[1].width = Inches(0.55)
    c0, c1 = t.rows[0].cells
    c0.width = Inches(5.9); c1.width = Inches(0.55)
    w, h = Image.open(img).size
    p0 = c0.paragraphs[0]; p0.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p0.add_run().add_picture(img, width=Inches(min(max_w, w / 600.0)))
    p1 = c1.paragraphs[0]; p1.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    p1.paragraph_format.space_before = Pt(4)
    set_font(p1.add_run(f"({number})"), 10)
    for c in (c0, c1):
        _borders(c)


def rule(doc):
    p = doc.add_paragraph(); p.paragraph_format.space_after = Pt(6)
    pPr = p._p.get_or_add_pPr(); pb = OxmlElement("w:pBdr")
    bt = OxmlElement("w:bottom"); bt.set(qn("w:val"), "single"); bt.set(qn("w:sz"), "6")
    bt.set(qn("w:space"), "1"); bt.set(qn("w:color"), "999999"); pb.append(bt); pPr.append(pb)


def page_numbers(doc):
    sec = doc.sections[0]
    p = sec.footer.paragraphs[0]; p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run()
    for tag, text in (("begin", None), (None, "PAGE"), ("end", None)):
        if tag:
            fc = OxmlElement("w:fldChar"); fc.set(qn("w:fldCharType"), tag); r._r.append(fc)
        else:
            it = OxmlElement("w:instrText"); it.set(qn("xml:space"), "preserve"); it.text = text
            r._r.append(it)
    set_font(r, 9)


def line_numbers(doc):
    sectPr = doc.sections[0]._sectPr
    ln = OxmlElement("w:lnNumType"); ln.set(qn("w:countBy"), "1"); ln.set(qn("w:restart"), "continuous")
    ln.set(qn("w:distance"), "240")
    pgMar = sectPr.find(qn("w:pgMar"))
    pgMar.addnext(ln)   # schema order: pgMar, paperSrc, pgBorders, lnNumType, pgNumType, cols
