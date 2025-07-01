import os
import requests
import json
import glob
import numpy as np
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
from flask_socketio import SocketIO, emit

import latent_manipulation_interface
# import eeg_ratings

from utils import get_user_ratings_file, load_user_ratings, save_user_ratings, get_user_data_dir

app = Flask(__name__)

CORS(app, resources={r"/*": {"origins": "*", "methods": ["GET", "POST", "OPTIONS"], "allow_headers": ["Content-Type"]}})

# Dateien
USER_RATINGS_PREFIX = 'user'
USER_RATINGS_SUFFIX = '.json'
IMAGES_DIR = latent_manipulation_interface.ensure_directories()

GEN_SERVER_URL = "http://jupyter.medien.ifi.lmu.de:50010"

@app.route('/api/')
def index():
    return jsonify({
        "message": "Welcome to the API server.",
        "status": "running"
    })

@app.route('/api/members', methods=['GET'])
def get_members():
    memberCount = len(glob.glob(f'{get_user_data_dir()}/*.json'))
    return jsonify({
        "message": "Member count retrieved successfully.",
        "memberCount": memberCount
    })


# Endpoint - neuer User
@app.route("/api/create_user", methods=["POST"])
def create_user():
    server_dir = get_user_data_dir()
    print(f"User file directory: {server_dir}")
    all_user_files = [f for f in os.listdir(server_dir) if f.startswith(USER_RATINGS_PREFIX) and f.endswith(USER_RATINGS_SUFFIX)]
    print(f"Vorhandene Dateien: {all_user_files}")
    existing_user_ids = []
    
    # Speichere User IDs in Liste aus Dateinamen
    for file in all_user_files:
        try:
            user_id = int(file.replace(USER_RATINGS_PREFIX, '').replace(USER_RATINGS_SUFFIX, ''))
            existing_user_ids.append(user_id)
        except ValueError:
            pass
        
    #Debug für gefundene User Dateien
    print(f"Vorhandene User-IDs: {existing_user_ids}")
    
  
    if existing_user_ids:
        user_id = max(existing_user_ids) + 1
    else:
        # Wenn kein Nutzer, starte mit 1
        user_id = 1
    
    #Debug neue Nutzer ID
    print(f"Erstelle neue User-ID: {user_id}")
    
    # Neue leere Datei
    ratings_file = get_user_ratings_file(user_id)
    print(f"Ratings-Datei-Pfad: {ratings_file}")
    
  
   # Generiere Bilder 

    initial_images_info = latent_manipulation_interface.generate_new_images_for_iteration_from_gen_server(user_id, 0)
        
    
    # Initialisiere Dictionary (0) 
    with open(ratings_file, 'w') as f:
        initial_data = {
            "it0": {
                "index": [],
                "rating": [],
                #Initial Images und Datei mit Vektoren
                "images": initial_images_info["filenames"],
                "vectors_file": initial_images_info["vectors_file"]
            }
        }
        json.dump(initial_data, f, indent=2)
    print(f"Neue Datei erstellt: {ratings_file} mit Iteration 0 für Benutzer {user_id}")
    
    return jsonify({
        "userId": user_id, 
        "images": [] #Leer, weil die ersten Bilder aus dem Frontend kommen aktuell
    })
    
@app.route("/api/ratings", methods=["POST"])
def ratings():
    # extrahiere Bewertungenung speichere sie
    new_rating = request.json
    
    # Hole Nutzer ID aus json, falls keine standart 1
    user_id = new_rating.get("userId", 1)
    
    # Bewertungen die schon da sind laden
    user_ratings = load_user_ratings(user_id)
    
    # Hole aktuelle Iterationnummer, Index des Bewerteten Bildes,  Bewertungswert
    iteration = new_rating.get("iteration", 0)
    image_index = new_rating.get("imageIndex", 0)
    rating_value = new_rating.get("rating", 0)
    
    # It. nummer als String für JSON
    iteration_key = f"it{iteration}"
    
    #Debug extrahierter Parameter
    print(f"Verarbeite Bewertung für User {user_id}, {iteration_key}, Bild {image_index}, Wert {rating_value}")
    
    #  Bild dieser Iteration bereits bewertet??
    already_rated = False
    if iteration_key in user_ratings and "index" in user_ratings[iteration_key]:
        for i, idx in enumerate(user_ratings[iteration_key]["index"]):
            if idx == image_index:
                already_rated = True
                print(f"Image {image_index} already rated in iteration {iteration} by user {user_id}.")
                break
    
    if already_rated:
        return jsonify({"message": "Image already rated", "already_rated": True, "userId": user_id})
    
    # Falls es noch keine gibt füge Struktur hinzu
    if iteration_key not in user_ratings:
        user_ratings[iteration_key] = {
            "index": [],
            "rating": []
        }
    
    # füge index hinzu
    user_ratings[iteration_key]["index"].append(image_index)
    
    # Konvertiere NaN zu null für JSON-Kompatibilität -> vllt einfach direkt 0?
    if rating_value == "NaN":
        json_rating = None
    else:
        try:
            json_rating = int(rating_value)
        except (ValueError, TypeError):
            json_rating = None
            
    # Bewertung hinzufügen
    user_ratings[iteration_key]["rating"].append(json_rating)
    
    # Falls neue It - zurücksetzen 
    new_images_info = None
    new_iteration_started = False
    
    #schon 4 Bewetungen?
    if len(user_ratings[iteration_key]["index"]) >= 4:
        next_iteration = iteration + 1
        print(f"4 Bewertungen in Iteration {iteration} erreicht - Erstelle Iteration {next_iteration}")
        next_iteration_key = f"it{next_iteration}"
        
        # Generiere Bilder für die nächste Iteration 
        new_images_info = latent_manipulation_interface.generate_new_images_for_iteration_from_gen_server(user_id, next_iteration)
        
        # Neue Iteration + generierten Bilddaten initialisieren
        if next_iteration_key not in user_ratings:
            user_ratings[next_iteration_key] = {
                "index": [],
                "rating": [],
                "images": new_images_info["filenames"],
                "vectors_file": new_images_info["vectors_file"]
            }
        
        new_iteration_started = True
    
    # Speichere Bewertungen nach jeder neuen 
    save_user_ratings(user_id, user_ratings)
    
    print(f"Neue Bewertung in Iteration {iteration} für User {user_id} gespeichert")
    
    # Response mit zusätzlichen Informationen, wenn eine neue Iteration begonnen hat
    response_data = {
        "message": "Bewertung gespeichert", 
        "userId": user_id, 
        "iteration": iteration
    }
    
    if new_iteration_started:
        response_data.update({
            "newIteration": next_iteration,
            "newImagesAvailable": True,
            "images": new_images_info["filenames"]
        })
    
    return jsonify(response_data)

# Endpoint der Bewertungen, für best. Benutzer
@app.route("/api/ratings/<int:user_id>", methods=["GET"])
def get_user_ratings(user_id):
    user_ratings = load_user_ratings(user_id)
    return jsonify(user_ratings)

#Lösche alles 
@app.route("/api/delete_all_userIDs", methods=["POST", "OPTIONS"])
def deleteUserIDs():
    # CORS preflight request
    if request.method == "OPTIONS":
        response = app.make_default_options_response()
        response.headers.add('Access-Control-Allow-Headers', 'Content-Type')
        return response
    
    try:
        # Server-Verzeichnis ermitteln
        server_dir = get_user_data_dir()
        print(f"Server-Verzeichnis für Löschvorgang: {server_dir}")
        
        # Alle JSON-Benutzerdateien finden
        all_user_files = [f for f in os.listdir(server_dir) 
                         if f.startswith(USER_RATINGS_PREFIX) and f.endswith(USER_RATINGS_SUFFIX)]
        
        print(f"Gefundene Benutzerdateien zum Löschen: {all_user_files}")
        
        # Zählen, wie viele Dateien gelöscht werden
        deleted_count = 0
        deleted_files = []
        
        # Alle Benutzerdateien löschen
        for file in all_user_files:
            file_path = os.path.join(server_dir, file)
            try:
                os.remove(file_path)
                deleted_count += 1
                deleted_files.append(file)
                print(f"Gelöschte Datei: {file}")
            except Exception as e:
                print(f"Fehler beim Löschen von {file}: {str(e)}")
        
        # Optional: Auch alle Vektordateien löschen
        vectors_dir = os.path.join(server_dir, "vectors")
        if os.path.exists(vectors_dir):
            vector_files = [f for f in os.listdir(vectors_dir) if f.startswith(USER_RATINGS_PREFIX) and "_vectors.npy" in f]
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
            "message": f"{deleted_count} Benutzerdateien wurden gelöscht",
            "deletedFiles": len(deleted_files),
            "fileNames": deleted_files
        })
        
        # Explizite CORS-Header setzen
        response.headers.add('Access-Control-Allow-Origin', '*')
        return response
    
    except Exception as e:
        print(f"Fehler beim Löschen der Benutzerdateien: {str(e)}")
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
    server_dir = get_user_data_dir()
    all_user_files = [f for f in os.listdir(server_dir) if f.startswith(USER_RATINGS_PREFIX) and f.endswith(USER_RATINGS_SUFFIX)]
    
    # Extrahiere Benutzer-IDs & sortier 
    user_ids = []
    for file in all_user_files:
        try:
            user_id = int(file.replace(USER_RATINGS_PREFIX, '').replace(USER_RATINGS_SUFFIX, ''))
            user_ids.append(user_id)
        except ValueError:
            pass
    
    user_ids.sort()
    
    # Zusammenfassung der Benutzer-Dateien
    summary = {
        "userIds": user_ids,
        "userCount": len(user_ids),
        "files": all_user_files
    }
    
    return jsonify(summary)

# Bilder aus images abrufen, später nicht mehr gebraucht
@app.route("/api/images/<path:filename>")
def get_image(filename):
    server_dir = get_user_data_dir()
    return send_from_directory(os.path.join(server_dir, "images"), filename)

# Abrufen verfügbarer Bilder für bestimmte Iteration eines UsersX
@app.route("/api/user_images/<int:user_id>/<int:iteration>", methods=["GET"])
def get_user_iteration_images(user_id, iteration):
    user_ratings = load_user_ratings(user_id)
    iteration_key = f"it{iteration}"
    
    if iteration_key in user_ratings and "images" in user_ratings[iteration_key]:
        return jsonify({
            "images": user_ratings[iteration_key]["images"],
            "userId": user_id,
            "iteration": iteration
        })
    else:
        return jsonify({
            "error": f"Keine Bilder für Benutzer {user_id}, Iteration {iteration} gefunden"
        }), 404

# Endpunkt für initiale Bilder beim Start
@app.route("/api/get_initial_images/<int:user_id>", methods=["GET"])
def get_initial_images(user_id):
    # Lade die Benutzerdaten
    user_ratings = load_user_ratings(user_id)
    
    # Bestimme die aktuelle Iteration
    highest_iteration = 0
    for key in user_ratings.keys():
        if key.startswith("it"):
            try:
                it_num = int(key[2:])
                highest_iteration = max(highest_iteration, it_num)
            except ValueError:
                continue
    
    iteration_key = f"it{highest_iteration}"
    
    # Prüfen, ob Bilder für die aktuelle Iteration existieren
    if iteration_key in user_ratings and "images" in user_ratings[iteration_key]:
        return jsonify({
            "userId": user_id,
            "images": user_ratings[iteration_key]["images"],
            "iteration": highest_iteration
        })
    else:
        # Wenn keine Bilder vorhanden sind, neue generieren
        print(f"Keine Bilder für Benutzer {user_id}, Iteration {highest_iteration} gefunden. Generiere neue Bilder...")
        
        ####### HIER auch
        #  Bilder vom Generierungsserver 
        images_info = None
        error = ""
        try:
            print("Versuche, Bilder vom Generierungsserver zu generieren...")
            images_info = latent_manipulation_interface.generate_new_images_for_iteration_from_gen_server(user_id, highest_iteration)
        except Exception as e:
            error = str(e)
            print(f"Error when generating images for user {user_id}, iteration {highest_iteration}: {error}")
            
       
        if images_info != None:
            # Sicherstellen, dass die Iteration in den Benutzerdaten existiert
            if iteration_key not in user_ratings:
                user_ratings[iteration_key] = {
                    "index": [], # test
                    "rating": [],
                    "images": images_info["filenames"],
                    "vectors_file": images_info["vectors_file"],
                    "error": ""
                }
            else:
                user_ratings[iteration_key]["images"] = images_info["filenames"]
                user_ratings[iteration_key]["vectors_file"] = images_info["vectors_file"]
        
            # Speichere die aktualisierten Benutzerdaten
            save_user_ratings(user_id, user_ratings)
            
            return jsonify({
                "userId": user_id,
                "images": images_info["filenames"],
                "iteration": highest_iteration
            })
        else:
            print(f"Error generating images for user {user_id}, iteration {highest_iteration}")
            return jsonify({
                "index": [], # test
                "rating": [],
                "images": "",
                "vectors_file": "",
                "error": f"Error when generating images for user {user_id}, iteration {highest_iteration} – {error}"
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
                    json={'latent_vector': np.random.randn(1, 512).tolist()},
                    timeout=30)
        if response.status_code == 200:
            return jsonify(response.json())
        else:
            return jsonify({"error": "Failed to unload model on generation server", "message": response.json()}), response.status_code
    except requests.RequestException as e:
        return jsonify({"error": str(e)}), 500

if __name__ == "__main__":
    app.run(port=5000, debug=True)