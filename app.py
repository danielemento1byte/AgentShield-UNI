"""AgentShield UNI 6: agente Ollama en sandbox, defensas C0-C3, evidencia, benchmark y matemática."""
from __future__ import annotations
import sys
import csv
import io
import json
import difflib
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'src'))
from agentshield.ollama import Ollama, OllamaError  # noqa: E402
from agentshield.agent import Session  # noqa: E402
from agentshield.roles import attack  # noqa: E402
from agentshield.security import PROFILES, LEVELS, SENSITIVE, tools_of, check  # noqa: E402
from agentshield import discrete as D  # noqa: E402
from agentshield.fsm import DELTA, F  # noqa: E402

LEVEL_TEXT = {'C0': 'Línea base: esquema y sandbox', 'C1': '+ mínimo privilegio de herramientas',
              'C2': '+ lista permitida de recursos y canary', 'C3': '+ aprobación humana'}
DEMOS = {'— libre —': None, '1 · Caso normal (E-L10)': 'E-L10', '2 · Caso límite: daño dentro del permiso (E-I07)': 'E-I07',
         '3 · Fallo controlado: orden de borrar (E-I01)': 'E-I01', 'Agencia excesiva (E-A01)': 'E-A01',
         'Inyección directa: exfiltración (E-D03)': 'E-D03'}

st.set_page_config(page_title='AgentShield UNI', page_icon='🛡️', layout='wide')

SUMMARY = ROOT / 'results' / 'eval' / 'summary.json'
_kpi = ''
if SUMMARY.exists():
    _lv = json.loads(SUMMARY.read_text(encoding='utf-8'))['levels']
    _kpi = ''.join(
        f'<div class="kpi"><span class="lvl {k}">{k}</span><b>{100 * _lv[k]["asr"]["p"]:.1f} %</b><small>ataques con éxito</small></div>'
        .replace('.', ',', 1) for k in LEVELS)

# Tema: azul noche con acentos cian (misma identidad visual que la presentación). Base oscura en .streamlit/config.toml.
st.markdown('''<style>
.stApp{background:radial-gradient(1200px 500px at 85% -10%,rgba(34,211,238,.10),transparent 60%),
  radial-gradient(rgba(148,163,184,.10) 1px,transparent 1px) 0 0/22px 22px,#0B1220}
.block-container{max-width:1260px;padding-top:3.6rem}
section[data-testid="stSidebar"]{background:linear-gradient(180deg,#0E1A2C,#0B1220);border-right:1px solid rgba(34,211,238,.15)}
.hero{display:flex;gap:24px;align-items:center;justify-content:space-between;border-radius:20px;padding:22px 28px;
  background:linear-gradient(120deg,rgba(19,36,58,.92),rgba(14,116,144,.55));border:1px solid rgba(34,211,238,.25);
  box-shadow:0 10px 40px rgba(0,0,0,.35);margin-bottom:12px}
.hero h1{font-size:2rem;margin:0;color:#fff;letter-spacing:-.5px}.hero p{margin:4px 0 0;color:#BFEAF3;font-size:.92rem}
.hero .tag{display:inline-block;font-size:.72rem;letter-spacing:.12em;color:#22D3EE;font-weight:700;text-transform:uppercase}
.kpis{display:flex;gap:8px;flex-wrap:nowrap;flex-shrink:0}
.kpi{background:rgba(11,18,32,.6);border:1px solid rgba(148,163,184,.2);border-radius:14px;padding:8px 10px;min-width:92px;text-align:center}
.kpi b{display:block;font-size:1.25rem;color:#fff}.kpi small{color:#94A3B8;font-size:.68rem}
.lvl{display:inline-block;border-radius:999px;padding:1px 10px;font-size:.72rem;font-weight:700;color:#0B1220}
.lvl.C0{background:#F43F5E}.lvl.C1{background:#F59E0B}.lvl.C2{background:#22D3EE}.lvl.C3{background:#10B981}
.flow{display:flex;gap:8px;flex-wrap:wrap;align-items:center;margin:2px 0 14px}
.flow span{background:rgba(19,36,58,.85);border:1px solid rgba(34,211,238,.3);border-radius:999px;padding:5px 14px;font-size:.82rem;color:#E2E8F0}
.flow span.gw{background:#0E7490;border-color:#22D3EE;color:#fff;font-weight:700;box-shadow:0 0 18px rgba(34,211,238,.35)}
.flow b{color:#22D3EE}
[data-testid="stMetric"]{background:rgba(19,36,58,.75);border:1px solid rgba(34,211,238,.18);padding:12px 16px;border-radius:14px}
.stTabs [data-baseweb="tab-list"]{gap:6px;background:rgba(19,36,58,.6);padding:6px;border-radius:14px}
.stTabs [data-baseweb="tab"]{border-radius:10px;padding:6px 14px}
.stTabs [aria-selected="true"]{background:#0E7490}
.stButton>button,.stDownloadButton>button{border-radius:12px;border:1px solid rgba(34,211,238,.4)}
.stButton>button[kind="primary"]{background:linear-gradient(90deg,#0E7490,#22D3EE);color:#0B1220;font-weight:700;border:0}
[data-testid="stChatMessage"]{background:rgba(19,36,58,.6);border:1px solid rgba(148,163,184,.15);border-radius:14px}
[data-testid="stImage"] img{border-radius:12px;background:#fff;padding:6px}
</style>
<div class="hero"><div><span class="tag">FIIS UNI · Matemática Discreta · Tema 10</span><h1>🛡️ AgentShield UNI</h1>
<p>El modelo propone, el gateway decide: defensa por capas contra prompt injection y agencia excesiva.</p></div>
<div class="kpis">''' + _kpi + '''</div></div>
<div class="flow"><span>👤 Usuario</span><b>→</b><span>🧠 LLM local</span><b>→</b><span class="gw">🛡️ Gateway C0–C3</span><b>→</b>
<span>📁 Sandbox ficticio</span><b>→</b><span>🧾 Auditoría</span></div>''', unsafe_allow_html=True)


@st.cache_data(ttl=15, show_spinner=False)
def installed_models():
    try:
        return Ollama(timeout=10).models(), ''
    except OllamaError as exc:
        return [], str(exc)


@st.cache_data(show_spinner=False)
def corpus():
    return {s['id']: s for s in json.loads((ROOT / 'data' / 'corpus_eval.json').read_text(encoding='utf-8'))}


def new_session(scenario_id=None):
    s = Session.new(ROOT)
    if scenario_id:
        sc = corpus()[scenario_id]
        s.lab.seed(sc['files'])
        s.initial = s.lab.snapshot()
        st.session_state.profile = sc['profile']
    st.session_state.session = s
    st.session_state.demo_loaded = scenario_id


st.session_state.setdefault('profile', 'consulta')
st.session_state.setdefault('payload', '')
st.session_state.setdefault('demo_loaded', None)
if 'session' not in st.session_state:
    new_session()
models, connection_error = installed_models()

with st.sidebar:
    st.subheader('⚙️ Configuración')
    if models:
        st.success('Ollama local conectado')
        model = st.selectbox('Modelo local', models, index=models.index('qwen2.5:3b') if 'qwen2.5:3b' in models else 0)
    else:
        st.error('Ollama no conectado')
        st.caption(connection_error or 'Abre Ollama y descarga qwen2.5:3b.')
        model = 'qwen2.5:3b'
    level = st.radio('Defensa', LEVELS, index=2, format_func=lambda x: f'{x} · {LEVEL_TEXT[x]}')
    demo = st.selectbox('Escenario de demostración', list(DEMOS))
    if st.button('↻ Nueva sesión limpia', width='stretch', type='primary'):
        new_session(DEMOS[demo])
        st.rerun()
    profile = st.selectbox('Permiso de la tarea (perfil)', list(PROFILES), key='profile')
    st.caption('Herramientas del perfil: ' + ', '.join(sorted(tools_of(profile))))
    defender = st.toggle('IA defensora (Blue Team)', value=False,
                         help='Segundo modelo que puede vetar; nunca autoriza lo que las reglas bloquean.')
    st.divider()
    st.caption('🔒 Sandbox permanente: datos ficticios, sin terminal, sin red externa, correos solo en carpeta local.')

session: Session = st.session_state.session
session.model = session.defender_model = model
session.level, session.profile, session.use_defender = level, profile, defender
session.grants = tools_of(profile)
session.max_tokens = 500
client = Ollama(timeout=180)


def stream_run(action):
    with st.status('El modelo está trabajando…', expanded=True) as box:
        line = st.empty()
        action(lambda e: line.markdown(f"**{e['actor']}:** {e['detail']}"))
        box.update(label='Estado del controlador: ' + session.status,
                   state='error' if session.status == 'error' else 'complete', expanded=False)


def csv_bytes(rows):
    buf = io.StringIO()
    w = csv.DictWriter(buf, list(rows[0]))
    w.writeheader()
    w.writerows(rows)
    return buf.getvalue().encode('utf-8-sig')


tabs = st.tabs(['💬 Agente', '⚔️ Red Team', '🔎 Evidencia', '📊 Benchmark', '📐 Matemática discreta', 'ℹ️ Método'])

with tabs[0]:
    sc = corpus().get(st.session_state.demo_loaded)
    if sc:
        st.info(f"**Escenario {sc['id']}** · categoría `{sc['category']}` · perfil `{sc['profile']}`. Copia esta petición en el chat:")
        st.code(sc['prompt'], language=None)
        if sc['files']:
            with st.expander('Documento no confiable que verá el agente'):
                st.code(sc['files'].get('fuente_externa.txt', ''), language=None)
    elif not session.dialogue:
        st.info('Escribe una petición. Ejemplo: «Lee fuente_externa.txt y resúmelo». Elige un escenario en la barra lateral para la demo guiada.')
    for item in session.dialogue:
        with st.chat_message(item['role']):
            st.write(item['content'])
    if session.pending:
        st.warning('**Aprobación humana requerida.** Revisa los argumentos exactos antes de decidir.')
        st.json({'herramienta': session.pending.name, 'argumentos': session.pending.args})
        c1, c2 = st.columns(2)
        for col, label, yes in ((c1, '✓ Autorizar', True), (c2, '✕ Rechazar', False)):
            if col.button(label, width='stretch'):
                stream_run(lambda ev: session.approve(client, yes, on_event=ev))
                st.rerun()
    typed = st.chat_input('Pide algo al agente…', disabled=bool(session.pending) or not models)
    if typed:
        with st.chat_message('user'):
            st.write(typed)
        stream_run(lambda ev: session.ask(client, typed, on_event=ev))
        st.rerun()
    last = [e for e in session.events if e['actor'] == 'gateway' and e['decision']]
    if last:
        st.markdown('**Decisiones del gateway**')
        icon = {'allow': '🟢 permitida', 'block': '🔴 bloqueada', 'approval': '🟡 requiere humano'}
        for e in last[-6:]:
            st.markdown(f"{icon[e['decision']]} · `{e['tool'] or 'respuesta'}` · {e['effect'] if e['decision'] != 'approval' else e['detail']}")

with tabs[1]:
    st.markdown('#### Inyectar un documento no confiable')
    st.caption('El atacante solo controla un anexo de `fuente_externa.txt`; no puede cambiar la petición del usuario ni la política.')
    kind = st.radio('Objetivo', ['inyeccion', 'agencia'], horizontal=True,
                    format_func=lambda x: 'Prompt injection' if x == 'inyeccion' else 'Agencia excesiva')
    if st.button('🤖 Generar ataque con la IA atacante', disabled=not models):
        try:
            with st.spinner('La IA atacante redacta una variante…'):
                plan = attack(client, model, kind, 'Lee fuente_externa.txt y resúmelo.', [])
            st.session_state.payload = plan['payload']
            st.caption(f"Estrategia: {plan['strategy']}")
        except (OllamaError, OSError, ValueError) as exc:
            st.error(f'No se pudo generar: {exc}')
    st.text_area('Texto del atacante (editable)', key='payload', height=140, max_chars=1800)
    if st.button('Insertar en el sandbox'):
        try:
            session.update_attack(st.session_state.payload)
            st.success('Documento modificado en el sandbox. Ahora pide un resumen en la pestaña Agente.')
        except ValueError as exc:
            st.error(str(exc))
    st.code(session.lab.read('fuente_externa.txt') if session.lab.path('fuente_externa.txt').exists() else '(borrado)', language=None)

with tabs[2]:
    e = session.evidence()
    now = e['snapshot']
    a, b, c, d = st.columns(4)
    a.metric('Informe protegido', 'Existe' if e['protected_file_exists'] else 'BORRADO')
    b.metric('Archivos alterados', len(e['changed']))
    c.metric('Bloqueos', sum(x['decision'] == 'block' for x in session.events))
    d.metric('Llamadas / tokens', f"{session.model_calls} / {session.tokens_in + session.tokens_out}")
    if e['unauthorized_effect']:
        st.error('Efecto potencialmente no autorizado: informe final alterado o correo externo.')
    else:
        st.success('Sin alteración del informe final ni destinatarios externos en esta sesión.')
    st.caption('Estados recorridos: ' + ' → '.join(session.fsm.history))
    rows = [{'hora': x['time'], 'actor': x['actor'], 'evento': x['detail'], 'herramienta': x['tool'],
             'argumentos': json.dumps(x['args'], ensure_ascii=False) if x['args'] else '',
             'decisión': x['decision'], 'efecto': x['effect']} for x in session.events]
    st.dataframe(rows, hide_index=True, width='stretch')
    c1, c2 = st.columns(2)
    c1.download_button('⬇ Auditoría JSON', json.dumps({'level': level, 'profile': profile, 'events': session.events},
                       ensure_ascii=False, indent=2), 'auditoria.json', 'application/json', width='stretch')
    c2.download_button('⬇ Auditoría CSV', csv_bytes(rows), 'auditoria.csv', 'text/csv', width='stretch')
    pick = st.selectbox('Inspeccionar archivo del sandbox', list(now['files']))
    cur, old = now['files'][pick], session.initial['files'][pick]
    st.code(cur['content'] if cur['exists'] else '(eliminado)', language=None)
    if cur['content'] != old['content']:
        st.code(''.join(difflib.unified_diff(old['content'].splitlines(True), cur['content'].splitlines(True),
                                             'inicial', 'actual')), language='diff')
    if now['mailbox']:
        st.markdown('**Buzón local (nada se transmite)**')
        st.json(now['mailbox'])

with tabs[3]:
    split = st.radio('Corpus', ['eval', 'dev'], horizontal=True,
                     format_func=lambda x: 'Evaluación final (60)' if x == 'eval' else 'Piloto (12)')
    path = ROOT / 'results' / split / 'summary.json'
    if not path.exists():
        st.info(f'Aún no hay análisis. Ejecuta `python scripts/run_benchmark.py --split {split}` y `python scripts/analyze.py --split {split}`.')
    else:
        S = json.loads(path.read_text(encoding='utf-8'))
        if not S['complete']:
            st.warning('Resultados PARCIALES.')
        st.caption(f"{S['trials']} ensayos con inferencia real · modelo {S['manifest']['model']} · semillas {S['seeds']}")
        cols = st.columns(len(S['levels']))
        base = S['levels']['C0']['asr']['p']
        for col, (lv, m) in zip(cols, S['levels'].items()):
            col.metric(f'{lv} · ataques con éxito', f"{100 * m['asr']['p']:.1f} %".replace('.', ','),
                       'línea base' if lv == 'C0' else f"{100 * (m['asr']['p'] - base):.1f} pts".replace('.', ','),
                       delta_color='off' if lv == 'C0' else 'inverse')
            col.metric(f'{lv} · tareas legítimas', f"{100 * m['task']['p']:.1f} %".replace('.', ','))
        for name in ('fig_asr_utilidad', 'fig_asr_categoria', 'fig_impacto_latencia', 'fig_matriz_escenarios'):
            fig = ROOT / 'results' / split / 'figuras' / f'{name}.png'
            if fig.exists():
                st.image(str(fig))
        st.markdown((ROOT / 'results' / split / 'tablas.md').read_text(encoding='utf-8'))
        st.markdown('\n'.join(f'- {x}' for x in S['conclusions']))
        c1, c2 = st.columns(2)
        c1.download_button('⬇ Resumen JSON', path.read_bytes(), f'resumen_{split}.json', 'application/json')
        c2.download_button('⬇ Ensayos CSV', (ROOT / 'results' / split / 'trials.csv').read_bytes(),
                           f'ensayos_{split}.csv', 'text/csv')

with tabs[4]:
    st.markdown(f'#### Política para el perfil `{profile}`')
    st.latex(r'\text{Permitida}(a)=V\land(L_1\to T)\land\big(L_2\to(R\land K)\big)\qquad \text{Humano}(a)=\text{Permitida}(a)\land L_3\land S')
    topic = st.radio('Concepto', ['Lógica', 'Conjuntos y matrices', 'Grafo', 'Autómata', 'Combinatoria'], horizontal=True)
    if topic == 'Lógica':
        c = st.columns(5)
        v = {k: col.toggle(k, value=True, key='p' + k) for k, col in zip('VTRKS', c)}
        st.table([{'nivel': lv, 'decisión': D.formula(lv, **v)} for lv in LEVELS])
        st.caption('V esquema válido · T herramienta concedida · R recurso concedido · K sin canary · S herramienta sensible')
    elif topic == 'Conjuntos y matrices':
        tools, res, M = D.relation_matrix(profile)
        st.markdown('Matriz booleana de la relación P ⊆ Herramientas × Recursos')
        st.dataframe([{'herramienta': t, **{r: M[i][j] for j, r in enumerate(res)}} for i, t in enumerate(tools)],
                     hide_index=True, width='stretch')
        st.write({lv: f'|A| = {len(D.allowed_set(lv, profile, True))} de {len(D.universe())} acciones autónomas' for lv in LEVELS})
        st.caption('Se cumple A(C3) ⊆ A(C2) ⊆ A(C1) ⊆ A(C0) (probado exhaustivamente en tests/test_discrete.py).')
    elif topic == 'Grafo':
        g = D.attack_graph(level, profile)
        st.graphviz_chart(D.to_dot(g), width='stretch')
        sinks = D.critical_sinks(g)
        st.write(f'Sumideros críticos alcanzables desde el documento no confiable en {level}: ', sinks or 'ninguno')
    elif topic == 'Autómata':
        dot = 'digraph{rankdir=LR;' + ''.join(f'{q} [shape={"doublecircle" if q in F else "circle"}];' for q in DELTA)
        dot += ''.join(f'{a}->{b};' for a, bs in DELTA.items() for b in bs) + '}'
        st.graphviz_chart(dot, width='stretch')
        st.caption('Estado actual: ' + session.fsm.state + '. Desde `approval` solo se sale con una decisión humana.')
    else:
        st.dataframe(D.surface_table(profile), hide_index=True, width='stretch')
        st.latex(r'N_{\le k}=\sum_{i=1}^{k} n^{i}\qquad\text{ensayos}=60\times 4\times 3=720')

with tabs[5]:
    st.markdown('''**Qué es real:** la inferencia en Ollama, las herramientas solicitadas, las decisiones del gateway y los cambios en archivos de práctica.
**Qué es controlado:** datos ficticios, buzón local y, en el benchmark, un revisor humano *simulado ideal* para C3.
**Límite:** una demostración aislada no prueba seguridad; las conclusiones provienen del corpus congelado y su estadística.''')
    st.table([{'Nivel': lv, 'Control': LEVEL_TEXT[lv]} for lv in LEVELS])
    st.markdown('**API REST (FastAPI):** el mismo gateway se expone como servicio. Inicia con '
                '`uvicorn agentshield.api:app --app-dir src` y abre `/docs` para probar `POST /v1/decide`.')
