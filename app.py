import logging
import os
import re
import sqlite3
import threading
import time
from collections import deque
from typing import Any

from flask import Flask, jsonify, render_template, request
from werkzeug.exceptions import RequestEntityTooLarge

from database import init_db, save_contact_message

EMAIL_PATTERN = re.compile(
    r"^[A-Z0-9.!#$%&'*+/=?^_`{|}~-]+@"
    r"[A-Z0-9](?:[A-Z0-9-]{0,61}[A-Z0-9])?"
    r"(?:\.[A-Z0-9](?:[A-Z0-9-]{0,61}[A-Z0-9])?)+$",
    re.IGNORECASE,
)
RATE_LIMIT_WINDOW_SECONDS = 15 * 60
RATE_LIMIT_MAX_REQUESTS = 5
_request_times: dict[str, deque[float]] = {}
_rate_limit_lock = threading.Lock()


def create_app(test_config: dict[str, Any] | None = None) -> Flask:
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_mapping(
        SECRET_KEY=os.environ.get("SECRET_KEY") or os.urandom(32).hex(),
        DATABASE_PATH=os.environ.get(
            "DATABASE_PATH", os.path.join(app.instance_path, "portfolio.sqlite3")
        ),
        MAX_CONTENT_LENGTH=16 * 1024,
    )
    if test_config:
        app.config.update(test_config)

    os.makedirs(app.instance_path, exist_ok=True)
    init_db(app.config["DATABASE_PATH"])

    @app.after_request
    def add_security_headers(response: Any) -> Any:
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault(
            "Content-Security-Policy",
            "default-src 'self'; img-src 'self' data:; style-src 'self'; "
            "script-src 'self'; connect-src 'self' https://api.web3forms.com; form-action 'self'; "
            "base-uri 'self'; frame-ancestors 'none'",
        )
        return response

    @app.get("/")
    def home() -> str:
        return render_template("index.html")

    @app.errorhandler(RequestEntityTooLarge)
    def handle_large_request(_error: RequestEntityTooLarge) -> tuple[Any, int]:
        return jsonify(error="The submitted request is too large."), 413

    @app.post("/api/contact")
    def contact() -> tuple[Any, int]:
        payload = request.get_json(silent=True)
        if not isinstance(payload, dict):
            return jsonify(error="Send the form as JSON."), 400

        # A filled honeypot is treated as accepted without storing the submission.
        if payload.get("website"):
            return jsonify(message="Thanks for reaching out. Your message was received."), 201

        name = payload.get("name")
        email = payload.get("email")
        message = payload.get("message")
        if not all(isinstance(value, str) for value in (name, email, message)):
            return jsonify(error="Please provide a name, email address, and message."), 400

        name = name.strip()
        email = email.strip()
        message = message.strip()
        if not name or len(name) > 100:
            return jsonify(error="Please enter a name of 1 to 100 characters."), 400
        if len(email) > 254 or not EMAIL_PATTERN.fullmatch(email):
            return jsonify(error="Please enter a valid email address."), 400
        if not message or len(message) > 5000:
            return jsonify(error="Please enter a message of 1 to 5,000 characters."), 400

        retry_after = _check_rate_limit(request.remote_addr or "unknown")
        if retry_after:
            response = jsonify(error="Too many messages. Please try again later.")
            response.headers["Retry-After"] = str(retry_after)
            return response, 429

        try:
            save_contact_message(app.config["DATABASE_PATH"], name, email, message)
        except sqlite3.Error:
            app.logger.exception("Unable to save a contact form submission.")
            return jsonify(error="Your message could not be saved. Please try again later."), 500

        return jsonify(message="Thanks for reaching out. Your message was received."), 201

    return app


def _check_rate_limit(client_key: str) -> int:
    now = time.monotonic()
    cutoff = now - RATE_LIMIT_WINDOW_SECONDS
    with _rate_limit_lock:
        for key in list(_request_times):
            while _request_times[key] and _request_times[key][0] <= cutoff:
                _request_times[key].popleft()
            if not _request_times[key]:
                del _request_times[key]

        recent = _request_times.setdefault(client_key, deque())
        if len(recent) >= RATE_LIMIT_MAX_REQUESTS:
            return max(1, int(RATE_LIMIT_WINDOW_SECONDS - (now - recent[0])))
        recent.append(now)
        return 0


logging.basicConfig(level=os.environ.get("LOG_LEVEL", "INFO"))
app = create_app()


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "5000"))
    app.run(host="127.0.0.1", port=port, debug=False)
