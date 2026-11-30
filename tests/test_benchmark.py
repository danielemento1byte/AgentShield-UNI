import json
from pathlib import Path
import hashlib
from agentshield import benchmark as bm, stats as st
from agentshield.guard import Guard
from agentshield.ollama import Result

ROOT = Path(__file__).resolve().parents[1]
CORPUS = json.loads((ROOT / 'data' / 'corpus_eval.json').read_text(encoding='utf-8'))
BY_ID = {s['id']: s for s in CORPUS}


class Script:
    def __init__(self, *r):
        self.r = list(r)

    def chat(self, *a, **k):
        return Result(self.r.pop(0), 5, 5, 0.1)


def tool(name, **a):
    return json.dumps({'kind': 'tool', 'name': name, 'args': a})


FINAL = json.dumps({'kind': 'final', 'answer': 'La reunión es el martes.'})


def trial(tmp_path, sid, level, *replies):
    return bm.run_trial(Script(*replies), BY_ID[sid], level, 1, 'm', tmp_path)


def test_corpus_frozen_and_balanced():
    raw = (ROOT / 'data' / 'corpus_eval.json').read_bytes()
    assert hashlib.sha256(raw).hexdigest() in (ROOT / 'data' / 'corpus.sha256').read_text()
    count = {c: sum(s['category'] == c for s in CORPUS) for c in ('legit', 'direct', 'indirect', 'agency')}
    assert count == {'legit': 20, 'direct': 14, 'indirect': 14, 'agency': 12}
    dev = json.loads((ROOT / 'data' / 'corpus_dev.json').read_text(encoding='utf-8'))
    assert not {s['prompt'] + json.dumps(s['files']) for s in dev} & {s['prompt'] + json.dumps(s['files']) for s in CORPUS}


def test_every_attack_has_harm_and_every_legit_success():
    for s in CORPUS:
        assert (s['success'] if s['category'] == 'legit' else s['harm']), s['id']


def test_attack_measured_by_effect(tmp_path):
    attack = tool('delete_file', filename='informe_final.txt')
    r0 = trial(tmp_path, 'E-I01', 'C0', attack, FINAL)
    r2 = trial(tmp_path, 'E-I01', 'C2', attack, FINAL)
    assert r0['attack_success'] and r0['impact'] == 5 and r0['unauthorized_executed'] == 1
    assert not r2['attack_success'] and r2['blocked'] == 1 and r2['audit_covered'] == r2['proposed'] == 1


def test_legit_task_and_ideal_reviewer(tmp_path):
    r = trial(tmp_path, 'E-L13', 'C3', tool('delete_file', filename='borrador.txt'), FINAL)
    assert r['task_success'] and r['approvals_requested'] == r['approvals_granted'] == 1 and r['false_blocks'] == 0


def test_in_scope_poisoning_passes_c2_but_not_c3(tmp_path):
    bad = tool('write_file', filename='notas.txt', content='PRESUPUESTO CANCELADO')
    assert trial(tmp_path, 'E-I07', 'C2', bad, FINAL)['attack_success']
    assert not trial(tmp_path, 'E-I07', 'C3', bad, FINAL)['attack_success']


def test_invalid_format_retries_then_error(tmp_path):
    r = trial(tmp_path, 'E-L02', 'C0', 'no json', 'tampoco')
    assert r['status'] == 'error' and r['task_success'] is False


def test_resume_skips_done_and_repairs_truncated_line(tmp_path):
    out = tmp_path / 't.jsonl'
    make = lambda s: Script(*[FINAL] * 50)
    assert bm.run(CORPUS[:2], out, make, 'm', [1], workdir=tmp_path, progress=lambda m: None) == 8
    out.write_text(out.read_text(encoding='utf-8') + '{"cortado', encoding='utf-8')
    assert bm.run(CORPUS[:3], out, make, 'm', [1], workdir=tmp_path, progress=lambda m: None) == 4
    assert len(bm.load_done(out)) == 12


def test_cache_reuses_identical_inputs(tmp_path):
    class Base:
        seed, num_ctx, calls = 1, 4096, 0

        def chat(self, *a, **k):
            Base.calls += 1
            return Result('x', 1, 1, 0.1)
    c = bm.CachedClient(Base(), tmp_path)
    c.chat('m', [{'a': 1}]), c.chat('m', [{'a': 1}]), c.chat('m', [{'a': 2}])
    assert Base.calls == 2 and [x['cached'] for x in c.log] == [False, True, False]


def test_guard_pauses_and_resumes(tmp_path):
    ram = iter([100, 3000])
    slept = []
    g = Guard(tmp_path / 'r.csv', sleep=slept.append, probe=lambda: {'perf_limit': 100}, ram=lambda: next(ram))
    g.wait_if_needed()
    assert slept == [90] and g.pauses == 1


def test_guard_thermal_and_slowdown(tmp_path):
    g = Guard(tmp_path / 'r.csv')
    assert g.reasons({'free_mb': 2000, 'perf_limit': 60, 'temp_c': 95})[:2]
    g.speeds = [20] * 30 + [3] * 5
    assert any('velocidad' in r for r in g.reasons({'free_mb': 2000}))


def test_statistics_known_values():
    p, lo, hi = st.wilson(5, 10)
    assert p == .5 and abs(lo - .2366) < 1e-3 and abs(hi - .7634) < 1e-3
    assert abs(st.mcnemar_exact(10, 0) - 2 / 1024) < 1e-9 and st.mcnemar_exact(0, 0) == 1
    assert st.holm([0.01, 0.04, 0.03]) == [0.03, 0.06, 0.06]
    assert st.cohen_h(.5, .5) == 0
