from pathlib import Path

from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).resolve().parents[1] / "app.py")


def test_password_protects_the_app(monkeypatch):
    monkeypatch.setenv("APP_PASSWORD", "test-only")
    app = AppTest.from_file(APP, default_timeout=30).run()
    app.text_input[0].input("wrong").run()
    assert app.error[0].value == "Wrong password."
    app.text_input[0].input("test-only").run()
    assert not app.exception and not app.text_input
