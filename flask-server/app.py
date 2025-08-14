import os
import requests
import json
import glob
import numpy as np
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
from flask_socketio import SocketIO, emit
import uuid

import latent_manipulation_interface
# import eeg_ratings

from utils import get_task_ratings_file, load_task_ratings, save_task_ratings, get_task_data_dir, ensure_directories

app = Flask(__name__)

CORS(app, resources={r"/*": {"origins": "*", "methods": ["GET", "POST", "OPTIONS"], "allow_headers": ["Content-Type"]}})

# Dateien
task_RATINGS_PREFIX = 'task'
task_RATINGS_SUFFIX = '.json'
IMAGES_DIR = latent_manipulation_interface.ensure_directories()

GEN_SERVER_URL = "http://jupyter.medien.ifi.lmu.de:50010"

@app.route('/api/')
def index():
    return jsonify({
        "message": "Welcome to the API server.",
        "status": "running"
    })

@app.route('/api/uuid', methods = ['GET', 'POST'])
def get_uuid():
    """
    Endpoint to retrieve the UUID of the server.
    """
    try:
        new_uuid = uuid.uuid4()
        counter = 0
        while (len(glob.glob(f'./task-data/{new_uuid}*')) > 0):
            new_uuid = uuid.uuid4()
            counter = counter +1
            if counter > 1000:
                break

        if counter > 1000:
            return jsonify({"error": "Could not generate a unique UUID after 1000 attempts"}), 500
        else:
            os.makedirs(f'./task-data/{new_uuid}', exist_ok=True)
            return jsonify({ "uuid": new_uuid }), 200
    except Exception as e:
        return jsonify({"error": f"An error occurred: {str(e)}"}), 500

@app.route('/api/members', methods=['GET'])
def get_members():
    memberCount = len(glob.glob(f'{get_task_data_dir()}/*.json'))
    return jsonify({
        "message": "Member count retrieved successfully.",
        "memberCount": memberCount
    })
    

# Endpoint - neuer Task
@app.route("/api/create_task", methods=["POST"])
def create_task():
    server_dir = get_task_data_dir()
    print(f"task file directory: {server_dir}")
    all_task_files = [f for f in os.listdir(server_dir) if f.startswith(task_RATINGS_PREFIX) and f.endswith(task_RATINGS_SUFFIX)]
    print(f"Vorhandene Dateien: {all_task_files}")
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
        # Wenn kein Nutzer, starte mit 1
        task_id = 1
    
    #Debug neue Nutzer ID
    print(f"Erstelle neue task-ID: {task_id}")
    
    # Neue leere Datei
    ratings_file = get_task_ratings_file(task_id)
    print(f"Ratings-Datei-Pfad: {ratings_file}")
    
  
   # Generiere Bilder 

    initial_images_info = latent_manipulation_interface.generate_new_images_for_iteration_from_gen_server(task_id, 0)
    print(initial_images_info)
    
    # Initialize Dictionary (iteration 0) 
    with open(ratings_file, 'w') as f:
        initial_data = {
            "it0": {
                "index": [],
                "rating": [],
                "decision_time": [],
                # Initial images and vector file
                "images": initial_images_info["filenames"],
                "vectors_file": initial_images_info["vectors_file"]
            }
        }
        json.dump(initial_data, f, indent=2)
    print(f"Neue Datei erstellt: {ratings_file} mit Iteration 0 für Benutzer {task_id}")
    
    return jsonify({
        "taskId": task_id, 
        "images": [] #Leer, weil die ersten Bilder aus dem Frontend kommen aktuell
    })
    
@app.route("/api/ratings", methods=["POST"])
def ratings():
    new_rating = request.json
    task_id = new_rating.get("taskId", 1)
    iteration = new_rating.get("iteration", 0)
    image_index = new_rating.get("imageIndex", 0)
    rating_value = convert_rating(new_rating.get("rating", 0))
    force_iteration = new_rating.get("forceIteration", None)
    # Optional decision time in milliseconds sent by client
    decision_time_ms = new_rating.get("decision_time_ms", None)
    
    # Wenn forceIteration gesetzt ist, verwenden wir diesen Wert statt des mitgesendeten iteration-Werts
    if force_iteration is not None:
        iteration = force_iteration
   
    task_ratings = load_task_ratings(task_id)
    iteration_key = f"it{iteration}"

    if iteration_key not in task_ratings:
        task_ratings[iteration_key] = {"index": [], "rating": [], "images": [], "vectors_file": None, "decision_time": []}

    indices = task_ratings[iteration_key]["index"]
    ratings = task_ratings[iteration_key]["rating"]
    images = task_ratings[iteration_key].get("images", [])
    vectors_file = task_ratings[iteration_key].get("vectors_file", None)
    decision_times = task_ratings[iteration_key].get("decision_time", [])

    # Überprüfen, ob die Bilder für diese Iteration existieren
    images_missing = False
    if images:
        server_dir = get_task_data_dir()
        images_dir = os.path.join(server_dir, "images")
        for img_filename in images:
            img_path = os.path.join(images_dir, img_filename)
            if not os.path.exists(img_path):
                print(f"Bild fehlt: {img_path}")
                images_missing = True
                break
    else:
        # Keine Bilder in den Daten gefunden
        images_missing = True
    
    # Falls Bilder fehlen, neu generieren
    if images_missing:
        print(f"Fehlende Bilder für task {task_id}, Iteration {iteration} erkannt. Generiere neu...")
        try:
            images_info = latent_manipulation_interface.generate_new_images_for_iteration_from_gen_server(task_id, iteration)
            if images_info and "filenames" in images_info and images_info["filenames"]:
                task_ratings[iteration_key]["images"] = images_info["filenames"]
                task_ratings[iteration_key]["vectors_file"] = images_info["vectors_file"]
                images = images_info["filenames"]
                print(f"Bilder erfolgreich neu generiert für task {task_id}, Iteration {iteration}")
            else:
                print(f"Fehler: Bilder konnten nicht neu generiert werden für task {task_id}, Iteration {iteration}")
        except Exception as e:
            print(f"Fehler bei Neugeneration der Bilder: {str(e)}")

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

    # Nur neue Iteration starten, wenn man sich gerade in der höchsten Iteration befindet
    if iteration == max_iteration and len(indices) >= 4:
        next_iteration = iteration + 1
        next_iteration_key = f"it{next_iteration}"

        if next_iteration_key not in task_ratings:
            print(f"4 Bewertungen erreicht in Iteration {iteration} – starte Iteration {next_iteration}")
            new_images_info = latent_manipulation_interface.generate_new_images_for_iteration_from_gen_server(task_id, next_iteration)

            task_ratings[next_iteration_key] = {
                "index": [],
                "rating": [],
                "decision_time": [],
                "images": new_images_info["filenames"],
                "vectors_file": new_images_info["vectors_file"]
            }

            response_data.update({
                "newIteration": next_iteration,
                "newImagesAvailable": True,
                "images": new_images_info["filenames"]
            })
    
    # Prüfen, ob zur höchsten Iteration navigiert werden soll
    # (wenn aktuelle Iteration nicht die höchste ist und gerade 4 Bewertungen erreicht wurden)
    if iteration < max_iteration and len(indices) >= 4 and previous_ratings_count < 4:
        go_highest_iteration = True
    
    # Navigations-Antwort hinzufügen, wenn nötig
    if iteration < max_iteration:
        if go_highest_iteration:
            response_data.update({
                "navigateToHighest": True,
                "highestIteration": max_iteration
            })
            print(f"Navigation zur höchsten Iteration {max_iteration} nach 4 Bewertungen in niedrigerer Iteration {iteration}")
        else:
            print(f"Bleibe in Iteration {iteration}, bisher {len(indices)} von 4 Bewertungen")

    # Speichern
    # Persist possibly updated decision_time
    task_ratings[iteration_key]["decision_time"] = decision_times
    save_task_ratings(task_id, task_ratings)
   
    print(f"Bewertung für task {task_id}, Iteration {iteration} gespeichert.")
    return jsonify(response_data)


@app.route('/api/initials/randomize', methods=['POST'])
def randomize_initial_images():
    """Shuffle and rename initial images in client/public/initial_images to 1.png..12.png.
    Uses a two-phase rename to avoid name collisions.
    """
    try:
        base_dir = os.path.dirname(os.path.abspath(__file__))
        #public directory for initial images randomization
        public_dir = os.path.abspath(os.path.join(base_dir, '..', 'client', 'public', 'initial_images'))
        if not os.path.isdir(public_dir):
            return jsonify({"error": f"initial_images directory not found: {public_dir}"}), 404

        # Get all  files, sort them to ensure consistent order before shuffle
        files = [f for f in os.listdir(public_dir) if f.lower().endswith('.png') and not f.startswith('.tmp')]
        files.sort()
        
        # Limit to exactly 12 images (1.png through 12.png)
        if len(files) > 12:
            files = files[:12]  # Take first 12 files
        elif len(files) < 12:
            print(f"Warning: Only {len(files)} images found, expected 12")
        
        import random, uuid as _uuid
        random.shuffle(files)

        # temp rename all files to avoid conflicts
        temp_names = []
        for f in files:
            src = os.path.join(public_dir, f)
            tmp = os.path.join(public_dir, f".tmp.{_uuid.uuid4().hex}.png")
            os.rename(src, tmp)
            temp_names.append(tmp)

        # rename to final sequential names 1.png..12.png
        for i, tmp in enumerate(temp_names, start=1):
            dst = os.path.join(public_dir, f"{i}.png")
            os.rename(tmp, dst)

        print(f"Successfully randomized {len(temp_names)} initial images in {public_dir}")
        return jsonify({"status": "ok", "count": len(temp_names), "dir": public_dir, "final_names": [f"{i}.png" for i in range(1, len(temp_names) + 1)]})
    except Exception as e:
        print(f"Error randomizing initial images: {str(e)}")
        return jsonify({"error": str(e)}), 500

def convert_rating(value):
    """Helper function for safe conversion"""
    if value in ("NaN", None):
        return None
    try:
        # Convert first to float then to int to handle decimal values correctly
        float_val = float(value)
        return int(float_val)
    except (ValueError, TypeError):
        return None


# Endpoint der Bewertungen, für best. Benutzer
@app.route("/api/ratings/<int:task_id>", methods=["GET"])
def get_task_ratings(task_id):
    task_ratings = load_task_ratings(task_id)
    return jsonify(task_ratings)

#Lösche alles 
@app.route("/api/delete_all_taskIDs", methods=["POST", "OPTIONS"])
def deletetaskIDs():
    # CORS preflight request
    if request.method == "OPTIONS":
        response = app.make_default_options_response()
        response.headers.add('Access-Control-Allow-Headers', 'Content-Type')
        return response
    
    try:
        # Server-Verzeichnis ermitteln
        server_dir = get_task_data_dir()
        print(f"Server-Verzeichnis für Löschvorgang: {server_dir}")
        
        # Zählen, wie viele Dateien gelöscht werden
        deleted_count = 0
        deleted_files = []
        
        # 1. Lösche alle Benutzerdaten-JSON-Dateien
        all_task_files = [f for f in os.listdir(server_dir) 
                         if f.startswith(task_RATINGS_PREFIX) and f.endswith(task_RATINGS_SUFFIX)]
        
        print(f"Gefundene Benutzerdateien zum Löschen: {all_task_files}")
        
        # Alle Benutzerdateien löschen
        for file in all_task_files:
            file_path = os.path.join(server_dir, file)
            try:
                os.remove(file_path)
                deleted_count += 1
                deleted_files.append(file)
                print(f"Gelöschte Datei: {file}")
            except Exception as e:
                print(f"Fehler beim Löschen von {file}: {str(e)}")
        
        # 2. Lösche alle Bilddateien
        images_dir = os.path.join(server_dir, "images")
        if os.path.exists(images_dir):
            images_file = [f for f in os.listdir(images_dir) 
                          if f.startswith(task_RATINGS_PREFIX) and f.endswith('.png')]
            
            for file in images_file:
                file_path = os.path.join(images_dir, file)
                try:
                    os.remove(file_path)
                    deleted_count += 1
                    deleted_files.append(file)
                    print(f"Gelöschte Bilddatei: {file}")
                except Exception as e:
                    print(f"Fehler beim Löschen von {file}: {str(e)}")
        
        # 3. Lösche alle Vektordateien
        vectors_dir = os.path.join(server_dir, "vectors")
        if os.path.exists(vectors_dir):
            vector_files = [f for f in os.listdir(vectors_dir) 
                           if f.startswith(task_RATINGS_PREFIX) and "_vectors.npy" in f]
            
            for file in vector_files:
                file_path = os.path.join(vectors_dir, file)
                try:
                    os.remove(file_path)
                    deleted_count += 1
                    deleted_files.append(file)
                    print(f"Gelöschte Vektordatei: {file}")
                except Exception as e:
                    print(f"Fehler beim Löschen von {file}: {str(e)}")
        
        # Erfolg melden
        response = jsonify({
            "success": True,
            "message": f"{deleted_count} Dateien wurden gelöscht",
            "deletedFiles": deleted_files
        })
        
        # Explizite CORS-Header setzen
        response.headers.add('Access-Control-Allow-Origin', '*')
        return response
    
    except Exception as e:
        print(f"Fehler beim Löschen der Dateien: {str(e)}")
        response = jsonify({
            "success": False,
            "message": f"Fehler beim Löschen der Dateien: {str(e)}"
        }), 500
        
        # Auch bei Fehlern CORS-Header setzen
        response.headers.add('Access-Control-Allow-Origin', '*')
        return response

@app.route("/api/ratings", methods=["GET"])
def get_all_ratings():
    # Alle Benutzer-Dateien
    server_dir = get_task_data_dir()
    all_task_files = [f for f in os.listdir(server_dir) if f.startswith(task_RATINGS_PREFIX) and f.endswith(task_RATINGS_SUFFIX)]
    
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
        "taskIds": task_ids,
        "taskCount": len(task_ids),
        "files": all_task_files
    }
    
    return jsonify(summary)

# Bilder aus images abrufen, später nicht mehr gebraucht
@app.route("/api/images/<path:filename>")
def get_image(filename):
    server_dir = get_task_data_dir()
    return send_from_directory(os.path.join(server_dir, "images"), filename)

# Abrufen verfügbarer Bilder für bestimmte Iteration eines tasksX
@app.route("/api/task_images/<int:task_id>/<int:iteration>", methods=["GET"])
def get_task_iteration_images(task_id, iteration):
    task_ratings = load_task_ratings(task_id)
    iteration_key = f"it{iteration}"
    
    # Fall 1: Die Iteration existiert nicht oder hat keine Bilder
    if iteration_key not in task_ratings or "images" not in task_ratings[iteration_key] or not task_ratings[iteration_key]["images"]:
        print(f"Keine Bilder für task {task_id}, Iteration {iteration} vorhanden. Generiere neue...")
        try:
            images_info = latent_manipulation_interface.generate_new_images_for_iteration_from_gen_server(task_id, iteration)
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
                save_task_ratings(task_id, task_ratings)
                
                print(f"Bilder erfolgreich neu generiert für task {task_id}, Iteration {iteration}")
                return jsonify({
                    "images": images_info["filenames"],
                    "taskId": task_id,
                    "iteration": iteration,
                    "regenerated": True,
                    "message": "Bilder wurden für diese Iteration neu generiert"
                })
            else:
                print(f"Fehler: Bilder konnten nicht neu generiert werden für task {task_id}, Iteration {iteration}")
                return jsonify({
                    "error": f"Fehler bei Generierung der Bilder für task {task_id}, Iteration {iteration}"
                }), 500
        except Exception as e:
            print(f"Fehler bei Generierung der Bilder: {str(e)}")
            return jsonify({
                "error": f"Fehler bei Generierung der Bilder für task {task_id}, Iteration {iteration}: {str(e)}"
            }), 500
    
    # Fall 2: Die Iteration existiert und hat Bilder, aber wir müssen prüfen, ob sie fehlen
    images = task_ratings[iteration_key]["images"]
    
    # Überprüfen, ob die Bilder tatsächlich existieren
    images_missing = False
    server_dir = get_task_data_dir()
    images_dir = os.path.join(server_dir, "images")
    
    for img_filename in images:
        img_path = os.path.join(images_dir, img_filename)
        if not os.path.exists(img_path):
            print(f"Bild fehlt: {img_path}")
            images_missing = True
            break
            
    # Falls Bilder fehlen, neu generieren
    if images_missing:
        print(f"Fehlende Bilder für task {task_id}, Iteration {iteration} erkannt. Generiere neu...")
        try:
            images_info = latent_manipulation_interface.generate_new_images_for_iteration_from_gen_server(task_id, iteration)
            if images_info and "filenames" in images_info and images_info["filenames"]:
                task_ratings[iteration_key]["images"] = images_info["filenames"]
                task_ratings[iteration_key]["vectors_file"] = images_info["vectors_file"]
                save_task_ratings(task_id, task_ratings)
                print(f"Bilder erfolgreich neu generiert für task {task_id}, Iteration {iteration}")
                
                return jsonify({
                    "images": images_info["filenames"],
                    "taskId": task_id,
                    "iteration": iteration,
                    "regenerated": True
                })
            else:
                print(f"Fehler: Bilder konnten nicht neu generiert werden für task {task_id}, Iteration {iteration}")
        except Exception as e:
            print(f"Fehler bei Neugeneration der Bilder: {str(e)}")
            return jsonify({
                "error": f"Fehler bei Neugeneration der Bilder für task {task_id}, Iteration {iteration}: {str(e)}"
            }), 500
    
    # Wenn keine Bilder fehlen oder neu generiert werden mussten
    return jsonify({
        "images": images,
        "taskId": task_id,
        "iteration": iteration
    })

# Endpunkt für initiale Bilder beim Start
@app.route("/api/get_initial_images/<int:task_id>", methods=["GET"])
def get_initial_images(task_id):
    # Lade die Benutzerdaten
    task_ratings = load_task_ratings(task_id)
    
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
            "taskId": task_id,
            "images": task_ratings[iteration_key]["images"],
            "iteration": highest_iteration
        })
    else:
        # Wenn keine Bilder vorhanden sind, neue generieren
        print(f"Keine Bilder für Benutzer {task_id}, Iteration {highest_iteration} gefunden. Generiere neue Bilder...")
        
        ####### HIER auch
        #  Bilder vom Generierungsserver 
        images_info = None
        error = ""
        try:
            print("Versuche, Bilder vom Generierungsserver zu generieren...")
            images_info = latent_manipulation_interface.generate_new_images_for_iteration_from_gen_server(task_id, highest_iteration)
        except Exception as e:
            error = str(e)
            print(f"Error when generating images for task {task_id}, iteration {highest_iteration}: {error}")
            
       
        if images_info != None:
            # Sicherstellen, dass die Iteration in den Benutzerdaten existiert
            if iteration_key not in task_ratings:
                task_ratings[iteration_key] = {
                    "index": [], # test
                    "rating": [],
                    "images": images_info["filenames"],
                    "vectors_file": images_info["vectors_file"],
                    "error": ""
                }
            else:
                task_ratings[iteration_key]["images"] = images_info["filenames"]
                task_ratings[iteration_key]["vectors_file"] = images_info["vectors_file"]
        
            # Speichere die aktualisierten Benutzerdaten
            save_task_ratings(task_id, task_ratings)
            
            return jsonify({
                "taskId": task_id,
                "images": images_info["filenames"],
                "iteration": highest_iteration
            })
        else:
            print(f"Error generating images for task {task_id}, iteration {highest_iteration}")
            return jsonify({
                "index": [], # test
                "rating": [],
                "images": "",
                "vectors_file": "",
                "error": f"Error when generating images for task {task_id}, iteration {highest_iteration} – {error}"
            })

@app.route("/api/gen-server/status", methods=["GET", "POST"])
def generate_server_status():
    '''
    Get the status of the generation server
    This endpoint is used to check the status of the generation server.
    '''
    try:
        response = requests.get(f"{GEN_SERVER_URL}")
        if response.status_code == 200:
            return jsonify(response.json())
        else:
            return jsonify({"error": "Failed to fetch status from generation server"}), response.status_code
    except requests.RequestException as e:
        return jsonify({"error": str(e)}), 500

@app.route("/api/gen-server/load_model", methods=["GET", "POST"])
def load_generation_model():
    '''
    Trigger the model loading on the generation server
    This endpoint is used to load the model on the generation server.
    '''
    try:
        response = requests.post(f"{GEN_SERVER_URL}/load_model")
        if response.status_code == 200:
            return jsonify(response.json())
        else:
            return jsonify({"error": "Failed to load model on generation server"}), response.status_code
    except requests.RequestException as e:
        return jsonify({"error": str(e)}), 500

@app.route("/api/gen-server/unload_model", methods=["GET", "POST"])
def unload_generation_model():
    '''
    Trigger the model unloading on the generation server
    This endpoint is used to unload the model from the generation server.
    '''
    try:
        response = requests.post(f"{GEN_SERVER_URL}/unload_model")
        if response.status_code == 200:
            return jsonify(response.json())
        else:
            return jsonify({"error": "Failed to unload model on generation server"}), response.status_code
    except requests.RequestException as e:
        return jsonify({"error": str(e)}), 500

@app.route("/api/gen-server/generate", methods=["GET", "POST"])
def generate():
    '''
    Trigger the model unloading on the generation server
    This endpoint is used to unload the model from the generation server.
    '''
    try:
        response = requests.post(f"{GEN_SERVER_URL}/generate",
                    json={'latent_vector': np.random.randn(1, 20).tolist()},
                    timeout=30)
        if response.status_code == 200:
            return jsonify(response.json())
        else:
            return jsonify({"error": "Failed to unload model on generation server", "message": response.json()}), response.status_code
    except requests.RequestException as e:
        return jsonify({"error": str(e)}), 500
    
@app.route('/api/save_duration/<int:task_id>', methods=['POST'])
def save_task_duration(task_id):
    try:
        data = request.json
        duration = data.get('duration', 0)


        json_path = os.path.join(os.path.dirname(__file__), 'task-data', f'task{task_id}.json')


        if os.path.exists(json_path):
            with open(json_path, 'r') as f:
                task_data = json.load(f)
        else:
            return jsonify({"error": f"Task {task_id} nicht gefunden"}), 404
        
        # Add duration to json 
        task_data["duration"] = duration
        
        with open(json_path, 'w') as f:
            json.dump(task_data, f, indent=2)
            
        return jsonify({"success": True, "message": f"Dauer {duration}s für Task {task_id} gespeichert"})
    
    except Exception as e:
        print(f"Fehler beim Speichern der Timer-Dauer: {e}")
        return jsonify({"error": str(e)}), 500

# Download Task-Data as Zip when delete button was hit
@app.route('/api/download_task_data', methods=['GET'])
def download_task_data():
    try:
        # Task-Data-Verzeichnis in eine ZIP-Datei packen
        import shutil
        import tempfile
        from datetime import datetime
        
        # Temporäre ZIP-Datei erstellen mit Zeitstempel
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        zip_filename = f"task_data_backup_{timestamp}.zip"
        zip_filepath = os.path.join(tempfile.gettempdir(), zip_filename)
        
        # Task-Data-Verzeichnis komprimieren
        task_data_dir = os.path.join(os.getcwd(), 'task-data')
        shutil.make_archive(zip_filepath[:-4], 'zip', task_data_dir)
        
        # ZIP-Datei zum Download anbieten
        return send_file(
            zip_filepath, 
            mimetype='application/zip',
            as_attachment=True, 
            download_name=zip_filename
        )
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

if __name__ == "__main__":
    app.run(port=5000, debug=True)