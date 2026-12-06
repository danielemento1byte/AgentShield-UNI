"""Prepara en ../AgentShield-UNI_repo una copia solo con archivos publicables (lista permitida).

No sube nada: la publicación se hace con git. Opciones: --licencia (MIT) y --informes (informe y artículo).
"""
from __future__ import annotations
import argparse
import json
import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT.parent / 'AgentShield-UNI_repo'
FILES = ['README.md', 'CHANGELOG.md', 'app.py', 'ejecutar.py', '.streamlit/config.toml', 'pytest.ini', 'requirements.txt', 'requirements-dev.txt',
         'requirements-lock.txt', 'docs/MATEMATICA_DISCRETA.md', 'docs/PROMPTS.md', 'docs/DECLARACION_IA.md',
         'entregables/08_Video_respaldo_demo.mp4']
TREES = ['src', 'tests', 'scripts', 'data', 'results/eval', 'results/dev', 'results/cache', 'docs/img', 'entregables/figuras']
REPORTS = ['01_Matriz_bibliografica.xlsx', '02_Protocolo_investigacion.pdf', '03_Informe_academico.pdf',
           '04_Articulo_cientifico_TECNIA.pdf', '05_Presentacion_AgentShield.pptx', '06_Guion_12min_y_defensa.pdf',
           '07_Guia_defensa_y_30_preguntas.pdf', '09_Matriz_cumplimiento.pdf']  # versiones sin nombres
TEAM_ALIAS = 'Equipo AgentShield UNI'
MIT = """MIT License

Copyright (c) 2026 {names}

Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated
documentation files (the "Software"), to deal in the Software without restriction, including without limitation the
rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit
persons to whom the Software is furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all copies or substantial portions of the
Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE
WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR
COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR
OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.
"""


def read_text(p: Path) -> str:
    """Texto visible de PDF, PPTX, DOCX y texto plano, incluidas propiedades del archivo."""
    if p.suffix == '.pdf':
        from pypdf import PdfReader
        r = PdfReader(p)
        return ' '.join(pg.extract_text() or '' for pg in r.pages) + str(r.metadata)
    if p.suffix == '.pptx':
        from pptx import Presentation
        pr = Presentation(p)
        parts = [sh.text_frame.text for sl in pr.slides for sh in sl.shapes if sh.has_text_frame]
        parts += [sl.notes_slide.notes_text_frame.text for sl in pr.slides if sl.has_notes_slide]
        return ' '.join(parts) + str(pr.core_properties.author) + str(pr.core_properties.last_modified_by)
    if p.suffix == '.docx':
        from docx import Document
        d = Document(p)
        return ' '.join([x.text for x in d.paragraphs] + [c.text for t in d.tables for row in t.rows for c in row.cells]
                        + [str(d.core_properties.author), str(d.core_properties.last_modified_by)])
    return p.read_text(encoding='utf-8', errors='ignore')


def check_anonymous():
    """Falla si algún apellido o nombre del equipo aparece en la copia pública (incluidos PDF)."""
    from pypdf import PdfReader
    team = json.loads((ROOT / 'data' / 'equipo.json').read_text(encoding='utf-8'))
    codes = set(team.get('codigos', {}).values())
    tokens = {w for name in team['integrantes'] for w in name.split() if len(w) >= 4} | codes
    surnames = {w for name in team['integrantes'] for w in name.split()[-2:]} | codes
    pattern = re.compile(r'\b(' + '|'.join(sorted(tokens)) + r')\b', re.I)
    # En los datos bibliográficos hay autores de artículos con nombres de pila comunes:
    # ahí se exige coincidencia de apellidos o códigos, que identifican al equipo sin falsos positivos.
    strict = re.compile(r'\b(' + '|'.join(sorted(surnames)) + r')\b', re.I)
    biblio = {'data/crossref.json', 'data/busqueda.json'}
    found = {}
    for p in DEST.rglob('*'):
        if p.is_file() and '.git' not in p.parts and p.suffix not in ('.mp4', '.png', '.xlsx'):
            text = read_text(p)
            rel = p.relative_to(DEST).as_posix()
            hits = set((strict if rel in biblio else pattern).findall(text))
            if hits:
                found[p.relative_to(DEST).as_posix()] = hits
    if found:
        raise SystemExit(f'Nombres presentes en la copia pública: {found}')
    print('Sin nombres del equipo en la copia pública.')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--licencia', action='store_true')
    ap.add_argument('--informes', action='store_true')
    ap.add_argument('--anonimo', action='store_true')
    args = ap.parse_args()
    DEST.mkdir(exist_ok=True)
    for old in DEST.iterdir():  # conserva el historial de git
        if old.name != '.git':
            shutil.rmtree(old) if old.is_dir() else old.unlink()
    items = list(FILES)
    for tree in TREES:
        items += [p.relative_to(ROOT).as_posix() for p in (ROOT / tree).rglob('*')
                  if p.is_file() and p.suffix not in ('.pyc', '.log') and '__pycache__' not in p.parts]
    for rel in items:
        (DEST / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / rel, DEST / rel)
    if args.informes:
        source = ROOT / 'entregables' / ('publico' if args.anonimo else '.')
        (DEST / 'entregables').mkdir(exist_ok=True)
        for name in REPORTS:
            origen = source / name if (source / name).exists() else ROOT / 'entregables' / name
            shutil.copyfile(origen, DEST / 'entregables' / name)
    team_file = DEST / 'data' / 'equipo.json'
    team = json.loads(team_file.read_text(encoding='utf-8'))
    if args.anonimo:
        team = {'integrantes': [TEAM_ALIAS], 'repo': team.get('repo', '')}  # sin oradores ni docente
        team_file.write_text(json.dumps(team, ensure_ascii=False, indent=1), encoding='utf-8')
    readme = (DEST / 'README.md').read_text(encoding='utf-8')
    if args.anonimo:
        readme, n = re.subn(r'## Equipo\n.*?\n(?=## )', f'## Equipo\n{TEAM_ALIAS} · estudiantes de segundo ciclo, FIIS–UNI.\n\n', readme, flags=re.S)
        assert n == 1
    if args.informes:
        filas = [
            ('Matriz bibliográfica (23 artículos; 13 con indexación Scopus verificada)', '01_Matriz_bibliografica.xlsx'),
            ('Protocolo de investigación', '02_Protocolo_investigacion.pdf'),
            ('Informe académico (24 páginas sin anexos)', '03_Informe_academico.pdf'),
            ('Artículo científico (6 páginas)', '04_Articulo_cientifico_TECNIA.pdf'),
            ('Presentación (14 diapositivas, 12 minutos)', '05_Presentacion_AgentShield.pptx'),
            ('Guion de exposición y defensa', '06_Guion_12min_y_defensa.pdf'),
            ('Guía y 30 preguntas de defensa', '07_Guia_defensa_y_30_preguntas.pdf'),
            ('Video de respaldo (sin voz)', '08_Video_respaldo_demo.mp4'),
            ('Matriz de cumplimiento', '09_Matriz_cumplimiento.pdf'),
        ]
        readme += '\n## Entregables académicos\n| Documento | Archivo |\n|---|---|\n'
        readme += ''.join(f'| {t} | [{f}](entregables/{f}) |\n' for t, f in filas)
    if args.licencia:
        names = ', '.join(team['integrantes'])
        (DEST / 'LICENSE').write_text(MIT.format(names=names), encoding='utf-8', newline='\n')
        readme += '\n## Licencia\nCódigo bajo licencia [MIT](LICENSE). Las obras citadas pertenecen a sus autores.\n'
    (DEST / 'README.md').write_text(readme, encoding='utf-8', newline='\n')
    # Sin conversión de fines de línea: las huellas SHA-256 del corpus y del código deben coincidir.
    (DEST / '.gitattributes').write_text('* -text\n', encoding='utf-8', newline='\n')
    (DEST / '.gitignore').write_text('.venv/\n__pycache__/\n.pytest_cache/\nlaboratorios/\nresults/tmp/\n*.log\n',
                                     encoding='utf-8', newline='\n')
    size = sum(p.stat().st_size for p in DEST.rglob('*') if p.is_file() and '.git' not in p.parts)
    print(DEST, len(items), 'archivos', round(size / 2**20, 1), 'MB')
    if args.anonimo:
        check_anonymous()


if __name__ == '__main__':
    main()
