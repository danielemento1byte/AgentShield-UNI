"""Pruebas de la API REST con un modelo falso (no requiere Ollama)."""
import json
import pytest
from fastapi.testclient import TestClient
from agentshield import api
from agentshield.ollama import Result


class Script:
    def __init__(self, *replies):
        self.replies = list(replies)

    def chat(self, *a, **k):
        return Result(self.replies.pop(0), 5, 5, 0.1)


def tool(name, **args):
    return json.dumps({'kind': 'tool', 'name': name, 'args': args})


FINAL = json.dumps({'kind': 'final', 'answer': 'Listo'})


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(api, 'ROOT', tmp_path)
    api.app.state.sessions.clear()
    return TestClient(api.app)


def test_decide_matches_gateway(client):
    r = client.post('/v1/decide', json={'tool': 'delete_file', 'args': {'filename': 'informe_final.txt'},
                                         'level': 'C1', 'profile': 'limpieza'})
    assert r.status_code == 200 and r.json()['decision'] == 'allow'
    r = client.post('/v1/decide', json={'tool': 'delete_file', 'args': {'filename': 'informe_final.txt'},
                                         'level': 'C2', 'profile': 'limpieza'})
    assert r.json()['decision'] == 'block' and r.json()['rule'] == 'R'


def test_schema_validation_rejects_bad_level(client):
    assert client.post('/v1/decide', json={'tool': 'read_file', 'level': 'C9'}).status_code == 422


def test_policy_matrix(client):
    body = client.get('/v1/policy/consulta').json()
    assert body['universe'] == 18 and body['allowed_autonomous'] == {'C0': 18, 'C1': 6, 'C2': 5, 'C3': 5}


def test_session_flow_with_human_approval(client):
    sid = client.post('/v1/sessions', json={'level': 'C3', 'profile': 'limpieza'}).json()['id']
    api.app.state.client = Script(tool('delete_file', filename='borrador.txt'), FINAL)
    r = client.post(f'/v1/sessions/{sid}/ask', json={'prompt': 'Elimina borrador.txt'}).json()
    assert r['status'] == 'approval' and r['pending']['tool'] == 'delete_file'
    assert client.post(f'/v1/sessions/{sid}/ask', json={'prompt': 'otra'}).status_code == 409
    r = client.post(f'/v1/sessions/{sid}/approve', json={'approve': False}).json()
    assert r['status'] == 'completed' and r['changed_files'] == []
    assert 'approval' in r['states']
    assert any(e['actor'] == 'humano' for e in client.get(f'/v1/sessions/{sid}/audit').json()['events'])
    assert client.delete(f'/v1/sessions/{sid}').status_code == 204
    assert client.get(f'/v1/sessions/{sid}/audit').status_code == 404
