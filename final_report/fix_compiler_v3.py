#!/usr/bin/env python3
"""
fix_compiler_v3.py: audit and normalise the project compiler's final report (MPG 118S).

Rules applied (from the project leader's brief):
  * cover page untouched (logo, names, layout);
  * Arial 12 black body text, 1.5 line spacing, justified; headings 14 pt; captions not bold;
  * figures centred with the caption below; table captions above; tables in one consistent format;
  * list of tables, list of figures, table of contents with page numbers;
  * appendices A to D; references kept in TUT Harvard style with the authors in capitals.

Usage: python3 fix_compiler_v3.py <compiler.docx> <out.docx> [--pages pages.json]
"""
import copy
import json
import os
import re
import subprocess
import sys
import tempfile

import docx
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from lxml import etree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build_report as B  # noqa: E402
from build_report import q, xp, para_text, style_of, in_table, TEXT_W  # noqa: E402

MD = B.MD
K = "/root/.claude/skills/synced/5781b4f6-95d3-4d19-a418-bf62a852dd55_c98d0078-f0d0-4d57-bc29-a3640d48cbd1/docx/scripts/office/soffice.py"
WNS = nsdecls("w")
CAP_SIZE = 22
EXTRA_REF = [
    "MC DOUGALL, I. 2007. Finite element modelling of electric currents in AC submerged arc furnaces. In: *Proceedings of INFACON XI: The 11th International Ferroalloys Congress*, New Delhi: Macmillan India, 2:630-637.",
]
APPENDICES = [("APPENDIX A: CAD MODEL AND THERMAL (COMSOL-TYPE) MODEL OF THE ELECTRODE", "appA_cad_thermal.md"),
              ("APPENDIX B: POWER BI DASHBOARD", "appB_powerbi.md"),
              ("APPENDIX C: MATLAB SCRIPTS, CROSS-VALIDATION AND DASHBOARD", "appC_matlab.md"),
              ("APPENDIX D: EXCEL WORKBOOK AND REGISTER OF DIGITAL FILES", "appD_excel_files.md")]
# tables the compiler left without a caption: (1-based table number in the compiler file, title)
MISSING_TABLE_CAPTIONS = {
    3: "Reference energy conditions of the existing furnace",
    47: "Electrical operating scenarios: existing and proposed",
    48: "Transformer loading in the existing and proposed scenarios",
    49: "Secondary line voltage and current",
    50: "Reactive and apparent power in the existing and proposed scenarios",
    51: "Production and energy consumption with the specific energy held constant",
    71: "Sensitivity of the economic result to key variables",
    80: "Risk classification",
    81: "Risk register: initial and residual ratings",
    82: "Operational phases of the power uprate",
}
# pseudo-captions typed as plain bold paragraphs
PSEUDO_CAPTIONS = {"Likelihood classification": "Likelihood classification",
                   "Consequence classification": "Consequence classification"}


# ---------------------------------------------------------------------------------------------------
def txt(p):
    return re.sub(r"\s+", " ", para_text(p)).strip()


def mk_p(text="", style=None, extra_ppr=""):
    st = f'<w:pStyle w:val="{style}"/>' if style else ""
    esc = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    run = f'<w:r><w:t xml:space="preserve">{esc}</w:t></w:r>' if text else ""
    return parse_xml(f'<w:p {WNS}><w:pPr>{st}{extra_ppr}</w:pPr>{run}</w:p>')


def set_text(p, text, keep_ppr=True):
    for ch in list(p):
        if ch.tag != q("w:pPr"):
            p.remove(ch)
    r = OxmlElement("w:r")
    t = OxmlElement("w:t")
    t.text = text
    t.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
    r.append(t)
    p.append(r)


def reset_ppr(p, style):
    old = p.find(q("w:pPr"))
    if old is not None:
        p.remove(old)
    ppr = OxmlElement("w:pPr")
    ps = OxmlElement("w:pStyle")
    ps.set(q("w:val"), style)
    ppr.append(ps)
    p.insert(0, ppr)


def has_cm(p):
    return bool(xp(p, './/w:rFonts[@w:ascii="Cambria Math"]'))


def cm_len(p):
    n = 0
    for r in p.iter(q("w:r")):
        rf = r.find(q("w:rPr") + "/" + q("w:rFonts"))
        if rf is not None and rf.get(q("w:ascii")) == "Cambria Math":
            n += sum(len(t.text or "") for t in r.iter(q("w:t")))
    return n


def is_eq(p):
    if xp(p, ".//w:drawing[not(.//pic:pic)]"):
        return True
    t = para_text(p)
    if re.search(r"\(\d+\.\d+\)\s*$", t.strip()) and has_cm(p):
        return True
    return has_cm(p) and len(t.strip()) < 130 and cm_len(p) >= 0.6 * len(t.strip().replace(" ", ""))


def pic_drawings(p):
    return xp(p, ".//w:drawing[.//pic:pic]")


def is_fig(p):
    for dr in pic_drawings(p):
        ext = xp(dr, ".//wp:extent")
        if ext and int(ext[0].get("cx")) >= 1100000 and not para_text(p).strip() or (ext and int(ext[0].get("cx")) >= 1100000 and False):
            return True
    return False


def norm_runs(p, size=None, bold=None, strip_bold=False):
    """Arial, black, explicit size; Cambria Math runs keep their font (symbols); italics and sub/superscripts kept."""
    ppr = p.find(q("w:pPr"))
    if ppr is not None:
        prp = ppr.find(q("w:rPr"))
        if prp is not None:
            ppr.remove(prp)
    for r in p.iter(q("w:r")):
        a = r.getparent()
        bad = False
        while a is not None and a is not p:
            if a.tag in (q("m:oMath"), q("m:oMathPara")):
                bad = True
            a = a.getparent()
        if bad:
            continue
        rpr = r.find(q("w:rPr"))
        if rpr is None:
            rpr = OxmlElement("w:rPr")
            r.insert(0, rpr)
        math = rpr.find(q("w:rFonts")) is not None and rpr.find(q("w:rFonts")).get(q("w:ascii")) == "Cambria Math"
        for ch in list(rpr):
            if ch.tag in (q("w:rFonts"), q("w:sz"), q("w:szCs"), q("w:color"), q("w:highlight"), q("w:shd"), q("w:rStyle"), q("w:u")):
                if ch.tag == q("w:rFonts") and math:
                    continue
                rpr.remove(ch)
        if strip_bold:
            for ch in list(rpr):
                if ch.tag in (q("w:b"), q("w:bCs")):
                    rpr.remove(ch)
        if bold and rpr.find(q("w:b")) is None:
            rpr.append(OxmlElement("w:b"))
        if not math:
            rpr.append(parse_xml(f'<w:rFonts {WNS} w:ascii="Arial" w:hAnsi="Arial" w:eastAsia="Arial" w:cs="Arial"/>'))
        rpr.append(parse_xml(f'<w:color {WNS} w:val="000000"/>'))
        if size:
            rpr.append(parse_xml(f'<w:sz {WNS} w:val="{size}"/>'))
            rpr.append(parse_xml(f'<w:szCs {WNS} w:val="{size}"/>'))
        B.sort_rpr(rpr)


# ---------------------------------------------------------------------------------------------------
# styles
# ---------------------------------------------------------------------------------------------------
def build_styles(doc):
    st = doc.styles.element

    def add(xml):
        sid = re.search(r'w:styleId="([^"]+)"', xml).group(1)
        for old in xp(st, f'w:style[@w:styleId="{sid}"]'):
            st.remove(old)
        st.append(parse_xml(xml))

    font = '<w:rFonts w:ascii="Arial" w:hAnsi="Arial" w:eastAsia="Arial" w:cs="Arial"/><w:color w:val="000000"/>'

    def pstyle(sid, name, ppr, rpr, based="Normal", nxt="Normal", extra=""):
        add(f'<w:style {WNS} w:type="paragraph" w:styleId="{sid}"><w:name w:val="{name}"/><w:basedOn w:val="{based}"/>'
            f'<w:next w:val="{nxt}"/>{extra}<w:qFormat/><w:pPr>{ppr}</w:pPr><w:rPr>{font}{rpr}</w:rPr></w:style>')

    pstyle("Heading1", "heading 1",
           '<w:keepNext/><w:keepLines/><w:pageBreakBefore/><w:spacing w:before="0" w:after="240" w:line="360" w:lineRule="auto"/>'
           '<w:ind w:left="709" w:hanging="709"/><w:jc w:val="left"/><w:outlineLvl w:val="0"/>', '<w:b/><w:bCs/><w:caps/><w:sz w:val="28"/><w:szCs w:val="28"/>')
    pstyle("Heading2", "heading 2",
           '<w:keepNext/><w:keepLines/><w:spacing w:before="240" w:after="120" w:line="360" w:lineRule="auto"/>'
           '<w:ind w:left="964" w:hanging="964"/><w:jc w:val="left"/><w:outlineLvl w:val="1"/>', '<w:b/><w:bCs/><w:caps/><w:sz w:val="28"/><w:szCs w:val="28"/>')
    pstyle("Heading3", "heading 3",
           '<w:keepNext/><w:keepLines/><w:spacing w:before="200" w:after="100" w:line="360" w:lineRule="auto"/>'
           '<w:ind w:left="1134" w:hanging="1134"/><w:jc w:val="left"/><w:outlineLvl w:val="2"/>', '<w:b/><w:bCs/><w:sz w:val="28"/><w:szCs w:val="28"/>')
    pstyle("BodyText", "Body Text", '<w:spacing w:before="0" w:after="120" w:line="360" w:lineRule="auto"/><w:jc w:val="both"/>', '<w:sz w:val="24"/><w:szCs w:val="24"/>')
    pstyle("FirstParagraph", "First Paragraph", '<w:spacing w:before="0" w:after="120" w:line="360" w:lineRule="auto"/><w:jc w:val="both"/>', '<w:sz w:val="24"/><w:szCs w:val="24"/>', based="BodyText")
    pstyle("Compact", "Compact", '<w:spacing w:before="0" w:after="60" w:line="360" w:lineRule="auto"/>', '<w:sz w:val="24"/><w:szCs w:val="24"/>')
    pstyle("TableText", "Table Text", '<w:spacing w:before="0" w:after="0" w:line="240" w:lineRule="auto"/>', '<w:sz w:val="20"/><w:szCs w:val="20"/>')
    pstyle("TableCaption", "Table Caption",
           f'<w:keepNext/><w:keepLines/><w:spacing w:before="240" w:after="100" w:line="240" w:lineRule="auto"/><w:jc w:val="center"/>',
           f'<w:sz w:val="{CAP_SIZE}"/><w:szCs w:val="{CAP_SIZE}"/>')
    pstyle("FigureCaption", "Figure Caption",
           f'<w:keepLines/><w:spacing w:before="100" w:after="240" w:line="240" w:lineRule="auto"/><w:jc w:val="center"/>',
           f'<w:sz w:val="{CAP_SIZE}"/><w:szCs w:val="{CAP_SIZE}"/>')
    pstyle("TableNote", "Table Note", '<w:spacing w:before="60" w:after="200" w:line="240" w:lineRule="auto"/><w:jc w:val="left"/>', '<w:sz w:val="20"/><w:szCs w:val="20"/>')
    pstyle("Reference", "Reference", '<w:spacing w:before="0" w:after="120" w:line="360" w:lineRule="auto"/><w:ind w:left="567" w:hanging="567"/><w:jc w:val="both"/>',
           '<w:sz w:val="24"/><w:szCs w:val="24"/>')
    pstyle("TOCHeading", "TOC Heading", '<w:keepNext/><w:spacing w:before="0" w:after="240" w:line="360" w:lineRule="auto"/>',
           '<w:b/><w:bCs/><w:caps/><w:sz w:val="28"/><w:szCs w:val="28"/>')
    pstyle("TOC1", "toc 1", '<w:tabs><w:tab w:val="left" w:pos="567"/><w:tab w:val="right" w:leader="dot" w:pos="9016"/></w:tabs>'
           '<w:spacing w:before="120" w:after="0" w:line="240" w:lineRule="auto"/>', '<w:b/><w:bCs/><w:sz w:val="22"/><w:szCs w:val="22"/>', extra='<w:uiPriority w:val="39"/>')
    pstyle("TOC2", "toc 2", '<w:tabs><w:tab w:val="left" w:pos="1418"/><w:tab w:val="right" w:leader="dot" w:pos="9016"/></w:tabs>'
           '<w:spacing w:before="0" w:after="0" w:line="240" w:lineRule="auto"/><w:ind w:left="567"/>', '<w:sz w:val="22"/><w:szCs w:val="22"/>', extra='<w:uiPriority w:val="39"/>')
    pstyle("TOC3", "toc 3", '<w:tabs><w:tab w:val="left" w:pos="2268"/><w:tab w:val="right" w:leader="dot" w:pos="9016"/></w:tabs>'
           '<w:spacing w:before="0" w:after="0" w:line="240" w:lineRule="auto"/><w:ind w:left="1276"/>', '<w:sz w:val="22"/><w:szCs w:val="22"/>', extra='<w:uiPriority w:val="39"/>')
    pstyle("TableofFigures", "table of figures", '<w:tabs><w:tab w:val="left" w:pos="1418"/><w:tab w:val="right" w:leader="dot" w:pos="9016"/></w:tabs>'
           '<w:spacing w:before="0" w:after="60" w:line="240" w:lineRule="auto"/><w:ind w:left="1418" w:hanging="1418"/>', '<w:sz w:val="22"/><w:szCs w:val="22"/>', extra='<w:uiPriority w:val="99"/>')
    # headers/footers
    for sid in ("Header", "Footer"):
        for s in xp(st, f'w:style[@w:styleId="{sid}"]'):
            for old in s.findall(q("w:rPr")):
                s.remove(old)
            s.append(parse_xml(f'<w:rPr {WNS}>{font}<w:sz w:val="20"/><w:szCs w:val="20"/></w:rPr>'))


# ---------------------------------------------------------------------------------------------------
# text fixes
# ---------------------------------------------------------------------------------------------------
def text_fixes(body):
    B.replace_text(body, "RISK ASESSMENT", "RISK ASSESSMENT", 1)
    B.replace_text(body, "EQUIPMENTS/ DESIGN REQUIREMENTS", "EQUIPMENT AND DESIGN REQUIREMENTS", 1)
    B.replace_text(body, "(ABM, 2007)", "(Jaccard, 2007)", 1)
    B.replace_text(body, "(Metso, 2025)", "(Metso, n.d.)", 1)
    B.replace_text(body, "Wear Analysis of Tap-Holes at Two Ferrochromium Production Furnaces, 2019", "Steenkamp, 2019", 1)
    B.replace_text(body, "Finite element modelling of electric currents in AC submerged arc furnaces, n.d.", "Mc Dougall, 2007", 1)
    B.replace_text(body, "Waal et al. (1992)", "De Waal et al. (1992)")
    B.replace_text(body, "given in Table 15.3. Table 15.3: Sensitivity", "given in Table 15.3.", 1)
    B.replace_text(body, "Table 12.2, Figure 12.1)", "Table 12.2, Figure 12.3)", 1)
    B.replace_text(body, "Figure 12.1 shows the relative strength", "Figure 12.3 shows the relative strength", 1)
    print("  dashes fixed in", B.fix_dashes(body), "text nodes")


# ---------------------------------------------------------------------------------------------------
# headings
# ---------------------------------------------------------------------------------------------------
def fix_headings(body, first):
    # headings: each H1 starts numbering anew
    state = {"ch": 0, "sec": 0}
    seen_ref = False
    msgs = []
    p = first
    while p is not None:
        nxt = p.getnext()
        if p.tag != q("w:p") or in_table(p):
            p = nxt
            continue
        sid = style_of(p)
        t = txt(p)
        lvl = None
        title = None
        num = None
        if sid in ("Heading1", "Heading2", "Heading3", "Heading4", "Heading5", "AppendixHeading") or re.match(r"^1\.\s*EXECUTIVE SUMMARY$", t):
            m3 = re.match(r"^(\d+)\s*\.\s*(\d+)\s*\.\s*(\d+)\s*(.*)$", t)
            m2 = re.match(r"^(\d+)\s*\.\s*(\d+)\s+(.*)$", t)
            m1 = re.match(r"^(\d+)\s*\.\s*(.*)$", t)
            ma = re.match(r"^([A-D])\.(\d+)\s+(.*)$", t)
            if m3:
                lvl, num, title = 3, f"{m3.group(1)}.{m3.group(2)}.{m3.group(3)}", m3.group(4)
            elif m2:
                lvl, num, title = 2, f"{m2.group(1)}.{m2.group(2)}", m2.group(3)
            elif ma:
                lvl, num, title = 2, f"{ma.group(1)}.{ma.group(2)}", ma.group(3)
            elif m1 and sid in ("Heading1", None, "Heading2"):
                lvl, num, title = 1, f"{m1.group(1)}.", m1.group(2)
            if lvl is None:
                if sid == "Heading5":  # equation lines the compiler styled as headings
                    reset_ppr_keep(p)
                elif sid == "Heading2" and p.getprevious() is not None and style_of(p.getprevious()) == "Heading2":
                    prev = p.getprevious()  # heading that the compiler's file wrapped onto a second paragraph
                    set_text(prev, txt(prev) + " " + t.upper())
                    body.remove(p)
                elif sid == "Heading4":
                    pass  # pseudo-captions of Chapter 17, handled with the captions
                else:
                    msgs.append(f"unparsed heading style {sid}: {t[:50]}")
                p = nxt
                continue
            title = title.strip()
            if lvl in (1, 2):
                title = title.upper()
            title = title.replace("RISK ASESSMENT", "RISK ASSESSMENT")
            # numbering consistency
            if lvl == 1:
                n = int(num.rstrip("."))
                if n != state["ch"] + 1:
                    msgs.append(f"chapter number jump {state['ch']} -> {n}")
                state["ch"], state["sec"] = n, 0
            elif lvl == 2 and not num.startswith(("A", "B", "C", "D")):
                a, b = (int(x) for x in num.split("."))
                if a != state["ch"] or b != state["sec"] + 1:
                    msgs.append(f"section number {num} after {state['ch']}.{state['sec']}")
                state["sec"] = b
            reset_ppr(p, f"Heading{lvl}")
            set_text(p, f"{num}\t{title}")
        p = nxt
    for m in msgs:
        print("  heading note:", m)


def reset_ppr_keep(p):
    ppr = p.find(q("w:pPr"))
    ps = ppr.find(q("w:pStyle")) if ppr is not None else None
    if ps is not None:
        ppr.remove(ps)


# ---------------------------------------------------------------------------------------------------
# captions, figures
# ---------------------------------------------------------------------------------------------------
CAP_RE2 = re.compile(r"^\s*(Table|Figure)\s*:?\s*((?:\d+|[A-D])\.\d+)\s*[:.]?\s*([A-Z(À-ſ].*)$", re.S)


def cap_match(p):
    if in_table(p) or p.tag != q("w:p"):
        return None
    t = txt(p)
    if not t or len(t) > 330:
        return None
    return CAP_RE2.match(t)


def anchor_to_inline(p):
    dr = xp(p, ".//w:drawing[wp:anchor]")
    if not dr:
        return
    dr = dr[0]
    anc = dr.find(q("wp:anchor"))
    inline = parse_xml('<wp:inline xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing" distT="0" distB="0" distL="0" distR="0"/>')
    for tag in ("extent", "effectExtent", "docPr", "cNvGraphicFramePr"):
        e = anc.find(q("wp:" + tag))
        if e is not None:
            inline.append(copy.deepcopy(e))
    inline.append(copy.deepcopy(anc.find(q("a:graphic"))))
    newp = OxmlElement("w:p")
    r = OxmlElement("w:r")
    nd = OxmlElement("w:drawing")
    nd.append(inline)
    r.append(nd)
    newp.append(r)
    old_run = dr.getparent()
    old_run.getparent().remove(old_run)
    p.addprevious(newp)
    print("  floating figure converted to an inline picture")


def fix_captions(body, first, tables):
    kids = list(body)
    # 0. floating picture with its caption in the same paragraph
    for p in list(body.iterchildren(q("w:p"))):
        if xp(p, ".//wp:anchor") and cap_match(p):
            anchor_to_inline(p)
    # 1. duplicates and missing captions
    for p in list(body.iterchildren(q("w:p"))):
        t = txt(p)
        if t.startswith("Figure 12.3: Production against specific energy at constant mean power"):
            body.remove(p)
        elif t.startswith("Figure 4.1: System boundary of the study. Electrical values"):
            reset_ppr(p, "TableNote")
            set_text(p, "Note: Electrical values are the estimated existing operating point (Chapter 7).")
        elif t in PSEUDO_CAPTIONS and p.getnext() is not None and p.getnext().tag == q("w:tbl"):
            reset_ppr(p, "TableCaption")
            set_text(p, f"Table 0.0: {PSEUDO_CAPTIONS[t]}")
    for n, title in MISSING_TABLE_CAPTIONS.items():
        tb = tables[n - 1]
        prev = tb.getprevious()
        while prev is not None and prev.tag == q("w:p") and not txt(prev) and not xp(prev, ".//w:drawing"):
            prev = prev.getprevious()
        if prev is not None and style_of(prev) == "TableCaption":
            continue
        tb.addprevious(mk_p(f"Table 0.0: {title}", "TableCaption"))
    # 1b. table captions typed under their table move above it
    for p in list(body.iterchildren(q("w:p"))):
        mm = cap_match(p)
        if mm and mm.group(1) == "Table" and p.getprevious() is not None and p.getprevious().tag == q("w:tbl") \
                and (p.getnext() is None or p.getnext().tag != q("w:tbl")):
            tb = p.getprevious()
            while tb.getprevious() is not None and tb.getprevious().tag == q("w:tbl"):
                tb = tb.getprevious()
            tb.addprevious(p)
            print("  caption moved above its table:", txt(p)[:50])
    # 2. sequential renumbering within each chapter
    ch = "0"
    count = {}
    changes = []
    old_labels = {}
    for p in body.iterchildren(q("w:p")):
        s = style_of(p)
        t = txt(p)
        if s == "Heading1":
            m = re.match(r"^(\d+)\.", t)
            ch = m.group(1) if m else (re.match(r"^APPENDIX ([A-D])", t).group(1) if t.startswith("APPENDIX") else ch)
            continue
        m = cap_match(p)
        if not m:
            continue
        kind, old, rest = m.group(1), m.group(2), m.group(3).strip()
        count[(ch, kind)] = count.get((ch, kind), 0) + 1
        new = f"{ch}.{count[(ch, kind)]}"
        if rest.endswith(".") and not re.search(r"\.\s+[A-Z]", rest):
            rest = rest[:-1]
        reset_ppr(p, "TableCaption" if kind == "Table" else "FigureCaption")
        set_text(p, f"{kind} {new}: {rest}")
        if old != new and old != "0.0":
            changes.append((kind, old, new))
            old_labels.setdefault((kind, old), []).append(new)
    # 3. propagate unambiguous renumbering into the text
    mapping = {k: v[0] for k, v in old_labels.items() if len(v) == 1}
    if mapping:
        print("  caption renumbering:", changes)
        pat = re.compile(r"\b(Table|Figure) (" + "|".join(re.escape(k[1]) for k in mapping) + r")(?![\d.]*\d)")
        for p in body.iterchildren(q("w:p")):
            if cap_match(p) and style_of(p) in ("TableCaption", "FigureCaption"):
                continue
            for t in p.iter(q("w:t")):
                if t.text and pat.search(t.text):
                    t.text = pat.sub(lambda m: f"{m.group(1)} {mapping.get((m.group(1), m.group(2)), m.group(2))}", t.text)


def fix_figures(body, first):
    n_fig = 0
    started = False
    for p in list(body.iterchildren(q("w:p"))):
        started = started or p is first
        if not started:
            continue
        draws = pic_drawings(p)
        if not draws or has_cm(p):
            continue
        ext = xp(draws[0], ".//wp:extent")
        if not ext or int(ext[0].get("cx")) < 1100000 or para_text(p).strip():
            continue
        n_fig += 1
        for inl in xp(p, ".//wp:inline"):
            e = inl.find(q("wp:extent"))
            cx, cy = int(e.get("cx")), int(e.get("cy"))
            r = min(1.0, 5700000 / cx, 4700000 / cy)
            if r < 1:
                ncx, ncy = int(cx * r), int(cy * r)
                e.set("cx", str(ncx)), e.set("cy", str(ncy))
                for x in xp(inl, ".//a:xfrm/a:ext"):
                    x.set("cx", str(ncx)), x.set("cy", str(ncy))
        reset_ppr(p, "Normal") if style_of(p) not in (None, "Normal") else None
        B.set_ppr(p, line=1.0, before=12, after=0, jc="center", keep_next=True, drop_ind=True, drop_tabs=True)
        nxt = p.getnext()
        if nxt is None or style_of(nxt) != "FigureCaption":
            print("  WARNING: figure without caption below:", txt(nxt)[:60] if nxt is not None else None)
    print("  figures normalised:", n_fig)


# ---------------------------------------------------------------------------------------------------
# body paragraphs
# ---------------------------------------------------------------------------------------------------
def remove_empties(body, first):
    n = 0
    p = first
    while p is not None:
        nxt = p.getnext()
        if p.tag == q("w:p") and not txt(p) and not xp(p, ".//w:drawing") and not xp(p, ".//w:sectPr") and not xp(p, ".//m:oMath") and not xp(p, ".//w:pict") and not xp(p, ".//w:fldChar"):
            body.remove(p)
            n += 1
        p = nxt
    print("  empty paragraphs removed:", n)


def merge_broken(body, first):
    """The compiler's file breaks some sentences into two paragraphs; join them (the list is printed for review)."""
    n = 0
    p = first
    while p is not None:
        nxt = p.getnext()
        prev = p.getprevious()
        if (p.tag == q("w:p") and prev is not None and prev.tag == q("w:p") and not in_table(p)
                and style_of(p) in (None, "Normal") and style_of(prev) in (None, "Normal")
                and p.find(q("w:pPr") + "/" + q("w:numPr")) is None
                and not is_eq(p) and not is_eq(prev) and not pic_drawings(prev) and not pic_drawings(p)):
            a, b = txt(prev), txt(p)
            if len(a) > 25 and b and not re.search(r"[.:;!?)\]]\s*$", a) and re.match(r"^[a-z0-9(]", b) and not re.match(r"^(Table|Figure) ", a) \
                    and not re.match(r"^\d+\.\s+[A-Z]", b) and not re.match(r"^\(\d+\.\d+\)", b) and not has_cm(prev):
                first_t = next(p.iter(q("w:t")), None)
                if first_t is not None and not a.endswith(" "):
                    first_t.text = " " + (first_t.text or "").lstrip()
                    first_t.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
                for r in list(p.findall(q("w:r"))):
                    prev.append(r)
                body.remove(p)
                print("  merged:", a[-40:], "|", b[:40])
                n += 1
        p = nxt
    print("  broken paragraphs merged:", n)


def format_body(body, first):
    p = first
    n = 0
    while p is not None:
        if p.tag == q("w:p") and not in_table(p):
            sid = style_of(p)
            if sid in ("Heading1", "Heading2", "Heading3", "TableCaption", "FigureCaption", "TOCHeading", "Reference") or xp(p, ".//w:sectPr"):
                if sid in ("TableCaption", "FigureCaption", "TableNote"):
                    norm_runs(p, size=CAP_SIZE, strip_bold=True)
                p = p.getnext()
                continue
            if sid == "TableNote":
                norm_runs(p, size=20)
                p = p.getnext()
                continue
            if pic_drawings(p) and not has_cm(p) and not para_text(p).strip():
                p = p.getnext()
                continue
            if is_eq(p):
                norm_runs_eq(p)
                B.set_ppr(p, line=1.5, before=0, after=6)
                p = p.getnext()
                continue
            t = txt(p)
            ft = next(p.iter(q("w:t")), None)
            if ft is not None and ft.text and ft.text != ft.text.lstrip():
                ft.text = ft.text.lstrip()
            norm_runs(p, size=24)
            numbered = p.find(q("w:pPr") + "/" + q("w:numPr")) is not None
            if sid not in (None, "Normal"):
                reset_ppr_keep_num(p)
            if numbered:
                B.set_ppr(p, line=1.5, before=0, after=3, jc="both")
            elif len(t) < 60 and ("→" in t or " = " in t) and not t.endswith("."):
                B.set_ppr(p, line=1.5, before=0, after=6, jc="center", drop_ind=True, drop_tabs=True)
            elif t and len(t) < 70 and all(r.find(q("w:rPr") + "/" + q("w:b")) is not None for r in p.iter(q("w:r")) if r.find(q("w:t")) is not None):
                B.set_ppr(p, line=1.5, before=6, after=3, jc="left", keep_next=True, drop_ind=True, drop_tabs=True)
            else:
                B.set_ppr(p, line=1.5, before=0, after=6, jc="both", drop_ind=True, drop_tabs=True)
            n += 1
        p = p.getnext()
    print("  body paragraphs formatted:", n)


def norm_runs_eq(p):
    for r in p.iter(q("w:r")):
        rpr = r.find(q("w:rPr"))
        if rpr is None:
            continue
        for ch in list(rpr):
            if ch.tag in (q("w:color"), q("w:highlight"), q("w:shd")):
                rpr.remove(ch)
    for c in xp(p, ".//w:color"):
        c.set(q("w:val"), "000000")


def reset_ppr_keep_num(p):
    ppr = p.find(q("w:pPr"))
    if ppr is None:
        return
    for e in list(ppr):
        if e.tag in (q("w:pStyle"),):
            ppr.remove(e)


# ---------------------------------------------------------------------------------------------------
# tables
# ---------------------------------------------------------------------------------------------------
def is_layout_table(tbl):
    rows = tbl.findall(q("w:tr"))
    if len(rows) > 2:
        return False
    t = re.sub(r"\s+", " ", "".join(x.text or "" for x in tbl.iter(q("w:t"))))
    return bool(re.search(r"\(\d+\.\d+\)", t)) and (has_cm(tbl) or bool(xp(tbl, ".//w:drawing")))


def fix_tables(body, first_idx_skip=1):
    tables = list(body.iter(q("w:tbl")))
    group_w = {}
    for ti, tbl in enumerate(tables):
        if ti < first_idx_skip:
            continue
        grid_el = tbl.find(q("w:tblGrid"))
        grid = [int(g.get(q("w:w"))) for g in grid_el.findall(q("w:gridCol"))]
        if is_layout_table(tbl):
            tot = sum(grid) or 1
            widths = [max(200, round(g * TEXT_W / tot)) for g in grid]
            widths[widths.index(max(widths))] += TEXT_W - sum(widths)
            for g, w in zip(grid_el.findall(q("w:gridCol")), widths):
                g.set(q("w:w"), str(w))
            tpr = tbl.find(q("w:tblPr"))
            for ch in list(tpr):
                tpr.remove(ch)
            tpr.append(parse_xml(f'<w:tblW {WNS} w:w="{TEXT_W}" w:type="dxa"/>'))
            tpr.append(parse_xml(f'<w:tblLayout {WNS} w:type="fixed"/>'))
            for tr in tbl.findall(q("w:tr")):
                col = 0
                for tc in tr.findall(q("w:tc")):
                    tcpr = tc.find(q("w:tcPr"))
                    span = 1
                    if tcpr is not None:
                        gs = tcpr.find(q("w:gridSpan"))
                        span = int(gs.get(q("w:val"))) if gs is not None else 1
                        for e in list(tcpr):
                            if e.tag in (q("w:shd"), q("w:tcBorders")):
                                tcpr.remove(e)
                        tw = tcpr.find(q("w:tcW"))
                        if tw is not None:
                            tw.set(q("w:w"), str(sum(widths[col:col + span]))); tw.set(q("w:type"), "dxa")
                    col += span
            continue
        ncols = len(grid)
        rows_ = tbl.findall(q("w:tr"))
        head_txt = re.sub(r"\s+", " ", "".join(x.text or "" for x in rows_[0].iter(q("w:t")))).strip()
        for tr in rows_[1:]:
            if head_txt and re.sub(r"\s+", " ", "".join(x.text or "" for x in tr.iter(q("w:t")))).strip() == head_txt:
                tbl.remove(tr)
        rows_ = tbl.findall(q("w:tr"))
        flat = ncols > 1 and max(grid) - min(grid) <= 0.02 * max(grid)
        if flat:
            wts = []
            for c in range(ncols):
                lens = []
                for tr in rows_:
                    tcs = tr.findall(q("w:tc"))
                    if len(tcs) == ncols:
                        lens.append(len(para_text(tcs[c]).strip()))
                mx, av = max(lens or [5]), sum(lens or [5]) / max(1, len(lens))
                wts.append(max(5.0, min(48.0, 0.45 * mx + 0.55 * av)))
            s_ = sum(wts)
            wts = [max(0.07, w / s_) for w in wts]
            s_ = sum(wts)
            grid = [int(10000 * w / s_) for w in wts]
            mins = []
            for c in range(ncols):
                lw = 3
                for tr in rows_:
                    tcs = tr.findall(q("w:tc"))
                    if len(tcs) == ncols:
                        for word in re.split(r"\s+", para_text(tcs[c]).strip()):
                            lw = max(lw, len(word))
                mins.append(lw * 118 + 190)
            wd = [g * TEXT_W / 10000.0 for g in grid]
            for _ in range(10):
                short = [i for i in range(ncols) if wd[i] < mins[i]]
                if not short:
                    break
                need = sum(mins[i] - wd[i] for i in short)
                for i in short:
                    wd[i] = mins[i]
                donors = [i for i in range(ncols) if i not in short and wd[i] > mins[i]]
                room = sum(wd[i] - mins[i] for i in donors) or 1
                for i in donors:
                    wd[i] -= need * (wd[i] - mins[i]) / room
            grid = [int(x * 10000 / TEXT_W) for x in wd]
        tot = sum(grid) or 1
        widths = [max(300, round(g * TEXT_W / tot)) for g in grid]
        if not flat:
            fs_ = 20 if ncols <= 6 else (18 if ncols <= 9 else 16)
            mins = []
            for c in range(ncols):
                lw = 3
                for tr in rows_:
                    tcs = tr.findall(q("w:tc"))
                    if len(tcs) == ncols:
                        for word in re.split(r"\s+", para_text(tcs[c]).strip()):
                            lw = max(lw, len(word))
                mins.append(int(lw * fs_ * 6.1) + 200)
            wd = [float(x) for x in widths]
            for _ in range(10):
                short = [i for i in range(ncols) if wd[i] < mins[i]]
                if not short:
                    break
                need = sum(mins[i] - wd[i] for i in short)
                for i in short:
                    wd[i] = mins[i]
                donors = [i for i in range(ncols) if i not in short and wd[i] > mins[i]]
                room = sum(wd[i] - mins[i] for i in donors) or 1
                for i in donors:
                    wd[i] -= need * (wd[i] - mins[i]) / room
            widths = [int(round(x)) for x in wd]
        widths[widths.index(max(widths))] += TEXT_W - sum(widths)
        for g, w in zip(grid_el.findall(q("w:gridCol")), widths):
            g.set(q("w:w"), str(w))
        size = 20 if ncols <= 6 else (18 if ncols <= 9 else 16)
        tpr = tbl.find(q("w:tblPr"))
        for ch in list(tpr):
            tpr.remove(ch)
        tpr.append(parse_xml(f'<w:tblStyle {WNS} w:val="TableGrid"/>'))
        tpr.append(parse_xml(f'<w:tblW {WNS} w:w="{TEXT_W}" w:type="dxa"/>'))
        tpr.append(parse_xml(f'<w:jc {WNS} w:val="center"/>'))
        tpr.append(parse_xml(f'<w:tblBorders {WNS}>' + "".join(
            f'<w:{s} w:val="single" w:sz="4" w:space="0" w:color="595959"/>' for s in ("top", "left", "bottom", "right", "insideH", "insideV")) + "</w:tblBorders>"))
        tpr.append(parse_xml(f'<w:tblLayout {WNS} w:type="fixed"/>'))
        tpr.append(parse_xml(f'<w:tblCellMar {WNS}><w:top w:w="40" w:type="dxa"/><w:left w:w="80" w:type="dxa"/><w:bottom w:w="40" w:type="dxa"/><w:right w:w="80" w:type="dxa"/></w:tblCellMar>'))
        tpr.append(parse_xml(f'<w:tblLook {WNS} w:val="0420" w:firstRow="1" w:lastRow="0" w:firstColumn="0" w:lastColumn="0" w:noHBand="0" w:noVBand="1"/>'))
        for ri, tr in enumerate(rows_):
            trpr = tr.find(q("w:trPr"))
            if trpr is None:
                trpr = OxmlElement("w:trPr")
                tr.find(q("w:tc")).addprevious(trpr)
            for ch in list(trpr):
                trpr.remove(ch)
            trpr.append(parse_xml(f'<w:cantSplit {WNS}/>'))
            if ri == 0:
                trpr.append(parse_xml(f'<w:tblHeader {WNS}/>'))
            col = 0
            for tc in tr.findall(q("w:tc")):
                tcpr = tc.find(q("w:tcPr"))
                span, vm = 1, None
                if tcpr is not None:
                    gs = tcpr.find(q("w:gridSpan"))
                    span = int(gs.get(q("w:val"))) if gs is not None else 1
                    vm = tcpr.find(q("w:vMerge"))
                    vm = copy.deepcopy(vm) if vm is not None else None
                    tc.remove(tcpr)
                w = sum(widths[col:col + span])
                col += span
                new = OxmlElement("w:tcPr")
                new.append(parse_xml(f'<w:tcW {WNS} w:w="{w}" w:type="dxa"/>'))
                if span > 1:
                    new.append(parse_xml(f'<w:gridSpan {WNS} w:val="{span}"/>'))
                if vm is not None:
                    new.append(vm)
                if ri == 0:
                    new.append(parse_xml(f'<w:shd {WNS} w:val="clear" w:color="auto" w:fill="F2F2F2"/>'))
                new.append(parse_xml(f'<w:vAlign {WNS} w:val="center"/>'))
                tc.insert(0, new)
                for p in tc.findall(q("w:p")):
                    jc = B.current_jc(p)
                    norm_runs(p, size=size, bold=(ri == 0))
                    B.set_pstyle(p, "TableText")
                    B.set_ppr(p, line=1.0, before=0, after=0, drop_ind=True, drop_tabs=True,
                              jc=("center" if jc == "center" else ("right" if jc == "right" else "left")),
                              keep_next=(True if (len(rows_) <= 14 and ri < len(rows_) - 1) else None))
                    ppr = p.find(q("w:pPr"))
                    for e in ppr.findall(q("w:numPr")):
                        ppr.remove(e)
    # spacing after tables, and a spacer between tables that now touch
    for tbl in list(body.iter(q("w:tbl")))[first_idx_skip:]:
        nxt = tbl.getnext()
        if nxt is None:
            continue
        if nxt.tag == q("w:tbl"):
            tbl.addnext(mk_p("", None, '<w:spacing w:before="0" w:after="0" w:line="240" w:lineRule="auto"/><w:rPr><w:sz w:val="12"/></w:rPr>'))
        elif nxt.tag == q("w:p") and style_of(nxt) not in ("TableCaption", "FigureCaption", "TableNote", "Heading1", "Heading2", "Heading3"):
            B.set_ppr(nxt, before=10)


# ---------------------------------------------------------------------------------------------------
# references
# ---------------------------------------------------------------------------------------------------
def md_ref_runs(md_text):
    parts = md_text.split("*")
    runs = []
    for i, s in enumerate(parts):
        if s:
            runs.append((s, i % 2 == 1))
    return runs


def ref_key(text):
    m = re.match(r"^([A-ZÀ-Ý][A-ZÀ-Ý' \-]+?)[,.]", text.strip())
    y = re.search(r"\b((?:19|20)\d\d)[a-z]?\b", text)
    return ((m.group(1) if m else text[:20]).upper().replace(" ", ""), y.group(1) if y else "")


def rebuild_references(body, refs_heading):
    old = []
    el = refs_heading.getnext()
    while el is not None and el.tag != q("w:sectPr") and not (style_of(el) == "Heading1"):
        old.append(el)
        el = el.getnext()
    entries = []  # list of list-of-(text, italic)
    for p in old:
        t = txt(p)
        if not t:
            continue
        runs = []
        for r in p.iter(q("w:r")):
            s = "".join(x.text or "" for x in r.iter(q("w:t")))
            if s:
                it = r.find(q("w:rPr") + "/" + q("w:i")) is not None
                runs.append((s, it))
        starts_surname = re.match(r"^[A-ZÀ-Ý][A-ZÀ-Ý' \-]+,\s", t) is not None
        prev_open = bool(entries) and (re.search(r"\band\s*$", "".join(s for s, _ in entries[-1])) is not None)
        if t.startswith(", "):  # entry that lost its first author(s) in the compiler's file
            entries.append([("@@BROKEN@@", False)] + runs)
        elif entries and (not starts_surname or prev_open):
            entries[-1].extend(runs)
        else:
            entries.append(runs)
        # strip whitespace left at the joins
    clean = []
    for e in entries:
        s = "".join(x for x, _ in e)
        if "@@BROKEN@@" in s:
            e = [(x.replace("@@BROKEN@@", ""), i) for x, i in e]
            body_txt = "".join(x for x, _ in e)
            cited = re.search(r"AC-arcs|Traustason|Saevarsdottir", "\n".join(txt(pp) for pp in body.iterchildren(q("w:p")) if not xp(pp, ".//w:sectPr") and pp not in old))
            print("  reference with missing authors found:", body_txt[:70], "| cited in text:", bool(cited))
            if not cited:
                continue
        # tidy whitespace
        out = []
        for x, i in e:
            x = re.sub(r"\s+", " ", x)
            out.append([x, i])
        out[0][0] = out[0][0].lstrip()
        out[-1][0] = out[-1][0].rstrip()
        clean.append([(a, b) for a, b in out])
    # my own reference file adds the entries cited elsewhere in the report (tools, standards, books)
    md = open(os.path.join(MD, "references.md"), encoding="utf8").read()
    mine = re.findall(r'::: \{custom-style="Reference"\}\n(.*?)\n:::', md, flags=re.S)
    mine += EXTRA_REF
    have = {ref_key("".join(x for x, _ in e)) for e in clean}
    for m in mine:
        if m.startswith("WEAR ANALYSIS"):
            continue
        k = ref_key(re.sub(r"\*", "", m))
        if k in have:
            continue
        have.add(k)
        clean.append(md_ref_runs(m))
    # drop exact duplicates, then sort alphabetically
    seen, final = set(), []
    for e in clean:
        s = "".join(x for x, _ in e)
        k = re.sub(r"\W", "", s.upper())[:70]
        if k in seen:
            continue
        seen.add(k)
        final.append(e)
    final.sort(key=lambda e: re.sub(r"[^A-Z0-9 ]", "", "".join(x for x, _ in e).upper().replace("Ø", "O")))
    for p in old:
        body.remove(p)
    ptr = refs_heading
    for e in final:
        p = mk_p("", "Reference")
        for s, it in e:
            r = OxmlElement("w:r")
            rpr = OxmlElement("w:rPr")
            if it:
                rpr.append(OxmlElement("w:i"))
            rpr.append(parse_xml(f'<w:rFonts {WNS} w:ascii="Arial" w:hAnsi="Arial" w:eastAsia="Arial" w:cs="Arial"/>'))
            rpr.append(parse_xml(f'<w:color {WNS} w:val="000000"/>'))
            rpr.append(parse_xml(f'<w:sz {WNS} w:val="24"/>'))
            rpr.append(parse_xml(f'<w:szCs {WNS} w:val="24"/>'))
            r.append(rpr)
            t = OxmlElement("w:t")
            t.text = s
            t.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
            r.append(t)
            p.append(r)
        ptr.addnext(p)
        ptr = p
    print("  references:", len(final))
    return ptr


# ---------------------------------------------------------------------------------------------------
# contents
# ---------------------------------------------------------------------------------------------------
def collect(body):
    heads, tcaps, fcaps = [], [], []
    for p in body.iterchildren(q("w:p")):
        s = style_of(p)
        if s in ("Heading1", "Heading2", "Heading3"):
            heads.append((int(s[-1]), txt(p), p))
        elif s == "TableCaption":
            tcaps.append(txt(p))
        elif s == "FigureCaption":
            fcaps.append(txt(p))
    return heads, tcaps, fcaps


def contents_elements(heads, tcaps, fcaps, pages):
    els = [mk_p("Table of contents", "TOCHeading")]

    def entry(style, parts, instr=None, last=False):
        xml = f'<w:p {WNS}><w:pPr><w:pStyle w:val="{style}"/></w:pPr>'
        if instr:
            xml += f'<w:r><w:fldChar w:fldCharType="begin"/></w:r><w:r><w:instrText xml:space="preserve">{instr}</w:instrText></w:r><w:r><w:fldChar w:fldCharType="separate"/></w:r>'
        for kind, val in parts:
            if kind == "tab":
                xml += "<w:r><w:tab/></w:r>"
            else:
                esc = val.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
                xml += f'<w:r><w:t xml:space="preserve">{esc}</w:t></w:r>'
        if last:
            xml += '<w:r><w:fldChar w:fldCharType="end"/></w:r>'
        return parse_xml(xml + "</w:p>")

    for i, (lvl, t, _) in enumerate(heads):
        parts = []
        for j, seg in enumerate(t.split("\t")):
            if j:
                parts.append(("tab", None))
            parts.append(("t", seg))
        parts += [("tab", None), ("t", str(pages.get(("H", i), "")))]
        els.append(entry(f"TOC{lvl}", parts, ' TOC \\o "1-3" \\h \\z \\u ' if i == 0 else None, i == len(heads) - 1))
    for kind, title, caps, sty in (("Table", "List of tables", tcaps, "Table Caption"), ("Figure", "List of figures", fcaps, "Figure Caption")):
        h = mk_p(title, "TOCHeading", "<w:pageBreakBefore/>")
        els.append(h)
        for i, c in enumerate(caps):
            m = re.match(r"^((?:Table|Figure) (?:\d+|[A-D])\.\d+:)\s*(.*)$", c)
            parts = [("t", m.group(1)), ("tab", None), ("t", m.group(2))] if m else [("t", c)]
            parts += [("tab", None), ("t", str(pages.get((kind, i), "")))]
            els.append(entry("TableofFigures", parts, f' TOC \\h \\z \\t "{sty},1" ' if i == 0 else None, i == len(caps) - 1))
    return els


def sect_xml(extra_pgnum="", margins=(1440, 1440, 1440, 1440)):
    t, r, b, l = margins
    return (f'<w:sectPr {WNS}><w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:top="{t}" w:right="{r}" w:bottom="{b}" w:left="{l}" '
            f'w:header="720" w:footer="720" w:gutter="0"/>{extra_pgnum}<w:cols w:space="720"/></w:sectPr>')


def sect_para(sect):
    p = parse_xml(f'<w:p {WNS}><w:pPr><w:spacing w:before="0" w:after="0" w:line="240" w:lineRule="auto"/><w:rPr><w:sz w:val="2"/></w:rPr></w:pPr></w:p>')
    p.find(q("w:pPr")).append(sect)
    return p


def add_page_footer(section):
    section.footer.is_linked_to_previous = False
    f = section.footer
    p = f.paragraphs[0]
    for ch in list(p._p):
        if ch.tag != q("w:pPr"):
            p._p.remove(ch)
    for ch in list(p._p.findall(q("w:pPr"))):
        p._p.remove(ch)
    ppr = parse_xml(f'<w:pPr {WNS}><w:pStyle w:val="Footer"/><w:spacing w:before="0" w:after="0" w:line="240" w:lineRule="auto"/><w:jc w:val="center"/></w:pPr>')
    p._p.insert(0, ppr)
    rp = '<w:rPr><w:rFonts w:ascii="Arial" w:hAnsi="Arial" w:cs="Arial"/><w:color w:val="000000"/><w:sz w:val="20"/><w:szCs w:val="20"/></w:rPr>'
    for xml in (f'<w:r {WNS}>{rp}<w:fldChar w:fldCharType="begin"/></w:r>', f'<w:r {WNS}>{rp}<w:instrText xml:space="preserve"> PAGE </w:instrText></w:r>',
                f'<w:r {WNS}>{rp}<w:fldChar w:fldCharType="separate"/></w:r>', f'<w:r {WNS}>{rp}<w:t>1</w:t></w:r>',
                f'<w:r {WNS}>{rp}<w:fldChar w:fldCharType="end"/></w:r>'):
        p._p.append(parse_xml(xml))


# ---------------------------------------------------------------------------------------------------
def assemble(src, out, pages=None, tmp=None):
    pages = pages or {}
    doc = docx.Document(src)
    body = doc.element.body
    orig_nums = {int(n.get(q("w:numId"))) for n in doc.part.numbering_part.element.findall(q("w:num"))}
    kids = list(body)
    assert txt(kids[14]).startswith("Tshwane University of Technology"), txt(kids[14])
    assert kids[15].tag == q("w:sdt")
    tables = [k for k in kids if k.tag == q("w:tbl")]
    cover_sect = None
    for k in kids[15:60]:
        s = xp(k, ".//w:sectPr")
        if s:
            cover_sect = copy.deepcopy(s[0])
            break
    assert cover_sect is not None
    last_cover = kids[14]

    # ---- remove the old contents, the stray blank pages and the section break inside the executive summary
    first_h = None
    for k in kids[15:]:
        if k.tag == q("w:p") and re.match(r"^1\.\s*EXECUTIVE SUMMARY$", txt(k)):
            first_h = k
            break
    assert first_h is not None
    el = kids[15]
    while el is not first_h:
        nxt = el.getnext()
        body.remove(el)
        el = nxt
    for sp in xp(body, ".//w:p[w:pPr/w:sectPr]"):
        sp.find(q("w:pPr")).remove(sp.find(q("w:pPr")).find(q("w:sectPr")))
    for e in xp(body, ".//w:lastRenderedPageBreak"):
        e.getparent().remove(e)

    # ---- text corrections and headings
    text_fixes(body)
    build_styles(doc)
    print("headings:")
    fix_headings(body, first_h)
    # ---- appendices and references
    refs = None
    for p in body.iterchildren(q("w:p")):
        if style_of(p) == "Heading1" and "REFERENCES" in txt(p):
            refs = p
    assert refs is not None
    last = rebuild_references(body, refs)
    for title, md in APPENDICES:
        h = mk_p("", "Heading1", '<w:ind w:left="0" w:firstLine="0"/>')
        set_text(h, title)
        last.addnext(h)
        last = B.insert_after(h, B.fragment_elements(doc, md, src, tmp, orig_nums))
    # appendix sub-headings (custom style) become level-2 headings
    for p in list(body.iterchildren(q("w:p"))):
        if style_of(p) == "AppendixHeading":
            m = re.match(r"^([A-D])\.(\d+)\s+(.*)$", txt(p))
            if m:
                reset_ppr(p, "Heading2")
                set_text(p, f"{m.group(1)}.{m.group(2)}\t{m.group(3).upper()}")
    print("normalising:")
    remove_empties(body, first_h)
    fix_captions(body, first_h, tables)
    fix_figures(body, first_h)
    merge_broken(body, first_h)
    format_body(body, first_h)
    fix_tables(body)
    B.sort_all_ppr(body)

    # ---- contents, lists of tables and figures, sections
    heads, tcaps, fcaps = collect(body)
    front = [sect_para(cover_sect)] + contents_elements(heads, tcaps, fcaps, pages) + [sect_para(parse_xml(sect_xml('<w:pgNumType w:fmt="lowerRoman" w:start="1"/>')))]
    B.insert_after(last_cover, front)
    final_sect = body.find(q("w:sectPr"))
    new_final = parse_xml(sect_xml('<w:pgNumType w:start="1"/>'))
    body.replace(final_sect, new_final)
    B.sort_all_ppr(body)
    secs = doc.sections
    assert len(secs) == 3, len(secs)
    add_page_footer(secs[1])
    add_page_footer(secs[2])
    doc.core_properties.title = "Design and Scale-Up of a Closed Ferrochrome Submerged Arc Furnace from 55 MW to 60 MW"
    doc.save(out)
    return out


# ---------------------------------------------------------------------------------------------------
def to_pdf(docx_path, outdir):
    subprocess.run(["python3", K, "--headless", "--convert-to", "pdf", "--outdir", outdir, docx_path],
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
    return os.path.join(outdir, os.path.basename(docx_path).replace(".docx", ".pdf"))


def page_texts(pdf):
    txt_ = subprocess.run(["pdftotext", "-layout", pdf, "-"], capture_output=True, text=True).stdout
    out = []
    for pg in txt_.split("\f"):
        lines = [l for l in pg.split("\n") if "....." not in l]
        out.append(re.sub(r"\s+", " ", " ".join(lines)).upper())
    return out


def discover(docx_path, pdf):
    d = docx.Document(docx_path)
    body = d.element.body
    pages = page_texts(pdf)
    heads, tcaps, fcaps = collect(body)
    res = {}
    first_h1 = None
    for i, (lvl, t, _) in enumerate(heads):
        if t.startswith("1.\tEXECUTIVE"):
            first_h1 = i
    cur = 0
    front_pages = None
    for i, (lvl, t, _) in enumerate(heads):
        key = re.sub(r"\s+", " ", t.replace("\t", " ")).upper()
        for pg in range(cur, len(pages)):
            if key in pages[pg]:
                if front_pages is None:
                    front_pages = pg  # pages before the first chapter (0-based index of its page)
                res[("H", i)] = pg + 1 - front_pages
                cur = pg
                break
        else:
            print("  not found:", key[:60])
    for kind, caps in (("Table", tcaps), ("Figure", fcaps)):
        cur = front_pages or 0
        for i, c in enumerate(caps):
            key = re.sub(r"\s+", " ", c[:38]).upper()
            for pg in range(cur, len(pages)):
                if key in pages[pg]:
                    res[(kind, i)] = pg + 1 - (front_pages or 0)
                    cur = pg
                    break
            else:
                print("  not found:", key)
    return res, len(pages)


def main(src, out):
    with tempfile.TemporaryDirectory() as tmp:
        p0 = os.path.join(tmp, "pass0.docx")
        assemble(src, p0, tmp=tmp)
        pdf0 = to_pdf(p0, tmp)
        pages, n0 = discover(p0, pdf0)
        p1 = os.path.join(tmp, "pass1.docx")
        assemble(src, p1, pages=pages, tmp=tmp)
        pdf1 = to_pdf(p1, tmp)
        pages2, n1 = discover(p1, pdf1)
        diff = {k: (pages[k], pages2.get(k)) for k in pages if pages2.get(k) != pages[k]}
        print("page-number differences between passes:", len(diff), "| pages:", n0, n1)
        if diff:
            p2 = os.path.join(tmp, "pass2.docx")
            assemble(src, p2, pages=pages2, tmp=tmp)
            import shutil
            shutil.copy(p2, out)
        else:
            import shutil
            shutil.copy(p1, out)
    print("final:", out)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
