"""
Jump server to the generator: /api/generator has the same routes as the generator, for computers that cannot reach it directly.

Every call needs the admin login (HTTP basic authentication). Only what is needed to generate images with the model of the study
is allowed, and nothing is saved. generator.py can use it, see there.
"""
import fcntl
import os

import requests
from flask import Blueprint, jsonify, request

import admin
import generator
import questionnaires

MAX_REQUEST_BYTES = 5_000_000

jump_server = Blueprint("jump_server", __name__, url_prefix="/api/generator")


def error(message, code, **more):
    return jsonify({"status": "error", "message": message, **more}), code


@jump_server.before_request
def check_login():
    """The cookie of the admin page does not count here, every call needs user name and password."""
    login = request.authorization
    if login is None or login.type != "basic":
        return error("Please send the admin login with every call (HTTP basic authentication)", 401)
    refused = admin.password_error(login.username, login.password)
    if refused:
        return refused
    if (request.content_length or 0) > MAX_REQUEST_BYTES:
        return error("The request is too large", 413)


def pass_on(path, content, timeout):
    """One call at a time for all processes, and none during a study on Prolific, so that participants do not have to wait."""
    if any(study["open"] for name, study in questionnaires.read_studies().items() if name != questionnaires.WEBSITE):
        return error("A study on Prolific is open, its participants need the generator. Close the study first.", 409)
    os.makedirs(admin.ADMIN_DATA_DIR, mode=0o700, exist_ok=True)
    with open(os.path.join(admin.ADMIN_DATA_DIR, "generator.lock"), "w") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)  # released when the file is closed
        except BlockingIOError:
            return error("Another call is still running, only one is allowed at a time", 429, busy=True)
        try:
            return jsonify(generator.post(path, json=content, timeout=timeout).json())
        except (requests.RequestException, ValueError) as e:
            return error(f"Generator: {e}", 502)


def sent(*names):
    """Returns only the known parameters of the request."""
    data = request.get_json(silent=True)
    return {name: data[name] for name in names if name in data} if isinstance(data, dict) else {}


@jump_server.route("/", methods=["GET"])
def status():
    try:
        return jsonify(generator.get("/").json())
    except (requests.RequestException, ValueError) as e:
        return error(f"Generator: {e}", 502)


@jump_server.route("/load_model", methods=["POST"])
def load_model():
    """Only the model of the study: a model file can contain program code, which would run on the generator."""
    if sent("model_path").get("model_path", generator.MODEL_PATH) != generator.MODEL_PATH:
        return error(f"Only the model {generator.MODEL_PATH} is allowed", 403)
    return pass_on("/load_model", {"model_path": generator.MODEL_PATH}, 60)


@jump_server.route("/generate", methods=["POST"])
def generate():
    return pass_on("/generate", sent("latent_vector", "latent_space", "truncation_psi"), 30)


@jump_server.route("/map", methods=["POST"])
def map_z_to_w():
    return pass_on("/map", sent("latent_vectors"), 30)
