"""
Questionnaires of the study. The questions are in questionnaires.json, the website shows them and this file checks and
saves the answers, as raw values. Every page is one file in the folder of the session: questionnaire_<page>.json.
Answers are only ever added: sending a page again keeps the earlier answers, the last ones count.

The settings of the studies come from the admin page and are saved in admin-data/studies.json, which is not in Git. The link
/study?study=<name> starts a session of a study on Prolific: it asks for the Prolific ID, shows the consent form with the
compensation and leads back to Prolific at the end. /study alone is for visitors of the website, without compensation.
"""
import csv
import hashlib
import io
import json
import math
import os
import re
from datetime import datetime

from flask import Blueprint, current_app, jsonify, request

import sessions
from sessions import WEBSITE  # the settings for visitors of the website, a study on Prolific cannot have this name
from utils import session_lock
from version import VERSION, client_version

questionnaires = Blueprint("questionnaires", __name__)

_folder = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(_folder, "questionnaires.json"), "rb") as f:
    _content = f.read()
STUDY = json.loads(_content)
PAGES = {page["id"]: page for page in STUDY["pages"]}
# The part after the "+" changes with every change of the file, also if the number was forgotten
QUESTIONS_VERSION = f"{STUDY['version']}+{hashlib.sha1(_content).hexdigest()[:7]}"

STUDIES_FILE = os.path.join(_folder, "admin-data", "studies.json")
DEFAULTS = {"participants": 20, "minutes": 60, "latent_space": "z", "compensation": "", "completion_url": "", "open": True}
WEB, PROLIFIC = "web", "prolific"

CONSENT, AGREED = "consent", {"Consent": "1"}
IMPORTED = "qualtrics-2025"  # instead of the version of the questions, for the answers of the user study in 2025
IMPORTED_CONSENT = ("Agreed to the consent form of the 2025 study (LMU). It says that the data will not be published and kept confidential, "
                    "stored for a maximum of 10 years, and deleted after the end of the research.")
IS_DRAFT = PAGES[CONSENT].get("draft", False)


def read_studies():
    """
    Returns {name: settings as in DEFAULTS}, first the one for the website. The admin page writes the file, always in one
    step. Studies on Prolific are closed as long as the consent form is a draft.
    """
    studies = {}
    if os.path.exists(STUDIES_FILE):
        with open(STUDIES_FILE, encoding="utf-8") as f:
            studies = json.load(f)
    studies = {name: {**DEFAULTS, **settings} for name, settings in {WEBSITE: {}, **studies}.items()}
    for name, settings in studies.items():
        if IS_DRAFT and name != WEBSITE:
            settings["open"] = False
    return studies


def start_settings(name, settings):
    """What a session keeps from its start on, also if the settings change later. "pages" are the pages to answer."""
    return {"name": name, **{key: settings[key] for key in ("compensation", "participants", "minutes")}, "pages": list(PAGES)}
MAX_TEXT = 5000

# These routes save data of a participant
NEEDS_CONSENT = {"create_task", "ratings", "get_initial_images", "get_task_iteration_images", "mark_task_satisfied",
                 "save_text", "skip_task", "save_task_duration"}


def pages_for(study):
    """
    Returns the pages for a session. "study" is its content of study.json, with an empty name for a web session. In questionnaires.json,
    a text can have one version for "web" and one for "prolific", and an item with "only" is left out for the other one.
    """
    kind = PROLIFIC if study.get("name") else WEB
    values = {**DEFAULTS, **study}
    pages = []
    for page in STUDY["pages"]:
        page = {**page, "items": [item for item in page["items"] if item.get("only", kind) == kind]}
        if "text" in page:
            lines = [line[kind] if isinstance(line, dict) else line for line in page["text"]]
            page["text"] = [re.sub(r"\{(compensation|participants|minutes)\}", lambda m: str(values[m.group(1)]), line) for line in lines]
        pages.append(page)
    return pages


def fields(page):
    """
    Returns {name of the answer: rule} of a page. The rule is {"values": allowed values}, {"min":, "max":} for whole
    numbers or {"text": True}. "optional" answers can be missing.
    """
    found = {}
    for item in page["items"]:
        rule = {"optional": item.get("optional", False), "question": item["text"]}
        if item["type"] == "choice":
            found[item["name"]] = {**rule, "values": {o["value"]: o["text"] for o in item["options"]}}
        elif item["type"] == "choices":
            found[item["name"]] = {**rule, "several": True, "values": {o["value"]: o["text"] for o in item["options"]}}
            if "other" in item:
                found[item["other"]["name"]] = {"optional": True, "text": True, "question": f"{item['text']} (own text)"}
        elif item["type"] in ("slider", "number"):
            found[item["name"]] = {**rule, "min": item["min"], "max": item["max"]}
        elif item["type"] == "text":
            found[item["name"]] = {**rule, "text": True}
        elif item["type"] == "matrix":
            for i, row in enumerate(item["rows"], 1):
                found[f"{item['name']}_{i}"] = {**rule, "question": row, "values": {str(k): o for k, o in enumerate(item["options"], 1)}}
        elif item["type"] == "pairs":
            for i, (left, right) in enumerate(item["rows"], 1):
                found[f"{item['name']}{i}"] = {**rule, "question": f"{left} (1) – {right} ({item['steps']})", "min": 1, "max": item["steps"]}
        else:
            raise ValueError(f"questionnaires.json: unknown type {item['type']}")
    return found


FIELDS = {page_id: fields(page) for page_id, page in PAGES.items()}
_names = [name for page in FIELDS.values() for name in page]
if len(_names) != len(set(_names)) or not all(re.fullmatch(r"\w+", page_id) for page_id in PAGES):
    raise ValueError("questionnaires.json: every answer needs its own name, page IDs can only have letters, digits and _")


def check(rules, answers):
    """Returns (answers to save, names of missing or wrong answers)."""
    clean, wrong = {}, []
    if not isinstance(answers, dict):
        return clean, list(rules)
    wrong += [str(name)[:100] for name in answers if name not in rules]
    for name, rule in rules.items():
        value = answers.get(name)
        if value is None or value == [] or (isinstance(value, str) and not value.strip()):
            if not rule["optional"]:
                wrong.append(name)
        elif rule.get("text"):
            if isinstance(value, str) and len(value) <= MAX_TEXT:
                clean[name] = value.strip()
            else:
                wrong.append(name)
        elif rule.get("several"):
            if isinstance(value, list) and all(isinstance(v, str) and v in rule["values"] for v in value):
                clean[name] = [v for v in rule["values"] if v in value]
            else:
                wrong.append(name)
        elif "values" in rule:
            if isinstance(value, str) and value in rule["values"]:
                clean[name] = value
            else:
                wrong.append(name)
        elif isinstance(value, int) and not isinstance(value, bool) and rule["min"] <= value <= rule["max"]:
            clean[name] = value
        else:
            wrong.append(name)
    return clean, wrong


def save(uuid, page_id, answers, duration_ms):
    path = os.path.join(sessions.TASK_DATA_DIR, uuid, f"questionnaire_{page_id}.json")
    with session_lock(uuid):
        content = {"page": page_id, "submissions": []}
        if os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                content = json.load(f)  # an unreadable file is an error, it must not be replaced
        content["submissions"].append({
            "submitted": datetime.now().astimezone().isoformat(timespec="seconds"),
            "duration_ms": duration_ms,
            "questions_version": QUESTIONS_VERSION,
            "client_version": client_version(),
            "server_version": VERSION,
            "answers": answers,
        })
        # Replace the file in one step, so that a crash never leaves half a file
        with open(path + ".tmp", "w", encoding="utf-8") as f:
            json.dump(content, f, indent=2, ensure_ascii=False)
            f.flush()
            os.fsync(f.fileno())
        os.replace(path + ".tmp", path)


def is_done(uuid, page_id):
    return os.path.exists(os.path.join(sessions.TASK_DATA_DIR, uuid, f"questionnaire_{page_id}.json"))


def error(message, code, **more):
    return jsonify({"status": "error", "message": message, **more}), code


@questionnaires.before_app_request
def check_consent():
    """Nothing is saved for a participant of the study before the consent."""
    if request.method == "OPTIONS" or request.endpoint not in NEEDS_CONSENT:
        return None
    uuid = (request.view_args or {}).get("uuid") or (request.get_json(silent=True) or {}).get("uuid")
    if uuid and sessions.mode(str(uuid)) == "study" and not is_done(str(uuid), CONSENT):
        return error("The consent is missing", 403)
    return None


@questionnaires.route("/api/questionnaire/<uuid>", methods=["GET"])
def get_questionnaire(uuid):
    """Get the pages of the study in order. "done" tells which ones this session has already answered. The answers are not sent."""
    if uuid not in sessions.session_ids():
        return error("This session does not exist", 404)
    if sessions.mode(uuid) != "study":
        return jsonify({"status": "success", "pages": [], "completion_url": ""})
    study = sessions.study(uuid)
    pages = [{**page, "done": is_done(uuid, page["id"])} for page in pages_for(study)]
    # The link has the code for the payment, so it is only sent at the end
    name = study.get("name")
    completion_url = read_studies().get(name, {}).get("completion_url", "") if name and all(p["done"] for p in pages) else ""
    return jsonify({"status": "success", "prolific": bool(name), "completion_url": completion_url, "pages": pages})


@questionnaires.route("/api/questionnaire", methods=["POST"])
def save_questionnaire():
    """Save JSON "uuid", "page", "answers" ({name: value}) and "duration_ms". Wrong or missing answers are listed in "fields"."""
    data = request.get_json(silent=True)
    data = data if isinstance(data, dict) else {}
    uuid, page_id, duration = data.get("uuid"), data.get("page"), data.get("duration_ms")
    if uuid not in sessions.session_ids():
        return error("This session does not exist", 404)
    if sessions.mode(uuid) != "study" or not isinstance(page_id, str) or page_id not in PAGES:
        return error("This questionnaire does not exist", 404)
    page = next(page for page in pages_for(sessions.study(uuid)) if page["id"] == page_id)
    answers, wrong = check(fields(page), data.get("answers"))
    if wrong:
        return error("Some answers are missing or not valid", 400, fields=wrong)
    if page_id == CONSENT and answers != AGREED:
        return error("Nothing is saved without consent", 400, fields=["Consent"])
    if page_id != CONSENT and not is_done(uuid, CONSENT):
        return error("The consent is missing", 403)
    if isinstance(duration, bool) or not isinstance(duration, (int, float)) or not math.isfinite(duration) or duration < 0:
        duration = None
    save(uuid, page_id, answers, duration and round(duration))
    current_app.logger.info(f"Saved questionnaire {page_id} of session {uuid}")
    return jsonify({"status": "success"})


# ---------- For the admin area ----------

def readable(answers):
    """Returns the last answers of every page with the text of the questions, for one session."""
    pages = []
    for page_id in [*PAGES, *(p for p in answers if p not in PAGES)]:
        if not answers.get(page_id):
            continue
        rules, last = FIELDS.get(page_id, {}), answers[page_id][-1]
        shown = []
        for name, value in last["answers"].items():
            rule = rules.get(name, {})
            values = value if isinstance(value, list) else [value]
            labels = [str(rule["values"].get(v, v)) if "values" in rule else str(v) for v in values]
            if page_id == CONSENT and last["questions_version"] == IMPORTED:
                labels = [IMPORTED_CONSENT]  # never the current text, these participants did not see it
            shown.append({"name": name, "question": rule.get("question", name), "answer": ", ".join(labels)})
        pages.append({"page": page_id, "title": PAGES.get(page_id, {}).get("title", page_id), "submitted": last["submitted"],
                      "duration_ms": last["duration_ms"], "questions_version": last["questions_version"],
                      "submissions": len(answers[page_id]), "answers": shown})
    return pages


def to_csv(found):
    """One row per session with answers. Codes and column names as in the Qualtrics export of the user study, times in seconds."""
    found = [s for s in found if s["answers"]]
    # Also the names of earlier versions of the questions, so that no answer is left out
    names = [*_names]
    for s in found:
        for submissions in s["answers"].values():
            names += [name for name in submissions[-1]["answers"] if name not in names]
    timed = [(page["id"], f"{page['timing']}_Page Submit") for page in STUDY["pages"]]
    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(["uuid", "study", "session_started", "session_result", "mark", "note", "answers_done", "questions_version",
                     *names, *(column for _, column in timed)])
    for s in found:
        last = {page_id: submissions[-1] for page_id, submissions in s["answers"].items()}
        values = {name: value for page in last.values() for name, value in page["answers"].items()}
        cells = [",".join(v) if isinstance(v, list) else v for v in (values.get(name) for name in names)]
        times = [last.get(page_id, {}).get("duration_ms") for page_id, _ in timed]
        writer.writerow([s["uuid"], s["study"], s["started"], s["result"], s["mark"], sessions.safe_text(s["note"]), s["answers_done"],
                         " ".join(sorted({page["questions_version"] for page in last.values()})),
                         *(sessions.safe_text(c) if isinstance(c, str) else c for c in cells),
                         *(None if t is None else round(t / 1000, 3) for t in times)])
    return out.getvalue()
