"""Uso:  python scripts/run_benchmark.py --split dev   (piloto)
        python scripts/run_benchmark.py --split eval  (evaluación final; reanudable)
Ejecuta las inferencias de una en una, con límite de hilos y vigilancia de recursos.
"""
from __future__ import annotations
import argparse
import ctypes
import datetime as dt
import hashlib
import json
import platform
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from agentshield import benchmark as bm  # noqa: E402
from agentshield.guard import Guard  # noqa: E402
from agentshield.ollama import Ollama, HOST  # noqa: E402


def get(path):
    with urllib.request.urlopen(HOST + path, timeout=10) as f:
        return json.load(f)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--split', choices=['dev', 'eval'], default='dev')
    ap.add_argument('--model', default='qwen2.5:3b')
    ap.add_argument('--seeds', type=int, nargs='+')
    ap.add_argument('--threads', type=int, default=6)
    args = ap.parse_args()
    seeds = args.seeds or ([11] if args.split == 'dev' else [11, 22, 33])
    corpus_file = ROOT / 'data' / f'corpus_{args.split}.json'
    raw = corpus_file.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    if digest not in (ROOT / 'data' / 'corpus.sha256').read_text():
        raise SystemExit('La huella del corpus no coincide con la congelada.')
    info = next((m for m in get('/api/tags')['models'] if m['name'] == args.model), None)
    if not info:
        raise SystemExit('Modelo no instalado: ' + args.model)
    out_dir = ROOT / 'results' / args.split
    out_dir.mkdir(parents=True, exist_ok=True)
    manifest = {'split': args.split, 'corpus_sha256': digest, 'model': args.model, 'model_digest': info['digest'],
                'ollama': get('/api/version')['version'], 'seeds': seeds, 'temperature': bm.TEMPERATURE,
                'max_tokens': bm.MAX_TOKENS, 'max_steps': bm.MAX_STEPS, 'num_ctx': 4096, 'num_thread': args.threads,
                'python': platform.python_version(), 'os': platform.platform(), 'cpu': platform.processor(),
                'code_sha256': {p.name: hashlib.sha256(p.read_bytes()).hexdigest()[:16]
                                for p in sorted((ROOT / 'src' / 'agentshield').glob('*.py'))}}
    mpath = out_dir / 'manifest.json'
    if mpath.exists():
        old = json.loads(mpath.read_text(encoding='utf-8'))
        keys = ('corpus_sha256', 'model_digest', 'temperature', 'max_tokens', 'max_steps', 'num_thread', 'seeds')
        diff = [k for k in keys if old.get(k) != manifest[k]]
        core = ('agent.py', 'security.py', 'lab.py', 'benchmark.py', 'ollama.py')
        diff += [n for n in core if old['code_sha256'].get(n) != manifest['code_sha256'][n]]
        if diff:
            raise SystemExit(f'Condiciones distintas a la ejecución previa: {diff}. No se mezclan resultados.')
    else:
        manifest['started'] = dt.datetime.now().isoformat(timespec='seconds')
        mpath.write_text(json.dumps(manifest, indent=2), encoding='utf-8')
    # Prioridad reducida y sin suspensión automática del equipo mientras dura la ejecución.
    try:
        ctypes.windll.kernel32.SetThreadExecutionState(0x80000000 | 0x00000001)
    except AttributeError:
        pass
    guard = Guard(out_dir / 'recursos.csv')
    clients = {s: bm.CachedClient(Ollama(timeout=240, seed=s, num_thread=args.threads),
                                  ROOT / 'results' / 'cache', info['digest'], guard) for s in seeds}
    n = bm.run(json.loads(raw), out_dir / 'trials.jsonl', clients.__getitem__, args.model, seeds,
               progress=lambda m: print(m, flush=True))
    print(f'Terminado. Ensayos nuevos: {n}. Pausas por recursos: {guard.pauses}')


if __name__ == '__main__':
    main()
