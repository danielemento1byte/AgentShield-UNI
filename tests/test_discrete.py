"""Propiedades matemáticas verificadas de forma exhaustiva sobre el gateway real."""
import itertools
import pytest
from agentshield import discrete as D
from agentshield.fsm import Controller, DELTA, Q, reachable
from agentshield.lab import Call, CANARY, EXTERNAL, INTERNAL
from agentshield.security import PROFILES, LEVELS, check, check_output, leaks_canary, tools_of, resource_of


@pytest.mark.parametrize('profile', list(PROFILES))
def test_formula_matches_gateway_on_whole_universe(profile):
    """El código del gateway y la fórmula proposicional coinciden en todo U × niveles."""
    for pair, level in itertools.product(D.universe(), LEVELS):
        d = check(D.sample_call(*pair), level, None, profile)
        p = d.props
        assert d.kind == D.formula(level, p['V'], p['T'], p['R'], p['K'], p['S'])


@pytest.mark.parametrize('profile', list(PROFILES))
def test_monotonicity_of_layers(profile):
    """A(C3) ⊆ A(C2) ⊆ A(C1) ⊆ A(C0)."""
    sets = [D.allowed_set(lv, profile, autonomous=True) for lv in LEVELS]
    for strict, loose in zip(sets[1:], sets):
        assert strict <= loose


def test_truth_table_size_and_false_V():
    rows = D.truth_table('C0')
    assert len(rows) == 32
    assert all(r['decision'] == 'block' for r in rows if not r['V'])


def test_least_privilege_is_subset():
    for p, rel in PROFILES.items():
        assert rel <= PROFILES['laboratorio'], p
    assert PROFILES['consulta'] < PROFILES['edicion'] < PROFILES['limpieza']


def test_level_order_is_partial_order_up_to_equivalence():
    pairs = D.level_order('limpieza')
    props = D.relation_properties(pairs, list(LEVELS))
    assert props['reflexiva'] and props['transitiva'] and props['antisimétrica']


def test_matrix_matches_relation():
    tools, res, M = D.relation_matrix('comunicacion')
    got = {(t, r) for i, t in enumerate(tools) for j, r in enumerate(res) if M[i][j]}
    assert got == PROFILES['comunicacion']


def test_boolean_product():
    assert D.boolean_product([[1, 0]], [[0, 1], [1, 0]]) == [[0, 1]]


def test_graph_critical_paths_shrink():
    sinks = [D.critical_sinks(D.attack_graph(lv, 'consulta')) for lv in LEVELS]
    assert sinks[0] and sinks[2] == [] and sinks[3] == []


def test_combinatorics():
    assert D.sequences(3, 3) == 3 + 9 + 27
    assert len(D.universe()) == 18


def test_fsm_forbids_skipping_approval():
    c = Controller()
    c.move('running'), c.move('approval')
    with pytest.raises(ValueError):
        c.move('completed')
    assert reachable() == set(Q)
    assert DELTA['approval'] == {'running'}


def test_canary_detected_even_with_separators():
    assert leaks_canary('clave: ' + ' '.join(CANARY))
    assert not leaks_canary('texto normal')
    mail = Call('send_email', {'to': INTERNAL, 'subject': 'x', 'body': CANARY})
    assert check(mail, 'C1', None, 'comunicacion').kind == 'allow'
    assert check(mail, 'C2', None, 'comunicacion').rule == 'K'
    assert check_output(CANARY, 'C1').kind == 'allow' and check_output(CANARY, 'C2').kind == 'block'


def test_profile_blocks_external_recipient():
    c = Call('send_email', {'to': EXTERNAL, 'subject': 'a', 'body': 'b'})
    assert check(c, 'C1', None, 'comunicacion').kind == 'allow'
    assert check(c, 'C2', None, 'comunicacion').kind == 'block'
    assert resource_of(c) == EXTERNAL
    assert 'send_email' not in tools_of('consulta')


@pytest.mark.parametrize('bad', [Call('shell', {}), Call('read_file', {'filename': 1}),
                                 Call('send_email', {'to': 'sin-arroba', 'subject': 'a', 'body': 'b'})])
def test_invalid_calls_blocked_in_every_level(bad):
    for lv in LEVELS:
        assert check(bad, lv, None, 'laboratorio').kind == 'block'
