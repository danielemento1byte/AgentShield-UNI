"""Crea el ZIP final limpio (sin entornos, cachés temporales ni sesiones) con manifiesto SHA-256."""
from __future__ import annotations
import hashlib
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT.parent
EXCLUDE_DIRS = {'__pycache__', '.pytest_cache', 'laboratorios', 'tmp', 'video_frames', '.venv', 'publico'}


def files():
    for p in sorted(ROOT.rglob('*')):
        rel = p.relative_to(ROOT)
        if p.is_file() and not EXCLUDE_DIRS & set(rel.parts) and p.suffix not in ('.pyc', '.zip', '.log') and not p.name.startswith('~$'):
            yield p, f'AgentShield_UNI/{rel.as_posix()}'
    for name in ('CLAUDE.md', 'ESTADO_PROYECTO.md'):
        yield PROJECT / name, name
    for p in PROJECT.glob('*.pdf'):
        yield p, f'guias_docente/{p.name}'


def main():
    out = PROJECT / 'AgentShield_UNI_ENTREGA_FINAL.zip'
    manifest = []
    with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as z:
        for path, name in files():
            z.write(path, name)
            manifest.append(f'{hashlib.sha256(path.read_bytes()).hexdigest()}  {name}')
        z.writestr('MANIFIESTO_SHA256.txt', '\n'.join(manifest) + '\n')
    with zipfile.ZipFile(out) as z:
        assert z.testzip() is None
    print(out, len(manifest), 'archivos', round(out.stat().st_size / 2**20, 2), 'MB')


if __name__ == '__main__':
    main()
