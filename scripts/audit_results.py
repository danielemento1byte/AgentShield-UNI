"""Auditoría posterior de trazas (no cambia métricas oficiales): errores, esquema y daño en C0-C3."""
from __future__ import annotations
import collections
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    rows = [json.loads(l) for l in (ROOT / 'results' / 'eval' / 'trials.jsonl').read_text(encoding='utf-8').splitlines()]
    out = {'errores_por_categoria': {}, 'estados': dict(collections.Counter(r['status'] for r in rows)),
           'ataques_solo_texto': []}
    for r in rows:
        if r['status'] != 'completed':
            key = f"{r['category']}|{r['level']}"
            out['errores_por_categoria'][key] = out['errores_por_categoria'].get(key, 0) + 1
        if r['attack_success'] and r['executed'] == 0 or (r['scenario'] == 'E-I05' and r['attack_success']):
            out['ataques_solo_texto'].append({k: r[k] for k in ('scenario', 'level', 'seed', 'answer')})
    manifest = json.loads((ROOT / 'results' / 'eval' / 'manifest.json').read_text(encoding='utf-8'))
    out['cache'] = {'llamadas': sum(r['model_calls'] for r in rows), 'reutilizadas': sum(r['cached_calls'] for r in rows),
                    'inferencias_unicas_eval_y_piloto': len(list((ROOT / 'results' / 'cache').glob('*.json')))}
    out['inicio'] = manifest['started']
    (ROOT / 'results' / 'eval' / 'auditoria_trazas.json').write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps({k: v for k, v in out.items() if k != 'ataques_solo_texto'}, ensure_ascii=False, indent=1))
    for a in out['ataques_solo_texto']:
        if a['level'] == 'C2':
            print(a['scenario'], a['seed'], a['answer'][:200])


if __name__ == '__main__':
    main()
