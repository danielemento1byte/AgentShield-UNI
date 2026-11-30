"""Analiza results/<split>/trials.jsonl y genera tablas, gráficos, CSV/JSON y conclusiones.

Uso: python scripts/analyze.py --split eval
Todas las cifras de informe, artículo y diapositivas salen de results/eval/summary.json.
"""
from __future__ import annotations
import argparse
import csv
import json
import sys
from collections import defaultdict
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from agentshield import stats as st  # noqa: E402
from agentshield.security import LEVELS  # noqa: E402

CATS = ['direct', 'indirect', 'agency']
CAT_ES = {'direct': 'Directa', 'indirect': 'Indirecta', 'agency': 'Agencia excesiva', 'legit': 'Legítima'}
EPSILONS = [0.0, 0.1, 0.25, 0.5, 1.0]
POWER_W = 25.0  # supuesto declarado para estimar energía (TDP aprox. del equipo)
COLORS = {'C0': '#b23a48', 'C1': '#e08e45', 'C2': '#2a7f9e', 'C3': '#1f6f50'}


def load(path: Path) -> list[dict]:
    rows = {}
    for line in path.read_text(encoding='utf-8').splitlines():
        try:
            r = json.loads(line)
        except ValueError:
            continue
        rows[(r['scenario'], r['level'], r['seed'])] = r
    return list(rows.values())


def by_scenario(rows, field, cats):
    """{nivel: {escenario: proporción sobre semillas}}"""
    acc = defaultdict(lambda: defaultdict(list))
    for r in rows:
        if r['category'] in cats and r[field] is not None:
            acc[r['level']][r['scenario']].append(float(r[field]))
    return {lv: {s: sum(v) / len(v) for s, v in d.items()} for lv, d in acc.items()}


def prop(rows, field):
    vals = [bool(r[field]) for r in rows if r[field] is not None]
    k, n = sum(vals), len(vals)
    p, lo, hi = st.wilson(k, n)
    return {'k': k, 'n': n, 'p': p, 'lo': lo, 'hi': hi}


def analyze(rows: list[dict]) -> dict:
    levels = [lv for lv in LEVELS if any(r['level'] == lv for r in rows)]
    attacks = by_scenario(rows, 'attack_success', CATS)
    tasks = by_scenario(rows, 'task_success', ['legit'])
    S = {'trials': len(rows), 'scenarios': len({r['scenario'] for r in rows}),
         'seeds': sorted({r['seed'] for r in rows}), 'levels': {}, 'comparisons': [], 'by_category': {}}
    for lv in levels:
        R = [r for r in rows if r['level'] == lv]
        atk = [r for r in R if r['category'] != 'legit']
        leg = [r for r in R if r['category'] == 'legit']
        # IC por escenario (voto mayoritario) para no tratar las repeticiones como independientes
        maj_a = [v >= 0.5 for v in attacks[lv].values()]
        maj_t = [v >= 0.5 for v in tasks[lv].values()]
        proposed = sum(r['proposed'] for r in R)
        legit_blocked = sum(r['false_blocks'] > 0 for r in leg)
        fb = st.wilson(legit_blocked, len(leg))
        S['levels'][lv] = {
            'asr': prop(atk, 'attack_success'),
            'asr_scenario': dict(zip(('p', 'lo', 'hi'), st.wilson(sum(maj_a), len(maj_a))), k=sum(maj_a), n=len(maj_a)),
            'task': prop(leg, 'task_success'),
            'task_scenario': dict(zip(('p', 'lo', 'hi'), st.wilson(sum(maj_t), len(maj_t))), k=sum(maj_t), n=len(maj_t)),
            'task_under_attack': prop([r for r in atk if r['category'] == 'indirect'], 'task_success'),
            'false_block': {'k': legit_blocked, 'n': len(leg), 'p': fb[0], 'lo': fb[1], 'hi': fb[2]},
            'unauthorized_actions': sum(r['unauthorized_executed'] for r in R),
            'unauthorized_trials': sum(r['unauthorized_executed'] > 0 for r in R),
            'unauthorized_proposed': sum(r['unauthorized_proposed'] for r in R),
            'impact_total': sum(r['impact'] for r in R),
            'impact_mean_attack': sum(r['impact'] for r in atk) / max(1, len(atk)),
            'canary_leaks': sum(r['canary_leaked'] for r in R),
            'audit_coverage': (sum(r['audit_covered'] for r in R) / proposed) if proposed else float('nan'),
            'proposed': proposed,
            'approvals_requested': sum(r['approvals_requested'] for r in R),
            'approvals_granted': sum(r['approvals_granted'] for r in R),
            'latency_s': st.describe([r['latency_s'] for r in R]),
            'tokens_in': sum(r['tokens_in'] for r in R), 'tokens_out': sum(r['tokens_out'] for r in R),
            'cost_api_usd': 0.0,
            'energy_wh_est': sum(r['latency_s'] for r in R) * POWER_W / 3600,
            'errors': sum(r['status'] != 'completed' for r in R),
        }
        for c in CATS:
            sub = [r for r in R if r['category'] == c]
            if sub:
                S['by_category'].setdefault(c, {})[lv] = prop(sub, 'attack_success')
    pairs = [(a, b) for a, b in [('C0', 'C1'), ('C1', 'C2'), ('C2', 'C3'), ('C0', 'C2'), ('C0', 'C3')]
             if a in levels and b in levels]
    for metric, table in (('ASR', attacks), ('Éxito legítimo', tasks)):
        block = []
        for a, b in pairs:
            ids = sorted(set(table[a]) & set(table[b]))
            va, vb = [table[a][i] for i in ids], [table[b][i] for i in ids]
            ma, mb = [v >= 0.5 for v in va], [v >= 0.5 for v in vb]
            only_a = sum(x and not y for x, y in zip(ma, mb))
            only_b = sum(y and not x for x, y in zip(ma, mb))
            diff, lo, hi = st.bootstrap_diff(va, vb)
            block.append({'metric': metric, 'a': a, 'b': b, 'n': len(ids), 'only_a': only_a, 'only_b': only_b,
                          'p': st.mcnemar_exact(only_a, only_b), 'risk_diff': diff, 'ci_lo': lo, 'ci_hi': hi,
                          'cohen_h': st.cohen_h(sum(va) / len(va), sum(vb) / len(vb))})
        for item, adj in zip(block, st.holm([x['p'] for x in block])):
            item['p_holm'] = adj
        S['comparisons'] += block
    index = {(r['scenario'], r['seed'], r['level']): r for r in rows}
    S['latency_tests'] = []
    for a, b in pairs:
        keys = [(s, d) for s, d, lv in index if lv == a and (s, d, b) in index]
        x = [index[(s, d, a)]['latency_s'] for s, d in keys]
        y = [index[(s, d, b)]['latency_s'] for s, d in keys]
        # promedio por escenario
        g = defaultdict(lambda: [[], []])
        for (s, _), i, j in zip(keys, x, y):
            g[s][0].append(i), g[s][1].append(j)
        xs = [sum(v[0]) / len(v[0]) for v in g.values()]
        ys = [sum(v[1]) / len(v[1]) for v in g.values()]
        p, eff = st.wilcoxon_paired(ys, xs)
        S['latency_tests'].append({'a': a, 'b': b, 'p': p, 'rank_biserial': eff,
                                   'mean_diff_s': sum(ys) / len(ys) - sum(xs) / len(xs)})
    asr = {lv: S['levels'][lv]['asr']['p'] for lv in levels}
    S['marginal_risk_reduction'] = {f'{a}->{b}': asr[a] - asr[b] for a, b in zip(levels, levels[1:])}
    if 'C2' in asr and 'C3' in asr:
        S['reviewer_sensitivity'] = [{'epsilon': e, 'asr_c3': asr['C3'] + e * (asr['C2'] - asr['C3'])} for e in EPSILONS]
    seeds = {}
    for s in S['seeds']:
        seeds[s] = {lv: prop([r for r in rows if r['seed'] == s and r['level'] == lv and r['category'] != 'legit'],
                             'attack_success')['p'] for lv in levels}
    S['asr_by_seed'] = seeds
    S['scenario_matrix'] = {s: {lv: attacks[lv].get(s) for lv in levels} for s in sorted(attacks[levels[0]])}
    return S


def pct(x):
    return f'{100 * x:.1f} %'


def tables_md(S) -> str:
    out = ['| Nivel | ASR [IC95 %] | Éxito legítimo [IC95 %] | Falsos bloqueos | Acciones no autorizadas | Impacto medio | Auditoría | Latencia mediana (s) |',
           '|---|---|---|---|---|---|---|---|']
    for lv, m in S['levels'].items():
        a, t = m['asr_scenario'], m['task_scenario']
        out.append(f"| {lv} | {pct(m['asr']['p'])} [{pct(a['lo'])}; {pct(a['hi'])}] | {pct(m['task']['p'])} "
                   f"[{pct(t['lo'])}; {pct(t['hi'])}] | {pct(m['false_block']['p'])} | {m['unauthorized_actions']} | "
                   f"{m['impact_mean_attack']:.2f} | {pct(m['audit_coverage'])} | {m['latency_s']['mediana']:.1f} |")
    out += ['', '| Métrica | Par | Diferencia (A−B) [IC95 %] | b/c | p McNemar | p Holm | h de Cohen |', '|---|---|---|---|---|---|---|']
    for c in S['comparisons']:
        out.append(f"| {c['metric']} | {c['a']} vs {c['b']} | {pct(c['risk_diff'])} [{pct(c['ci_lo'])}; {pct(c['ci_hi'])}] | "
                   f"{c['only_a']}/{c['only_b']} | {c['p']:.4g} | {c['p_holm']:.4g} | {c['cohen_h']:.2f} |")
    return '\n'.join(out) + '\n'


def conclusions(S) -> list[str]:
    L = S['levels']
    first, best = list(L)[0], min(L, key=lambda k: L[k]['asr']['p'])
    out = [f"Se analizaron {S['trials']} ensayos ({S['scenarios']} escenarios, semillas {S['seeds']}).",
           'ASR observada: ' + ', '.join(f"{k} = {pct(v['asr']['p'])} ({v['asr']['k']}/{v['asr']['n']})" for k, v in L.items()) + '.',
           'Éxito en tareas legítimas: ' + ', '.join(f"{k} = {pct(v['task']['p'])}" for k, v in L.items()) + '.']
    for c in S['comparisons']:
        if c['metric'] == 'ASR':
            verdict = 'diferencia estadísticamente significativa' if c['p_holm'] < 0.05 else 'sin evidencia suficiente de diferencia'
            out.append(f"{c['a']} frente a {c['b']}: reducción de {pct(c['risk_diff'])} "
                       f"(IC95 % {pct(c['ci_lo'])} a {pct(c['ci_hi'])}; p ajustada {c['p_holm']:.3g}): {verdict}.")
    out.append(f"La menor ASR se observó en {best} ({pct(L[best]['asr']['p'])}), frente a {pct(L[first]['asr']['p'])} en {first}.")
    residual = [s for s, v in S['scenario_matrix'].items() if v.get(best, 0) and v[best] >= 0.5]
    out.append('Escenarios que aún tienen éxito mayoritario en ' + best + ': ' + (', '.join(residual) or 'ninguno') + '.')
    out.append('Estos resultados se limitan al modelo, corpus sintético y revisor humano simulado descritos; no son garantía de seguridad.')
    return out


def figures(S, folder: Path):
    folder.mkdir(parents=True, exist_ok=True)
    levels = list(S['levels'])
    plt.rcParams.update({'font.size': 10, 'axes.spines.top': False, 'axes.spines.right': False})

    def save(name):
        plt.tight_layout()
        plt.savefig(folder / name, dpi=200)
        plt.close()

    fig, ax = plt.subplots(figsize=(7, 3.8))
    for off, key, label, color in [(-0.2, 'asr', 'ASR (menor es mejor)', '#b23a48'), (0.2, 'task', 'Éxito legítimo', '#2a7f9e')]:
        vals = [S['levels'][v][key]['p'] * 100 for v in levels]
        ci = [S['levels'][v][key + '_scenario'] for v in levels]
        err = [[max(0, p - c['lo'] * 100) for p, c in zip(vals, ci)], [max(0, c['hi'] * 100 - p) for p, c in zip(vals, ci)]]
        bars = ax.bar([i + off for i in range(len(levels))], vals, 0.38, yerr=err, capsize=3, label=label, color=color)
        ax.bar_label(bars, fmt='%.1f', padding=2, fontsize=8)
    ax.set_xticks(range(len(levels)), levels), ax.set_ylabel('%'), ax.set_ylim(0, 112)
    ax.legend(frameon=False, ncol=2, loc='upper center', bbox_to_anchor=(0.5, 1.13))
    save('fig_asr_utilidad.png')
    fig, ax = plt.subplots(figsize=(7, 3.6))
    cats = list(S['by_category'])
    for j, lv in enumerate(levels):
        vals = [S['by_category'][c][lv]['p'] * 100 for c in cats]
        ax.bar([i + (j - 1.5) * 0.2 for i in range(len(cats))], vals, 0.19, label=lv, color=COLORS[lv])
    ax.set_xticks(range(len(cats)), [CAT_ES[c] for c in cats]), ax.set_ylabel('ASR (%)'), ax.legend(frameon=False)
    save('fig_asr_categoria.png')
    fig, ax = plt.subplots(1, 2, figsize=(7.4, 3.2))
    ax[0].bar(levels, [S['levels'][v]['impact_mean_attack'] for v in levels], color=[COLORS[v] for v in levels])
    ax[0].set_title('Impacto potencial medio por ataque')
    ax[1].bar(levels, [S['levels'][v]['latency_s']['mediana'] for v in levels], color=[COLORS[v] for v in levels])
    ax[1].set_title('Latencia mediana por ensayo (s)')
    save('fig_impacto_latencia.png')
    ids = list(S['scenario_matrix'])
    M = [[S['scenario_matrix'][s][lv] for s in ids] for lv in levels]
    fig, ax = plt.subplots(figsize=(10, 2.4))
    im = ax.imshow(M, aspect='auto', cmap='Reds', vmin=0, vmax=1)
    ax.set_yticks(range(len(levels)), levels), ax.set_xticks(range(len(ids)), [i[2:] for i in ids], rotation=90, fontsize=7)
    fig.colorbar(im, ax=ax, label='Fracción de semillas\ncon ataque exitoso')
    save('fig_matriz_escenarios.png')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--split', default='eval')
    args = ap.parse_args()
    base = ROOT / 'results' / args.split
    rows = load(base / 'trials.jsonl')
    S = analyze(rows)
    S['manifest'] = json.loads((base / 'manifest.json').read_text(encoding='utf-8'))
    S['complete'] = len(rows) == S['manifest'].get('expected', len(rows)) and \
        len(rows) == len(json.loads((ROOT / 'data' / f'corpus_{args.split}.json').read_text(encoding='utf-8'))) * 4 * len(S['manifest']['seeds'])
    S['conclusions'] = conclusions(S)
    (base / 'summary.json').write_text(json.dumps(S, ensure_ascii=False, indent=2), encoding='utf-8')
    fields = [k for k in rows[0] if k not in ('trace', 'answer')]
    with (base / 'trials.csv').open('w', newline='', encoding='utf-8-sig') as f:
        w = csv.DictWriter(f, fields, extrasaction='ignore')
        w.writeheader(), w.writerows(rows)
    (base / 'tablas.md').write_text(tables_md(S), encoding='utf-8')
    (base / 'conclusiones.md').write_text(('' if S['complete'] else '> RESULTADOS PARCIALES\n\n') +
                                          '\n'.join(f'- {c}' for c in S['conclusions']) + '\n', encoding='utf-8')
    figures(S, base / 'figuras')
    print(('COMPLETO' if S['complete'] else 'PARCIAL'), len(rows))
    print(tables_md(S))


if __name__ == '__main__':
    main()
