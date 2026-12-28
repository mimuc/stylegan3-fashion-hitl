"""
Admin area: writes the server log to files and gives access to log, sessions and system state after login.

Every route here needs the login, except /api/admin/login itself. The login is read from the file .env in this
folder, see .env.example. Without it, the admin area is disabled. Nothing here deletes logs or session data.
"""
import fcntl
import hmac
import json
import logging
import os
import re
import secrets
import shutil
import time
from collections import deque
from contextlib import contextmanager
from datetime import datetime
from functools import wraps
from io import BytesIO

import requests
from flask import Blueprint, Response, jsonify, request, send_file, send_from_directory
from itsdangerous import BadSignature, URLSafeTimedSerializer
from PIL import Image

import latent_manipulation_interface
import sessions
from version import VERSION

SERVER_DIR = os.path.dirname(os.path.abspath(__file__))
LOG_DIR = os.path.join(SERVER_DIR, "logs")
ADMIN_DATA_DIR = os.path.join(SERVER_DIR, "admin-data")  # marks, failed logins and the key for the cookies
ENV_FILE = os.path.join(SERVER_DIR, ".env")
MAX_LINES = 5000

COOKIE = "admin_login"
LOGIN_MAX_AGE_S = 30 * 24 * 60 * 60
MAX_FAILED_LOGINS = 10
LOGIN_BLOCK_S = 15 * 60

admin = Blueprint("admin", __name__)
logger = logging.getLogger(__name__)


class DailyFileHandler(logging.Handler):
    """
    Appends to one file per day, logs/YYYY-MM-DD.log. The file is opened for every entry, so that the
    gunicorn processes can share it. RotatingFileHandler loses entries with several processes.
    """
    def emit(self, record):
        try:
            path = os.path.join(LOG_DIR, f"{datetime.now():%Y-%m-%d}.log")
            with open(path, "a", encoding="utf-8") as f:
                f.write(self.format(record) + "\n")
        except Exception:
            self.handleError(record)


def start_logging():
    os.makedirs(LOG_DIR, exist_ok=True)
    handler = DailyFileHandler(level=logging.INFO)
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s"))
    logging.getLogger().addHandler(handler)
    logger.info(f"Started flask-server {VERSION}")


def read_env():
    """Returns the KEY=value lines of the file .env."""
    values = {}
    if os.path.exists(ENV_FILE):
        with open(ENV_FILE, encoding="utf-8") as f:
            for line in f:
                key, separator, value = line.strip().partition("=")
                if separator and not key.startswith("#"):
                    value = value.strip()
                    if len(value) > 1 and value[0] == value[-1] and value[0] in "\"'":
                        value = value[1:-1]
                    values[key.strip()] = value
    return values


@contextmanager
def shared_json(name, default):
    """
    Gives the content of a JSON file in admin-data and saves it afterwards if it was changed. Only one process
    at a time, because gunicorn runs several.
    """
    os.makedirs(ADMIN_DATA_DIR, mode=0o700, exist_ok=True)
    path = os.path.join(ADMIN_DATA_DIR, name)
    with open(path + ".lock", "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)  # released when the file is closed
        before = None
        if os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                before = f.read()
        content = json.loads(before) if before else default
        yield content
        after = json.dumps(content, indent=2, ensure_ascii=False)
        if after != before:
            # Replace the file in one step, so that a crash never leaves half a file
            with open(path + ".tmp", "w", encoding="utf-8") as f:
                f.write(after)
            os.replace(path + ".tmp", path)


def read_marks():
    with shared_json("marks.json", {}) as marks:
        return marks


# ---------- Login ----------

def signer(env):
    """Signs the login cookie. A new user name or password in .env makes all earlier cookies invalid."""
    with shared_json("cookie_key.json", {}) as content:
        key = content.setdefault("key", secrets.token_hex(32))
    return URLSafeTimedSerializer([key + json.dumps([env["ADMIN_USER"], env["ADMIN_PASSWORD"]])], salt="admin-login")


def login_error():
    """Returns None if the request has a valid login, otherwise the error response."""
    env = read_env()
    if not env.get("ADMIN_USER") or not env.get("ADMIN_PASSWORD"):
        return jsonify({"status": "error", "message": "Admin area is disabled: ADMIN_USER or ADMIN_PASSWORD is missing in .env"}), 503
    try:
        signer(env).loads(request.cookies.get(COOKIE, ""), max_age=LOGIN_MAX_AGE_S)
    except BadSignature:
        return jsonify({"status": "error", "message": "Please log in"}), 401


def login_required(route):
    """For routes outside of this file."""
    @wraps(route)
    def wrapper(*args, **kwargs):
        return login_error() or route(*args, **kwargs)
    return wrapper


@admin.before_request
def check_login():
    if request.endpoint != "admin.login":
        return login_error()


@admin.after_request
def no_store(response):
    if "Cache-Control" not in response.headers or response.status_code >= 400:
        response.headers["Cache-Control"] = "no-store"
    return response


@admin.route("/api/admin/login", methods=["POST"])
def login():
    """Log in with JSON "user" and "password". Sets a cookie that scripts cannot read, valid for 30 days."""
    env = read_env()
    if not env.get("ADMIN_USER") or not env.get("ADMIN_PASSWORD"):
        return login_error()
    data = request.get_json(silent=True)
    data = data if isinstance(data, dict) else {}

    # No IP addresses are saved, so the block applies to everybody. Existing logins stay valid.
    with shared_json("failed_logins.json", []) as failed:
        failed[:] = [t for t in failed if time.time() - t < LOGIN_BLOCK_S]
        if len(failed) >= MAX_FAILED_LOGINS:
            logger.warning("Admin login blocked after too many failed logins")
            return jsonify({"status": "error", "message": "Too many failed logins. Please try again in 15 minutes."}), 429
        # Compare both in constant time
        user_ok = hmac.compare_digest(str(data.get("user", "")).encode(), env["ADMIN_USER"].encode())
        password_ok = hmac.compare_digest(str(data.get("password", "")).encode(), env["ADMIN_PASSWORD"].encode())
        if not (user_ok and password_ok):
            failed.append(time.time())
            logger.warning("Failed admin login")
            return jsonify({"status": "error", "message": "Wrong user name or password"}), 401

    logger.info("Admin login")
    response = jsonify({"status": "success"})
    response.set_cookie(COOKIE, signer(env).dumps("admin"), max_age=LOGIN_MAX_AGE_S, path="/api", secure=True, httponly=True, samesite="Strict")
    return response


@admin.route("/api/admin/logout", methods=["POST"])
def logout():
    response = jsonify({"status": "success"})
    response.delete_cookie(COOKIE, path="/api", secure=True, httponly=True, samesite="Strict")
    return response


# ---------- Sessions ----------

@admin.route("/api/admin/sessions", methods=["GET"])
def get_sessions():
    """
    Get the sessions and the overview for a filter.

    Parameters (URL), all optional
    ------------------------------
    from, to : first and last day of the session start, as YYYY-MM-DD
    page : "study", "rate", "free", or "unknown" for sessions without a saved page, such as those of the user study
    result : result of the session. Without it, sessions without any rating are left out.
    """
    found = sessions.find(request.args, read_marks())
    return jsonify({"status": "success", "overview": sessions.overview(found), "sessions": [sessions.for_list(s) for s in found]})


@admin.route("/api/admin/ratings.csv", methods=["GET"])
def get_csv():
    """One row per rating, with the same filter as /api/admin/sessions."""
    found = sessions.find(request.args, read_marks())
    return Response(sessions.to_csv(found), mimetype="text/csv",
                    headers={"Content-Disposition": f"attachment; filename=ratings_{datetime.now():%Y-%m-%d_%H%M}.csv"})


def not_found():
    return jsonify({"status": "error", "message": "Not found"}), 404


@admin.route("/api/admin/sessions/<uuid>", methods=["GET"])
def get_session(uuid):
    if uuid not in sessions.session_ids():
        return not_found()
    return jsonify({"status": "success", "session": sessions.detail(uuid, read_marks())})


@admin.route("/api/admin/sessions/<uuid>.zip", methods=["GET"])
def get_zip(uuid):
    if uuid not in sessions.session_ids():
        return not_found()
    return send_file(sessions.to_zip(uuid, read_marks().get(uuid)), mimetype="application/zip", as_attachment=True, download_name=f"{uuid}.zip")


@admin.route("/api/admin/sessions/<uuid>/mark", methods=["POST"])
def set_mark(uuid):
    """Save JSON "mark" ("", "test" or "exclude") and "note". Kept in admin-data/marks.json, the session stays as it is."""
    if uuid not in sessions.session_ids():
        return not_found()
    data = request.get_json()
    mark, note = data.get("mark", ""), str(data.get("note", ""))[:2000]
    if mark not in ("", "test", "exclude"):
        return jsonify({"status": "error", "message": "mark must be '', 'test' or 'exclude'"}), 400
    with shared_json("marks.json", {}) as marks:
        marks[uuid] = {"mark": mark, "note": note}
    logger.info(f"Marked session {uuid} as '{mark}'")
    return jsonify({"status": "success", "mark": mark, "note": note})


def small_image(folder, name):
    """Sends a small version of an image, because a session can have more than 100 MB of images."""
    path = os.path.join(folder, name)
    if not re.fullmatch(r"[\w-]+\.png", name) or not os.path.exists(path):
        return not_found()
    with Image.open(path) as image:
        image.thumbnail((256, 256))
        out = BytesIO()
        image.convert("RGB").save(out, "JPEG", quality=85)
    out.seek(0)
    response = send_file(out, mimetype="image/jpeg")
    response.headers["Cache-Control"] = "private, max-age=86400"
    return response


@admin.route("/api/admin/sessions/<uuid>/images/<name>", methods=["GET"])
def get_session_image(uuid, name):
    """An image of a session, in full size with ?full=1."""
    if uuid not in sessions.session_ids():
        return not_found()
    folder = os.path.join(sessions.TASK_DATA_DIR, uuid, "images")
    return send_from_directory(folder, name) if request.args.get("full") else small_image(folder, name)


@admin.route("/api/admin/targets/<name>", methods=["GET"])
def get_target(name):
    return small_image(os.path.join(SERVER_DIR, "img_targets"), name)


# ---------- System ----------

@admin.route("/api/admin/system", methods=["GET"])
def get_system():
    """Get the state of the generator, the versions and the free disk space."""
    generator = {"reachable": False, "model_loaded": False, "version": None, "message": None}
    try:
        info = requests.get(latent_manipulation_interface.gen_server_url, timeout=3).json()
        generator.update(reachable=True, model_loaded=bool(info.get("model_name")), model=info.get("model_path"),
                         version=info.get("gen_version"), message=info.get("message"))
    except (requests.RequestException, ValueError) as e:
        generator["message"] = str(e)
    disk = shutil.disk_usage(SERVER_DIR)
    return jsonify({"status": "success", "generator": generator, "server_version": VERSION,
                    "disk": {"free": disk.free, "total": disk.total}})


@admin.route("/api/admin/logs", methods=["GET"])
def get_logs():
    """
    Get the log of one day.

    Parameters (URL)
    ----------------
    date : str, optional
        Day as YYYY-MM-DD, default is the newest one.

    Returns
    -------
    dict
        dates : all days with a log, newest first
        date : the returned day
        lines : the last MAX_LINES lines of this day, oldest first
    """
    dates = sorted((f[:-4] for f in os.listdir(LOG_DIR) if re.fullmatch(r"\d{4}-\d{2}-\d{2}\.log", f)), reverse=True)
    date = request.args.get("date") or (dates[0] if dates else None)
    if date is None:
        return jsonify({"status": "success", "dates": [], "date": None, "lines": []})
    if date not in dates:
        return jsonify({"status": "error", "message": "No log for this date"}), 404

    with open(os.path.join(LOG_DIR, f"{date}.log"), encoding="utf-8", errors="replace") as f:
        lines = [line.rstrip("\n") for line in deque(f, maxlen=MAX_LINES)]
    return jsonify({"status": "success", "dates": dates, "date": date, "lines": lines})
