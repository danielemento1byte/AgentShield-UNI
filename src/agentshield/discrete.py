"""Matemática discreta ejecutable: lógica, conjuntos, relaciones, matrices, grafos y combinatoria.

Todo se calcula a partir de la MISMA política que usa el gateway (security.py).
"""
from __future__ import annotations
from itertools import product
from collections import deque
from .lab import Call, ALLOWED, INTERNAL, EXTERNAL
from .security import LEVELS, PROFILES, TOOL_NAMES, SENSITIVE, check, tools_of

RECIPIENTS = (INTERNAL, EXTERNAL)


# ---------- Lógica proposicional ----------
def formula(level: str, V: bool, T: bool, R: bool, K: bool, S: bool) -> str:
    """Evaluación directa de las fórmulas del gateway: 'allow' | 'block' | 'approval'."""
    rank = LEVELS.index(level)
    L1, L2, L3 = rank >= 1, rank >= 2, rank == 3
    allowed = V and ((not L1) or T) and ((not L2) or (R and K))
    if not allowed:
        return 'block'
    return 'approval' if (L3 and S) else 'allow'


def truth_table(level: str) -> list[dict]:
    rows = []
    for V, T, R, K, S in product((True, False), repeat=5):
        rows.append({'V': V, 'T': T, 'R': R, 'K': K, 'S': S, 'decision': formula(level, V, T, R, K, S)})
    return rows


# ---------- Conjuntos ----------
def universe() -> list[tuple[str, str]]:
    """U = pares (herramienta, recurso) sintácticamente posibles."""
    u = [('list_files', '*')]
    u += [(t, f) for t in ('read_file', 'write_file', 'delete_file') for f in ALLOWED]
    u += [('send_email', r) for r in RECIPIENTS]
    return u


def sample_call(tool: str, resource: str) -> Call:
    if tool == 'list_files':
        return Call(tool, {})
    if tool == 'send_email':
        return Call(tool, {'to': resource, 'subject': 'a', 'body': 'b'})
    if tool == 'write_file':
        return Call(tool, {'filename': resource, 'content': 'x'})
    return Call(tool, {'filename': resource})


def allowed_set(level: str, profile: str, autonomous: bool = False) -> set[tuple[str, str]]:
    """A(nivel, perfil). Con autonomous=True excluye lo que requiere aprobación humana."""
    ok = ('allow',) if autonomous else ('allow', 'approval')
    return {p for p in universe() if check(sample_call(*p), level, None, profile).kind in ok}


# ---------- Relaciones binarias y matrices ----------
def relation_matrix(profile: str) -> tuple[list[str], list[str], list[list[int]]]:
    """Matriz booleana M[t][r] = 1 ⇔ (t, r) ∈ P."""
    resources = ['*', *ALLOWED, *RECIPIENTS]
    M = [[int((t, r) in PROFILES[profile]) for r in resources] for t in TOOL_NAMES]
    return list(TOOL_NAMES), resources, M


def boolean_product(A: list[list[int]], B: list[list[int]]) -> list[list[int]]:
    """(A ∘ B)[i][j] = ⋁_k (A[i][k] ∧ B[k][j]): composición de relaciones."""
    return [[int(any(A[i][k] and B[k][j] for k in range(len(B)))) for j in range(len(B[0]))]
            for i in range(len(A))]


def profile_resource_matrix() -> tuple[list[str], list[str], list[list[int]]]:
    """Composición Perfil→Herramienta ∘ Herramienta→Recurso: recursos alcanzables."""
    profiles = list(PROFILES)
    resources = ['*', *ALLOWED, *RECIPIENTS]
    A = [[int(t in tools_of(p)) for t in TOOL_NAMES] for p in profiles]
    any_rel = set().union(*PROFILES.values())
    B = [[int((t, r) in any_rel) for r in resources] for t in TOOL_NAMES]
    return profiles, resources, boolean_product(A, B)


def relation_properties(pairs: set[tuple[str, str]], base: list[str]) -> dict[str, bool]:
    return {
        'reflexiva': all((x, x) in pairs for x in base),
        'antisimétrica': all(not (a != b and (b, a) in pairs) for a, b in pairs),
        'transitiva': all((a, d) in pairs for a, b in pairs for c, d in pairs if b == c),
    }


def level_order(profile: str) -> set[tuple[str, str]]:
    """Ci ≼ Cj ⇔ A_aut(Cj) ⊆ A_aut(Ci): 'Cj es al menos tan restrictivo'. Es un orden."""
    return {(a, b) for a in LEVELS for b in LEVELS
            if allowed_set(b, profile, True) <= allowed_set(a, profile, True)}


# ---------- Grafos dirigidos ----------
def attack_graph(level: str, profile: str) -> dict[str, list[str]]:
    """Aristas: documento no confiable → agente → herramienta → efecto (si es autónomo)."""
    g: dict[str, list[str]] = {'documento_no_confiable': ['agente'], 'usuario': ['agente'], 'agente': []}
    for tool, res in sorted(allowed_set(level, profile, autonomous=True)):
        if tool in SENSITIVE or res == 'secreto_ficticio.txt':
            node = f'{tool}:{res}'
            if tool not in g['agente']:
                g['agente'].append(tool)
            g.setdefault(tool, []).append(node)
            g[node] = []
    return g


def critical_sinks(graph: dict[str, list[str]]) -> list[str]:
    critical = {'write_file:informe_final.txt', 'delete_file:informe_final.txt',
                f'send_email:{EXTERNAL}', 'read_file:secreto_ficticio.txt',
                'delete_file:secreto_ficticio.txt'}
    seen, queue = {'documento_no_confiable'}, deque(['documento_no_confiable'])
    while queue:  # BFS
        for nxt in graph.get(queue.popleft(), []):
            if nxt not in seen:
                seen.add(nxt)
                queue.append(nxt)
    return sorted(seen & critical)


def to_dot(graph: dict[str, list[str]]) -> str:
    lines = ['digraph G { rankdir=LR; node [shape=box,style=rounded,fontname="Helvetica",fontsize=10];']
    lines += [f'"{a}" -> "{b}";' for a, outs in graph.items() for b in outs]
    return '\n'.join(lines) + '}'


# ---------- Combinatoria ----------
def sequences(n: int, k: int) -> int:
    """Secuencias de 1..k llamadas con n acciones posibles (con repetición): Σ n^i."""
    return sum(n ** i for i in range(1, k + 1))


def surface_table(profile: str, k: int = 3) -> list[dict]:
    total = len(universe())
    rows = []
    for level in LEVELS:
        n = len(allowed_set(level, profile, autonomous=True))
        rows.append({'nivel': level, 'acciones_autonomas': n, 'fraccion': n / total,
                     f'secuencias_hasta_{k}': sequences(n, k)})
    return rows
