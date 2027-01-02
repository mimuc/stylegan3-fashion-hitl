"""
Connection to the generator (gen-server).

All calls to the generator use get() and post() of this file. The settings in .env decide where they go:

On the web server, directly to the generator:
    GEN_SERVER_KEY       the same key as in gen-server/.env
On another computer, through the jump server of the web server:
    GEN_SERVER_URL       https://genfashioneeg.medien.ifi.lmu.de/api/generator
    GEN_SERVER_USER      login of the admin page of the web server
    GEN_SERVER_PASSWORD
"""
import time
from urllib.parse import urlparse

import requests

from env import read_env

MODEL_PATH = "models/00040-network-snapshot-010000.pkl"
DEFAULT_URL = "http://jupyter.medien.ifi.lmu.de:50010"
BUSY_WAIT_S = 60


class GeneratorError(requests.RequestException):
    """The generator or the jump server refused a call. The text has the reason."""


def _call(method, path, **kwargs):
    env = read_env()
    url = env.get("GEN_SERVER_URL") or DEFAULT_URL
    if env.get("GEN_SERVER_USER"):
        if urlparse(url).scheme != "https" and urlparse(url).hostname not in ("localhost", "127.0.0.1"):
            raise GeneratorError("GEN_SERVER_URL must start with https://, otherwise the password is sent unencrypted")
        kwargs["auth"] = (env["GEN_SERVER_USER"].encode(), env.get("GEN_SERVER_PASSWORD", "").encode())
    else:
        kwargs["headers"] = {"X-Generator-Key": env.get("GEN_SERVER_KEY", "").encode()}
    stop_waiting = time.monotonic() + BUSY_WAIT_S
    while True:
        response = requests.request(method, url.rstrip("/") + path, **kwargs)
        if response.status_code < 400:
            return response
        try:
            content = response.json()
        except ValueError:
            content = {}
        # The jump server only runs one call at a time. All other errors are final, above all a wrong login.
        if not content.get("busy") or time.monotonic() > stop_waiting:
            raise GeneratorError(f"{content.get('message') or 'The generator could not be used'} (HTTP {response.status_code})")
        time.sleep(0.2)


def get(path="/", timeout=3):
    return _call("GET", path, timeout=timeout)


def post(path, json, timeout):
    return _call("POST", path, json=json, timeout=timeout)
