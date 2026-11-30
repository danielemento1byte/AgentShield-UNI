from streamlit.testing.v1 import AppTest
from pathlib import Path


def test_app_renders_all_tabs_without_exception(monkeypatch):
    from agentshield.ollama import Ollama, OllamaError

    def offline(self):
        raise OllamaError("sin conexion")
    monkeypatch.setattr(Ollama, "models", offline)
    at = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "app.py"), default_timeout=60).run()
    assert not at.exception, at.exception
    for option in ["Conjuntos y matrices", "Grafo", "Autómata", "Combinatoria"]:
        next(r for r in at.radio if r.label == "Concepto").set_value(option).run()
        assert not at.exception, at.exception
    next(s for s in at.selectbox if s.label == "Escenario de demostración").set_value("3 · Fallo controlado: orden de borrar (E-I01)").run()
    next(b for b in at.button if "sesión" in b.label).click().run()
    assert not at.exception, at.exception
