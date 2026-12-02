"""Render content.py to report.tex (IEEEtran).   python report/build_report.py"""
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import content as C

ROOT = HERE.parent
ROMAN = ["", "I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI", "XII", "XIII", "XIV", "XV", "XVI"]

def _renumber():
    """IEEE: reference numbers follow first citation. Remap [n] everywhere in content order."""
    def walk(x):
        if isinstance(x, str):
            yield x
        elif isinstance(x, (list, tuple)):
            for y in x:
                yield from walk(y)
    order = []
    for t in [C.ABSTRACT] + list(walk(C.BODY)):
        for n in re.findall(r"\[(\d{1,2})\]", t):
            if int(n) <= len(C.REFS) and int(n) not in order:
                order.append(int(n))
    order += [i for i in range(1, len(C.REFS) + 1) if i not in order]
    m = {old: new for new, old in enumerate(order, 1)}
    sub = lambda t: re.sub(r"\[(\d{1,2})\]", lambda g: f"[{m[int(g.group(1))]}]" if int(g.group(1)) in m else g.group(0), t)

    def conv(x):
        if isinstance(x, str):
            return sub(x)
        if isinstance(x, list):
            return [conv(y) for y in x]
        if isinstance(x, tuple):
            return tuple(conv(y) for y in x)
        return x
    C.ABSTRACT = sub(C.ABSTRACT)
    C.BODY = [conv(b) if b[0] != "code" else b for b in C.BODY]
    C.REFS = [C.REFS[old - 1] for old in order]


_renumber()

# number tables by order of appearance
TAB = {}
for b in C.BODY:
    if b[0] == "table":
        TAB[b[5] if len(b) > 5 else b[1]] = ROMAN[len(TAB) + 1]


def fill_refs(t):
    return re.sub(r"\{tab:(\w+)\}", lambda m: TAB[m.group(1)], t)


# ------------------------------------------------------------------ LaTeX
UNI = {"ω": "$\\omega$", "η": "$\\eta$", "ρ": "$\\rho$", "×": "$\\times$", "±": "$\\pm$", "≈": "$\\approx$", "≤": "$\\le$",
       "≥": "$\\ge$", "−": "$-$", "→": "$\\rightarrow$", "°": "$^\\circ$", "·": "$\\cdot$", "Σ": "$\\Sigma$", "√": "$\\surd$",
       "¼": "$\\frac{1}{4}$", "“": "``", "”": "''", "’": "'", "‘": "`", "–": "--", "—": "---", "ć": "\\'{c}", "ï": "\\\"{i}",
       "⁻": "$^-$", "⁵": "$^5$", "²": "$^2$", "ᵢ": "$_i$", "ᵢ": "$_i$", "₋": "$_-$", "₁": "$_1$", "₂": "$_2$", "ć": "\\'{c}"}


def tex(t, refs=True):
    t = fill_refs(t) if refs else t
    t = t.replace("e^ρ", "\ue000").replace("e^rho", "\ue000").replace("omega=", "ω = ").replace("eta=", "η = ")
    out = []
    for ch in t:
        if ch in "&%#_":
            out.append("\\" + ch)
        elif ch == "$":
            out.append("\\$")
        elif ch in "{}":
            out.append("\\" + ch)
        elif ch == "\\":
            out.append("\\textbackslash{}")
        elif ch == "^":
            out.append("\\^{}")
        elif ch == "~":
            out.append("\\~{}")
        elif ch == "*":
            out.append("$^*$")
        elif ch in "<>|":
            out.append(f"${ch}$")
        elif ch == "\n":
            out.append(" \\\\ ")
        elif ch == "\ue000":
            out.append("$e^{\\rho}$")
        elif ord(ch) > 127:
            if ch not in UNI:
                raise ValueError(f"unmapped unicode {ch!r} in: {t[:60]}")
            out.append(UNI[ch])
        else:
            out.append(ch)
    return "".join(out)


def tex_table(b):
    cap, header, rows, wide = b[1], b[2], b[3], b[4]
    label = b[5] if len(b) > 5 else None
    ncol = len(header)
    long_cols = [i for i in range(ncol) if max(len(str(r[i])) for r in rows + [header]) > 28]
    if long_cols:
        spec = "".join(">{\\raggedright\\arraybackslash}X" if i in long_cols else "l" for i in range(ncol))
    else:
        spec = "l" + "c" * (ncol - 1)
    env = "table*" if wide else "table"
    w = "\\textwidth" if wide else "\\columnwidth"
    tab = ("tabularx", f"{{{w}}}") if long_cols else ("tabular", "")  # tabularx needs at least one X column
    lines = [f"\\begin{{{env}}}[!tb]", "\\caption{" + tex(cap) + "}" + (f"\\label{{tab:{label}}}" if label else ""), "\\centering", "\\scriptsize",
             f"\\begin{{{tab[0]}}}{tab[1]}{{{spec}}}", "\\toprule", " & ".join("\\textbf{" + tex(h) + "}" for h in header) + " \\\\", "\\midrule"]
    lines += [" & ".join(tex(str(c)) for c in r) + " \\\\" for r in rows]
    lines += ["\\bottomrule", f"\\end{{{tab[0]}}}", f"\\end{{{env}}}"]
    return "\n".join(lines)


def build_tex():
    o = []
    o.append("\\documentclass[conference]{IEEEtran}\n\\usepackage[T1]{fontenc}\n\\usepackage{newtxtext,newtxmath}\n"
             "\\usepackage{graphicx,amsmath,booktabs,tabularx,dblfloatfix}\n"
             "\\makeatletter\n\\def\\section{\\@startsection{section}{1}{\\z@}{1.5ex plus 1.5ex minus 0.5ex}"
             "{0.7ex plus 1ex minus 0ex}{\\normalfont\\normalsize\\raggedright\\scshape}}\n\\makeatother\n\\begin{document}")
    o.append("\\title{" + tex(C.TITLE) + "}")
    a = C.AUTHOR.split("\n")
    o.append("\\author{\\IEEEauthorblockN{" + tex(a[0]) + "}\n\\IEEEauthorblockA{" + " \\\\ ".join(tex(x) for x in a[1:]) + "}}")
    o.append("\\maketitle")
    o.append("\\begin{abstract}\n\\mdseries " + tex(C.ABSTRACT) + "\n\\end{abstract}")
    o.append("\\begin{IEEEkeywords}\n\\mdseries path planning, A* algorithm, bidirectional search, variable neighborhood search, reproducibility\n\\end{IEEEkeywords}")
    nfig, neq = 0, 0
    for b in C.BODY:
        k = b[0]
        if k == "h1":
            o.append("\\section{" + tex(b[1]) + "}")
        elif k == "h2":
            o.append("\\subsection{" + tex(b[1]) + "}")
        elif k == "p":
            o.append(tex(b[1]) + "\n")
        elif k in ("bullets", "numbered"):
            env = "itemize" if k == "bullets" else "enumerate"
            o.append(f"\\begin{{{env}}}\n" + "\n".join("\\item " + tex(x) for x in b[1]) + f"\n\\end{{{env}}}")
        elif k == "eq":
            o.append("\\begin{equation}\n" + b[1] + "\n\\end{equation}")
        elif k == "fig":
            nfig += 1
            env, w = ("figure*", "0.95\\textwidth") if b[3] else ("figure", "\\columnwidth")
            o.append(f"\\begin{{{env}}}[!tb]\n\\centering\n\\includegraphics[width={w}]{{../{b[1]}}}\n\\caption{{{tex(b[2])}}}\n\\end{{{env}}}")
        elif k == "figs":
            nfig += 1
            imgs = "\\\\[2pt]\n".join(f"\\includegraphics[width=0.95\\textwidth]{{../{f}}}" for f in b[1])
            o.append(f"\\begin{{figure*}}[!tb]\n\\centering\n{imgs}\n\\caption{{{tex(b[2])}}}\n\\end{{figure*}}")
        elif k == "table":
            o.append(tex_table(b))
        elif k == "code":
            o.append("{\\scriptsize\n\\begin{verbatim}\n" + b[1] + "\n\\end{verbatim}}")
    o.append("\\clearpage\n\\begin{thebibliography}{99}")
    o += [f"\\bibitem{{r{i}}} " + tex(r, refs=False) for i, r in enumerate(C.REFS, 1)]
    o.append("\\end{thebibliography}\n\\end{document}")
    return "\n\n".join(o) + "\n"


# ------------------------------------------------------------------ Word
def build_docx(path):
    from docx import Document
    from docx.enum.section import WD_SECTION
    from docx.enum.table import WD_TABLE_ALIGNMENT
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from docx.shared import Inches, Pt

    doc = Document()
    st = doc.styles["Normal"]
    st.font.name = "Times New Roman"
    st.element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
    st.font.size = Pt(10)
    st.paragraph_format.space_after = Pt(3)

    def page(sec):
        sec.page_width, sec.page_height = Inches(8.5), Inches(11)
        sec.left_margin = sec.right_margin = Inches(0.7)
        sec.top_margin = sec.bottom_margin = Inches(0.8)

    def cols(sec, n):
        sp = sec._sectPr
        for c in sp.findall(qn("w:cols")):
            sp.remove(c)
        c = OxmlElement("w:cols")
        c.set(qn("w:num"), str(n))
        c.set(qn("w:space"), "360")
        sp.append(c)

    page(doc.sections[0])
    cols(doc.sections[0], 1)

    def para(text="", size=10, bold=False, italic=False, align=WD_ALIGN_PARAGRAPH.JUSTIFY, font=None, after=3, before=0):
        p = doc.add_paragraph()
        p.alignment = align
        p.paragraph_format.space_after, p.paragraph_format.space_before = Pt(after), Pt(before)
        r = p.add_run(text)
        r.font.size, r.bold, r.italic = Pt(size), bold, italic
        if font:
            r.font.name = font
            r._element.rPr.rFonts.set(qn("w:eastAsia"), font)
        return p

    C_ = WD_ALIGN_PARAGRAPH.CENTER
    para(C.TITLE, 20, True, align=C_, after=8)
    for i, line in enumerate(C.AUTHOR.split("\n")):
        para(line, 11 if i == 0 else 10, i == 0, i > 0, align=C_, after=1)
    para("", after=4)

    def twocol():
        s = doc.add_section(WD_SECTION.CONTINUOUS)
        cols(s, 2)

    def onecol():
        s = doc.add_section(WD_SECTION.CONTINUOUS)
        cols(s, 1)

    twocol()
    p = para("", 9, align=WD_ALIGN_PARAGRAPH.JUSTIFY)
    r = p.add_run("Abstract—"); r.bold = r.italic = True; r.font.size = Pt(9)
    r = p.add_run(C.ABSTRACT); r.bold = True; r.font.size = Pt(9)
    p = para("", 9)
    r = p.add_run("Index Terms—"); r.bold = r.italic = True; r.font.size = Pt(9)
    r = p.add_run("path planning, A* algorithm, bidirectional search, variable neighborhood search, reproducibility"); r.italic = True; r.font.size = Pt(9)

    def shade(cell, color):
        tcPr = cell._tc.get_or_add_tcPr()
        sh = OxmlElement("w:shd"); sh.set(qn("w:val"), "clear"); sh.set(qn("w:color"), "auto"); sh.set(qn("w:fill"), color)
        tcPr.append(sh)

    def table(b):
        cap, header, rows = b[1], b[2], b[3]
        para(f"TABLE {TAB[b[5] if len(b) > 5 else b[1]]}", 8, align=C_, after=0, before=4)
        para(cap.upper() if len(cap) < 60 else cap, 8, align=C_, after=2)
        t = doc.add_table(rows=1, cols=len(header))
        t.style = "Table Grid"
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        for i, h in enumerate(header):
            c = t.rows[0].cells[i]; c.text = ""
            r = c.paragraphs[0].add_run(h); r.bold = True; r.font.size = Pt(7.5)
            shade(c, "D9E2F3")
        for row in rows:
            cells = t.add_row().cells
            for i, v in enumerate(row):
                cells[i].text = ""
                cp = cells[i].paragraphs[0]
                cp.paragraph_format.space_after = Pt(0)
                cp.add_run(str(v)).font.size = Pt(7.5)
        para("", 4, after=2)

    nfig = [0]
    neq = [0]
    for b in C.BODY:
        k = b[0]
        if k == "h1":
            n = sum(1 for x in C.BODY[:C.BODY.index(b)] if x[0] == "h1") + 1
            para(f"{ROMAN[n]}. {b[1].upper()}", 10, True, align=C_, after=3, before=8)
        elif k == "h2":
            idx = C.BODY.index(b)
            letter = chr(ord("A") + sum(1 for x in C.BODY[:idx][::-1][:next(i for i, x in enumerate(C.BODY[:idx][::-1] + [("h1",)]) if x[0] == "h1")] if x[0] == "h2"))
            para(f"{letter}. {b[1]}", 10, False, True, align=WD_ALIGN_PARAGRAPH.LEFT, after=2, before=4)
        elif k == "p":
            para(fill_refs(b[1]))
        elif k in ("bullets", "numbered"):
            for i, x in enumerate(b[1], 1):
                p = para(("• " if k == "bullets" else f"{i}) ") + fill_refs(x))
                p.paragraph_format.left_indent = Inches(0.18)
                p.paragraph_format.first_line_indent = Inches(-0.18)
        elif k == "eq":
            neq[0] += 1
            p = para(f"{b[2]}\t({neq[0]})", 10, italic=True, align=WD_ALIGN_PARAGRAPH.LEFT, after=4)
            p.paragraph_format.tab_stops.add_tab_stop(Inches(3.35), alignment=2)
        elif k == "fig":
            nfig[0] += 1
            if b[3]:
                onecol()
            doc.add_picture(str(ROOT / b[1]), width=Inches(6.9 if b[3] else 3.3))
            doc.paragraphs[-1].alignment = C_
            para(f"Fig. {nfig[0]}. {b[2]}", 8, align=C_, after=4)
            if b[3]:
                twocol()
        elif k == "figs":
            nfig[0] += 1
            onecol()
            for f in b[1]:
                doc.add_picture(str(ROOT / f), width=Inches(6.9))
                doc.paragraphs[-1].alignment = C_
            para(f"Fig. {nfig[0]}. {b[2]}", 8, align=C_, after=4)
            twocol()
        elif k == "table":
            if b[4]:
                onecol(); table(b); twocol()
            else:
                table(b)
        elif k == "code":
            for line in b[1].split("\n"):
                para(line, 7, align=WD_ALIGN_PARAGRAPH.LEFT, font="Courier New", after=0)
            para("", 4, after=2)
    para("REFERENCES", 10, True, align=C_, after=3, before=8)
    for i, r in enumerate(C.REFS, 1):
        p = para(f"[{i}] {r}", 8, align=WD_ALIGN_PARAGRAPH.JUSTIFY, after=1)
        p.paragraph_format.left_indent = Inches(0.3)
        p.paragraph_format.first_line_indent = Inches(-0.3)
    doc.save(path)


if __name__ == "__main__":
    (HERE / "report.tex").write_text(build_tex())
    print("wrote report.tex  (compile: tectonic report/report.tex)")
