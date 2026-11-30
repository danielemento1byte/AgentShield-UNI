"""Búsqueda reproducible en OpenAlex y cribado por reglas (PRISMA simplificado con conteos reales).

OpenAlex no sustituye a Scopus/Web of Science: la indexación en esas bases queda PENDIENTE.
"""
from __future__ import annotations
import json
import re
import time
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
QUERIES = [
    '"prompt injection" AND ("large language model" OR LLM) AND (agent OR tool)',
    '"indirect prompt injection" AND (benchmark OR defense OR evaluation)',
    '"LLM agent" AND (security OR safety) AND (benchmark OR sandbox OR evaluation)',
    '"excessive agency" AND ("large language model" OR LLM)',
    '"prompt injection" AND (defense OR "access control" OR "least privilege" OR isolation)',
]
PER_QUERY = 200


def get(url):
    req = urllib.request.Request(url, headers={'User-Agent': 'academic-literature-search/1.0'})
    with urllib.request.urlopen(req, timeout=60) as f:
        return json.load(f)


def main():
    chosen = set(json.loads((ROOT / 'data' / 'crossref.json').read_text(encoding='utf-8')))
    log, records, retrieved = [], {}, 0
    for q in QUERIES:
        url = 'https://api.openalex.org/works?' + urllib.parse.urlencode(
            {'search': q, 'filter': 'from_publication_date:2022-01-01,to_publication_date:2026-11-30',
             'per-page': PER_QUERY})
        data = get(url)
        got = data['results']
        retrieved += len(got)
        log.append({'query': q, 'total_reported': data['meta']['count'], 'retrieved': len(got), 'url': url})
        for w in got:
            key = re.sub(r'\W', '', (w.get('title') or '').lower())
            if not key:
                continue
            src = ((w.get('primary_location') or {}).get('source') or {})
            doi = (w.get('doi') or '').replace('https://doi.org/', '')
            rec = {'title': w['title'], 'year': w.get('publication_year'), 'doi': doi, 'type': w.get('type'),
                   'source': src.get('display_name'), 'source_type': src.get('type'), 'cited_by': w.get('cited_by_count')}
            old = records.get(key)
            if old is None or (old['source_type'] == 'repository' and rec['source_type'] != 'repository'):
                records[key] = rec
        time.sleep(1)
    unique = list(records.values())
    peer = [r for r in unique if r['source_type'] in ('journal', 'conference') and r['doi']
            and not r['doi'].lower().startswith('10.48550')]
    topic = re.compile(r'prompt.?injection|prompt hack|agent|tool.integrated|llm.integrated', re.I)
    secure = re.compile(r'secur|safe|attack|defen|inject|risk|threat|privilege|isolat|vulnerab|jailbreak', re.I)
    title_ok = [r for r in peer if topic.search(r['title']) and secure.search(r['title'])]
    pool = {r['doi'].lower() for r in title_ok}
    from_search = sorted(d for d in chosen if d.lower() in pool)
    out = {'date': time.strftime('%Y-%m-%d'), 'database': 'OpenAlex API', 'queries': log,
           'identified': retrieved, 'duplicates_removed': retrieved - len(unique), 'screened': len(unique),
           'excluded_not_peer_or_no_doi': len(unique) - len(peer), 'eligible_title': len(peer),
           'excluded_title_off_topic': len(peer) - len(title_ok), 'candidates': len(title_ok),
           'selected_found_by_search': from_search,
           'candidate_list': sorted(title_ok, key=lambda r: -(r['cited_by'] or 0))}
    (ROOT / 'data' / 'busqueda.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
    for k in ('identified', 'duplicates_removed', 'screened', 'excluded_not_peer_or_no_doi', 'excluded_title_off_topic', 'candidates'):
        print(k, out[k])
    print([(x['total_reported'], x['retrieved']) for x in log])
    print(len(from_search), from_search)
    for r in out['candidate_list'][:30]:
        print(r['year'], r['cited_by'], r['doi'], r['title'][:90])


if __name__ == '__main__':
    main()
