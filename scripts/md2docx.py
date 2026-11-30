"""Convierte las fuentes Markdown de docs/ a Word (y a PDF con Microsoft Word).

Sintaxis: #,##,### títulos · - viñetas · 1. numeradas · tablas | a | b | · ![leyenda](ruta){ancho_cm}
$$ ecuación · \\pagebreak · [@clave] cita · [@@clave] cita narrativa · [[REFERENCIAS]] ·
{{ruta.en.datos}} valor calculado · [[TABLA:nombre]] bloque generado.
"""
from __future__ import annotations
import re
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

import refs as R

INK = RGBColor(0x0D, 0x3B, 0x4C)


class Citer:
    def __init__(self, style: str):
        self.style, self.order = style, []

    def cite(self, keys: list[str], narrative: bool) -> str:
        for k in keys:
            if k not in self.order:
                self.order.append(k)
        if self.style == 'ieee':
            nums = ', '.join(f'[{self.order.index(k) + 1}]' for k in keys)
            return f'{R.surname(keys[0])} {nums}' if narrative else nums
        suffix = {'owasp01': 'a', 'owasp06': 'b'}
        if narrative:
            return f'{R.surname(keys[0])} ({R.year(keys[0])}{suffix.get(keys[0], "")})'
        parts = sorted(f'{R.surname(k).replace(" y ", " & ")}, {R.year(k)}{suffix.get(k, "")}' for k in keys)
        return '(' + '; '.join(parts) + ')'

    def apply(self, text: str) -> str:
        return re.sub(r'\[(@{1,2})([\w;@ ]+)\]', lambda m: self.cite(
            [k.strip().lstrip('@') for k in m.group(2).split(';')], m.group(1) == '@@'), text)

    def bibliography(self) -> list[str]:
        if self.style == 'ieee':
            return [f'[{i}] {R.ieee(k)}' for i, k in enumerate(self.order, 1)]
        return sorted((R.apa(k) for k in self.order), key=str.lower)


def lookup(data: dict, path: str) -> str:
    fmt = None
    if '|' in path:
        path, fmt = path.split('|')
    cur = data
    for part in path.split('.'):
        cur = cur[int(part)] if isinstance(cur, list) else cur[part]
    if fmt == 'pct':
        return f'{100 * cur:.1f} %'.replace('.', ',')
    if fmt == 'p':
        return '< 0,001' if cur < 0.001 else f'{cur:.3f}'.replace('.', ',')
    if fmt:
        return format(cur, fmt)
    return str(cur)


def _runs(paragraph, text: str, size=None, bold=False):
    for chunk in re.split(r'(\*\*[^*]+\*\*|`[^`]+`|(?<![\w*])\*[^*\n]+\*(?![\w*]))', text):
        if not chunk:
            continue
        if chunk.startswith('**'):
            run = paragraph.add_run(chunk[2:-2])
            run.bold = True
        elif chunk.startswith('`'):
            run = paragraph.add_run(chunk[1:-1])
            run.font.name = 'Consolas'
            run.font.size = Pt((size or 11) - 1.5)
            continue
        elif chunk.startswith('*'):
            run = paragraph.add_run(chunk[1:-1])
            run.italic = True
        else:
            run = paragraph.add_run(chunk)
        if size:
            run.font.size = Pt(size)
        if bold:
            run.bold = True


def _shade(cell, color: str):
    shd = OxmlElement('w:shd')
    shd.set(qn('w:val'), 'clear'), shd.set(qn('w:fill'), color)
    cell._tc.get_or_add_tcPr().append(shd)


def _page_number(section):
    p = section.footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for tag, text in (('begin', None), (None, 'PAGE'), ('end', None)):
        r = p.add_run()._r
        if tag:
            el = OxmlElement('w:fldChar')
            el.set(qn('w:fldCharType'), tag)
        else:
            el = OxmlElement('w:instrText')
            el.text = text
        r.append(el)


def new_document(font='Calibri', size=11, spacing=1.15, margins=2.5) -> Document:
    d = Document()
    sec = d.sections[0]
    sec.page_height, sec.page_width = Cm(29.7), Cm(21)
    sec.left_margin = sec.right_margin = sec.top_margin = sec.bottom_margin = Cm(margins)
    normal = d.styles['Normal']
    normal.font.name, normal.font.size = font, Pt(size)
    normal.element.rPr.rFonts.set(qn('w:eastAsia'), font)
    normal.paragraph_format.line_spacing = spacing
    normal.paragraph_format.space_after = Pt(6)
    for level, delta in ((1, 4), (2, 2), (3, 0.5)):
        st = d.styles[f'Heading {level}']
        st.font.name, st.font.size, st.font.color.rgb, st.font.bold = font, Pt(size + delta), INK, True
        rf = st.element.rPr.rFonts
        for a in ('w:ascii', 'w:hAnsi', 'w:eastAsia', 'w:cs'):
            rf.set(qn(a), font)
        st.paragraph_format.space_before = Pt(10 if level == 1 else 7)
        st.paragraph_format.space_after = Pt(5)
        st.paragraph_format.keep_with_next = True
    _page_number(sec)
    return d


def table(d, rows: list[list[str]], size: float):
    t = d.add_table(rows=len(rows), cols=len(rows[0]))
    t.style, t.alignment = 'Table Grid', WD_TABLE_ALIGNMENT.CENTER
    for i, row in enumerate(rows):
        for j, text in enumerate(row):
            c = t.cell(i, j)
            c.text = ''
            p = c.paragraphs[0]
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.0
            _runs(p, text, size=size, bold=i == 0)
            if i == 0:
                _shade(c, 'D5E8EF')
    tr = t.rows[0]._tr.get_or_add_trPr()
    h = OxmlElement('w:tblHeader')
    tr.append(h)
    d.add_paragraph().paragraph_format.space_after = Pt(0)


def render(d, source: str, data: dict, citer: Citer, root: Path, blocks: dict | None = None, table_size=9,
           justify=True):
    blocks = blocks or {}
    source = re.sub(r'\[\[TABLA:(\w+)\]\]', lambda m: blocks[m.group(1)], source)
    source = re.sub(r'\{\{([^{}]+)\}\}', lambda m: lookup(data, m.group(1)), source)
    lines = source.split('\n')
    i = 0
    while i < len(lines):
        line = lines[i].rstrip()
        if not line:
            i += 1
            continue
        if line.startswith('|'):
            rows = []
            while i < len(lines) and lines[i].startswith('|'):
                cells = [citer.apply(c.strip()) for c in lines[i].strip().strip('|').split('|')]
                if not all(re.fullmatch(r':?-{2,}:?', c) for c in cells):
                    rows.append(cells)
                i += 1
            table(d, rows, table_size)
            continue
        m = re.match(r'!\[(.*)\]\((.+?)\)(?:\{([\d.]+)\})?$', line)
        if m:
            p = d.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.keep_with_next = True
            p.add_run().add_picture(str(root / m.group(2)), width=Cm(float(m.group(3) or 15)))
            cap = d.add_paragraph()
            cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
            _runs(cap, citer.apply(m.group(1)), size=9)
        elif line == '\\pagebreak':
            d.add_paragraph().add_run().add_break(WD_BREAK.PAGE)
        elif line == '[[REFERENCIAS]]':
            for ref in citer.bibliography():
                p = d.add_paragraph()
                p.paragraph_format.left_indent = Cm(1)
                p.paragraph_format.first_line_indent = Cm(-1)
                _runs(p, ref, size=table_size + 0.5)
        elif line.startswith('#'):
            level = len(line) - len(line.lstrip('#'))
            d.add_heading(citer.apply(line[level:].strip()), level=min(level, 3))
        elif line.startswith('$$'):
            p = d.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            run = p.add_run(line[2:].strip())
            run.font.name = 'Cambria Math'
        elif re.match(r'(- |\d+\. )', line):
            p = d.add_paragraph(style='List Bullet' if line.startswith('- ') else None)
            p.paragraph_format.space_after = Pt(2)
            if line.startswith('- '):
                line = line[2:]
            else:  # número literal: Word no encadena la numeración entre listas distintas
                p.paragraph_format.left_indent = Cm(0.8)
                p.paragraph_format.first_line_indent = Cm(-0.6)
            _runs(p, citer.apply(line))
        else:
            p = d.add_paragraph()
            if justify:
                p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            _runs(p, citer.apply(line))
        i += 1


def to_pdf(paths: list[Path]) -> dict[str, int]:
    """Convierte con Microsoft Word (COM), actualiza campos y devuelve el número de páginas."""
    import pythoncom
    import win32com.client
    pythoncom.CoInitialize()
    word = win32com.client.DispatchEx('Word.Application')
    word.Visible = False
    word.DisplayAlerts = 0
    pages = {}
    try:
        for p in paths:
            doc = word.Documents.Open(str(p.resolve()), ReadOnly=True)
            doc.ExportAsFixedFormat(str(p.resolve().with_suffix('.pdf')), 17)
            pages[p.name] = doc.ComputeStatistics(2)
            doc.Close(False)
    finally:
        word.Quit()
    return pages
