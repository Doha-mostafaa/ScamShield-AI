import re

import pytest
from fastapi.testclient import TestClient

import server
from conftest import ROOT


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(server, "state", server.State())
    monkeypatch.setattr(server.config, "DEMO_PASSWORD", "")
    return TestClient(server.app)


@pytest.mark.parametrize("path", ["/", "/how", "/registry", "/evaluation", "/static/style.css", "/static/js/check.js"])
def test_pages_load(client, path):
    assert client.get(path).status_code == 200


@pytest.mark.parametrize("path", ["/nothing", "/server.py", "/static/../server.py", "/static/%2e%2e/%2e%2e/server.py", "/docs", "/openapi.json"])
def test_nothing_else_is_served(client, path):
    assert client.get(path).status_code == 404


def test_analyze(client):
    body = client.post("/api/analyze", json={"message": "Reply with your PIN", "language": "en"}).json()
    assert body["verdict"]["risk_level"] == "High"
    assert body["explanation_source"] == "template"


@pytest.mark.parametrize("body", [{}, {"message": ""}, {"message": "   "}, {"message": "x" * 2001}, {"message": "a", "language": "fr"}])
def test_bad_requests(client, body):
    assert client.post("/api/analyze", json=body).status_code == 422


def test_password_protects_every_data_route(client, monkeypatch):
    monkeypatch.setattr(server.config, "DEMO_PASSWORD", "correct horse")
    for path in ("registry", "evaluation", "rules"):
        assert client.get(f"/api/{path}").status_code == 401
    assert client.post("/api/analyze", json={"message": "hi there"}).status_code == 401
    assert client.post("/api/login", json={"password": "wrong"}).status_code == 401
    assert client.post("/api/login", json={"password": "correct horse"}).status_code == 200
    assert client.get("/api/registry").status_code == 200


def test_password_guessing_is_slowed_down(client, monkeypatch):
    monkeypatch.setattr(server.config, "DEMO_PASSWORD", "secret")
    codes = [client.post("/api/login", json={"password": "x"}).status_code for _ in range(11)]
    assert codes == [401] * 10 + [429]


def test_messages_are_not_logged(client, caplog):
    with caplog.at_level("DEBUG"):
        client.post("/api/analyze", json={"message": "very-private-text reply with your pin"})
    assert "very-private-text" not in caplog.text


def test_frontend_never_inserts_html():
    """Reports contain text written by strangers, so it must only be added as text."""
    for path in (ROOT / "web/static/js").glob("*.js"):
        assert not re.search(r"innerHTML|outerHTML|insertAdjacentHTML|document\.write|eval\(", path.read_text(encoding="utf-8"))


def test_both_languages_have_the_same_strings():
    source = (ROOT / "web/static/js/i18n.js").read_text(encoding="utf-8")
    english, arabic = source.split("const AR = {")
    key = re.compile(r'(?:^|[,{]\s*|\n\s*)(?:"([\w.]+)"|(\w+)):\s')
    keys = [{a or b for a, b in key.findall(part.split("\n};")[0])} for part in (english, arabic)]
    assert keys[0] == keys[1]


@pytest.mark.parametrize("path", ["/", "/how", "/registry", "/evaluation"])
def test_page_files_exist_and_nothing_is_inline(client, path):
    """The server's security header blocks inline code, so a page that used it would break without an error here."""
    page = client.get(path).text
    files = re.findall(r'(?:src|href)="(/static/[^"]+)"', page)
    assert "/static/js/boot.js" in files and all(client.get(f).status_code == 200 for f in files)
    assert not re.search(r"<style|\sstyle=|\son\w+=|<script(?![^>]*\ssrc=)", page)


def test_fonts_in_the_stylesheet_exist(client):
    fonts = re.findall(r"url\([\"']?([^)\"']+\.woff2)", client.get("/static/style.css").text)
    assert fonts and all(client.get(f if f.startswith("/") else f"/static/{f}").status_code == 200 for f in fonts)
