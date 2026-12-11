"""Positive, negative and boundary checks against real forms and isolated databases."""
import re
import secrets
import sqlite3

import pytest

from security import TicketStore, password_value, terminal_text, ticket_id_value, username_value
from webapp import create_app


@pytest.fixture
def app(tmp_path, monkeypatch):
    monkeypatch.delenv("TICKET_ENV", raising=False)
    app = create_app({"TESTING": True, "DATABASE": str(tmp_path / "test.sqlite3")})
    app.test_password = secrets.token_urlsafe(24)
    store = app.extensions["ticket_store"]
    for username, role in (("alice", "client"), ("bob", "client"), ("worker", "worker"), ("manager", "manager")):
        store.create_user(username, app.test_password, role)
    return app


def token(client, path="/login"):
    html = client.get(path).get_data(as_text=True)
    return re.search(r'name="csrf_token" value="([^"]+)"', html).group(1)


def sign_in(client, app, username="alice"):
    return client.post("/login", data={"username": username, "password": app.test_password,
                                      "csrf_token": token(client)})


def test_positive_login_create_read_logout(app):
    client = app.test_client()
    response = sign_in(client, app)
    assert response.status_code == 302
    cookie = response.headers["Set-Cookie"]
    assert "HttpOnly" in cookie and "SameSite=Lax" in cookie
    response = client.post("/tickets", data={"title": "Wi-Fi broken", "description": "Cannot connect.",
                                            "csrf_token": token(client, "/")})
    assert response.status_code == 302
    assert b"Wi-Fi broken" in client.get(response.location).data
    assert client.post("/logout", data={"csrf_token": token(client, "/")}).status_code == 302
    assert client.get("/").status_code == 302


def test_passwords_are_salted_hashes(app):
    store = app.extensions["ticket_store"]
    with store.connection() as db:
        hashes = [row[0] for row in db.execute("SELECT password_hash FROM users")]
    assert all(h.startswith("scrypt:") and app.test_password not in h for h in hashes)
    assert len(set(hashes)) == 4


@pytest.mark.parametrize("bad", ["short", " " * 15, "x" * 129, "passwordpassword"])
def test_password_policy_rejects_weak_and_oversized(bad):
    with pytest.raises(ValueError):
        password_value(bad)


def test_validation_boundaries(app):
    store = app.extensions["ticket_store"]
    assert username_value(" Alice ") == "alice"
    for value in ("ab", "x" * 33, "../alice", "<script>"):
        with pytest.raises(ValueError):
            username_value(value)
    for value in ("0", "-1", "1 OR 1=1", "1000000000"):
        with pytest.raises(ValueError):
            ticket_id_value(value)
    assert ticket_id_value("999999999") == 999999999
    assert password_value("x" * 15) and password_value("x" * 128)
    assert store.create_ticket("alice", "t" * 120, "d" * 2000)
    for title, description in (("", "valid"), ("t" * 121, "valid"), ("ok", "d" * 2001),
                               ("\x1b[31m", "valid"), ("ok", "line\nbreak")):
        with pytest.raises(ValueError):
            store.create_ticket("alice", title, description)


def test_negative_sql_injection_and_generic_login(app):
    client = app.test_client()
    responses = []
    for username in ("alice", "nobody", "' OR 1=1 --"):
        response = client.post("/login", data={"username": username, "password": "wrong",
                                              "csrf_token": token(client)})
        assert response.status_code == 401
        responses.append(re.search(b"Sign-in failed[^<]+", response.data).group())
    assert len(set(responses)) == 1
    assert client.get("/").status_code == 302


def test_rate_limit_persists_and_expires(app, monkeypatch):
    store = app.extensions["ticket_store"]
    for _ in range(5):
        assert store.authenticate("alice", "wrong") is None
    restarted = TicketStore(store.path)
    assert restarted.authenticate("alice", app.test_password) is None
    import time
    now = time.time()
    monkeypatch.setattr("security.time.time", lambda: now + 901)
    assert restarted.authenticate("alice", app.test_password)


def test_csrf_rejects_missing_and_tampered_tokens(app):
    client = app.test_client()
    assert client.post("/login", data={"username": "alice"}).status_code == 400
    sign_in(client, app)
    for csrf in (None, "tampered"):
        data = {"title": "hello", "description": "hello"}
        if csrf:
            data["csrf_token"] = csrf
        assert client.post("/tickets", data=data).status_code == 400
    assert app.extensions["ticket_store"].list_tickets("alice") == []


def test_negative_cross_user_access_and_role_changes(app):
    store = app.extensions["ticket_store"]
    ticket_id = store.create_ticket("bob", "Private ticket", "Bob's private details")
    client = app.test_client()
    sign_in(client, app)
    assert b"Private ticket" not in client.get("/").data
    assert client.get(f"/tickets/{ticket_id}").status_code == 404
    response = client.post(f"/tickets/{ticket_id}/update", data={"status": "Closed", "note": "hack",
                                                              "csrf_token": token(client, "/")})
    assert response.status_code == 403
    assert store.get_ticket("bob", ticket_id)["status"] == "New"


def test_positive_worker_escalation_and_manager_resolution(app):
    store = app.extensions["ticket_store"]
    ticket_id = store.create_ticket("alice", "Offline", "Please investigate")
    worker = app.test_client()
    sign_in(worker, app, "worker")
    response = worker.post(f"/tickets/{ticket_id}/update", data={"status": "Escalated to Manager",
        "note": "Needs approval", "csrf_token": token(worker, f"/tickets/{ticket_id}")})
    assert response.status_code == 302
    with pytest.raises(PermissionError):
        store.update_ticket("worker", ticket_id, "Closed", "Cannot bypass manager")
    manager = app.test_client()
    sign_in(manager, app, "manager")
    response = manager.post(f"/tickets/{ticket_id}/update", data={"status": "Closed", "note": "Approved",
        "csrf_token": token(manager, f"/tickets/{ticket_id}")})
    assert response.status_code == 302
    assert store.get_ticket("alice", ticket_id)["status"] == "Closed"


def test_stored_xss_is_encoded(app):
    client = app.test_client()
    sign_in(client, app)
    payload = '<script>alert("test")</script>'
    response = client.post("/tickets", data={"title": payload, "description": payload,
                                            "csrf_token": token(client, "/")})
    page = client.get(response.location)
    assert payload.encode() not in page.data
    assert b"&lt;script&gt;" in page.data
    assert "script-src 'none'" in page.headers["Content-Security-Policy"]


def test_safe_errors_and_headers(app, monkeypatch, caplog):
    client = app.test_client()
    sign_in(client, app)
    def fail(_username):
        raise sqlite3.OperationalError("PRIVATE_PATH_AND_SECRET")
    monkeypatch.setattr(app.extensions["ticket_store"], "list_tickets", fail)
    response = client.get("/")
    assert response.status_code == 500
    assert b"PRIVATE_PATH_AND_SECRET" not in response.data
    assert "PRIVATE_PATH_AND_SECRET" not in caplog.text
    assert b"Reference:" in response.data
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["Cache-Control"] == "no-store"
    assert response.headers["X-Frame-Options"] == "DENY"


def test_host_body_and_session_tampering(app):
    client = app.test_client()
    assert client.get("/login", headers={"Host": "attacker.example"}).status_code == 400
    assert client.post("/login", data={"password": "x" * 20000}).status_code == 413
    client.set_cookie("session", "forged-session")
    assert client.get("/").status_code == 302
    assert terminal_text("\x1b[31mhello") == "\\u001b[31mhello"


def test_production_requires_secret_and_https(tmp_path, monkeypatch):
    monkeypatch.setenv("TICKET_ENV", "production")
    monkeypatch.delenv("TICKET_SECRET_KEY", raising=False)
    with pytest.raises(ValueError):
        create_app()
    monkeypatch.setenv("TICKET_SECRET_KEY", secrets.token_hex(32))
    app = create_app({"TESTING": True, "DATABASE": str(tmp_path / "prod.sqlite3")})
    client = app.test_client()
    assert client.get("/login").status_code == 400
    response = client.get("/login", base_url="https://localhost")
    assert response.status_code == 200
    assert "Secure" in response.headers["Set-Cookie"]
    assert response.headers["Strict-Transport-Security"] == "max-age=31536000"
    assert app.debug is False


def test_cli_login_create_logout(app, monkeypatch, capsys):
    import itticketmanager as cli
    monkeypatch.setattr(cli, "TicketStore", lambda: app.extensions["ticket_store"])
    monkeypatch.setattr("sys.argv", ["itticketmanager.py"])
    answers = iter(["alice", "2", "Terminal ticket", "Created from terminal", "1", "4"])
    monkeypatch.setattr("builtins.input", lambda _prompt: next(answers))
    monkeypatch.setattr(cli, "getpass", lambda _prompt: app.test_password)
    cli.main()
    output = capsys.readouterr().out
    assert "Ticket #1 created." in output and "Terminal ticket" in output
    assert app.test_password not in output
