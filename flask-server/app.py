import os
import requests
import json
import glob
import numpy as np
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
from flask_socketio import SocketIO, emit
import uuid
from functools import wraps
import re
from config import IMAGES_PER_ITERATION

import latent_manipulation_interface
import admin
from questionnaires import questionnaires, read_studies, start_settings, WEBSITE
# import eeg_ratings

from version import client_version
from utils import get_task_ratings_file, load_task_ratings, save_task_ratings, get_task_data_dir, ensure_directories, get_user_data_dir, get_user_data_dir_legacy, load_task_vectors, save_task_vectors, save_latent_space, save_mode, save_study, save_start_time, session_lock

app = Flask(__name__)
admin.start_logging()
app.register_blueprint(admin.admin)

CORS(app, resources={r"/*": {"origins": "*", "methods": ["GET", "POST", "OPTIONS"], "allow_headers": ["Content-Type", "X-Client-Version"]}})

@app.after_request
def log_request(response):
    """Logs every request for /admin, except the many image files. No IP addresses."""
    if not request.path.startswith("/api/images/"):
        client = client_version()
        app.logger.info(f"{request.method} {request.path} -> {response.status_code}" + (f" (client {client})" if client else ""))
    return response

@app.before_request
def check_ids():
    """The session ID and task ID become part of file names, so they must not lead to other folders, such as admin-data."""
    data = request.get_json(silent=True)
    data = data if isinstance(data, dict) else {}
    user = (request.view_args or {}).get("uuid", data.get("uuid"))
    task_id = data.get("taskId")
    if (user is not None and not re.fullmatch(r"[\w-]{1,64}", str(user))) or (task_id is not None and not re.fullmatch(r"-?\d{1,3}", str(task_id))):
        return jsonify({"status": "error", "message": "Invalid uuid or taskId"}), 400

def one_at_a_time(route):
    """For routes that can generate images: requests of the same user wait for each other."""
    @wraps(route)
    def wrapper(*args, **kwargs):
        user = kwargs.get("uuid") or (request.get_json(silent=True) or {}).get("uuid")
        if not user:
            return route(*args, **kwargs)
        with session_lock(user):
            return route(*args, **kwargs)
    return wrapper

# Registered here, so that check_ids runs before its check of the consent
app.register_blueprint(questionnaires)

# Dateien
task_RATINGS_PREFIX = 'task'
task_RATINGS_SUFFIX = '.json'

GEN_SERVER_URL = "http://jupyter.medien.ifi.lmu.de:50010"

@app.route('/api/')
def index():
    """
    Index route for the API. Available endpoints are listed to that the server is online.
    """

    return jsonify({
        "status": "success",
        "message": "Welcome to the API server."
    })

@app.route('/api/uuid', methods = ['GET', 'POST'])
def get_uuid():
    """
    Endpoint to retrieve the UUID of the server.
    The optional parameter "space" sets the latent space for this user: "z" (as in the user study) or "w". The default is the
    setting from the admin page for the mode "study", otherwise "z". Studies on Prolific always use their setting.
    The optional parameter "mode" tells which page started the session: "study" (default), "rate" or "free".
    The optional parameter "study" is the name of a Prolific study from the admin page, for the mode "study".

    Returns
    -------
    str
        The UUID of the server. "status" can be "success" or "error". If "error", the "message" key will contain the error details.
    """
    latent_space = request.args.get("space")
    if latent_space not in (None, "z", "w"):
        return jsonify({"status": "error", "message": "space must be 'z' or 'w'"}), 200
    mode = request.args.get("mode", "study")
    if mode not in ("study", "rate", "free"):
        return jsonify({"status": "error", "message": "mode must be 'study', 'rate' or 'free'"}), 200
    if mode == "study":
        study = request.args.get("study")
        settings = read_studies().get(WEBSITE if study is None else study) if study != WEBSITE else None
        if not settings or not settings["open"]:
            # Never fall back to the consent form without compensation
            return jsonify({"status": "error", "message": "This study does not exist or is closed", "study_error": "closed" if settings else "unknown"}), 200
        if study is not None or latent_space is None:
            latent_space = settings["latent_space"]

    # try:
    new_uuid = uuid.uuid4()
    counter = 0
    while (len(glob.glob(f'./task-data/{new_uuid}*')) > 0):
        new_uuid = uuid.uuid4()
        counter = counter +1
        if counter > 1000:
            break

    new_uuid = str(new_uuid)
    if counter > 1000:
        return jsonify({"status": "error", "message": "Could not generate a unique UUID after 1000 attempts"}), 200
    else:
        ensure_directories(new_uuid)
        save_latent_space(new_uuid, latent_space or "z")
        save_mode(new_uuid, mode)
        if mode == "study":
            save_study(new_uuid, start_settings(study or "", settings))
        save_start_time(new_uuid)
        return jsonify({"status": "success",  "uuid": new_uuid }), 200

@app.route('/api/members', methods=['GET'])
def get_members():
    """
    Fetch the list of members.

    Returns
    -------
    dict
        The list of members. "status" can be "success" or "error". If "error", the "message" key will contain the error details.
    """

    memberCount = len(glob.glob(f'{get_task_data_dir()}/*'))
    return jsonify({
        "status": "success",
        "message": "Member count retrieved successfully.",
        "memberCount": memberCount
    })
    
@app.route("/api/create_task", methods=["POST"])
@one_at_a_time
def create_task():
    """
    Create a new task for a user.

    Returns
    -------
    dict
        The created task data. "status" can be "success" or "error". If "error", the "message" key will contain the error details.
    """
    uuid = request.json.get("uuid")

    app.logger.info(f"Received request to create task for user: {uuid}")
    if not uuid:
        return jsonify({"status": "error", "message": "UUID is required"}), 200

    # For create_task, use legacy approach as we don't know the task_id yet
    user_data_dir = get_user_data_dir_legacy(uuid)
    app.logger.info(f"Task file directory: {user_data_dir}")
    all_task_files = [f for f in os.listdir(user_data_dir) if f.startswith(task_RATINGS_PREFIX) and f.endswith(task_RATINGS_SUFFIX)]
    app.logger.info(f"Available task files: {all_task_files}")
    existing_task_ids = []
    
    # Speichere task IDs in Liste aus Dateinamen
    for file in all_task_files:
        try:
            task_id = int(file.replace(task_RATINGS_PREFIX, '').replace(task_RATINGS_SUFFIX, ''))
            existing_task_ids.append(task_id)
        except ValueError:
            pass
        
    #Debug für gefundene task Dateien
    print(f"Vorhandene task-IDs: {existing_task_ids}")
    
  
    if existing_task_ids:
        task_id = max(existing_task_ids) + 1
    else:
        # Wenn kein Nutzer, starte mit 1: warum 1?
        task_id = 0

    #Debug neue Nutzer ID
    print(f"Erstelle neue task-ID: {task_id}")
    
    # Neue leere Datei
    ratings_file = get_task_ratings_file(uuid, task_id)
    print(f"Ratings-Datei-Pfad: {ratings_file}")
    
    # Generiere Bilder 
    try:
        initial_images_info = latent_manipulation_interface.generate_new_images_for_iteration_from_gen_server(uuid, task_id, 0)
    except Exception as e:
        app.logger.error(f"Error when generating images for task {task_id}: {e}")
        # Remove the still empty file of the new task, otherwise the next try would skip this task
        if os.path.exists(ratings_file):
            os.remove(ratings_file)
        return jsonify({"status": "error", "message": f"Error when generating images for task {task_id}: {e}"}), 200
    
    # Initialize Dictionary (iteration 0) 
    with open(ratings_file, 'w') as f:
        initial_data = {
            "it0": {
                "index": [],
                "rating": [],
                "decision_time": [],
                # Initial images and vector file
                "images": initial_images_info["filenames"],
                "vectors_file": initial_images_info["vectors_file"],
                **initial_images_info.get("generation", {})
            }
        }
        json.dump(initial_data, f, indent=2)
    print(f"Neue Datei erstellt: {ratings_file} mit Iteration 0 für Benutzer {task_id}")
    
    return jsonify({
        "status": "success",
        "taskId": task_id, 
        "images": [] 
    })
    
@app.route("/api/ratings/set", methods=["POST"])
@one_at_a_time
def ratings():
    """
    Set the rating for a specific image in a task.

    Returns
    -------
    dict
        The updated task data. "status" can be "success" or "error". If "error", the "message" key will contain the error details.
    """

    new_rating = request.json
    app.logger.info(f"Received new rating: {new_rating}")
    uuid = new_rating.get("uuid")
    task_id = new_rating.get("taskId")
    iteration = new_rating.get("iteration", 0)
    image_index = new_rating.get("imageIndex", 0)
    rating_value = convert_rating(new_rating.get("rating", 0))
    
    # Optional decision time in milliseconds sent by client
    decision_time_ms = new_rating.get("decision_time_ms", None)

    if uuid is None or task_id is None or image_index is None or rating_value is None:
        app.logger.warning(f"Missing fields in rating: {new_rating}")
        return jsonify({"status": "error", "message": "Missing fields in rating"}), 200
   
    task_ratings = load_task_ratings(uuid, task_id)
    iteration_key = f"it{iteration}"

    if iteration_key not in task_ratings:
        task_ratings[iteration_key] = {"index": [], "rating": [], "images": [], "vectors_file": None, "decision_time": []}

    indices = task_ratings[iteration_key]["index"]
    ratings = task_ratings[iteration_key]["rating"]
    images = task_ratings[iteration_key].get("images", [])
    vectors_file = task_ratings[iteration_key].get("vectors_file", None)
    decision_times = task_ratings[iteration_key].get("decision_time", [])

    # Block further ratings and any generation if task is marked satisfied
    satisfied_info = task_ratings.get("_satisfied_info")
    is_satisfied = bool(task_ratings.get("_satisfied", False))

    if is_satisfied:
        # If rating refers to an image after the satisfaction point, ignore it
        if satisfied_info is not None:
            sat_it = int(satisfied_info.get("iteration", -1))
            sat_idx = int(satisfied_info.get("imageIndex", -1))
            if iteration > sat_it or (iteration == sat_it and image_index > sat_idx):
                return jsonify({
                    "message": "Task already satisfied; rating ignored",
                    "taskId": task_id,
                    "iteration": iteration,
                    "satisfied": True,
                    "satisfiedInfo": satisfied_info
                })

    # Überprüfen, ob die Bilder für diese Iteration existieren
    images_missing = False
    if images:
        user_data_dir = get_user_data_dir(uuid)
        images_dir = os.path.join(user_data_dir, "images")
        for img_filename in images:
            img_path = os.path.join(images_dir, img_filename)
            if not os.path.exists(img_path):
                print(f"Bild fehlt: {img_path}")
                images_missing = True
                break
    else:
        # Keine Bilder in den Daten gefunden
        images_missing = True
    
    # Falls Bilder fehlen, neu generieren (nur wenn nicht satisfied)
    if images_missing and not is_satisfied:
        print(f"Fehlende Bilder für task {task_id}, Iteration {iteration} erkannt. Generiere neu...")
        try:
            images_info = latent_manipulation_interface.generate_new_images_for_iteration_from_gen_server(uuid, task_id, iteration)
            if images_info and "filenames" in images_info and images_info["filenames"]:
                task_ratings[iteration_key]["images"] = images_info["filenames"]
                task_ratings[iteration_key]["vectors_file"] = images_info["vectors_file"]
                task_ratings[iteration_key].update(images_info.get("generation", {}))
                images = images_info["filenames"]
                print(f"Bilder erfolgreich neu generiert für task {task_id}, Iteration {iteration}")
            else:
                app.logger.error(f"Fehler: Bilder konnten nicht neu generiert werden für task {task_id}, Iteration {iteration}")
        except Exception as e:
            app.logger.error(f"Fehler bei Neugeneration der Bilder: {str(e)}")

    # Speichern der vorherigen Anzahl von Bewertungen
    previous_ratings_count = len(indices)
    
    try:
        existing_index = indices.index(image_index)
        ratings[existing_index] = rating_value  # Bestehende Bewertung aktualisieren
        # Keep decision time array aligned by index
        if decision_time_ms is not None:
            # Expand decision_times if needed
            if len(decision_times) <= existing_index:
                # pad with None until index exists
                decision_times += [None] * (existing_index - len(decision_times) + 1)
            decision_times[existing_index] = decision_time_ms
        print(f"Bewertung aktualisiert für task {task_id}, {iteration_key}, Bild {image_index}, Wert {rating_value}")
    except (ValueError, IndexError):
        indices.append(image_index)
        ratings.append(rating_value)
        # Align decision_time with new entry
        if decision_time_ms is not None:
            if len(decision_times) < len(indices):
                decision_times += [None] * (len(indices) - len(decision_times) - 1)
            decision_times.append(decision_time_ms)
        print(f"Neue Bewertung hinzugefügt für task {task_id}, {iteration_key}, Bild {image_index}, Wert {rating_value}")
    
    response_data = {
        "message": "Bewertung gespeichert",
        "taskId": task_id,
        "iteration": iteration
    }

    # Ermittle höchste vorhandene Iteration
    existing_iterations = [
        int(key[2:]) for key in task_ratings.keys() if key.startswith("it") and key[2:].isdigit()
    ]
    max_iteration = max(existing_iterations) if existing_iterations else 0
    
    # Flag für Navigation zur höchsten Iteration
    go_highest_iteration = False

    task_ratings[iteration_key]["decision_time"] = decision_times
    save_task_ratings(uuid, task_id, task_ratings)
    print(f"Bewertung für task {task_id}, Iteration {iteration} gespeichert. Ratings count: {len(indices)}")

    # Nur neue Iteration starten, wenn man sich gerade in der höchsten Iteration befindet und nicht satisfied
    if (not is_satisfied) and iteration == max_iteration and len(indices) >= IMAGES_PER_ITERATION:
        next_iteration = iteration + 1
        next_iteration_key = f"it{next_iteration}"

        if next_iteration_key not in task_ratings:
            print(f"{IMAGES_PER_ITERATION} Bewertungen erreicht in Iteration {iteration} – starte Iteration {next_iteration}")
            
            try:
                new_images_info = latent_manipulation_interface.generate_new_images_for_iteration_from_gen_server(uuid, task_id, next_iteration)
            except Exception as e:
                # The rating is saved. Sending it again tries to generate the images again.
                app.logger.error(f"Error when generating images for task {task_id}, iteration {next_iteration}: {e}")
                response_data.update({"status": "error", "message": f"Error when generating images: {e}"})
                return jsonify(response_data)
 
            task_ratings[next_iteration_key] = {
                "index": [],
                "rating": [],
                "decision_time": [],
                "images": new_images_info["filenames"],
                "vectors_file": new_images_info["vectors_file"],
                **new_images_info.get("generation", {})
            }

            response_data.update({
                "newIteration": next_iteration,
                "newImagesAvailable": True,
                "images": new_images_info["filenames"]
            })
            
            # Save again after adding the new iteration
            save_task_ratings(uuid, task_id, task_ratings)
    
    # Prüfen, ob zur höchsten Iteration navigiert werden soll
    # (wenn aktuelle Iteration nicht die höchste ist und gerade alle Bewertungen erreicht wurden)
    if iteration < max_iteration and len(indices) >= IMAGES_PER_ITERATION and previous_ratings_count < IMAGES_PER_ITERATION:
        go_highest_iteration = True
    
    # Navigations-Antwort hinzufügen, wenn nötig
    if iteration < max_iteration:
        if go_highest_iteration:
            response_data.update({
                "navigateToHighest": True,
                "highestIteration": max_iteration
            })
            print(f"Navigation zur höchsten Iteration {max_iteration} nach {IMAGES_PER_ITERATION} Bewertungen in niedrigerer Iteration {iteration}")
        else:
            print(f"Bleibe in Iteration {iteration}, bisher {len(indices)} von {IMAGES_PER_ITERATION} Bewertungen")
   
    return jsonify(response_data)

def convert_rating(value):
    """
    Helper function for safe conversion

    Parameters
    ----------
    value : any
        The value to convert.

    Returns
    -------
    int or None
        The converted integer value or None if conversion is not possible.
    """
    if value in ("NaN", None):
        return None
    try:
        float_val = float(value)
        return int(float_val)
    except (ValueError, TypeError):
        return None


@app.route("/api/ratings/get", methods=["POST"])
def get_task_ratings():
    """
    Fetch task ratings for a user and task. This endpoint retrieves the ratings for a specific task and user.

    Returns
    -------
    dict
        The task ratings data. "status" can be "success" or "error". If "error", the "message" key will contain the error details.
    """

    # Get uuid and task_id from json if not provided return error json
    data = request.get_json()
    uuid = data.get("uuid")
    task_id = data.get("taskId", -1)

    if uuid is None or task_id == -1:
        app.logger.error(f"[get_task_ratings] Missing parameters: uuid or taskId. Data: {data}")
        return jsonify({"status":"error", "message": "UUID and Task ID are required"}), 200
    else:
        app.logger.info(f"[get_task_ratings] Fetching ratings for user: {uuid}, taskId: {task_id}")
        task_ratings = load_task_ratings(uuid, task_id)
        return jsonify(task_ratings)

@app.route("/api/ratings/all", methods=["POST"])
def get_all_ratings():
    """
    Get all ratings for a specific user.

    Returns
    -------
    flask.Response
        A JSON response containing the user's ratings. "status" can be "success" or "error". If "error", the "message" key will contain the error details.
    """
    uuid = request.json.get("uuid")
    if not uuid:
        return jsonify({"status":"error", "message": "Invalid input required values: uuid, taskId, duration"}), 200

    # Alle Benutzer-Dateien
    user_data_dir = get_user_data_dir(uuid)
    all_task_files = [f for f in os.listdir(user_data_dir) if f.startswith(task_RATINGS_PREFIX) and f.endswith(task_RATINGS_SUFFIX)]

    # Extrahiere Benutzer-IDs & sortier 
    task_ids = []
    for file in all_task_files:
        try:
            task_id = int(file.replace(task_RATINGS_PREFIX, '').replace(task_RATINGS_SUFFIX, ''))
            task_ids.append(task_id)
        except ValueError:
            pass
    
    task_ids.sort()
    
    # Zusammenfassung der Benutzer-Dateien
    summary = {
        "status": "success",
        "uuid": uuid,
        "taskIds": task_ids,
        "taskCount": len(task_ids),
        "files": all_task_files
    }
    
    return jsonify(summary)

@app.route("/api/images/<uuid>/<path:filename>")
def get_image(uuid, filename):
    """ 
    Returns an image file for a specific user.

    Parameters
    ----------
    uuid : str
        The UUID of the user.
    filename : str
        The name of the image file.

    Returns
    -------
    flask.Response
        The image file response.
    """
    
    user_data_dir = get_user_data_dir(uuid)
    file_path = os.path.join(user_data_dir, "images")

    if not os.path.exists(file_path):
        abort(404, description="Image not found")
    else: 
        return send_from_directory(file_path, filename)

# Abrufen verfügbarer Bilder für bestimmte Iteration eines tasksX
@app.route("/api/image/<uuid>/<int:task_id>/<int:iteration>", methods=["GET"])
@one_at_a_time
def get_task_iteration_images(uuid, task_id, iteration):
    """
    Get images for a specific task and iteration.

    Parameters
    ----------
    uuid : str
        The UUID of the user.
    task_id : int
        The ID of the task.
    iteration : int
        The iteration number.

    Returns
    -------
    flask.Response
        A JSON response containing the images for the specified task and iteration. "status" can be "success" or "error". If "error", the "message" key will contain the error details.
    """
    task_ratings = load_task_ratings(uuid, task_id)
    iteration_key = f"it{iteration}"

    # If satisfied, never generate new images; only return already existing ones
    is_satisfied = bool(task_ratings.get("_satisfied", False))
    satisfied_info = task_ratings.get("_satisfied_info")
    
    # Fall 1: Die Iteration existiert nicht oder hat keine Bilder
    if iteration_key not in task_ratings or "images" not in task_ratings[iteration_key] or not task_ratings[iteration_key]["images"]:
        print(f"Keine Bilder für task {task_id}, Iteration {iteration} vorhanden. Generiere neue...")
        if is_satisfied:
            return jsonify({
                "status": "success",
                "images": [],
                "taskId": task_id,
                "iteration": iteration,
                "regenerated": False,
                "satisfied": True,
                "message": "Task satisfied; no further image generation"
            })
        try:
            images_info = latent_manipulation_interface.generate_new_images_for_iteration_from_gen_server(uuid, task_id, iteration)
            if images_info and "filenames" in images_info and images_info["filenames"]:
                # Stelle sicher, dass die Iteration existiert
                if iteration_key not in task_ratings:
                    task_ratings[iteration_key] = {
                        "index": [],
                        "rating": [],
                        "images": [],
                        "vectors_file": None
                    }
                    
                # Aktualisiere mit neuen Bildern
                task_ratings[iteration_key]["images"] = images_info["filenames"]
                task_ratings[iteration_key]["vectors_file"] = images_info["vectors_file"]
                task_ratings[iteration_key].update(images_info.get("generation", {}))
                save_task_ratings(uuid, task_id, task_ratings)
                
                print(f"Bilder erfolgreich neu generiert für task {task_id}, Iteration {iteration}")
                return jsonify({
                    "status": "success",
                    "images": images_info["filenames"],
                    "taskId": task_id,
                    "iteration": iteration,
                    "regenerated": True,
                    "message": "Bilder wurden für diese Iteration neu generiert"
                })
            else:
                app.logger.error(f"Fehler: Bilder konnten nicht neu generiert werden für task {task_id}, Iteration {iteration}")
                return jsonify({
                    "status": "error",
                    "message": f"Fehler bei Generierung der Bilder für task {task_id}, Iteration {iteration}"
                }), 200
        except Exception as e:
            app.logger.error(f"Fehler bei Generierung der Bilder: {str(e)}")
            return jsonify({
                "status": "error",
                "message": f"Fehler bei Generierung der Bilder für task {task_id}, Iteration {iteration}: {str(e)}"
            }), 200
    
    # Fall 2: Die Iteration existiert und hat Bilder, aber wir müssen prüfen, ob sie fehlen
    images = task_ratings[iteration_key]["images"]
    
    # Überprüfen, ob die Bilder tatsächlich existieren
    images_missing = False
    user_data_dir = get_user_data_dir(uuid)
    images_dir = os.path.join(user_data_dir, "images")

    for img_filename in images:
        img_path = os.path.join(images_dir, img_filename)
        if not os.path.exists(img_path):
            print(f"Bild fehlt: {img_path}")
            images_missing = True
            break
            
    # Falls Bilder fehlen, neu generieren
    if images_missing:
        print(f"Fehlende Bilder für task {task_id}, Iteration {iteration} erkannt. Generiere neu...")
        if is_satisfied:
            return jsonify({
                "status": "success",
                "images": images if not images_missing else [],
                "taskId": task_id,
                "iteration": iteration,
                "regenerated": False,
                "satisfied": True,
                "message": "Task satisfied; not regenerating missing images"
            })
        try:
            images_info = latent_manipulation_interface.generate_new_images_for_iteration_from_gen_server(uuid, task_id, iteration)
            if images_info and "filenames" in images_info and images_info["filenames"]:
                task_ratings[iteration_key]["images"] = images_info["filenames"]
                task_ratings[iteration_key]["vectors_file"] = images_info["vectors_file"]
                task_ratings[iteration_key].update(images_info.get("generation", {}))
                save_task_ratings(uuid, task_id, task_ratings)
                print(f"Bilder erfolgreich neu generiert für task {task_id}, Iteration {iteration}")
                
                return jsonify({
                    "status": "success",
                    "images": images_info["filenames"],
                    "taskId": task_id,
                    "iteration": iteration,
                    "regenerated": True
                })
            else:
                return jsonify({
                    "status": "error",
                    "message": f"Fehler: Bilder konnten nicht neu generiert werden für task {task_id}, Iteration {iteration}"
                }), 200
        except Exception as e:
            app.logger.error(f"Fehler bei Neugeneration der Bilder: {str(e)}")
            return jsonify({
                "status": "error",
                "message": f"Fehler bei Neugeneration der Bilder für task {task_id}, Iteration {iteration}: {str(e)}"
            }), 200
    
    # Wenn keine Bilder fehlen oder neu generiert werden mussten
    return jsonify({
        "status": "success",
        "images": images,
        "taskId": task_id,
        "iteration": iteration
    })

@app.route("/api/get_initial_images/", methods=["POST"])
@one_at_a_time
def get_initial_images():
    """
    Get the initial images for a user and task.

    Returns
    -------
    flask.Response
        A JSON response containing the initial images for the specified user and task. "status" can be "success" or "error". If "error", the "message" key will contain the error details.
    """
    
    data = request.json
    uuid = data.get("uuid")
    task_id = data.get("taskId", -1)

    if uuid is None or task_id == -1:
        app.logger.error(f"[get_initial_images] Missing parameter: uuid or taskId. Data: {data}")
        return jsonify({"status": "error", "message": "Request must contain uuid and taskId"}), 200

    task_ratings = load_task_ratings(uuid, task_id)
    is_satisfied = bool(task_ratings.get("_satisfied", False))
    
    # Bestimme die aktuelle Iteration
    highest_iteration = 0
    for key in task_ratings.keys():
        if key.startswith("it"):
            try:
                it_num = int(key[2:])
                highest_iteration = max(highest_iteration, it_num)
            except ValueError:
                continue
    
    iteration_key = f"it{highest_iteration}"
    
    # Prüfen, ob Bilder für die aktuelle Iteration existieren
    if iteration_key in task_ratings and "images" in task_ratings[iteration_key]:
        return jsonify({
            "status": "success",
            "taskId": task_id,
            "images": task_ratings[iteration_key]["images"],
            "iteration": highest_iteration
        })
    else:
        # Wenn keine Bilder vorhanden sind, neue generieren
        print(f"Keine Bilder für Benutzer {task_id}, Iteration {highest_iteration} gefunden. Generiere neue Bilder...")
        if is_satisfied:
            return jsonify({
                "status": "success",
                "taskId": task_id,
                "images": [],
                "iteration": highest_iteration,
                "satisfied": True,
                "message": "Task satisfied; initial images will not be regenerated"
            })
        
        ####### HIER auch
        #  Bilder vom Generierungsserver 
        images_info = None
        error = ""
        try:
            print("Versuche, Bilder vom Generierungsserver zu generieren...")
            images_info = latent_manipulation_interface.generate_new_images_for_iteration_from_gen_server(uuid, task_id, highest_iteration)
        except Exception as e:
            error = str(e)
            app.logger.error(f"Error when generating images for task {task_id}, iteration {highest_iteration}: {error}")
            
       
        if images_info != None:
            # Sicherstellen, dass die Iteration in den Benutzerdaten existiert
            if iteration_key not in task_ratings:
                task_ratings[iteration_key] = {
                    "index": [], # test
                    "rating": [],
                    "images": images_info["filenames"],
                    "vectors_file": images_info["vectors_file"],
                    **images_info.get("generation", {}),
                    "error": ""
                }
            else:
                task_ratings[iteration_key]["images"] = images_info["filenames"]
                task_ratings[iteration_key]["vectors_file"] = images_info["vectors_file"]
                task_ratings[iteration_key].update(images_info.get("generation", {}))
        
            # Speichere die aktualisierten Benutzerdaten
            save_task_ratings(uuid, task_id, task_ratings)
            
            return jsonify({
                "status": "success",
                "taskId": task_id,
                "images": images_info["filenames"],
                "iteration": highest_iteration
            })
        else:
            app.logger.error(f"Error generating images for task {task_id}, iteration {highest_iteration}")
            return jsonify({
                "status": "error",
                "message": f"Error when generating images for task {task_id}, iteration {highest_iteration} – {error}",
                "index": [], # test
                "rating": [],
                "images": "",
                "vectors_file": ""
            })

@app.route("/api/task/mark_satisfied", methods=["POST"]) 
def mark_task_satisfied():
    """Mark a task as satisfied, recording the iteration and imageIndex at which the user confirmed satisfaction.

    Body: { uuid: str, taskId: int, iteration: int, imageIndex: int, duration?: number, decisionTime?: number }
    """
    data = request.get_json() or {}
    uuid = data.get("uuid")
    task_id = data.get("taskId")
    iteration = data.get("iteration")
    image_index = data.get("imageIndex")
    duration = data.get("duration")  # Total task duration in ms
    decision_time = data.get("decisionTime")  # Decision time in ms

    if uuid is None or task_id is None or iteration is None or image_index is None:
        return jsonify({"status": "error", "message": "uuid, taskId, iteration, imageIndex are required"}), 200

    task_ratings = load_task_ratings(uuid, task_id)
    task_ratings["_satisfied"] = True
    task_ratings["_satisfied_info"] = {
        "iteration": int(iteration),
        "imageIndex": int(image_index)
    }
    
    # Add decision time to _satisfied_info if provided
    if decision_time is not None:
        task_ratings["_satisfied_info"]["decisionTime"] = decision_time
    
    # Save duration in the task.json
    if duration is not None:
        task_ratings["duration"] = duration

    # Trim current iteration images to the currently shown image (provided imageIndex)
    try:
        it_key = f"it{int(iteration)}"
        user_dir = get_user_data_dir(uuid, task_id)
        images_dir = os.path.join(user_dir, "images")
        if it_key in task_ratings and "images" in task_ratings[it_key]:
            images_list = task_ratings[it_key]["images"]
            # Use the currently visible image index as cutoff
            keep_upto = int(image_index)
            keep_upto = min(keep_upto, len(images_list) - 1) if images_list else -1
            # Delete on-disk images beyond satisfaction index
            for idx in range((keep_upto + 1) if keep_upto >= 0 else 0, len(images_list)):
                fname = images_list[idx]
                fpath = os.path.join(images_dir, fname)
                try:
                    if os.path.exists(fpath):
                        os.remove(fpath)
                except Exception:
                    pass
            # Trim list in metadata
            task_ratings[it_key]["images"] = images_list[: (keep_upto + 1) if keep_upto >= 0 else 0]

        # Also trim vectors file array for that iteration if present
        try:
            all_vectors = load_task_vectors(uuid, task_id)
            if it_key in all_vectors and keep_upto >= 0:
                vecs = all_vectors[it_key]
                if hasattr(vecs, "__len__") and len(vecs) > (keep_upto + 1):
                    all_vectors[it_key] = vecs[: (keep_upto + 1)]
                    save_task_vectors(uuid, task_id, all_vectors)
        except Exception:
            pass
    except Exception:
        pass

    save_task_ratings(uuid, task_id, task_ratings)

    return jsonify({
        "status": "success",
        "message": "Task marked as satisfied",
        "taskId": task_id,
        "iteration": iteration,
        "imageIndex": image_index
    })

@app.route("/api/save_text", methods=["POST"])
def save_text():
    try:
        data = request.json
        print(f"Received save-text request: {data}")
        
        uuid = data.get("uuid")
        task_id = data.get("taskId")
        text = data.get("text")
        
        if not uuid or not task_id or not text:
            return jsonify({"error": "Missing uuid, taskId or text"}), 400

        # Create directory for this UUID
        user_dir = get_user_data_dir(uuid)  # Pass UUID parameter
        print(f"User directory: {user_dir}")
        
        # Save file
        filename = f"task{task_id}.txt"
        filepath = os.path.join(user_dir, filename)

        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(text)
            
        return jsonify({
            "status": "success", 
            "message": "Text saved successfully"
        })
        
    except Exception as e:
        app.logger.error(f"Error saving text: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({"error": f"Failed to save text: {str(e)}"}), 500

@app.route("/api/gen-server/status", methods=["GET", "POST"])
@admin.login_required
def generate_server_status():
    '''
    Get the status of the generation server
    This endpoint is used to check the status of the generation server.

    Returns
    -------
    flask.Response
        A JSON response containing the status of the generation server. "status" can be "success" or "error". If "error", the "message" key will contain the error details.
    '''
    try:
        response = requests.get(f"{GEN_SERVER_URL}")
        if response.status_code == 200:
            return jsonify(response.json())
        else:
            return jsonify({"status": "error", "message": "Failed to fetch status from generation server"}), 200
    except requests.RequestException as e:
        return jsonify({"status": "error", "message": str(e)}), 200

@app.route("/api/gen-server/load_model", methods=["GET", "POST"])
def load_generation_model():
    '''
    Check whether the generation server is ready and load the model if needed.
    The landing page calls this until the model is ready.

    Returns
    -------
    flask.Response
        A JSON response. "status" is "success" when the model is ready, "loading" while it is being loaded, or "error" with the details in "message", e.g. if the generation server is offline.
    '''
    model_path = latent_manipulation_interface.model_path
    try:
        info = requests.get(GEN_SERVER_URL, timeout=3).json()
        if info.get("model_path") == model_path:
            return jsonify({"status": "success", "message": "Model is ready"})
        try:
            # Short timeout to keep the workers free, the generation server continues to load the model
            response = requests.post(f"{GEN_SERVER_URL}/load_model", json={"model_path": model_path}, timeout=3)
            return jsonify(response.json())
        except requests.ReadTimeout:
            return jsonify({"status": "loading", "message": "Model is being loaded"})
    except requests.RequestException as e:
        return jsonify({"status": "error", "message": str(e)}), 200

@app.route("/api/gen-server/unload_model", methods=["GET", "POST"])
@admin.login_required
def unload_generation_model():
    '''
    Trigger the model unloading on the generation server
    This endpoint is used to unload the model from the generation server.

    Returns
    -------
    flask.Response
        A JSON response containing the status of the model unloading process. "status" can be "success" or "error". If "error", the "message" key will contain the error details.
    '''
    try:
        response = requests.post(f"{GEN_SERVER_URL}/unload_model")
        if response.status_code == 200:
            return jsonify(response.json())
        else:
            return jsonify({"status": "error", "message": "Failed to unload model on generation server"}), 200
    except requests.RequestException as e:
        return jsonify({"status": "error", "message": str(e)}), 200

@app.route("/api/gen-server/generate", methods=["GET", "POST"])
@admin.login_required
def generate():
    '''
    Trigger the model unloading on the generation server
    This endpoint is used to unload the model from the generation server.

    Returns
    -------
    flask.Response
        A JSON response containing the status of the model unloading process. "status" can be "success" or "error". If "error", the "message" key will contain the error details.
    '''
    try:
        response = requests.post(f"{GEN_SERVER_URL}/generate",
                    json={'latent_vector': np.random.randn(1, 20).tolist()},
                    timeout=30)
        if response.status_code == 200:
            return jsonify(response.json())
        else:
            return jsonify({"status": "error", "message": "Failed to unload model on generation server", "details": response.json()}), response.status_code
    except requests.RequestException as e:
        return jsonify({"status": "error", "message": str(e)}), 500
@app.route("/api/skip_task", methods=["POST", "OPTIONS"])
def skip_task():
    """Skips a task and adds a discontinued flag"""
    # CORS preflight request
    if request.method == "OPTIONS":
        response = app.make_default_options_response()
        response.headers.add('Access-Control-Allow-Headers', 'Content-Type')
        return response
    
    try:
        data = request.json
        uuid = data.get('uuid')
        task_id = data.get('taskId')
        duration = data.get('duration')
      

        if not uuid or task_id is None:
            response = jsonify({"status": "error", "message": "Invalid input: uuid and taskId are required"})
            response.headers.add('Access-Control-Allow-Origin', '*')
            return response, 400

        # Use proper UUID folder path
        user_data_dir = get_user_data_dir(uuid)
        json_path = os.path.join(user_data_dir, f'task{task_id}.json')

        if os.path.exists(json_path):
            with open(json_path, 'r') as f:
                task_data = json.load(f)
        else:
            response = jsonify({"status": "error", "message": f"Task {task_id} not found"})
            response.headers.add('Access-Control-Allow-Origin', '*')
            return response, 404
        
        # discontinued flag to json when skip
        task_data["problematic_task_file"] = "discontinued"
        
        # Save duration 
        if duration is not None:
            task_data["duration"] = duration

        with open(json_path, 'w') as f:
            json.dump(task_data, f, indent=2)

        response = jsonify({"status": "success", "message": f"Task {task_id} marked as discontinued"})
        response.headers.add('Access-Control-Allow-Origin', '*')
        return response

    except Exception as e:
        app.logger.error(f"Error in skip_task: {str(e)}")  # Add logging
        response = jsonify({"status": "error", "message": f"Error skipping task: {e}"})
        response.headers.add('Access-Control-Allow-Origin', '*')
        return response, 500

@app.route('/api/duration/set', methods=['POST'])
def save_task_duration():
    """ 
    Save the duration of a task.

    Returns
    -------
    flask.Response
        A JSON response containing the status of the duration saving process. "status" can be "success" or "error". If "error", the "message" key will contain the error details.
    """
    try:  
        data = request.json
        uuid = data.get('uuid', -1)
        task_id = data.get('taskId', -1)
        duration = data.get('duration', -1)

        if uuid == -1 or task_id == -1 or duration == -1:
            return jsonify({"status": "error", "message": "Invalid input required values: uuid, taskId, duration"}), 200

        # Use proper UUID folder path like the skip_task function
        user_data_dir = get_user_data_dir(uuid)
        json_path = os.path.join(user_data_dir, f'task{task_id}.json')

        if os.path.exists(json_path):
            with open(json_path, 'r') as f:
                task_data = json.load(f)
        else:
            return jsonify({"status": "error", "message": f"Task {task_id} not found"}), 200
        
        # Add duration to json
        task_data["duration"] = duration
        
        with open(json_path, 'w') as f:
            json.dump(task_data, f, indent=2)

        return jsonify({"status": "success", "message": f"Duration of {duration}s for task {task_id} saved"})

    except Exception as e:
        return jsonify({"status": "error", "message": f"Error saving timer duration: {e}"}), 500
    
# # Download Task-Data as Zip when delete button was hit
# @app.route('/api/download_task_data', methods=['GET'])
# def download_task_data():
#     try:
#         # Task-Data-Verzeichnis in eine ZIP-Datei packen
#         import shutil
#         import tempfile
#         from datetime import datetime
        
#         # Temporäre ZIP-Datei erstellen mit Zeitstempel
#         timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
#         zip_filename = f"task_data_backup_{timestamp}.zip"
#         zip_filepath = os.path.join(tempfile.gettempdir(), zip_filename)
        
#         # Task-Data-Verzeichnis komprimieren
#         task_data_dir = os.path.join(os.getcwd(), 'task-data')
#         shutil.make_archive(zip_filepath[:-4], 'zip', task_data_dir)
        
#         # ZIP-Datei zum Download anbieten
#         return send_file(
#             zip_filepath, 
#             mimetype='application/zip',
#             as_attachment=True, 
#             download_name=zip_filename
#         )
#     except Exception as e:
#         return jsonify({"status": "error", "message": str(e)}), 500

if __name__ == "__main__":
    app.run(port=5000, debug=True)