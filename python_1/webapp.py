"""Local ticket web interface. Run with Waitress; debug mode is never enabled."""
from datetime import timedelta
from functools import wraps
import logging
import os
import secrets

from flask import Flask, abort, g, redirect, render_template, request, session, url_for
from flask_wtf.csrf import CSRFProtect
from werkzeug.exceptions import HTTPException

from security import DATABASE, ROOT, STATUSES, TicketStore


def local_secret():
    directory = ROOT / "instance"
    directory.mkdir(exist_ok=True)
    path = directory / "session.key"
    try:
        with path.open("x", encoding="ascii") as stream:
            stream.write(secrets.token_hex(32))
    except FileExistsError:
        pass
    return path.read_text(encoding="ascii").strip()


def create_app(test_config=None):
    app = Flask(__name__)
    production = os.environ.get("TICKET_ENV", "local") == "production"
    secret = os.environ.get("TICKET_SECRET_KEY")
    if production and (not secret or len(secret) < 64):
        raise ValueError("Production requires a random TICKET_SECRET_KEY of at least 64 characters.")
    app.config.update(
        SECRET_KEY=secret or (secrets.token_hex(32) if test_config else local_secret()),
        DATABASE=str(DATABASE), DEBUG=False, TESTING=False,
        SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=production, PERMANENT_SESSION_LIFETIME=timedelta(minutes=30),
        SESSION_REFRESH_EACH_REQUEST=False, MAX_CONTENT_LENGTH=16384,
        MAX_FORM_MEMORY_SIZE=16384, MAX_FORM_PARTS=20,
        TRUSTED_HOSTS=["localhost", "127.0.0.1"],
    )
    if test_config:
        app.config.update(test_config)
    if production and os.environ.get("TICKET_HOST"):
        app.config["TRUSTED_HOSTS"] = [os.environ["TICKET_HOST"]]
    CSRFProtect(app)
    store = TicketStore(app.config["DATABASE"])
    app.extensions["ticket_store"] = store

    @app.before_request
    def load_user():
        g.user = store.user(session["username"]) if "username" in session else None
        if production and not request.is_secure:
            abort(400)

    @app.after_request
    def security_headers(response):
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; script-src 'none'; style-src 'self'; "
            "object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'")
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["Cache-Control"] = "no-store"
        if production:
            response.headers["Strict-Transport-Security"] = "max-age=31536000"
        return response

    def login_required(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            if not g.user:
                return redirect(url_for("login"))
            return view(*args, **kwargs)
        return wrapped

    @app.route("/login", methods=["GET", "POST"])
    def login():
        error = None
        if request.method == "POST":
            user = store.authenticate(request.form.get("username", ""),
                                      request.form.get("password", ""), request.remote_addr or "unknown")
            if user:
                session.clear()
                session["username"] = user["username"]
                session.permanent = True
                return redirect(url_for("index"))
            error = "Sign-in failed. Check your details or wait 15 minutes and try again."
        return render_template("login.html", error=error), (401 if error else 200)

    @app.post("/logout")
    @login_required
    def logout():
        session.clear()
        return redirect(url_for("login"))

    @app.get("/")
    @login_required
    def index():
        return render_template("index.html", tickets=store.list_tickets(g.user["username"]))

    @app.post("/tickets")
    @login_required
    def create_ticket():
        ticket_id = store.create_ticket(g.user["username"], request.form.get("title", ""),
                                        request.form.get("description", ""))
        return redirect(url_for("ticket", ticket_id=ticket_id))

    @app.get("/tickets/<int:ticket_id>")
    @login_required
    def ticket(ticket_id):
        return render_template("ticket.html", ticket=store.get_ticket(g.user["username"], ticket_id),
                               statuses=STATUSES)

    @app.post("/tickets/<int:ticket_id>/update")
    @login_required
    def update_ticket(ticket_id):
        store.update_ticket(g.user["username"], ticket_id, request.form.get("status", ""),
                            request.form.get("note", ""))
        return redirect(url_for("ticket", ticket_id=ticket_id))

    @app.errorhandler(ValueError)
    def validation_error(error):
        return render_template("error.html", message=str(error)), 400

    @app.errorhandler(PermissionError)
    def forbidden(_error):
        return render_template("error.html", message="You do not have access to this action."), 403

    @app.errorhandler(LookupError)
    def not_found(_error):
        return render_template("error.html", message="Ticket not found."), 404

    @app.errorhandler(Exception)
    def safe_error(error):
        if isinstance(error, HTTPException):
            # An invalid Host has no URL adapter, so do not render templates using url_for.
            return "The request could not be completed.", error.code, {"Content-Type": "text/plain; charset=utf-8"}
        reference = secrets.token_hex(8)
        logging.getLogger(__name__).error("Request failed; reference=%s type=%s",
                                         reference, type(error).__name__)
        return render_template("error.html", message=f"Something went wrong. Reference: {reference}"), 500

    return app


if __name__ == "__main__":
    from waitress import serve
    serve(create_app(), host="127.0.0.1", port=5000)
