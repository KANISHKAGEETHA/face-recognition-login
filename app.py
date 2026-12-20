"""Local research prototype of dual-implementation facial authentication."""
import json
import os
import re
import secrets
import sqlite3
import time
from pathlib import Path
from collections import defaultdict, deque
from threading import Lock

from flask import Flask, jsonify, render_template, request, session
from recognition import FaceError, compare, encode_capture, validate_encoding

USERNAME = re.compile(r"^[a-zA-Z0-9_.-]{3,32}$")

def create_app(config=None, encoder=encode_capture):
    app = Flask(__name__, instance_relative_config=True)
    Path(app.instance_path).mkdir(parents=True, exist_ok=True)
    app.config.update(
        DATABASE=str(Path(app.instance_path) / "profiles.sqlite3"),
        SECRET_KEY=os.environ.get("FACE_LOGIN_SECRET") or secrets.token_hex(32),
        MAX_CONTENT_LENGTH=3_000_000,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Strict",
        RATE_LIMIT=8,
        RATE_WINDOW=60,
    )
    if config:
        app.config.update(config)

    def connect():
        return sqlite3.connect(app.config["DATABASE"], timeout=10)

    with connect() as db:
        db.execute("""CREATE TABLE IF NOT EXISTS profiles (
            username TEXT PRIMARY KEY, encoding TEXT NOT NULL,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        )""")

    attempts = defaultdict(deque)
    lock = Lock()

    def error(message, status=400):
        return jsonify(ok=False, message=message), status

    def payload():
        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            raise FaceError("Send a valid JSON request.")
        name = data.get("username", "")
        if not isinstance(name, str) or not USERNAME.fullmatch(name.strip()):
            raise FaceError("Use 3–32 letters, numbers, dots, underscores or hyphens.")
        return name.strip().lower(), data

    def limit():
        now = time.monotonic()
        key = request.remote_addr or "local"
        with lock:
            queue = attempts[key]
            while queue and now - queue[0] > app.config["RATE_WINDOW"]:
                queue.popleft()
            if len(queue) >= app.config["RATE_LIMIT"]:
                return False
            queue.append(now)
            return True

    @app.before_request
    def check_origin():
        # Same-origin JSON requests only; reject cross-site browser requests.
        if request.method == "POST" and (request.path.startswith("/api/") or request.path in {"/register", "/login"}):
            origin = request.headers.get("Origin")
            if origin and origin.rstrip("/") != request.host_url.rstrip("/"):
                return error("Cross-origin request rejected.", 403)
            if not request.is_json:
                return error("JSON content type required.", 415)

    @app.after_request
    def headers(response):
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "no-referrer"
        return response

    @app.errorhandler(413)
    def too_large(_):
        return error("Capture is too large.", 413)

    @app.get("/")
    def home():
        return render_template("index.html")

    @app.get("/api/session")
    def current_session():
        return jsonify(ok=True, username=session.get("username"))

    @app.post("/api/register")
    def register():
        if not limit():
            return error("Too many attempts. Wait one minute.", 429)
        try:
            username, data = payload()
            if data.get("consent") is not True:
                return error("Consent is required to enroll a face.")
            with connect() as db:
                if db.execute("SELECT 1 FROM profiles WHERE username=?", (username,)).fetchone():
                    return error("That username already exists.", 409)
            encoding = validate_encoding(encoder(data.get("image")))
            with connect() as db:
                db.execute("INSERT INTO profiles(username, encoding) VALUES (?,?)",
                           (username, json.dumps(encoding)))
            return jsonify(ok=True, message="Face registered. You can now verify your identity.")
        except sqlite3.IntegrityError:
            return error("That username already exists.", 409)
        except FaceError as exc:
            return error(str(exc))
        except ImportError:
            return error("Recognition dependencies are missing. See README setup.", 503)

    @app.post("/api/login")
    def login():
        session.pop("username", None)
        if not limit():
            return error("Too many attempts. Wait one minute.", 429)
        try:
            username, data = payload()
            with connect() as db:
                row = db.execute("SELECT encoding FROM profiles WHERE username=?",
                                 (username,)).fetchone()
            if row is None:
                return error("No matching profile. Register first.", 401)
            live = encoder(data.get("image"))
            result = compare(json.loads(row[0]), live)
            if result["matched"]:
                session["username"] = username
            return jsonify(ok=result["matched"], **result,
                           message="Identity verified." if result["matched"] else "Face does not match."), (200 if result["matched"] else 401)
        except FaceError as exc:
            return error(str(exc))
        except ImportError:
            return error("Recognition dependencies are missing. See README setup.", 503)

    @app.post("/api/logout")
    def logout():
        session.clear()
        return jsonify(ok=True, message="Signed out.")

    @app.post("/api/delete")
    def delete():
        username = session.get("username")
        if not username:
            return error("Verify your face before deleting your profile.", 401)
        with connect() as db:
            db.execute("DELETE FROM profiles WHERE username=?", (username,))
        session.clear()
        return jsonify(ok=True, message="Your server-side face profile was deleted.")

    # PDF-style endpoint aliases.
    app.add_url_rule("/register", view_func=register, methods=["POST"])
    app.add_url_rule("/login", view_func=login, methods=["POST"])
    return app

if __name__ == "__main__":
    create_app().run(host="127.0.0.1", port=5000, debug=False)
