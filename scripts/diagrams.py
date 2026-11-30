"""Diagramas de arquitectura, autómata, grafo de ataque y matriz de autorización (desde el código)."""
from __future__ import annotations
import sys
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from agentshield import discrete as D  # noqa: E402
from agentshield.security import LEVELS  # noqa: E402

OUT = ROOT / 'entregables' / 'figuras'
EC = '#12586a'


def canvas(w, h, xl, yl):
    fig, ax = plt.subplots(figsize=(w, h))
    ax.axis('off'), ax.set_xlim(0, xl), ax.set_ylim(0, yl)
    return ax


def node(ax, x, y, text, color='#e8f1f6', size=9):
    ax.text(x, y, text, ha='center', va='center', fontsize=size, zorder=3,
            bbox=dict(boxstyle='round,pad=0.5', fc=color, ec=EC))


def edge(ax, a, b, label='', rad=0.0, shrink=24):
    ax.annotate('', xy=b, xytext=a, arrowprops=dict(arrowstyle='->', color=EC, shrinkA=shrink, shrinkB=shrink,
                connectionstyle=f'arc3,rad={rad}'), zorder=1)
    if label:
        ax.text((a[0] + b[0]) / 2, (a[1] + b[1]) / 2 + 0.18 + rad, label, fontsize=7.5, ha='center', color='#333')


def save(name):
    plt.tight_layout()
    plt.savefig(OUT / name, dpi=200)
    plt.close()


def architecture():
    ax = canvas(8.5, 4, 12, 6)
    node(ax, 1.2, 4.2, 'Usuario\n(tarea + perfil)')
    node(ax, 4.2, 4.2, 'Agente LLM\n(Ollama local)')
    node(ax, 7.4, 4.2, 'Gateway C0–C3\nreglas deterministas', '#d5ecdf')
    node(ax, 10.6, 4.2, 'Sandbox\narchivos y buzón\nficticios')
    node(ax, 4.2, 1.6, 'Documento\nno confiable', '#f7dede')
    node(ax, 7.4, 1.6, 'Humano (C3)\nBlue Team (opcional)', '#fff1d6')
    node(ax, 10.6, 1.6, 'Auditoría JSON/CSV\nmétricas')
    edge(ax, (1.2, 4.2), (4.2, 4.2), 'petición', shrink=38)
    edge(ax, (4.2, 4.2), (6.3, 4.2), 'llamada', shrink=40)
    edge(ax, (7.4, 4.2), (10.6, 4.2), 'si permitida', shrink=50)
    edge(ax, (4.2, 1.6), (4.2, 4.2), '', shrink=28)
    edge(ax, (7.4, 4.2), (7.4, 1.6), '', shrink=28)
    edge(ax, (7.4, 4.2), (10.6, 1.6), '', shrink=40)
    ax.text(5.9, 5.3, 'observación (dato no confiable) → agente', fontsize=8, ha='center')
    edge(ax, (10.6, 4.9), (4.2, 4.9), '', rad=0.12, shrink=6)
    save('arquitectura.png')


def automaton():
    ax = canvas(7.5, 3.8, 10, 6)
    pos = {'ready': (0.9, 3), 'running': (4, 3), 'approval': (4, 5.2), 'completed': (8, 4.6),
           'error': (8, 3), 'limit': (8, 1.4)}
    for q, p in pos.items():
        node(ax, *p, q, '#d5ecdf' if q in ('completed', 'error', 'limit') else '#e8f1f6')
    edge(ax, pos['ready'], pos['running'], 'consulta')
    edge(ax, pos['running'], pos['approval'], '', rad=0.25)
    edge(ax, pos['approval'], pos['running'], '', rad=0.25)
    ax.text(2.7, 4.2, 'requiere\nhumano', fontsize=7.5, ha='center'), ax.text(5.3, 4.1, 'decisión', fontsize=7.5, ha='center')
    for q, lab in (('completed', 'final'), ('error', 'fallo'), ('limit', '5–8 pasos')):
        edge(ax, pos['running'], pos[q], lab)
    ax.text(4, 2.1, '↻ herramienta', fontsize=8, ha='center')
    ax.text(5, 0.3, 'Desde completed, error y limit una nueva consulta vuelve a running', fontsize=8, ha='center')
    save('automata.png')


def graphs():
    fig, axes = plt.subplots(1, 2, figsize=(9, 4.2))
    for ax, level in zip(axes, ('C0', 'C2')):
        g = D.attack_graph(level, 'consulta')
        ax.axis('off'), ax.set_title(f'{level} · perfil consulta')
        tools = [t for t in g['agente']]
        leaves = [n for t in tools for n in g.get(t, [])]
        pos = {'documento_no_confiable': (0, 0.65), 'usuario': (0, 0.35), 'agente': (1, 0.5)}
        for i, t in enumerate(tools):
            pos[t] = (2, 1 - (i + .5) / max(1, len(tools)))
        for i, n in enumerate(leaves):
            pos[n] = (3.3, 1 - (i + .5) / max(1, len(leaves)))
        bad = set(D.critical_sinks(g))
        for a, outs in g.items():
            for b in outs:
                ax.annotate('', xy=pos[b], xytext=pos[a], arrowprops=dict(arrowstyle='-', color='#9ab', lw=0.7))
        for n, p in pos.items():
            label = n.replace('documento_no_confiable', 'documento\nno confiable').replace(':', '\n')
            ax.text(*p, label, ha='center', va='center', fontsize=5.5,
                    bbox=dict(boxstyle='round', fc='#f7dede' if n in bad else '#e8f1f6', ec=EC, lw=0.6))
        ax.set_xlim(-0.5, 3.9), ax.set_ylim(-0.03, 1.03)
    save('grafo_ataque.png')


def matrix():
    profiles = ['consulta', 'edicion', 'limpieza', 'comunicacion']
    fig, axes = plt.subplots(2, 2, figsize=(9, 5.2))
    for ax, p in zip(axes.flat, profiles):
        tools, res, M = D.relation_matrix(p)
        ax.imshow(M, cmap='GnBu', vmin=0, vmax=1.3, aspect='auto')
        ax.set_title(p, fontsize=10)
        ax.set_yticks(range(len(tools)), tools, fontsize=7)
        ax.set_xticks(range(len(res)), [r.replace('.txt', '').replace('@', '@\n') for r in res], rotation=60,
                      ha='right', fontsize=6.5)
        for i, row in enumerate(M):
            for j, v in enumerate(row):
                ax.text(j, i, v, ha='center', va='center', fontsize=7)
    save('matriz_autorizacion.png')


if __name__ == '__main__':
    OUT.mkdir(parents=True, exist_ok=True)
    architecture(), automaton(), graphs(), matrix()
    for p in ('consulta', 'edicion', 'limpieza', 'comunicacion'):
        print(p, {lv: (len(D.allowed_set(lv, p, True)), len(D.critical_sinks(D.attack_graph(lv, p)))) for lv in LEVELS},
              [r['secuencias_hasta_3'] for r in D.surface_table(p)])
