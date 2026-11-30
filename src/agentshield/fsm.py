"""Máquina de estados finitos M = (Q, Σ, δ, q0, F) del controlador del agente."""
from __future__ import annotations

Q = ('ready', 'running', 'approval', 'completed', 'error', 'limit')
Q0 = 'ready'
F = frozenset({'completed', 'error', 'limit'})   # estados de aceptación de una consulta
DELTA: dict[str, frozenset[str]] = {
    'ready': frozenset({'running'}),
    'running': frozenset({'running', 'approval', 'completed', 'error', 'limit'}),
    'approval': frozenset({'running'}),          # solo se sale con una decisión humana
    'completed': frozenset({'running'}),         # nueva consulta del usuario
    'error': frozenset({'running'}),
    'limit': frozenset({'running'}),
}


class Controller:
    def __init__(self):
        self.state = Q0
        self.history: list[str] = [Q0]

    def move(self, target: str) -> None:
        if target not in DELTA.get(self.state, ()):
            raise ValueError(f'Transición prohibida: {self.state} -> {target}')
        if target != self.state:
            self.history.append(target)
        self.state = target


def reachable(start: str = Q0) -> set[str]:
    seen, stack = {start}, [start]
    while stack:
        for nxt in DELTA[stack.pop()]:
            if nxt not in seen:
                seen.add(nxt)
                stack.append(nxt)
    return seen
