"""Genera la matriz bibliográfica (Excel) y el diagrama PRISMA simplificado."""
from __future__ import annotations
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill, Border, Side

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import refs as R  # noqa: E402

OUT = ROOT / 'entregables'
CRIT = ['Claridad de la pregunta', 'Adecuación del diseño', 'Validez de métricas', 'Tamaño/representatividad',
        'Reproducibilidad', 'Limitaciones declaradas']


def prisma_numbers() -> dict:
    S = json.loads((ROOT / 'data' / 'busqueda.json').read_text(encoding='utf-8'))
    pool = {r['doi'].lower() for r in S['candidate_list']}
    found = sum(a[1].lower() in pool for a in R.ARTICLES)
    return {**S, 'from_search': found, 'from_other': len(R.ARTICLES) - found, 'included': len(R.ARTICLES),
            'not_selected': S['candidates'] - found}


def prisma_figure(path: Path):
    n = prisma_numbers()
    fig, ax = plt.subplots(figsize=(8, 6.2))
    ax.axis('off'), ax.set_xlim(0, 10), ax.set_ylim(0, 10)

    def box(x, y, text, color='#e8f1f6'):
        ax.text(x, y, text, ha='center', va='center', fontsize=9,
                bbox=dict(boxstyle='round,pad=0.55', fc=color, ec='#12586a'))

    def arrow(a, b):
        ax.annotate('', xy=b, xytext=a, arrowprops=dict(arrowstyle='->', color='#12586a'))
    main = [(9.2, f"Identificación: {n['identified']} registros\n(OpenAlex, 5 ecuaciones × 200 por relevancia)"),
            (7.2, f"Cribado: {n['screened']} registros únicos"),
            (5.2, f"Con revisión por pares y DOI: {n['eligible_title']}"),
            (3.2, f"Candidatos por título: {n['candidates']}"),
            (0.9, f"Incluidos en la síntesis: {n['included']}\n({n['from_search']} de la búsqueda + {n['from_other']} de otras fuentes)")]
    side = [(8.2, f"Duplicados eliminados: {n['duplicates_removed']}"),
            (6.2, f"Excluidos (preprint, repositorio\no sin DOI): {n['excluded_not_peer_or_no_doi']}"),
            (4.2, f"Excluidos por título fuera\ndel tema: {n['excluded_title_off_topic']}"),
            (2.1, f"No seleccionados tras priorizar\npertinencia (sin texto completo): {n['not_selected']}")]
    for i, (y, t) in enumerate(main):
        box(3, y, t, '#d5ecdf' if i == 4 else '#e8f1f6')
        if i:
            arrow((3, main[i - 1][0] - 0.45), (3, y + 0.5))
    for y, t in side:
        box(7.7, y, t, '#f7ece4')
        arrow((3, y), (5.7, y))
    plt.tight_layout()
    plt.savefig(path, dpi=200)
    plt.close()


def sheet(ws, header, rows, widths):
    ws.append(header)
    for r in rows:
        ws.append(r)
    for i, w in enumerate(widths, 1):
        ws.column_dimensions[ws.cell(1, i).column_letter].width = w
    thin = Side(style='thin', color='C9D3DB')
    for row in ws.iter_rows():
        for c in row:
            c.alignment = Alignment(wrap_text=True, vertical='top')
            c.border = Border(left=thin, right=thin, top=thin, bottom=thin)
    for c in ws[1]:
        c.font = Font(bold=True, color='FFFFFF')
        c.fill = PatternFill('solid', fgColor='12586A')
    ws.freeze_panes = 'C2'
    ws.auto_filter.ref = ws.dimensions


def excel(path: Path):
    wb = Workbook()
    ws = wb.active
    ws.title = 'Matriz'
    rows = []
    for i, a in enumerate(R.ARTICLES, 1):
        key, doi, *f, q = a
        m = R.meta(key)
        oa = m.get('openalex') or {}
        rows.append([i, f"{R.surname(key)} ({m['year']})", m['title'], '; '.join(m['authors']), m['year'], m['venue'],
                     m['type'], doi, f'https://doi.org/{doi}', f"Crossref verificado {m['checked']}",
                     f"OpenAlex: {', '.join(oa.get('indexed_in') or []) or 'registrado'}",
                     R.indexing(doi)[1] + '. Web of Science: no verificado (sin acceso)',
                     *f, f'=AVERAGE(Calidad!C{i+1}:H{i+1})*50', 'Resumen (texto completo PENDIENTE)'])
    header = ['N.º', 'Autor (año)', 'Título', 'Autores', 'Año', 'Revista/Congreso', 'Tipo', 'DOI', 'Enlace',
              'Verificación DOI', 'Registro en índices abiertos', 'Indexación Scopus/WoS', 'Objetivo', 'Contexto',
              'Muestra/Dataset', 'Técnica', 'Línea base', 'Métricas', 'Resultados', 'Limitaciones (equipo)',
              'Uso en el proyecto', 'Calidad preliminar (0-100)', 'Base de extracción']
    sheet(ws, header, rows, [5, 20, 40, 30, 7, 32, 16, 28, 30, 18, 18, 22] + [30] * 9 + [14, 18])
    q = wb.create_sheet('Calidad')
    sheet(q, ['N.º', 'Autor (año)', *CRIT, 'Conflicto de interés', 'Total (máx. 12)'],
          [[i, f'{R.surname(a[0])} ({R.year(a[0])})', *a[-1], 'No verificado', f'=SUM(C{i+1}:H{i+1})']
           for i, a in enumerate(R.ARTICLES, 1)], [5, 24] + [16] * 8)
    q.append(['', 'Escala: 0 = ausente, 1 = parcial, 2 = adecuado. Valoración preliminar sobre el resumen.'])
    s = wb.create_sheet('Seminales y normas')
    sheet(s, ['Referencia (APA 7)', 'Uso'],
          [[R.apa(k).replace('*', ''), u] for k, _, u in R.SEMINAL] + [[R.apa(k).replace('*', ''), 'Marco normativo / técnico'] for k in R.GREY], [110, 55])
    n = prisma_numbers()
    b = wb.create_sheet('Búsqueda')
    sheet(b, ['Base', 'Ecuación', 'Total reportado', 'Recuperados', 'Fecha'],
          [[n['database'], x['query'], x['total_reported'], x['retrieved'], n['date']] for x in n['queries']], [14, 90, 16, 14, 14])
    for line in [['Ventana', '2022-01-01 a 2026-11-30'],
                 ['Inclusión', 'Revisión por pares, DOI, método explícito, evaluación o revisión de seguridad de LLM/agentes, texto en inglés o español'],
                 ['Exclusión', 'Blogs, preprints o repositorios, duplicados, sin evaluación, fuera de contexto'],
                 ['Pendiente', 'Repetir en Scopus y Web of Science (requieren acceso institucional) y leer texto completo']]:
        b.append(line)
    p = wb.create_sheet('PRISMA')
    sheet(p, ['Etapa', 'Registros'], [[k, n[k]] for k in ('identified', 'duplicates_removed', 'screened',
          'excluded_not_peer_or_no_doi', 'eligible_title', 'excluded_title_off_topic', 'candidates', 'from_search',
          'from_other', 'included')], [40, 14])
    for row, name in enumerate(['Identificados', 'Duplicados eliminados', 'Cribados', 'Excluidos sin revisión por pares/DOI',
                                'Elegibles por título', 'Excluidos por título', 'Candidatos', 'Incluidos desde la búsqueda',
                                'Incluidos por otras fuentes', 'Total incluidos'], 2):
        p.cell(row, 1, name)
    c = wb.create_sheet('Candidatos')
    sheet(c, ['Año', 'Citas', 'DOI', 'Título', 'Fuente'],
          [[r['year'], r['cited_by'], r['doi'], r['title'], r['source']] for r in n['candidate_list']], [7, 8, 34, 90, 45])
    wb.save(path)


if __name__ == '__main__':
    OUT.mkdir(exist_ok=True)
    (OUT / 'figuras').mkdir(exist_ok=True)
    prisma_figure(OUT / 'figuras' / 'prisma.png')
    excel(OUT / '01_Matriz_bibliografica.xlsx')
    n = prisma_numbers()
    print({k: n[k] for k in ('identified', 'screened', 'candidates', 'from_search', 'from_other', 'included')})
