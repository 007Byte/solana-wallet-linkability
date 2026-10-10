"""Word helpers for the technical document (python-docx plus the few pieces of WordprocessingML it lacks):
numbered headings, generated table of contents and lists of figures and tables (real TOC fields with cached
entries), caption fields, a table style with a repeated header row, landscape sections, alt text, hyperlinks,
running header and page numbers, document properties. No content lives here.
"""
import copy
import re
from pathlib import Path

from docx import Document
from docx.enum.section import WD_ORIENT, WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Emu, Inches, Pt, RGBColor

INK = RGBColor(0x0B, 0x0B, 0x0B)
ACCENT = RGBColor(0x12, 0x3F, 0x7A)
MUTED = RGBColor(0x52, 0x51, 0x4E)
REPO_URL = "https://github.com/007Byte/solana-wallet-linkability"

GO_STRINGS = ["RUN-VALIDATION-ONCE", "RUN-LOCKED-TEST-ONCE", "BUILD-TEST-DENYLIST-ONCE", "PREP-TEST-PLACEBO-ONLY"]


def clean(text):
    """Safety and hygiene filter applied to every string copied from the repository:
    go strings are masked, paths into the private folder are replaced by a description, long hashes are
    shortened, characters that XML cannot hold are dropped. Numbers are never touched."""
    t = str(text)
    for g in GO_STRINGS:
        t = t.replace(g, "[go string]")
    t = re.sub(r"`?private/kol_registry\.csv`?", "the private seed registry", t)
    t = re.sub(r"`?seeds/kol_seed\.parquet`?", "the pseudonymised seed table", t)
    t = re.sub(r"`?private/[\w\-\*\.]+`?", "a file in the git-ignored private folder", t)
    t = re.sub(r"`private/`|\bprivate/(?=\W|$)", "the git-ignored private folder", t)
    t = re.sub(r"\b([0-9a-f]{12})[0-9a-f]{20,60}\b", r"\1...", t)
    t = t.replace("→", "->")
    return "".join(ch for ch in t if ch in "\n\t" or ord(ch) >= 32)


PPR_AFTER_NUMPR = ["suppressLineNumbers", "pBdr", "shd", "tabs", "suppressAutoHyphens", "kinsoku", "wordWrap", "overflowPunct", "topLinePunct", "autoSpaceDE", "autoSpaceDN", "bidi",
                   "adjustRightInd", "snapToGrid", "spacing", "ind", "contextualSpacing", "mirrorIndents", "suppressOverlap", "jc", "textDirection", "textAlignment", "textboxTightWrap",
                   "outlineLvl", "divId", "cnfStyle", "rPr", "sectPr", "pPrChange"]


def insert_before(parent, el, successors):
    """Insert el before the first existing child named in successors (schema order), else append."""
    for name in successors:
        nxt = parent.find(qn("w:" + name))
        if nxt is not None:
            nxt.addprevious(el)
            return
    parent.append(el)


class Doc:
    def __init__(self, title, subject, author, commit, repo_files=()):
        self.d = Document()
        self.commit = commit
        self.repo_files = set(repo_files)
        self.headings, self.captions = [], []   # for the generated lists
        self.n_fig = self.n_tab = 0
        self._bm = 100
        self._h = [0, 0, 0]
        self.sources = []                        # (kind, number, caption, sources)
        self._styles()
        self._numbering()
        sec = self.d.sections[0]
        sec.page_width, sec.page_height = Inches(8.5), Inches(11)
        for a in ("left_margin", "right_margin"):
            setattr(sec, a, Inches(1))
        sec.top_margin, sec.bottom_margin = Inches(0.95), Inches(0.9)
        cp = self.d.core_properties
        cp.title, cp.subject, cp.author, cp.keywords = title, subject, author, "Solana; wallet linkability; privacy measurement; pre-registration; MELT"
        cp.comments = f"Generated from repository commit {commit} by docs/technical_document/build.py"
        cp.category = "Technical record"
        self.title = title

    # ------------------------------------------------------------------ styles
    def _styles(self):
        st = self.d.styles
        n = st["Normal"]
        n.font.name, n.font.size, n.font.color.rgb = "Calibri", Pt(10.5), INK
        n.element.rPr.rFonts.set(qn("w:eastAsia"), "Calibri")
        n.paragraph_format.space_after, n.paragraph_format.line_spacing = Pt(6), 1.08
        for lvl, size, before, after in ((1, 17, 18, 8), (2, 13, 14, 5), (3, 11, 10, 3)):
            h = st[f"Heading {lvl}"]
            h.font.name, h.font.size, h.font.bold, h.font.color.rgb = "Calibri", Pt(size), True, ACCENT
            h.element.rPr.rFonts.set(qn("w:asciiTheme"), "")
            for a in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"):
                if h.element.rPr.rFonts.get(qn(a)) is not None:
                    del h.element.rPr.rFonts.attrib[qn(a)]
            h.element.rPr.rFonts.set(qn("w:ascii"), "Calibri"); h.element.rPr.rFonts.set(qn("w:hAnsi"), "Calibri")
            h.paragraph_format.space_before, h.paragraph_format.space_after = Pt(before), Pt(after)
            h.paragraph_format.keep_with_next = True
        st["Heading 1"].paragraph_format.page_break_before = True

        def para(name, base="Normal", size=None, italic=None, bold=None, color=None, before=None, after=None, keep=None, align=None, font=None, left=None):
            s = st.add_style(name, 1)
            s.base_style = st[base]
            if size: s.font.size = Pt(size)
            if italic is not None: s.font.italic = italic
            if bold is not None: s.font.bold = bold
            if color is not None: s.font.color.rgb = color
            if font: s.font.name = font
            if before is not None: s.paragraph_format.space_before = Pt(before)
            if after is not None: s.paragraph_format.space_after = Pt(after)
            if keep is not None: s.paragraph_format.keep_with_next = keep
            if align is not None: s.paragraph_format.alignment = align
            if left is not None: s.paragraph_format.left_indent = Inches(left)
            return s
        cap = st["Caption"]
        cap.font.name, cap.font.size, cap.font.bold, cap.font.italic, cap.font.color.rgb = "Calibri", Pt(9), False, False, MUTED
        cap.paragraph_format.space_before, cap.paragraph_format.space_after = Pt(4), Pt(10)
        para("Table Caption", "Caption", before=10, after=4, keep=True)
        para("Table Text", size=8.5, after=0, before=0)
        st["Table Text"].paragraph_format.line_spacing = 1.0
        para("Table Text Small", "Table Text", size=8)
        para("Table Head", "Table Text", bold=True)
        para("Table Head Small", "Table Text Small", bold=True)
        para("Formula", size=10, font="Cambria Math", before=2, after=6, left=0.35)
        para("Quote Block", size=10.5, italic=True, before=2, after=8, left=0.3)
        st["Quote Block"].paragraph_format.right_indent = Inches(0.3)
        para("Note", size=9.5, color=MUTED, after=6)
        para("Front Title", size=26, bold=True, color=ACCENT, after=6)
        para("Front Sub", size=13, color=MUTED, after=4)
        para("Unnumbered Heading", "Heading 1")
        para("Appendix Heading", "Heading 1")
        para("Figure Para", after=0, keep=True, align=WD_ALIGN_PARAGRAPH.CENTER)
        c = st.add_style("Code Char", 2)
        c.font.name, c.font.size = "Consolas", Pt(9)
        for nm in ("List Bullet", "List Number"):
            st[nm].font.name = "Calibri"
            st[nm].paragraph_format.space_after = Pt(3)
        for lvl in (1, 2, 3):
            try:
                t = st[f"TOC {lvl}"]
            except KeyError:
                t = st.add_style(f"TOC {lvl}", 1)
            t.base_style = st["Normal"]
            t.font.size = Pt(10.5 if lvl == 1 else 10)
            t.font.bold = lvl == 1
            t.paragraph_format.left_indent = Inches(0.22 * (lvl - 1))
            t.paragraph_format.space_after = Pt(2 if lvl > 1 else 3)
            t.paragraph_format.space_before = Pt(4 if lvl == 1 else 0)
        try:
            tf = st["Table of Figures"]
        except KeyError:
            tf = st.add_style("Table of Figures", 1)
        tf.base_style = st["Normal"]
        tf.font.size = Pt(9.5)
        tf.paragraph_format.space_after = Pt(2)
        # table style: header row shaded and bold, thin horizontal rules (formatting lives in the style, not in cells)
        st.element.append(parse_xml(
            f'<w:style {nsdecls("w")} w:type="table" w:customStyle="1" w:styleId="TDTable"><w:name w:val="TD Table"/><w:basedOn w:val="TableNormal"/><w:uiPriority w:val="59"/>'
            '<w:tblPr><w:tblBorders><w:top w:val="single" w:sz="8" w:space="0" w:color="123F7A"/><w:bottom w:val="single" w:sz="8" w:space="0" w:color="123F7A"/>'
            '<w:insideH w:val="single" w:sz="4" w:space="0" w:color="C9C8C2"/><w:insideV w:val="single" w:sz="4" w:space="0" w:color="E3E2DC"/></w:tblBorders>'
            '<w:tblCellMar><w:top w:w="35" w:type="dxa"/><w:left w:w="70" w:type="dxa"/><w:bottom w:w="35" w:type="dxa"/><w:right w:w="70" w:type="dxa"/></w:tblCellMar></w:tblPr>'
            '<w:tblStylePr w:type="firstRow"><w:rPr><w:b/></w:rPr><w:tcPr><w:tcBorders><w:bottom w:val="single" w:sz="8" w:space="0" w:color="123F7A"/></w:tcBorders>'
            '<w:shd w:val="clear" w:color="auto" w:fill="E4EDF8"/></w:tcPr></w:tblStylePr></w:style>'))

    def _numbering(self):
        """Multilevel numbering bound to Heading 1 to 3 (1, 1.1, 1.1.1); the unnumbered and appendix heading styles opt out."""
        npart = self.d.part.numbering_part.element
        npart.append(parse_xml(
            f'<w:abstractNum {nsdecls("w")} w:abstractNumId="90"><w:multiLevelType w:val="multilevel"/>'
            '<w:lvl w:ilvl="0"><w:start w:val="1"/><w:numFmt w:val="decimal"/><w:pStyle w:val="Heading1"/><w:lvlText w:val="%1"/><w:lvlJc w:val="left"/><w:pPr><w:ind w:left="432" w:hanging="432"/></w:pPr></w:lvl>'
            '<w:lvl w:ilvl="1"><w:start w:val="1"/><w:numFmt w:val="decimal"/><w:pStyle w:val="Heading2"/><w:lvlText w:val="%1.%2"/><w:lvlJc w:val="left"/><w:pPr><w:ind w:left="576" w:hanging="576"/></w:pPr></w:lvl>'
            '<w:lvl w:ilvl="2"><w:start w:val="1"/><w:numFmt w:val="decimal"/><w:pStyle w:val="Heading3"/><w:lvlText w:val="%1.%2.%3"/><w:lvlJc w:val="left"/><w:pPr><w:ind w:left="720" w:hanging="720"/></w:pPr></w:lvl>'
            '</w:abstractNum>'))
        npart.append(parse_xml(f'<w:num {nsdecls("w")} w:numId="90"><w:abstractNumId w:val="90"/></w:num>'))
        # abstractNum elements must precede num elements
        for an in npart.findall(qn("w:abstractNum")):
            npart.remove(an); npart.insert(0, an)
        for lvl in (1, 2, 3):
            ppr = self.d.styles[f"Heading {lvl}"].element.get_or_add_pPr()
            insert_before(ppr, parse_xml(f'<w:numPr {nsdecls("w")}><w:ilvl w:val="{lvl - 1}"/><w:numId w:val="90"/></w:numPr>'), PPR_AFTER_NUMPR)
        for nm in ("Unnumbered Heading", "Appendix Heading"):
            ppr = self.d.styles[nm].element.get_or_add_pPr()
            insert_before(ppr, parse_xml(f'<w:numPr {nsdecls("w")}><w:numId w:val="0"/></w:numPr>'), PPR_AFTER_NUMPR)
            insert_before(ppr, parse_xml(f'<w:outlineLvl {nsdecls("w")} w:val="0"/>'), PPR_AFTER_NUMPR[PPR_AFTER_NUMPR.index("divId"):])

    # ------------------------------------------------------------------ inline text
    def runs(self, p, text, small=False, link_files=False):
        """Minimal inline markdown: **bold**, *italic*, `code` (repository paths in code become hyperlinks when asked)."""
        text = clean(text)
        for tok in re.split(r"(\*\*.+?\*\*|`[^`]+`|(?<![\w*])\*[^*\s][^*]*?\*(?![\w*]))", text):
            if not tok:
                continue
            if tok.startswith("**") and tok.endswith("**") and len(tok) > 4:
                self._subruns(p, tok[2:-2], bold=True, link_files=link_files)
            elif tok.startswith("`") and tok.endswith("`"):
                path = tok[1:-1]
                if link_files and path in self.repo_files:
                    self.link(p, path, f"{REPO_URL}/blob/{self.commit}/{path}", code=True)
                else:
                    r = p.add_run(path); r.style = "Code Char"
                    if small: r.font.size = Pt(7.5)
            elif tok.startswith("*") and tok.endswith("*") and len(tok) > 2:
                p.add_run(tok[1:-1]).italic = True
            else:
                p.add_run(tok)
        return p

    def _subruns(self, p, text, bold=False, link_files=False):
        for tok in re.split(r"(`[^`]+`)", text):
            if not tok:
                continue
            if tok.startswith("`"):
                r = p.add_run(tok[1:-1]); r.style = "Code Char"; r.bold = bold
            else:
                p.add_run(tok).bold = bold

    def link(self, p, text, url, code=False):
        rid = p.part.relate_to(url, "http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink", is_external=True)
        h = OxmlElement("w:hyperlink"); h.set(qn("r:id"), rid)
        r = OxmlElement("w:r"); rpr = OxmlElement("w:rPr")
        if code:
            rs = OxmlElement("w:rStyle"); rs.set(qn("w:val"), "CodeChar"); rpr.append(rs)
        c = OxmlElement("w:color"); c.set(qn("w:val"), "123F7A"); rpr.append(c)
        u = OxmlElement("w:u"); u.set(qn("w:val"), "single"); rpr.append(u)
        r.append(rpr)
        t = OxmlElement("w:t"); t.text = text; t.set(qn("xml:space"), "preserve"); r.append(t)
        h.append(r); p._p.append(h)

    def _bookmark(self, p, name):
        self._bm += 1
        s = OxmlElement("w:bookmarkStart"); s.set(qn("w:id"), str(self._bm)); s.set(qn("w:name"), name)
        e = OxmlElement("w:bookmarkEnd"); e.set(qn("w:id"), str(self._bm))
        p._p.insert(1 if p._p.pPr is not None else 0, s); p._p.append(e)

    def _field(self, p, instr, cached="", bold=None):
        for kind in ("begin", None, "separate", "text", "end"):
            r = OxmlElement("w:r")
            if bold:
                rpr = OxmlElement("w:rPr"); rpr.append(OxmlElement("w:b")); r.append(rpr)
            if kind in ("begin", "separate", "end"):
                f = OxmlElement("w:fldChar"); f.set(qn("w:fldCharType"), kind); r.append(f)
            elif kind is None:
                i = OxmlElement("w:instrText"); i.set(qn("xml:space"), "preserve"); i.text = f" {instr} "; r.append(i)
            else:
                t = OxmlElement("w:t"); t.text = cached; r.append(t)
            p._p.append(r)

    # ------------------------------------------------------------------ blocks
    def h(self, level, text, numbered=True, style=None):
        text = clean(text)
        if style:
            p = self.d.add_paragraph(text, style=style); num = ""
        else:
            p = self.d.add_heading(text, level=level)
            self._h[level - 1] += 1
            for i in range(level, 3):
                self._h[i] = 0
            num = ".".join(str(x) for x in self._h[:level])
        name = f"_Toc{len(self.headings) + 1000}"
        self._bookmark(p, name)
        self.headings.append({"level": level, "text": text, "num": num, "bm": name})
        return p

    def p(self, text="", style=None, link_files=False):
        p = self.d.add_paragraph(style=style)
        return self.runs(p, text, link_files=link_files)

    def bullets(self, items, style="List Bullet"):
        for it in items:
            self.runs(self.d.add_paragraph(style=style), it)

    def numbered(self, items):
        # manual numerals keep each list independent (Word's List Number continues across lists)
        for i, it in enumerate(items, 1):
            p = self.d.add_paragraph(style="Normal")
            p.paragraph_format.left_indent, p.paragraph_format.first_line_indent = Inches(0.3), Inches(-0.3)
            p.paragraph_format.space_after = Pt(3)
            p.add_run(f"{i}.\t")
            self.runs(p, it)

    def quote(self, text):
        return self.p(text, style="Quote Block")

    def note(self, text):
        return self.p(text, style="Note")

    def formula(self, text):
        p = self.d.add_paragraph(style="Formula")
        p.add_run(clean(text))
        return p

    def page_break(self):
        self.d.add_paragraph().add_run().add_break(WD_BREAK.PAGE)

    def _caption(self, kind, text, sources, style):
        if kind == "Figure":
            self.n_fig += 1; n = self.n_fig
        else:
            self.n_tab += 1; n = self.n_tab
        p = self.d.add_paragraph(style=style)
        name = f"_Cap{kind[0]}{n}"
        p.add_run(f"{kind} ").bold = True
        self._field(p, f"SEQ {kind} \\* ARABIC", str(n), bold=True)
        p.add_run(". ").bold = True
        self.runs(p, text)
        if sources:
            p.add_run(" Source: ")
            for i, s in enumerate(sources):
                if i:
                    p.add_run("; ")
                self.runs(p, f"`{s}`" if re.match(r"^[\w./\-*]+$", s) else s, link_files=True)
            p.add_run(".")
        self._bookmark(p, name)
        self.captions.append({"kind": kind, "n": n, "text": clean(re.sub(r"[*`]", "", text)), "bm": name})
        self.sources.append((kind, n, clean(re.sub(r"[*`]", "", text)), list(sources or [])))
        return n

    def figure(self, path, caption, sources, alt, width_in=6.5):
        p = self.d.add_paragraph(style="Figure Para")
        run = p.add_run()
        pic = run.add_picture(str(path), width=Inches(width_in))
        # keep tall figures on one page
        max_h = Inches(7.6)
        if pic.height > max_h:
            ratio = max_h / pic.height
            pic.height, pic.width = max_h, int(pic.width * ratio)
        dp = run._r.xpath(".//wp:docPr")[0]
        dp.set("descr", clean(alt)); dp.set("title", clean(caption)[:120])
        return self._caption("Figure", caption, sources, "Caption")

    def table(self, header, rows, widths, caption, sources, small=False, align=None, bold_first_col=False, link_files=False):
        """header: list of str; rows: list of list of str (inline markdown allowed); widths in inches (sum = text width)."""
        n = self._caption("Table", caption, sources, "Table Caption")
        t = self.d.add_table(rows=1, cols=len(header))
        t.style = self.d.styles["TD Table"]
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        t.autofit = False
        tblPr = t._tbl.tblPr
        look = tblPr.find(qn("w:tblLook"))
        if look is None:
            look = OxmlElement("w:tblLook"); tblPr.append(look)
        for a, v in (("w:firstRow", "1"), ("w:lastRow", "0"), ("w:firstColumn", "0"), ("w:lastColumn", "0"), ("w:noHBand", "1"), ("w:noVBand", "1")):
            look.set(qn(a), v)
        grid = t._tbl.tblGrid
        for gc, w in zip(grid.findall(qn("w:gridCol")), widths):
            gc.set(qn("w:w"), str(int(w * 1440)))
        body_style = "Table Text Small" if small else "Table Text"
        head_style = "Table Head Small" if small else "Table Head"

        def fill(row, cells, style, is_head=False):
            for i, (c, txt) in enumerate(zip(row.cells, cells)):
                c.width = Inches(widths[i])
                p = c.paragraphs[0]
                p.style = self.d.styles[style]
                if align and align[i] == "r" and not is_head:
                    p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
                elif align and align[i] == "c":
                    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                txt = "" if txt is None else str(txt)
                if bold_first_col and i == 0 and not is_head and not txt.startswith("**"):
                    txt = f"**{txt}**"
                self.runs(p, txt, small=small, link_files=link_files)
        fill(t.rows[0], header, head_style, True)
        trPr = t.rows[0]._tr.get_or_add_trPr()
        trPr.append(OxmlElement("w:tblHeader"))
        cs = OxmlElement("w:cantSplit"); trPr.append(cs)
        for r in rows:
            row = t.add_row()
            fill(row, r, body_style)
            if sum(len(str(x)) for x in r) < 900:
                row._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
        sp = self.d.add_paragraph(style="Table Text")
        sp.paragraph_format.space_after = Pt(6)
        return n

    # ------------------------------------------------------------------ sections, header, footer
    def section(self, landscape=False):
        s = self.d.add_section(WD_SECTION.NEW_PAGE)
        if landscape:
            s.orientation, s.page_width, s.page_height = WD_ORIENT.LANDSCAPE, Inches(11), Inches(8.5)
        else:
            s.orientation, s.page_width, s.page_height = WD_ORIENT.PORTRAIT, Inches(8.5), Inches(11)
        s.left_margin = s.right_margin = Inches(1)
        s.top_margin, s.bottom_margin = Inches(0.95), Inches(0.9)
        return s

    def header_footer(self, header_text):
        for i, s in enumerate(self.d.sections):
            s.different_first_page_header_footer = (i == 0)
            if i > 0:
                s.header.is_linked_to_previous = True
                s.footer.is_linked_to_previous = True
                continue
            hp = s.header.paragraphs[0]
            hp.text = ""
            r = hp.add_run(header_text); r.font.size = Pt(8.5); r.font.color.rgb = MUTED
            ppr = hp._p.get_or_add_pPr()
            insert_before(ppr, parse_xml(f'<w:pBdr {nsdecls("w")}><w:bottom w:val="single" w:sz="4" w:space="3" w:color="C9C8C2"/></w:pBdr>'), PPR_AFTER_NUMPR[PPR_AFTER_NUMPR.index("shd"):])
            fp = s.footer.paragraphs[0]
            fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
            r = fp.add_run("Page "); r.font.size = Pt(8.5); r.font.color.rgb = MUTED
            self._field(fp, "PAGE", "1")
            r = fp.add_run(" of "); r.font.size = Pt(8.5); r.font.color.rgb = MUTED
            self._field(fp, "NUMPAGES", "1")

    # ------------------------------------------------------------------ generated lists (TOC fields with cached entries)
    def toc_placeholder(self, kind):
        p = self.d.add_paragraph()
        p.add_run(f"[[{kind}]]")
        return p

    def fill_lists(self, pages):
        """Replace the placeholders by real TOC fields whose cached entries are built from the headings and captions
        of this document (page numbers from the rendered PDF when available). Word refreshes them with F9."""
        body = self.d.element.body
        for p in list(body.iter(qn("w:p"))):
            txt = "".join(t.text or "" for t in p.iter(qn("w:t")))
            if txt not in ("[[TOC]]", "[[LOF]]", "[[LOT]]"):
                continue
            if txt == "[[TOC]]":
                instr = 'TOC \\o "1-3" \\h \\z \\u'
                entries = [(f"TOC {h['level']}", (h["num"] + "  " if h["num"] else "") + h["text"], h["bm"]) for h in self.headings if h["level"] <= 3 and h.get("toc", True)]
            else:
                kind = "Figure" if txt == "[[LOF]]" else "Table"
                instr = f'TOC \\h \\z \\c "{kind}"'
                entries = [("Table of Figures", f"{kind} {c['n']}. " + (c["text"] if len(c["text"]) < 150 else c["text"][:147].rsplit(" ", 1)[0] + " ..."), c["bm"])
                           for c in self.captions if c["kind"] == kind]
            new = []
            for i, (style, text, bm) in enumerate(entries):
                q = OxmlElement("w:p")
                ppr = OxmlElement("w:pPr"); ps = OxmlElement("w:pStyle"); ps.set(qn("w:val"), style.replace(" ", "")); ppr.append(ps)
                tabs = OxmlElement("w:tabs"); tab = OxmlElement("w:tab"); tab.set(qn("w:val"), "right"); tab.set(qn("w:leader"), "dot"); tab.set(qn("w:pos"), "9350")
                tabs.append(tab); ppr.append(tabs); q.append(ppr)
                if i == 0:
                    for kind_ in ("begin", "instr", "separate"):
                        r = OxmlElement("w:r")
                        if kind_ == "instr":
                            it = OxmlElement("w:instrText"); it.set(qn("xml:space"), "preserve"); it.text = f" {instr} "; r.append(it)
                        else:
                            f = OxmlElement("w:fldChar"); f.set(qn("w:fldCharType"), kind_); r.append(f)
                        q.append(r)
                hl = OxmlElement("w:hyperlink"); hl.set(qn("w:anchor"), bm); hl.set(qn("w:history"), "1")
                r = OxmlElement("w:r"); t = OxmlElement("w:t"); t.set(qn("xml:space"), "preserve"); t.text = text; r.append(t); hl.append(r)
                r = OxmlElement("w:r"); r.append(OxmlElement("w:tab")); hl.append(r)
                r = OxmlElement("w:r"); t = OxmlElement("w:t"); t.text = str(pages.get(bm, "")); r.append(t); hl.append(r)
                q.append(hl)
                if i == len(entries) - 1:
                    r = OxmlElement("w:r"); f = OxmlElement("w:fldChar"); f.set(qn("w:fldCharType"), "end"); r.append(f); q.append(r)
                new.append(q)
            for q in new:
                p.addprevious(q)
            body.remove(p) if p.getparent() is body else p.getparent().remove(p)

    def save(self, path):
        self.d.save(str(path))
