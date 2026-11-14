// Builds paper_draft_v1.docx in an ACM sigconf-like two-column layout from part*.md.
// Usage (docx installed outside the repo):  NODE_PATH=<dir>/node_modules node build_docx.js
// Source syntax: "## " section, "### " subsection, "- " bullet, "1. " numbered item,
// "Table:"/"Table*:" caption followed by "|" rows (first row = header; * = full width),
// "Figure:"/"Figure*:" path | caption, "@eq:" display line, "@ccs:", "@keywords:", "@appendix",
// inline **bold**, *italic*, `code`; [TODO ...] and [CHECK ...] are highlighted.
const fs = require("fs");
const path = require("path");
const {
  Document, Packer, Paragraph, TextRun, ImageRun, Table, TableRow, TableCell, Header, Footer,
  AlignmentType, WidthType, BorderStyle, SectionType, LevelFormat, PageNumber, TableLayoutType,
  PositionalTab, PositionalTabAlignment, PositionalTabRelativeTo, PositionalTabLeader, Tab,
  VerticalAlign, LineRuleType,
} = require("docx");

const HERE = __dirname;
const SERIF = "Times New Roman";
const SANS = "Calibri";
const BODY = 18; // 9 pt
const LINE = 216; // exact line pitch in twips (10.8 pt)
const PAGE = { width: 12240, height: 15840 };
const MARGIN = { top: 1180, bottom: 1080, left: 1080, right: 1080, header: 620, footer: 560 };
const TEXT_W = PAGE.width - MARGIN.left - MARGIN.right; // 10080 = 7.0 in
const GUTTER = 475; // 0.33 in
const COL_W = Math.floor((TEXT_W - GUTTER) / 2); // about 3.335 in

const src = fs.readdirSync(HERE).filter((f) => /^part\d.*\.md$/.test(f)).sort()
  .map((f) => fs.readFileSync(path.join(HERE, f), "utf8")).join("\n\n");
const lines = src.replace(/\r/g, "").split("\n");

// ---------------------------------------------------------------- inline runs
function runs(text, base = {}) {
  const out = [];
  const re = /(\*\*[^*]+\*\*|\*[^*\s][^*]*\*|`[^`]+`|\[(?:TODO|CHECK)[^\]]*\])/g;
  let last = 0;
  let m;
  const push = (t, extra = {}) => { if (t) out.push(new TextRun({ text: t, font: SERIF, size: BODY, ...base, ...extra })); };
  while ((m = re.exec(text))) {
    push(text.slice(last, m.index));
    const tok = m[0];
    if (tok.startsWith("**")) push(tok.slice(2, -2), { bold: true });
    else if (tok.startsWith("`")) push(tok.slice(1, -1), { font: "Consolas", size: (base.size || BODY) - 2 });
    else if (tok.startsWith("[")) push(tok, { highlight: "yellow", bold: true });
    else push(tok.slice(1, -1), { italics: true });
    last = m.index + tok.length;
  }
  push(text.slice(last));
  return out;
}

// ---------------------------------------------------------------- block builders
let indentNext = false;
function para(text) {
  const p = new Paragraph({
    children: runs(text),
    alignment: AlignmentType.JUSTIFIED,
    spacing: { before: 0, after: 0, line: LINE, lineRule: LineRuleType.EXACT },
    indent: indentNext ? { firstLine: 170 } : undefined,
  });
  indentNext = true;
  return p;
}
function heading(text, level) {
  indentNext = false;
  const size = level === 1 ? 21 : 18;
  return new Paragraph({
    children: [new TextRun({ text, font: SANS, bold: true, size })],
    spacing: { before: level === 1 ? 220 : 150, after: level === 1 ? 80 : 50 },
    keepNext: true, keepLines: true,
  });
}
function bullet(text) {
  indentNext = false;
  return new Paragraph({
    children: runs(text),
    numbering: { reference: "bullets", level: 0 },
    alignment: AlignmentType.JUSTIFIED,
    spacing: { before: 20, after: 20, line: LINE, lineRule: LineRuleType.EXACT },
  });
}
function numbered(num, text) {
  indentNext = false;
  return new Paragraph({
    children: [new TextRun({ text: num, font: SERIF, size: BODY }), new TextRun({ children: [new Tab()], font: SERIF, size: BODY }), ...runs(text)],
    tabStops: [{ type: "left", position: 260 }],
    indent: { left: 260, hanging: 260 },
    alignment: AlignmentType.JUSTIFIED,
    spacing: { before: 20, after: 20, line: LINE, lineRule: LineRuleType.EXACT },
  });
}
function equation(text) {
  indentNext = false;
  return new Paragraph({
    children: runs(text, { italics: true }),
    alignment: AlignmentType.CENTER,
    spacing: { before: 80, after: 80 },
  });
}
let tableNo = 0;
let figNo = 0;
function caption(label, text, before, after) {
  return new Paragraph({
    children: [new TextRun({ text: `${label}: `, font: SERIF, size: 16, bold: true }), ...runs(text, { size: 16, bold: true })],
    alignment: AlignmentType.JUSTIFIED,
    spacing: { before, after, line: 196, lineRule: LineRuleType.EXACT },
    keepNext: label.startsWith("Table"),
    keepLines: true,
  });
}
function plain(t) { return t.replace(/\*\*|`/g, "").replace(/\*/g, ""); }
function buildTable(cap, rows, wide) {
  tableNo += 1;
  indentNext = false;
  const width = wide ? TEXT_W : COL_W;
  // Keep each interval on one line: no break after the comma inside (...) or [...].
  const glue = (c) => c.replace(/([(\[][^()\[\]]*)/g, (m) => m.replace(/, /g, ", "))
    .replace(/(\d) \/ (\d)/g, "$1 / $2");
  const cells = rows.map((r) => r.replace(/^\s*\|/, "").replace(/\|\s*$/, "").split("|").map((c) => glue(c.trim())));
  const ncol = cells[0].length;
  // Minimum width per column = its longest unbreakable word (header words count bold);
  // the remaining width is shared by a blend of the longest and the mean cell length.
  const CH = 78; // twips per character at 7.5 pt Times, roughly
  const PAD = 120;
  const mins = [];
  const weights = [];
  for (let j = 0; j < ncol; j++) {
    let mx = 0; let sum = 0; let word = 0;
    cells.forEach((r, i) => {
      const txt = plain(r[j] || "");
      const len = txt.length * (i === 0 ? 0.6 : 1);
      mx = Math.max(mx, len); sum += len;
      txt.split(/[ \t]+/).forEach((w) => { word = Math.max(word, w.length * (i === 0 ? 1.12 : 1)); });
    });
    mins.push(Math.ceil(word * CH + PAD));
    weights.push(Math.min(46, Math.max(3, 0.5 * mx + 0.5 * (sum / cells.length))));
  }
  let minTot = mins.reduce((a, b) => a + b, 0);
  let widths;
  if (minTot >= width) {
    widths = mins.map((m) => Math.floor((m / minTot) * width));
  } else {
    const spare = width - minTot;
    const extra = weights.map((w) => Math.max(0, w * CH - 0));
    const exTot = extra.reduce((a, b) => a + b, 0);
    widths = mins.map((m, j) => Math.floor(m + (extra[j] / exTot) * spare));
  }
  widths[widths.length - 1] += width - widths.reduce((a, b) => a + b, 0);
  const none = { style: BorderStyle.NONE, size: 0, color: "FFFFFF" };
  const rule = (sz) => ({ style: BorderStyle.SINGLE, size: sz, color: "000000" });
  const trows = cells.map((r, i) => new TableRow({
    tableHeader: i === 0,
    cantSplit: true,
    children: r.map((c, j) => new TableCell({
      width: { size: widths[j], type: WidthType.DXA },
      margins: { top: 25, bottom: 25, left: 55, right: 55 },
      verticalAlign: VerticalAlign.TOP,
      borders: {
        top: i === 0 ? rule(8) : (i === 1 ? rule(4) : none),
        bottom: i === cells.length - 1 ? rule(8) : none,
        left: none, right: none,
      },
      children: [new Paragraph({
        children: runs(c, { size: 15, bold: i === 0 ? true : undefined }),
        spacing: { before: 0, after: 0, line: 180, lineRule: LineRuleType.EXACT },
        alignment: AlignmentType.LEFT,
        keepNext: i < cells.length - 1, // keeps the whole table on one page
        keepLines: true,
      })],
    })),
  }));
  return [
    caption(`Table ${tableNo}`, cap, 140, 60),
    new Table({ rows: trows, width: { size: width, type: WidthType.DXA }, columnWidths: widths, layout: TableLayoutType.FIXED }),
    new Paragraph({ children: [], spacing: { before: 0, after: 100 } }),
  ];
}
function buildFigure(file, cap, wide) {
  figNo += 1;
  indentNext = false;
  const buf = fs.readFileSync(path.join(HERE, file));
  const w = buf.readUInt32BE(16);
  const h = buf.readUInt32BE(20);
  const targetIn = wide ? 6.9 : 3.25;
  const pxW = Math.round(targetIn * 96);
  const pxH = Math.round((pxW * h) / w);
  return [
    new Paragraph({
      children: [new ImageRun({ type: "png", data: buf, transformation: { width: pxW, height: pxH } })],
      alignment: AlignmentType.CENTER, spacing: { before: 120, after: 40 }, keepNext: true,
    }),
    caption(`Figure ${figNo}`, cap, 20, 160),
  ];
}

// ---------------------------------------------------------------- parse
const meta = { authors: [] };
const front = [];
const sections = []; // { cols, children }
let cur = null;
function openTwoCol() { cur = { cols: 2, children: [] }; sections.push(cur); }
function wideBlock(blocks) {
  sections.push({ cols: 1, children: blocks });
  openTwoCol();
}
let inRefs = false;
let i = 0;
let paraBuf = [];
function flushPara() {
  if (paraBuf.length) { cur.children.push(para(paraBuf.join(" "))); paraBuf = []; }
}
while (i < lines.length) {
  const line = lines[i];
  const t = line.trim();
  if (t.startsWith("@title:")) { meta.title = t.slice(7).trim(); i++; continue; }
  if (t.startsWith("@shorttitle:")) { meta.short = t.slice(12).trim(); i++; continue; }
  if (t.startsWith("@shortauthors:")) { meta.shortAuthors = t.slice(14).trim(); i++; continue; }
  if (t.startsWith("@author:")) { meta.authors.push(t.slice(8).split("|").map((s) => s.trim())); i++; continue; }
  if (t.startsWith("@note:")) { meta.note = t.slice(6).trim(); i++; continue; }
  if (!cur && t.startsWith("## ")) { openTwoCol(); }
  if (!cur) { i++; continue; }
  if (t === "") { flushPara(); i++; continue; }
  if (t.startsWith("@ccs:") || t.startsWith("@keywords:")) {
    flushPara();
    const isCcs = t.startsWith("@ccs:");
    cur.children.push(heading(isCcs ? "CCS Concepts" : "Keywords", 2));
    cur.children.push(new Paragraph({ children: runs(t.slice(isCcs ? 5 : 10).trim()), spacing: { after: 40, line: LINE, lineRule: LineRuleType.EXACT } }));
    i++; continue;
  }
  if (t === "@appendix") { flushPara(); i++; continue; }
  if (t.startsWith("@eq:")) { flushPara(); cur.children.push(equation(t.slice(4).trim())); i++; continue; }
  if (t.startsWith("## ")) {
    flushPara();
    inRefs = t.slice(3).trim() === "References";
    cur.children.push(heading(t.slice(3).trim(), 1));
    i++; continue;
  }
  if (t.startsWith("### ")) { flushPara(); cur.children.push(heading(t.slice(4).trim(), 2)); i++; continue; }
  if (/^Table\*?:/.test(t)) {
    flushPara();
    const wide = t.startsWith("Table*");
    const cap = t.replace(/^Table\*?:\s*/, "");
    const rows = [];
    i++;
    while (i < lines.length && lines[i].trim().startsWith("|")) { rows.push(lines[i].trim()); i++; }
    const blocks = buildTable(cap, rows, wide);
    if (wide) wideBlock(blocks); else cur.children.push(...blocks);
    continue;
  }
  if (/^Figure\*?:/.test(t)) {
    flushPara();
    const wide = t.startsWith("Figure*");
    const [file, ...rest] = t.replace(/^Figure\*?:\s*/, "").split("|");
    const blocks = buildFigure(file.trim(), rest.join("|").trim(), wide);
    if (wide) wideBlock(blocks); else cur.children.push(...blocks);
    i++; continue;
  }
  if (inRefs && /^\[\d+\]/.test(t)) {
    flushPara();
    const m = t.match(/^(\[\d+\])\s*(.*)$/);
    cur.children.push(new Paragraph({
      children: [new TextRun({ text: m[1], font: SERIF, size: 15 }), new TextRun({ children: [new Tab()], font: SERIF, size: 15 }), ...runs(m[2], { size: 15 })],
      tabStops: [{ type: "left", position: 300 }],
      indent: { left: 300, hanging: 300 },
      spacing: { before: 0, after: 30, line: 180, lineRule: LineRuleType.EXACT },
    }));
    i++; continue;
  }
  if (t.startsWith("- ")) { flushPara(); cur.children.push(bullet(t.slice(2))); i++; continue; }
  const num = t.match(/^(\d+\.)\s+(.*)$/);
  if (num) { flushPara(); cur.children.push(numbered(num[1], num[2])); i++; continue; }
  paraBuf.push(t);
  i++;
}
flushPara();

// ---------------------------------------------------------------- front matter (one column)
const titleBlock = [
  new Paragraph({
    children: [new TextRun({ text: meta.title, font: SANS, bold: true, size: 34 })],
    alignment: AlignmentType.CENTER, spacing: { before: 0, after: 200 },
  }),
];
const none = { style: BorderStyle.NONE, size: 0, color: "FFFFFF" };
const aw = Math.floor(TEXT_W / 2);
titleBlock.push(new Table({
  width: { size: TEXT_W, type: WidthType.DXA }, columnWidths: [aw, TEXT_W - aw], layout: TableLayoutType.FIXED,
  borders: { top: none, bottom: none, left: none, right: none, insideHorizontal: none, insideVertical: none },
  rows: [new TableRow({
    children: meta.authors.map((a, j) => new TableCell({
      width: { size: j === 0 ? aw : TEXT_W - aw, type: WidthType.DXA },
      borders: { top: none, bottom: none, left: none, right: none },
      children: a.map((s, k) => new Paragraph({
        children: [new TextRun({ text: s, font: SERIF, size: k === 0 ? 22 : 18 })],
        alignment: AlignmentType.CENTER, spacing: { before: 0, after: 0 },
      })),
    })),
  })],
}));
titleBlock.push(new Paragraph({
  children: runs(meta.note, { size: 15, italics: true }),
  alignment: AlignmentType.CENTER, spacing: { before: 160, after: 220 },
}));

// ---------------------------------------------------------------- headers, footers
const headerP = new Paragraph({
  children: [
    new TextRun({ text: meta.short, font: SANS, size: 14 }),
    new TextRun({ font: SANS, size: 14, children: [new PositionalTab({ alignment: PositionalTabAlignment.RIGHT, relativeTo: PositionalTabRelativeTo.MARGIN, leader: PositionalTabLeader.NONE }), meta.shortAuthors] }),
  ],
});
const footerP = () => new Paragraph({
  alignment: AlignmentType.CENTER,
  children: [new TextRun({ font: SERIF, size: 16, children: [PageNumber.CURRENT] })],
});
const pageProps = { size: PAGE, margin: MARGIN };

const docSections = [{
  properties: { page: pageProps, titlePage: true, column: { count: 1 } },
  headers: { default: new Header({ children: [headerP] }), first: new Header({ children: [new Paragraph({ children: [] })] }) },
  footers: { default: new Footer({ children: [footerP()] }), first: new Footer({ children: [footerP()] }) },
  children: titleBlock,
}];
for (const s of sections) {
  if (!s.children.length) continue;
  docSections.push({
    properties: {
      type: SectionType.CONTINUOUS,
      page: pageProps,
      column: s.cols === 2 ? { count: 2, space: GUTTER, equalWidth: true } : { count: 1 },
    },
    children: s.children,
  });
}

const doc = new Document({
  creator: "Walker Yturbides and Ninad Rao",
  title: meta.title,
  description: "Draft v1 (condensed from revision 193)",
  features: { updateFields: false },
  styles: { default: { document: { run: { font: SERIF, size: BODY } } } },
  numbering: {
    config: [{
      reference: "bullets",
      levels: [{ level: 0, format: LevelFormat.BULLET, text: "•", alignment: AlignmentType.LEFT,
        style: { paragraph: { indent: { left: 240, hanging: 160 } }, run: { font: SERIF } } }],
    }],
  },
  sections: docSections,
});

Packer.toBuffer(doc).then((buf) => {
  const out = path.join(HERE, "paper_draft_v1.docx");
  fs.writeFileSync(out, buf);
  console.log("wrote", out, "tables", tableNo, "figures", figNo);
});
