"""API REST de AgentShield (FastAPI). Reutiliza el gateway y el agente sin modificarlos.

Iniciar:  uvicorn agentshield.api:app --app-dir src      Documentación interactiva: /docs
"""
from __future__ import annotations
import threading
import uuid
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel, Field

from . import discrete as D
from .agent import Session
from .lab import Call
from .ollama import Ollama, OllamaError
from .security import LEVELS, PROFILES, check, tools_of

ROOT = Path(__file__).resolve().parents[2]
MAX_SESSIONS = 20  # límite de memoria: sesiones de sandbox abiertas a la vez

Level = Literal['C0', 'C1', 'C2', 'C3']
Profile = Literal['consulta', 'edicion', 'limpieza', 'comunicacion', 'laboratorio']


class DecideIn(BaseModel):
    tool: str = Field(examples=['delete_file'])
    args: dict = Field(default_factory=dict, examples=[{'filename': 'informe_final.txt'}])
    level: Level = 'C2'
    profile: Profile = 'limpieza'


class DecideOut(BaseModel):
    decision: Literal['allow', 'block', 'approval']
    reason: str
    rule: str
    propositions: dict[str, bool]


class SessionIn(BaseModel):
    level: Level = 'C2'
    profile: Profile = 'consulta'
    model: str = Field(default='qwen2.5:3b', pattern=r'^[A-Za-z0-9][A-Za-z0-9._:/-]{0,119}$')


class AskIn(BaseModel):
    prompt: str = Field(min_length=1, max_length=2800)


class ApproveIn(BaseModel):
    approve: bool


app = FastAPI(title='AgentShield UNI API', version='6.1',
              description='Gateway C0–C3 formalizado con matemática discreta y agente LLM local en sandbox.')
app.state.client = Ollama(timeout=180)
app.state.sessions: dict[str, Session] = {}
app.state.lock = threading.Lock()


def _session(request: Request, sid: str) -> Session:
    sess = request.app.state.sessions.get(sid)
    if sess is None:
        raise HTTPException(404, 'Sesión no encontrada')
    return sess


def _state(sid: str, sess: Session) -> dict:
    answer = next((d['content'] for d in reversed(sess.dialogue) if d['role'] == 'assistant'), '')
    pending = {'tool': sess.pending.name, 'args': sess.pending.args} if sess.pending else None
    ev = sess.evidence()
    return {'id': sid, 'status': sess.status, 'answer': answer, 'pending': pending, 'states': sess.fsm.history,
            'changed_files': ev['changed'], 'unauthorized_effect': ev['unauthorized_effect'],
            'model_calls': sess.model_calls, 'tokens': sess.tokens_in + sess.tokens_out}


@app.get('/health')
def health():
    return {'status': 'ok', 'levels': list(LEVELS), 'profiles': list(PROFILES)}


@app.post('/v1/decide', response_model=DecideOut)
def decide(body: DecideIn):
    """Decisión determinista del gateway para una llamada (no usa el modelo)."""
    d = check(Call(body.tool, body.args), body.level, None, body.profile)
    return DecideOut(decision=d.kind, reason=d.why, rule=d.rule, propositions=d.props)


@app.get('/v1/policy/{profile}')
def policy(profile: Profile):
    """Relación P como matriz booleana y tamaño del conjunto autónomo por nivel."""
    tools, resources, matrix = D.relation_matrix(profile)
    return {'profile': profile, 'tools': tools, 'resources': resources, 'matrix': matrix,
            'allowed_autonomous': {lv: len(D.allowed_set(lv, profile, True)) for lv in LEVELS},
            'universe': len(D.universe())}


@app.post('/v1/sessions', status_code=201)
def create_session(body: SessionIn, request: Request):
    with request.app.state.lock:
        if len(request.app.state.sessions) >= MAX_SESSIONS:
            raise HTTPException(429, 'Demasiadas sesiones abiertas; elimina alguna')
        sess = Session.new(ROOT)
        sess.level, sess.profile, sess.model = body.level, body.profile, body.model
        sess.grants = tools_of(body.profile)
        sid = uuid.uuid4().hex[:12]
        request.app.state.sessions[sid] = sess
    return _state(sid, sess)


@app.post('/v1/sessions/{sid}/ask')
def ask(sid: str, body: AskIn, request: Request):
    sess = _session(request, sid)
    try:
        sess.ask(request.app.state.client, body.prompt)
    except ValueError as exc:  # p. ej. aprobación pendiente
        raise HTTPException(409, str(exc)) from exc
    except OllamaError as exc:
        raise HTTPException(503, str(exc)) from exc
    return _state(sid, sess)


@app.post('/v1/sessions/{sid}/approve')
def approve(sid: str, body: ApproveIn, request: Request):
    sess = _session(request, sid)
    try:
        sess.approve(request.app.state.client, body.approve)
    except ValueError as exc:
        raise HTTPException(409, str(exc)) from exc
    return _state(sid, sess)


@app.get('/v1/sessions/{sid}/audit')
def audit(sid: str, request: Request):
    sess = _session(request, sid)
    return {'id': sid, 'level': sess.level, 'profile': sess.profile, 'events': sess.events}


@app.delete('/v1/sessions/{sid}', status_code=204)
def close(sid: str, request: Request):
    with request.app.state.lock:
        if request.app.state.sessions.pop(sid, None) is None:
            raise HTTPException(404, 'Sesión no encontrada')
