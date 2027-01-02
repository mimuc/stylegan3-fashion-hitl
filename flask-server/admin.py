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
import questionnaires
import sessions
from version import VERSION

SERVER_DIR = os.path.dirname(os.path.abspath(__file__))
LOG_DIR = os.path.join(SERVER_DIR, "logs")
ADMIN_DATA_DIR = os.path.join(SERVER_DIR, "admin-data")  # marks, studies, failed logins and the key for the cookies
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
    study : name of a study on Prolific, "(website)" for the other sessions of /study, or "User study 2025"
    result : result of the session. Without it, sessions without any rating are left out.
    """
    found = sessions.find(request.args, read_marks())
    return jsonify({"status": "success", "overview": sessions.overview(found), "sessions": [sessions.for_list(s) for s in found],
                    "studies": [name for name in questionnaires.read_studies() if name != sessions.WEBSITE]})


@admin.route("/api/admin/ratings.csv", methods=["GET"])
def get_csv():
    """One row per rating, with the same filter as /api/admin/sessions."""
    found = sessions.find(request.args, read_marks())
    return Response(sessions.to_csv(found), mimetype="text/csv",
                    headers={"Content-Disposition": f"attachment; filename=ratings_{datetime.now():%Y-%m-%d_%H%M}.csv"})


@admin.route("/api/admin/answers.csv", methods=["GET"])
def get_answers_csv():
    """One row per session with answers to the questionnaires, with the same filter as /api/admin/sessions."""
    found = sessions.find(request.args, read_marks())
    return Response(questionnaires.to_csv(found), mimetype="text/csv",
                    headers={"Content-Disposition": f"attachment; filename=answers_{datetime.now():%Y-%m-%d_%H%M}.csv"})


def not_found():
    return jsonify({"status": "error", "message": "Not found"}), 404


@admin.route("/api/admin/sessions/<uuid>", methods=["GET"])
def get_session(uuid):
    if uuid not in sessions.session_ids():
        return not_found()
    session = sessions.detail(uuid, read_marks())
    session["answers"] = questionnaires.readable(session["answers"])
    return jsonify({"status": "success", "session": session})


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


# ---------- Studies ----------

def studies_response():
    """All studies with the number of participants per result, first the one for the website."""
    counts = sessions.participants(read_marks())
    studies = [{"name": name, **study, "counts": counts.get(name, {})} for name, study in questionnaires.read_studies().items()]
    return jsonify({"status": "success", "website": sessions.WEBSITE, "is_draft": questionnaires.IS_DRAFT, "studies": studies})


@admin.route("/api/admin/studies", methods=["GET"])
def get_studies():
    return studies_response()


@admin.route("/api/admin/studies", methods=["POST"])
def save_study():
    """
    Add ("is_new": true) or change a study with JSON "name", "participants", "minutes", "latent_space", "compensation",
    "completion_url" and "open". The name "(website)" is for visitors of the website, without compensation and completion link.
    There is no route to delete or rename a study, because sessions refer to it. Started sessions keep their settings.
    """
    data = request.get_json(silent=True)
    data = data if isinstance(data, dict) else {}
    name, compensation, url = (str(data.get(key) or "").strip() for key in ("name", "compensation", "completion_url"))
    is_open, people, minutes, space = (data.get(key) for key in ("open", "participants", "minutes", "latent_space"))
    is_website = name == sessions.WEBSITE
    whole = lambda value, highest: isinstance(value, int) and not isinstance(value, bool) and 1 <= value <= highest
    error = None
    if not is_website and not re.fullmatch(r"[A-Za-z0-9_-]{1,60}", name):
        error = "The name can only have letters, digits, _ and -, and up to 60 characters."
    elif not is_website and (not compensation or len(compensation) > 200):
        error = "Please enter the compensation, with up to 200 characters."
    elif not is_website and (not re.fullmatch(r"https://[^\s/]+\.[^\s/]+/\S*", url) or len(url) > 500):
        error = "Please enter the complete completion link from Prolific, starting with https://"
    elif not isinstance(is_open, bool):
        error = "open must be true or false"
    elif not whole(people, 100000):
        error = "Please enter the number of participants as a whole number."
    elif not whole(minutes, 600):
        error = "Please enter the duration in minutes, as a whole number up to 600."
    elif space not in ("z", "w"):
        error = "latent_space must be 'z' or 'w'"
    elif is_open and not is_website and questionnaires.IS_DRAFT:
        error = "The study cannot be open while the consent form is a draft."
    if error:
        return jsonify({"status": "error", "message": error}), 400
    settings = {"participants": people, "minutes": minutes, "latent_space": space, "open": is_open}
    if not is_website:
        settings.update(compensation=compensation, completion_url=url)
    has_participants = bool(sessions.participants(read_marks()).get(name))
    with shared_json("studies.json", {}) as studies:
        if data.get("is_new") and (name in studies or is_website):
            return jsonify({"status": "error", "message": "A study with this name already exists."}), 409
        if not data.get("is_new") and name not in studies and not is_website:
            return not_found()
        if not data.get("is_new") and has_participants and space != {**questionnaires.DEFAULTS, **studies.get(name, {})}["latent_space"]:
            return jsonify({"status": "error", "message": "The latent space cannot change anymore, because the study has participants."}), 409
        studies[name] = settings
    logger.info(f"Saved study {name}: " + ", ".join(f"{key} '{value}'" for key, value in settings.items() if key != "completion_url"))
    return studies_response()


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
