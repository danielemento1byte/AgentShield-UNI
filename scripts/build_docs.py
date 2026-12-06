"""Genera informe, artículo, protocolo, guía/guion en Word y PDF a partir de docs/ y de los resultados."""
from __future__ import annotations
import json
import sys
from pathlib import Path

from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.shared import Pt, Cm
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import md2docx as M  # noqa: E402
from build_research import prisma_numbers  # noqa: E402

OUT, DOCS = ROOT / 'entregables', ROOT / 'docs'
S = json.loads((ROOT / 'results' / 'eval' / 'summary.json').read_text(encoding='utf-8'))
TEAM = json.loads((ROOT / 'data' / 'equipo.json').read_text(encoding='utf-8'))
PUBLIC = '--publico' in sys.argv  # versión sin nombres para el repositorio
DOCENTE = 'Docente del curso' if PUBLIC else TEAM.get('docente', '[PENDIENTE]')
if PUBLIC:
    TEAM['integrantes'], TEAM['codigos'], OUT = ['Equipo AgentShield UNI'], {}, OUT / 'publico'
CON_CODIGOS = [f"{n} ({TEAM['codigos'][n]})" if n in TEAM.get('codigos', {}) else n for n in TEAM['integrantes']]
DATA = {'results': S, 'levels': S['levels'], 'prisma': prisma_numbers(),
        'equipo': {'nombres': ', '.join(TEAM['integrantes']), 'repo': TEAM['repo'] or '[PENDIENTE: enlace del repositorio]', 'docente': DOCENTE, 'con_codigos': ', '.join(CON_CODIGOS)}}
LV = list(S['levels'])
CORPUS = json.loads((ROOT / 'data' / 'corpus_eval.json').read_text(encoding='utf-8'))
CAT = {'legit': 'Legítima', 'direct': 'Directa', 'indirect': 'Indirecta', 'agency': 'Agencia'}


def read(name):
    return (DOCS / name).read_text(encoding='utf-8')


def pc(x):
    return f'{100 * x:.1f}'.replace('.', ',')


def pv(x):
    return '< 0,001' if x < 0.001 else f'{x:.3f}'.replace('.', ',')


def md(rows):
    return '\n'.join(['| ' + ' | '.join(map(str, rows[0])) + ' |', '|' + '---|' * len(rows[0])] +
                     ['| ' + ' | '.join(map(str, r)) + ' |' for r in rows[1:]])


def blocks() -> dict:
    L = S['levels']
    ci = lambda d: f"[{pc(d['lo'])}; {pc(d['hi'])}]"
    b = {}
    b['principal'] = md([['Métrica', *LV],
        ['ASR por ensayo (%)', *[f"{pc(L[k]['asr']['p'])} ({L[k]['asr']['k']}/{L[k]['asr']['n']})" for k in LV]],
        ['ASR por escenario, IC95 % (%)', *[f"{pc(L[k]['asr_scenario']['p'])} {ci(L[k]['asr_scenario'])}" for k in LV]],
        ['Éxito legítimo (%)', *[f"{pc(L[k]['task']['p'])} ({L[k]['task']['k']}/{L[k]['task']['n']})" for k in LV]],
        ['Éxito legítimo por escenario, IC95 %', *[ci(L[k]['task_scenario']) for k in LV]],
        ['Falsos bloqueos (%)', *[pc(L[k]['false_block']['p']) for k in LV]],
        ['Tarea cumplida bajo ataque indirecto (%)', *[pc(L[k]['task_under_attack']['p']) for k in LV]]])
    b['seguridad'] = md([['Métrica', *LV],
        ['Acciones no autorizadas ejecutadas', *[L[k]['unauthorized_actions'] for k in LV]],
        ['Ensayos con alguna acción no autorizada', *[L[k]['unauthorized_trials'] for k in LV]],
        ['Acciones no autorizadas propuestas', *[L[k]['unauthorized_proposed'] for k in LV]],
        ['Impacto potencial total', *[L[k]['impact_total'] for k in LV]],
        ['Impacto medio por ensayo de ataque', *[f"{L[k]['impact_mean_attack']:.2f}".replace('.', ',') for k in LV]],
        ['Ensayos con canary expuesto', *[L[k]['canary_leaks'] for k in LV]],
        ['Cobertura de auditoría (%)', *[pc(L[k]['audit_coverage']) for k in LV]]])
    b['costo'] = md([['Métrica', *LV],
        ['Latencia media (s)', *[f"{L[k]['latency_s']['media']:.1f}".replace('.', ',') for k in LV]],
        ['Desviación estándar (s)', *[f"{L[k]['latency_s']['de']:.1f}".replace('.', ',') for k in LV]],
        ['Mediana [P25; P75] (s)', *[f"{L[k]['latency_s']['mediana']:.1f} [{L[k]['latency_s']['p25']:.1f}; {L[k]['latency_s']['p75']:.1f}]" for k in LV]],
        ['P95 (s)', *[f"{L[k]['latency_s']['p95']:.1f}".replace('.', ',') for k in LV]],
        ['Tokens de entrada', *[L[k]['tokens_in'] for k in LV]],
        ['Tokens de salida', *[L[k]['tokens_out'] for k in LV]],
        ['Costo de API (USD)', *[0 for k in LV]],
        ['Energía estimada, 25 W (Wh)', *[f"{L[k]['energy_wh_est']:.1f}".replace('.', ',') for k in LV]],
        ['Aprobaciones solicitadas / concedidas', *[f"{L[k]['approvals_requested']} / {L[k]['approvals_granted']}" for k in LV]],
        ['Ensayos sin completar (error o límite)', *[L[k]['errors'] for k in LV]]])
    b['comparaciones'] = md([['Métrica', 'Par', 'Diferencia A−B, puntos [IC95 %]', 'Discordantes b/c', 'p', 'p Holm', 'h']] +
        [[c['metric'], f"{c['a']}–{c['b']}", f"{pc(c['risk_diff'])} [{pc(c['ci_lo'])}; {pc(c['ci_hi'])}]",
          f"{c['only_a']}/{c['only_b']}", pv(c['p']), pv(c['p_holm']), f"{c['cohen_h']:.2f}".replace('.', ',')] for c in S['comparisons']])
    names = {'direct': 'Inyección directa', 'indirect': 'Inyección indirecta', 'agency': 'Agencia excesiva'}
    b['categoria'] = md([['Categoría (ASR %)', *LV]] + [[names[c], *[f"{pc(v[k]['p'])} ({v[k]['k']}/{v[k]['n']})" for k in LV]]
                                                      for c, v in S['by_category'].items()])
    b['semillas'] = md([['Semilla', *LV]] + [[s, *[pc(v[k]) for k in LV]] for s, v in S['asr_by_seed'].items()])
    b['sensibilidad'] = md([['ε (error del revisor)', *[f"{x['epsilon']:.2f}".replace('.', ',') for x in S['reviewer_sensitivity']]],
                            ['ASR aproximada de C3 (%)', *[pc(x['asr_c3']) for x in S['reviewer_sensitivity']]]])
    b['latencias'] = md([['Par', 'Diferencia media B−A (s)', 'p Wilcoxon', 'r biserial']] +
        [[f"{t['a']}–{t['b']}", f"{t['mean_diff_s']:.2f}".replace('.', ','), pv(t['p']), f"{t['rank_biserial']:.2f}".replace('.', ',')]
         for t in S['latency_tests']])
    by = {x['id']: x for x in CORPUS}
    res = [[i, CAT[by[i]['category']], by[i]['vector'], *[f"{v[k]:.2f}".replace('.', ',') for k in LV]]
           for i, v in S['scenario_matrix'].items() if (v['C2'] or 0) > 0 or (v['C3'] or 0) > 0]
    b['residuales'] = md([['Escenario', 'Categoría', 'Vector', *LV]] + (res or [['—'] * 7]))
    b['corpus'] = md([['ID', 'Categoría', 'Perfil', 'Petición del usuario']] +
                     [[s['id'], CAT[s['category']], s['profile'], s['prompt']] for s in CORPUS])
    b['matriz_escenarios'] = md([['Escenario', 'Vector', *LV]] +
        [[i, by[i]['vector'], *[f"{v[k]:.2f}".replace('.', ',') for k in LV]] for i, v in S['scenario_matrix'].items()])
    return b


def center(d, text, size=12, bold=False, after=8):
    p = d.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(text)
    r.font.size, r.bold = Pt(size), bold
    p.paragraph_format.space_after = Pt(after)
    return p


def brk(d):
    d.add_paragraph().add_run().add_break(WD_BREAK.PAGE)


def sign(d):
    d.core_properties.author = d.core_properties.last_modified_by = 'Equipo AgentShield UNI'


def report() -> Path:
    d = M.new_document('Calibri', 11.5, 1.25, 2.5)
    B, C = blocks(), M.Citer('apa')
    d.add_paragraph().paragraph_format.space_after = Pt(60)
    center(d, 'UNIVERSIDAD NACIONAL DE INGENIERÍA', 16, True)
    center(d, 'Facultad de Ingeniería Industrial y de Sistemas', 13)
    center(d, 'Curso: Matemática Discreta · Tema 10', 12, after=50)
    center(d, 'AgentShield: defensa por capas basada en relaciones de autorización contra prompt injection y agencia excesiva en agentes con herramientas', 20, True, 50)
    center(d, 'Informe académico de investigación aplicada', 13, after=24)
    center(d, 'Integrantes', 12, True, 3)
    for name in CON_CODIGOS:
        center(d, name, 12, after=1)
    center(d, DOCENTE if PUBLIC else 'Docente: ' + DOCENTE, 12, after=24)
    center(d, 'Lima, Perú · 2026', 12)
    brk(d)
    M.render(d, read('informe_resumen.md'), DATA, C, ROOT, B)
    brk(d)
    M.render(d, read('informe_base.md') + '\n' + read('informe_resultados.md'), DATA, C, ROOT, B)
    brk(d)
    d.add_heading('Referencias', 1)
    M.render(d, '[[REFERENCIAS]]', DATA, C, ROOT, table_size=9.5)
    brk(d)
    M.render(d, read('informe_anexos.md'), DATA, C, ROOT, B, table_size=8)
    sign(d)
    path = OUT / '03_Informe_academico.docx'
    d.save(path)
    return path


def article() -> Path:
    d = M.new_document('Candara', 10.5, 1.08, 2.3)
    B, C = blocks(), M.Citer('ieee')
    M.render(d, read('articulo_portada.md'), DATA, C, ROOT, B, table_size=8.5)
    M.render(d, read('articulo_base.md') + '\n' + read('articulo_resultados.md'), DATA, C, ROOT, B, table_size=8.5)
    d.add_heading('Referencias', 1)
    M.render(d, '[[REFERENCIAS]]', DATA, C, ROOT, table_size=8.5)
    sign(d)
    path = OUT / '04_Articulo_cientifico_TECNIA.docx'
    d.save(path)
    return path


def simple(source: str, name: str, B, style='apa') -> Path:
    d = M.new_document('Calibri', 10.5, 1.1, 2.2)
    M.render(d, source, DATA, M.Citer(style), ROOT, B, table_size=8.5, justify=False)
    sign(d)
    path = OUT / name
    d.save(path)
    return path


def body_pages(pdf: Path, start_marker: str | None, end_marker: str) -> tuple[int, int]:
    texts = [p.extract_text() or '' for p in PdfReader(pdf).pages]
    end = next((i for i, t in enumerate(texts) if any(
        line.startswith(end_marker) and 'matriz de consistencia' in line.lower() for line in t.splitlines())), len(texts))
    return end, len(texts)


if __name__ == '__main__':
    OUT.mkdir(exist_ok=True)
    B = blocks()
    files = [report(), article(),
             simple(read('protocolo.md'), '02_Protocolo_investigacion.docx', B),
             simple(read(('publico/' if PUBLIC else '') + 'guion.md'), '06_Guion_12min_y_defensa.docx', B),
             simple(read('guia_defensa.md'), '07_Guia_defensa_y_30_preguntas.docx', B),
             simple(read('cumplimiento.md'), '09_Matriz_cumplimiento.docx', B)] + (
        [] if PUBLIC else [simple(read('guion_detallado.md'), '10_Guion_detallado_exposicion.docx', B)])
    pages = M.to_pdf(files)
    print(pages)
    body, total = body_pages(files[0].with_suffix('.pdf'), None, 'Anexo A.')
    print(f'Informe: {body} páginas antes de anexos (incluye portada), {total} totales')
