"""Verifica DOI en Crossref (metadatos públicos) y guarda la evidencia en data/crossref.json."""
from __future__ import annotations
import json
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOIS = [
    '10.1145/3605764.3623985', '10.18653/v1/2024.findings-acl.624', '10.1145/3690624.3709179',
    '10.52202/079017-2636', '10.18653/v1/2024.findings-emnlp.79', '10.18653/v1/2023.emnlp-main.302',
    '10.1145/3658644.3690291', '10.18653/v1/2025.findings-naacl.395', '10.1145/3719027.3744836',
    '10.14722/ndss.2025.241131', '10.1145/3716628', '10.1016/j.hcc.2024.100211',
    '10.1109/PROC.1975.9939', '10.1109/2.485845', '10.1007/BF02295996', '10.1080/01621459.1927.10502953',
    '10.1145/360303.360333',
]


def get(url):
    req = urllib.request.Request(url, headers={'User-Agent': 'academic-reference-check/1.0'})
    with urllib.request.urlopen(req, timeout=30) as f:
        return json.load(f)


def main():
    dois = sys.argv[1:] or DOIS
    path = ROOT / 'data' / 'crossref.json'
    out = json.loads(path.read_text(encoding='utf-8')) if path.exists() else {}
    for doi in dois:
        try:
            m = get('https://api.crossref.org/works/' + urllib.parse.quote(doi))['message']
            rec = {'verified': True, 'title': (m.get('title') or [''])[0],
                   'authors': [f"{a.get('family', a.get('name', ''))}, {a.get('given', '')}" for a in m.get('author', [])],
                   'venue': (m.get('container-title') or [''])[0], 'publisher': m.get('publisher'),
                   'year': m['issued']['date-parts'][0][0], 'type': m.get('type'), 'page': m.get('page'),
                   'volume': m.get('volume'), 'issue': m.get('issue'),
                   'checked': time.strftime('%Y-%m-%d'), 'abstract': (m.get('abstract') or '')[:2500]}
        except Exception as exc:  # se informa, no se inventa
            rec = {'verified': False, 'error': str(exc)[:200]}
        try:
            w = get('https://api.openalex.org/works/doi:' + urllib.parse.quote(doi))
            inv = w.get('abstract_inverted_index') or {}
            words = sorted((i, k) for k, v in inv.items() for i in v)
            if words and not rec.get('abstract'):
                rec['abstract'] = ' '.join(k for _, k in words)[:2500]
            src = ((w.get('primary_location') or {}).get('source') or {})
            rec['openalex'] = {'cited_by': w.get('cited_by_count'), 'source': src.get('display_name'),
                               'source_type': src.get('type'), 'indexed_in': w.get('indexed_in')}
        except Exception:
            rec['openalex'] = None
        out[doi] = rec
        print(doi, '|', rec.get('year'), '|', rec.get('title', rec.get('error'))[:90], '|', rec.get('venue', '')[:70])
        time.sleep(0.5)
    for rec in out.values():
        rec.pop('abstract', None)  # no se redistribuyen resúmenes de terceros
    path.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')


if __name__ == '__main__':
    main()
