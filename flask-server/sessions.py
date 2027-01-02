"""
Reads the saved sessions for the admin area. Never changes or deletes session data.

Only sessions that exist in the task-data folder are opened. The functions of utils.py are not used here,
because they create a folder for every ID they are asked for.
"""
import csv
import io
import json
import os
import re
import tempfile
import time
import zipfile
from datetime import datetime
from statistics import mean, median

SERVER_DIR = os.path.dirname(os.path.abspath(__file__))
TASK_DATA_DIR = os.path.join(SERVER_DIR, "task-data")
TUTORIAL_DIR = os.path.join(SERVER_DIR, "tutorial-uuid")

ABANDONED_AFTER_S = 60 * 60
TASK_B = 10
EXPECTED_TASKS = {"rate": [1], "free": [TASK_B]}  # all others: 1 to 10
OLD_STUDY = "unknown"  # no page was saved, as in the user study
WEBSITE = "(website)"  # name for sessions of /study without a study on Prolific

VERSION_KEYS = ("client_version", "server_version", "gen_version")


def session_ids():
    if not os.path.isdir(TASK_DATA_DIR):
        return []
    return [d for d in os.listdir(TASK_DATA_DIR) if os.path.isdir(os.path.join(TASK_DATA_DIR, d))]


def _read(folder, name):
    path = os.path.join(folder, name)
    if not os.path.exists(path):
        return None
    with open(path, encoding="utf-8", errors="replace") as f:
        return f.read()


def mode(uuid):
    """Page that started the session: "study", "rate" or "free"."""
    return _read(os.path.join(TASK_DATA_DIR, uuid), "mode.txt") or OLD_STUDY


def study(uuid):
    """
    Returns the settings that a session of /study started with, see start_settings in questionnaires.py. "name" is empty for
    visitors of the website. Sessions of the user study in 2025 have "source": "Qualtrics", their answers were imported later.
    """
    content = _read(os.path.join(TASK_DATA_DIR, uuid), "study.json")
    return json.loads(content) if content else {}


def _read_questionnaires(folder):
    """Returns {page ID: list of submissions}, the last one counts."""
    pages = {}
    for name in os.listdir(folder):
        match = re.fullmatch(r"questionnaire_(\w+)\.json", name)
        if match:
            pages[match.group(1)] = json.loads(_read(folder, name))["submissions"]
    return pages


def _prolific_id(answers):
    for submissions in answers.values():
        if "PROLIFIC_PID" in submissions[-1]["answers"]:
            return submissions[-1]["answers"]["PROLIFIC_PID"]
    return ""


def same_person(marks):
    """Returns {Prolific ID in lower case: [{"uuid":, "study":, "started":}]} for IDs with several sessions, without marked sessions."""
    people = {}
    for uuid in session_ids():
        if marks.get(uuid, {}).get("mark"):
            continue
        folder = os.path.join(TASK_DATA_DIR, uuid)
        prolific_id = _prolific_id(_read_questionnaires(folder)).lower()
        if prolific_id:
            people.setdefault(prolific_id, []).append({"uuid": uuid, "study": study(uuid).get("name", ""), "started": _read(folder, "started.txt") or ""})
    return {key: sorted(found, key=lambda s: s["started"]) for key, found in people.items() if len(found) > 1}


def _others(session, people):
    """The other sessions of the same person. Empty for a marked session, because it does not count."""
    found = [] if session["mark"] else people.get(session["prolific_id"].lower(), [])
    return [s for s in found if s["uuid"] != session["uuid"]]


def _read_tasks(folder):
    """Returns {task ID: content of the task file}. Files that are empty or just being written are left out."""
    tasks = {}
    for name in os.listdir(folder):
        match = re.fullmatch(r"task(\d+)\.json", name)
        if match:
            try:
                content = json.loads(_read(folder, name))
            except ValueError:
                continue
            if isinstance(content, dict):
                tasks[int(match.group(1))] = content
    return dict(sorted(tasks.items()))


def _iterations(task):
    """Returns [(number, content)] in order."""
    return sorted((int(k[2:]), v) for k, v in task.items() if re.fullmatch(r"it\d+", k) and isinstance(v, dict))


def _ratings(iteration):
    """Returns [(image index, rating, decision time in ms or None)]."""
    times = iteration.get("decision_time") or []
    return [(index, rating, times[i] if i < len(times) else None)
            for i, (index, rating) in enumerate(zip(iteration.get("index", []), iteration.get("rating", [])))]


def _iso(timestamp):
    return datetime.fromtimestamp(timestamp).astimezone().isoformat(timespec="seconds")


def load(uuid):
    """Returns the summary of one session, including the content of its task files in "raw"."""
    folder = os.path.join(TASK_DATA_DIR, uuid)
    raw = _read_tasks(folder)
    answers = _read_questionnaires(folder)
    page = _read(folder, "mode.txt") or OLD_STUDY
    settings = study(uuid)

    targets = {}
    if os.path.exists(os.path.join(folder, "randomized.csv")):
        for row in csv.DictReader(io.StringIO(_read(folder, "randomized.csv"))):
            targets[int(row["Index"])] = row["original"]

    imported = settings.get("source", "")
    files = [os.path.join(folder, f) for f in os.listdir(folder) if re.fullmatch(r"(task\d+\.(json|txt)|randomized\.csv|started\.txt|questionnaire_\w+\.json)", f)
             and not (imported and f.startswith("questionnaire_"))]  # the time of the import says nothing about the session
    times = [os.path.getmtime(f) for f in files] or [os.path.getmtime(folder)]
    # Sessions before version 0.2.0 have no saved start time, the oldest file is the best estimate
    started = _read(folder, "started.txt") or _iso(min(times))
    open_result = "abandoned" if time.time() - max(times) > ABANDONED_AFTER_S else "in progress"

    tasks = []
    for task_id, task in raw.items():
        iterations = _iterations(task)
        rated = [(number, _ratings(it)) for number, it in iterations]
        rated = [(number, r) for number, r in rated if r]
        final = task.get("_satisfied_info") or {}
        if task.get("_satisfied"):
            result = "satisfied"
        elif task.get("problematic_task_file"):
            result = "skipped"
        elif task_id < max(raw):
            # A later task exists. In the user study, the end of task 9 was not saved.
            result = "not recorded" if rated else "not started"
        else:
            result = open_result if rated else "not started"
        # The user study saved a wrong duration for task 1
        duration_ok = result in ("satisfied", "skipped") and not (page == OLD_STUDY and task_id == 1)
        tasks.append({
            "id": task_id,
            "type": "B" if task_id == TASK_B else "A",
            "result": result,
            "target": None if task_id == TASK_B else targets.get(task_id),
            "description": _read(folder, f"task{task_id}.txt"),
            "iterations": final["iteration"] + 1 if "iteration" in final else len(rated),
            "ratings": sum(len(r) for _, r in rated),
            "duration_ms": task.get("duration") if duration_ok else None,
            "mean_ratings": [{"iteration": number + 1, "mean": mean(x[1] for x in r)} for number, r in rated],
            "decision_times": [x[2] for _, r in rated for x in r if x[2] is not None],
        })

    started_tasks = [t for t in tasks if t["result"] != "not started"]
    expected = EXPECTED_TASKS.get(page, range(1, TASK_B + 1))
    results = {t["id"]: t["result"] for t in tasks}
    ended = ("satisfied", "skipped", "not recorded")
    missing = [p for p in settings.get("pages", []) if p not in answers]
    if not started_tasks and not answers:
        result = "not started"
    elif results.get(expected[-1]) in ended:  # earlier tasks can be left out in the study
        result = results[expected[0]] if len(expected) == 1 else "completed"
        if missing:
            result = "in progress" if open_result == "in progress" else "questionnaires missing"
    else:
        result = open_result

    versions = {key: sorted({str(it[key]) for task in raw.values() for _, it in _iterations(task) if it.get(key)}) for key in VERSION_KEYS}
    return {
        "uuid": uuid,
        "page": page,
        "study": settings.get("name", ""),
        "source": imported,
        "prolific_id": _prolific_id(answers),
        "latent_space": _read(folder, "latent_space.txt") or "z",
        "started": started,
        "last_activity": _iso(max(times)),
        "result": result,
        "tasks_done": sum(results.get(i) in ended for i in expected),
        "tasks_expected": len(expected),
        "iterations": sum(t["iterations"] for t in started_tasks),
        "ratings": sum(t["ratings"] for t in started_tasks),
        "versions": versions,
        "answers_done": len(answers),
        "answers_expected": len(settings.get("pages", answers)),
        "answers": answers,
        "tasks": tasks,
        "raw": raw,
    }


def find(args, marks):
    """Returns the sessions for the filter of the admin page, newest first."""
    found = []
    people = same_person(marks)
    for uuid in session_ids():
        session = load(uuid)
        if (args.get("from") and session["started"][:10] < args["from"]) or (args.get("to") and session["started"][:10] > args["to"]):
            continue
        if args.get("page") and session["page"] != args["page"]:
            continue
        if args.get("study") and (session["study"] or (WEBSITE if session["page"] == "study" else "")) != args["study"]:
            continue
        if args.get("result"):
            if session["result"] != args["result"]:
                continue
        elif session["result"] == "not started":
            continue
        session.update({"mark": "", "note": "", **marks.get(uuid, {})})
        session["same_person"] = _others(session, people)
        found.append(session)
    return sorted(found, key=lambda s: datetime.fromisoformat(s["started"]), reverse=True)


def participants(marks):
    """Returns {name of the study: {result: number of sessions}} of the sessions with consent. Marked sessions are left out."""
    counts = {}
    for uuid in session_ids():
        if mode(uuid) != "study" or marks.get(uuid, {}).get("mark"):
            continue
        session = load(uuid)
        if "consent" in session["answers"]:
            results = counts.setdefault(session["study"] or WEBSITE, {})
            results[session["result"]] = results.get(session["result"], 0) + 1
    return counts


def overview(sessions):
    """Key figures and chart data. Sessions marked as "test" or "exclude" are left out."""
    sessions = [s for s in sessions if not s["mark"]]
    tasks = [t for s in sessions for t in s["tasks"] if t["result"] != "not started"]
    satisfied = [t for t in tasks if t["result"] == "satisfied"]
    ended = [t for t in tasks if t["result"] in ("satisfied", "skipped", "abandoned")]
    middle = lambda values: median(values) if values else None

    def count(values):
        counts = {}
        for value in values:
            counts[value] = counts.get(value, 0) + 1
        return counts

    per_iteration = {}
    for task in tasks:
        for entry in task["mean_ratings"]:
            per_iteration.setdefault(entry["iteration"], {"A": [], "B": []})[task["type"]].append(entry["mean"])

    targets = {}
    for task in ended:
        if task["target"]:
            targets.setdefault(task["target"], []).append(task)

    return {
        "sessions": len(sessions),
        "pages": count(s["page"] for s in sessions),
        "tasks": len(tasks),
        "ended": len(ended),
        "results": count(t["result"] for t in tasks),
        "median_iterations": middle([t["iterations"] for t in satisfied]),
        "median_duration_ms": middle([t["duration_ms"] for t in tasks if t["duration_ms"]]),
        "median_decision_ms": middle([x for t in tasks for x in t["decision_times"]]),
        "per_day": [{"day": day, "sessions": n} for day, n in sorted(count(s["started"][:10] for s in sessions).items())],
        # Mean of the task means, so that every task counts the same
        "rating_per_iteration": [{"iteration": i, **{k: mean(v[k]) if v[k] else None for k in "AB"}, "nA": len(v["A"]), "nB": len(v["B"])}
                                 for i, v in sorted(per_iteration.items())],
        "iterations_until_satisfied": [{"iterations": i, **{k: sum(t["iterations"] == i and t["type"] == k for t in satisfied) for k in "AB"}}
                                       for i in range(1, max([t["iterations"] for t in satisfied], default=0) + 1)],
        "targets": sorted(({"target": name, **{r: sum(t["result"] == r for t in ts) for r in ("satisfied", "skipped", "abandoned")}}
                           for name, ts in targets.items()), key=lambda x: x["satisfied"] / (x["satisfied"] + x["skipped"] + x["abandoned"])),
    }


def for_list(session):
    return {k: v for k, v in session.items() if k not in ("raw", "tasks", "answers")}


def stored_in(uuid, marks):
    """Returns [{"what":, "path":}] with every place on this server that has data of a session, for deletion requests."""
    found = [{"what": what, "path": os.path.join(base, uuid)}
             for what, base in (("Session with ratings, answers and images", TASK_DATA_DIR), ("Tutorial", TUTORIAL_DIR))
             if os.path.isdir(os.path.join(base, uuid))]
    if uuid in marks:
        found.append({"what": "Mark and note, the entry with this session ID", "path": os.path.join(SERVER_DIR, "admin-data", "marks.json")})
    folder = os.path.join(SERVER_DIR, "admin-data", "user-study-2025")
    for name in sorted(os.listdir(folder)) if study(uuid).get("source") and os.path.isdir(folder) else []:
        with open(os.path.join(folder, name), encoding="utf-8", errors="replace") as f:
            if uuid in f.read():
                found.append({"what": "Original export of Qualtrics, the row with this session ID", "path": os.path.join(folder, name)})
    folder = os.path.join(SERVER_DIR, "logs")
    for name in sorted(os.listdir(folder)) if os.path.isdir(folder) else []:
        if name.endswith(".log"):
            with open(os.path.join(folder, name), encoding="utf-8", errors="replace") as f:
                if any(uuid in line for line in f):
                    found.append({"what": "Log, the lines with this session ID", "path": os.path.join(folder, name)})
    return found


def detail(uuid, marks):
    """Returns one session with every iteration, its images, ratings and decision times."""
    session = {**load(uuid), "mark": "", "note": "", **marks.get(uuid, {})}
    session["same_person"] = _others(session, same_person(marks))
    session["stored_in"] = stored_in(uuid, marks)
    raw = session.pop("raw")
    for task in session["tasks"]:
        final = raw[task["id"]].get("_satisfied_info") or {}
        task.pop("decision_times")
        task["steps"] = []
        for number, iteration in _iterations(raw[task["id"]]):
            ratings = {index: (rating, ms) for index, rating, ms in _ratings(iteration)}
            task["steps"].append({
                "iteration": number + 1,
                "images": [{
                    "file": name,
                    "rating": ratings.get(i, (None, None))[0],
                    "decision_ms": ratings.get(i, (None, None))[1],
                    "final": final.get("iteration") == number and final.get("imageIndex") == i,
                } for i, name in enumerate(iteration.get("images") or [])],
            })
    return session


CSV_COLUMNS = ["session", "page", "latent_space", "session_started", "session_result", "mark", "note",
               "task", "task_type", "task_result", "task_duration_ms", "target", "description",
               "iteration", "image_index", "image_file", "rating", "decision_time_ms", "final_choice",
               "truncation_psi", *VERSION_KEYS, "study"]


def safe_text(value):
    """Visitors write some of the texts: keep spreadsheets from running them as formulas."""
    return "'" + value if value and value[0] in "=+-@\t\r" else value


def to_csv(sessions):
    """One row per rating. "iteration" and "image_index" start with 0, as in the files."""
    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(CSV_COLUMNS)
    for s in sessions:
        for t in s["tasks"]:
            final = s["raw"][t["id"]].get("_satisfied_info") or {}
            for number, iteration in _iterations(s["raw"][t["id"]]):
                images = iteration.get("images") or []
                for index, rating, ms in _ratings(iteration):
                    writer.writerow([
                        s["uuid"], s["page"], s["latent_space"], s["started"], s["result"], s["mark"], safe_text(s["note"]),
                        t["id"], t["type"], t["result"], t["duration_ms"], t["target"], safe_text(t["description"]),
                        number, index, images[index] if index < len(images) else None, rating, ms,
                        final.get("iteration") == number and final.get("imageIndex") == index,
                        iteration.get("truncation_psi"), *(iteration.get(k) for k in VERSION_KEYS), s["study"]])
    return out.getvalue()


def to_zip(uuid, mark):
    """Returns a temporary file with all files of a session. It disappears when it is closed."""
    file = tempfile.TemporaryFile()
    with zipfile.ZipFile(file, "w", zipfile.ZIP_STORED) as archive:  # the images are already compressed
        for base, prefix in ((TASK_DATA_DIR, uuid), (TUTORIAL_DIR, f"{uuid}/tutorial")):
            for folder, _, names in os.walk(os.path.join(base, uuid)):
                for name in names:
                    if name != "session.lock":
                        path = os.path.join(folder, name)
                        archive.write(path, os.path.join(prefix, os.path.relpath(path, os.path.join(base, uuid))))
        if mark:
            archive.writestr(f"{uuid}/admin-mark.json", json.dumps(mark, indent=2, ensure_ascii=False))
    file.seek(0)
    return file
