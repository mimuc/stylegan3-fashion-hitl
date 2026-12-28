"""Version of the flask-server, e.g. "0.2.0+08552df": the number is increased by hand, the Git commit is added automatically."""
import os
import re

from flask import has_request_context, request

NUMBER = "0.2.0"  # increase with every change of the flask-server


def git_commit():
    """Commit of the checked out code, "unknown" if it cannot be read. Reads the files, because the git command refuses folders of other users."""
    folder = os.path.dirname(os.path.abspath(__file__))
    while not os.path.isdir(os.path.join(folder, ".git")):
        if folder == os.path.dirname(folder):
            return "unknown"
        folder = os.path.dirname(folder)
    git = os.path.join(folder, ".git")
    try:
        with open(os.path.join(git, "HEAD")) as f:
            head = f.read().strip()
        if not head.startswith("ref: "):
            return head[:7]
        ref = head[5:]
        if os.path.exists(os.path.join(git, ref)):
            with open(os.path.join(git, ref)) as f:
                return f.read().strip()[:7]
        with open(os.path.join(git, "packed-refs")) as f:
            for line in f:
                if line.strip().endswith(" " + ref):
                    return line[:7]
    except OSError:
        pass
    return "unknown"


VERSION = f"{NUMBER}+{git_commit()}"  # read once at the start, so it is the version that is running


def client_version():
    """Version of the website that sent the current request, None if unknown."""
    version = request.headers.get("X-Client-Version", "") if has_request_context() else ""
    return version if re.fullmatch(r"[\w.+-]{1,40}", version) else None
