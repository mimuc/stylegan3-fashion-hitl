import json 
import shutil
import os
import glob
import re

import numpy as np
import pandas


'''Utility functions for managing task data and ratings in a Flask server application.
This module provides functions to handle task ratings, load and save task data, and manage task directories.
'''

def randomize_target_images(uuid, user_data_dir=None):
    
    dir_target_images="img_targets"

    if user_data_dir is None:
        user_data_dir = get_user_data_dir(uuid)
    randomized_csv_path = os.path.join(user_data_dir, "randomized.csv")
    if os.path.exists(randomized_csv_path) == True:
        return
    else:
        lst = []
        server_dir = os.path.dirname(os.path.abspath(__file__))
        for img_path in glob.glob(os.path.join(server_dir, dir_target_images, "*.png")):
            img_name = os.path.basename(img_path)
            lst.append(img_name)

        dfImages = pandas.DataFrame(lst, columns=["original"])
        dfImages = dfImages.sample(frac=1, replace=False, ignore_index=True) #.reset_index(drop=True)
        dfImages["Index"] = list(range(len(dfImages)))
        dfImages["FileName"] = dfImages["Index"].apply(lambda x: f"task{x}_target.png")
        dfImages.to_csv(randomized_csv_path, index=False)

        for i, e in dfImages.iterrows():
            src = os.path.join(server_dir, dir_target_images, e["original"])
            dst = os.path.join(user_data_dir, "images", e["FileName"])
            if not os.path.exists(dst):
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                shutil.copy(src, dst)

def ensure_directories(uuid, user_data_dir=None):
    """
    Ensures that the necessary directories exist for a user's task data.

    Parameters
    ----------
    uuid : str
        The UUID of the user.

    Returns
    -------
    str
        The path to the user data directory.
    """
    if user_data_dir is None:
        user_data_dir = get_user_data_dir(uuid)
    images_dir = os.path.join(user_data_dir, "images")
    os.makedirs(images_dir, exist_ok=True)
    vectors_dir = os.path.join(user_data_dir, "vectors")
    os.makedirs(vectors_dir, exist_ok=True)

    randomize_target_images(uuid, user_data_dir=user_data_dir)

    return images_dir

#  vorhandene Vektoren 
def load_task_vectors(uuid, task_id):
    user_data_dir = get_user_data_dir(uuid)
    
    vectors_filename = f"task{task_id}_vectors.npy"
    vectors_filepath = os.path.join(user_data_dir, "vectors", vectors_filename)
    
  
    if os.path.exists(vectors_filepath):
       
        vectors_data = np.load(vectors_filepath, allow_pickle=True).item()
        return vectors_data
       
    else:
       
        return {}

def save_task_vectors(uuid, task_id, vectors_data):
    # Verwende task-data/vectors statt flask-server/vectors
    user_data_dir = get_user_data_dir(uuid)
    vectors_dir = os.path.join(user_data_dir, "vectors")
    os.makedirs(vectors_dir, exist_ok=True)
    
    vectors_filename = f"task{task_id}_vectors.npy"
    vectors_filepath = os.path.join(vectors_dir, vectors_filename)
    
    np.save(vectors_filepath, vectors_data)
    return vectors_filename


## both app.py and bayes.py
def get_task_data_dir():
    """
    Returns the directory where task data is stored.
    If the directory does not exist, it will be created.

    Returns
    -------
        str: The path to the task data directory.
    """
    server_dir = os.path.dirname(os.path.abspath(__file__))
    task_data_dir = os.path.join(server_dir, "task-data")
    
    if not os.path.exists(task_data_dir):
        os.makedirs(task_data_dir)
    
    return task_data_dir

def get_user_data_dir(uuid):
    """
    Returns the directory where user data is stored for a specific user.
    If the directory does not exist, it will be created.

    Parameters
    ----------
        uuid : str
            The UUID of the user.

    Returns
    -------
        str: The path to the user data directory.
    """
    task_data_dir = get_task_data_dir()
    user_data_dir = os.path.join(task_data_dir, uuid)

    ensure_directories(uuid, user_data_dir)
    return user_data_dir

def get_task_ratings_file(uuid, task_id):
    """
    Returns the path to the task ratings JSON file for a specific user and task.

    Parameters
    ----------
    uuid : str
        The UUID of the user.
    task_id : int
        The ID of the task.

    Returns
    -------
    str
        The path to the task ratings JSON file.
    """
    task_RATINGS_PREFIX = 'task'
    task_RATINGS_SUFFIX = '.json'

    user_data_dir = get_user_data_dir(uuid)
    return os.path.join(user_data_dir, f"{task_RATINGS_PREFIX}{task_id}{task_RATINGS_SUFFIX}")

def load_task_ratings(uuid, task_id):
    """
    Loads the task ratings from a JSON file for a task and user via uuid

    Parameters
    ----------
    uuid : str
        The UUID of the user.
    task_id : int
        The ID of the task.

    Returns
    -------
    dict
        The task ratings data.
    """
    ratings_file = get_task_ratings_file(uuid, task_id)
    if os.path.exists(ratings_file):
        with open(ratings_file, 'r') as f:
            try:
                #lese
                data = json.load(f)
                
                #  nicht? dann erstelle Leeres
                if not data:
                    data = {}
                # gebe Daten zurück
                return data
            except json.JSONDecodeError:
                print(f"Fehler beim Laden der JSON-Datei für task {task_id}, erstelle neue Struktur")
                return {}
    else:
        print(f"Datei {ratings_file} existiert nicht, erstelle neue")
        # Datei mit Grundstruktur
        data = {}
        with open(ratings_file, 'w') as f:
            # Leere Struktur als json geschrieben mit zwei Einrückungen für bessere Lesbarkeit
            json.dump(data, f, indent=2)
        return data

# def get_all_vectors_and_ratings(task_id):
#     """Sammelt alle Vektoren und Ratings aus allen Iterationen einer Task."""
#     task_file = os.path.join(get_task_data_dir(), f"task{task_id}.json")
    
#     print(f"[DEBUG] Suche nach Task-Datei: {task_file}")
    
#     if not os.path.exists(task_file):
#         print(f"[DEBUG] Datei existiert nicht: {task_file}")
#         return {}
    
#     with open(task_file, 'r') as f:
#         task_data = json.load(f)
    
#     print(f"[DEBUG] Task-Datei geladen, enthält: {list(task_data.keys())}")
    
#     # Bestimme aktuelle Iteration
#     current_iteration = 0
#     for key in task_data:
#         if key.startswith('it'):
#             try:
#                 iteration_num = int(key[2:])
#                 current_iteration = max(current_iteration, iteration_num)
#             except ValueError:
#                 pass
    
#     print(f"[DEBUG] Aktuelle Iteration: {current_iteration}")
    
#     # Sammle alle Vektoren und Ratings
#     all_vectors = []
#     all_ratings = []
    
#     # Lade Vektoren-Datei (für alle Iterationen gleich)
#     vectors_path = None
#     for i in range(current_iteration + 1):
#         it_key = f'it{i}'
#         if it_key in task_data and 'vectors_file' in task_data[it_key]:
#             vectors_path = os.path.join(get_task_data_dir(), task_data[it_key]['vectors_file'])
#             print(f"[DEBUG] Vektordatei gefunden in {it_key}: {vectors_path}")
#             break
    
#     if vectors_path:
#         print(f"[DEBUG] Versuche Vektordatei zu laden: {vectors_path}")
#         print(f"[DEBUG] Datei existiert: {os.path.exists(vectors_path)}")
    
#     if vectors_path and os.path.exists(vectors_path):
#         try:
#             all_vectors_array = np.load(vectors_path)
#             print(f"[DEBUG] Vektordatei geladen, Shape: {all_vectors_array.shape}")
        
#             # Sammle Ratings aus allen Iterationen
#             for i in range(current_iteration + 1):
#                 it_key = f'it{i}'
#                 if it_key in task_data and 'rating' in task_data[it_key] and 'index' in task_data[it_key]:
#                     ratings = task_data[it_key]['rating']
#                     indices = task_data[it_key]['index']
#                     print(f"[DEBUG] Iteration {it_key}: {len(ratings)} Ratings, {len(indices)} Indices")
                
#                     # Füge Rating und Vektor hinzu
#                     for j, (idx, rating) in enumerate(zip(indices, ratings)):
#                         if rating is not None and rating != "NaN":
#                             try:
#                                 all_ratings.append(rating)
#                                 all_vectors.append(all_vectors_array[idx])
#                                 print(f"[DEBUG] {it_key}: Rating {rating} für Index {idx} hinzugefügt")
#                             except Exception as e:
#                                 print(f"[DEBUG] Fehler bei Vektor {j}, Index {idx}: {str(e)}")
#         except Exception as e:
#             print(f"[DEBUG] Fehler beim Laden der Vektordatei: {str(e)}")
    
#     print(f"[DEBUG] Gesammelt: {len(all_ratings)} Ratings, {len(all_vectors)} Vektoren")
    
#     # Ergebnisse zurückgeben
#     if all_vectors:
#         result = {
#             'current_iteration': current_iteration,
#             'vectors': np.array(all_vectors),
#             'rating': all_ratings
#         }
#     else:
#         result = {
#             'current_iteration': current_iteration,
#         }
    
#     return result

def save_task_ratings(uuid, task_id, ratings):
    """
    Save the rating from the user with user id `uuid` for the task with the task id `task_id`

    Parameters
    ----------
    uuid : str
        The UUID of the user.
    task_id : int
        The ID of the task.
    ratings : list
        The ratings to be saved.
    """
    ratings_file = get_task_ratings_file(uuid, task_id)
    with open(ratings_file, 'w') as f:
        json.dump(ratings, f, indent=2)
        
#bayes.py
def get_current_task_id(uuid):
    user_data_dir = get_user_data_dir(uuid)

    # Alle JSON-Dateien im Verzeichnis finden
    json_files = [f for f in os.listdir(user_data_dir) if f.endswith('.json')]

    # Regulärer Ausdruck, um Dateien im Format "taskX.json" zu finden und X zu extrahieren
    task_ids = []
    pattern = re.compile(r'task(\d+)\.json')

    for filename in json_files:
        match = pattern.match(filename)
        if match:
            task_id = int(match.group(1))
            task_ids.append(task_id)
            
    return max(task_ids) if task_ids else 0


def get_vectors_and_ratings(uuid, taskId):
    # acces task data dir
    user_data_dir = get_user_data_dir(uuid)
    #suche task data 
    json_path = os.path.join(user_data_dir, f"task{taskId}.json")
    print(f"Suche JSON-Datei: {json_path}")
    if not os.path.exists(json_path):
        raise FileNotFoundError(f"Benutzerdatei nicht gefunden: {json_path}")
    
    with open(json_path,'r') as f:
        #task data = json inhalt
        task_data = json.load(f)
        
    iterations = [int(key.replace("it", "")) for key in task_data.keys() 
                  if key.startswith("it")]
    max_iteration = max(iterations) if iterations else 0
    rating_key = f"it{max_iteration}"
    if rating_key not in task_data:
        raise ValueError(f"No data for {max_iteration} found.")
    
    ratings = task_data[rating_key].get("rating", [])
    print(f"Geladene Bewertungen aus {rating_key}: {ratings}")

    # Für die Vektoren verwenden wir die maximale Iteration 
    # (damit Bewertungen und Vektoren der gleichen Iteration entsprechen)
    iteration_key = f"it{max_iteration}"
    vectors_filename = task_data.get("vectors_file", f"task{taskId}_vectors.npy")
    
    # Suche nur im task-data/vectors Verzeichnis
    vectors_dir = os.path.join(get_user_data_dir(uuid), "vectors")
    vectors_path = os.path.join(vectors_dir, vectors_filename)
    print(f"Suche nach Vektordatei: {vectors_path}")
    
    if not os.path.exists(vectors_path):
        raise ValueError(f"Vektordatei {vectors_filename} nicht gefunden in: {vectors_path}")
    
    # Überprüfe die Dateiendung, um die richtige Ladefunktion zu verwenden
    if vectors_path.endswith('.npy'):
        # .npy Datei - ein einzelnes Array oder Dictionary
        loaded_data = np.load(vectors_path, allow_pickle=True)
        print(f"Vektordatei geladen. Typ: {type(loaded_data)}")
        
        # Wenn es ein Dictionary ist (oft bei .npy der Fall wenn item() verwendet wurde)
        if isinstance(loaded_data, np.ndarray) and loaded_data.dtype == np.dtype('O'):
            try:
                # Versuchen, es als Dictionary zu behandeln
                vectors_dict = loaded_data.item()
                print(f"Vektordatei enthält ein Dictionary mit Schlüsseln: {list(vectors_dict.keys())}")
                
                if iteration_key in vectors_dict:
                    print(f"Verwende Vektoren aus Iteration {iteration_key}")
                    vectors = vectors_dict[iteration_key]
                else:
                    # Versuchen, das erste Element zu nehmen, wenn kein passender Schlüssel gefunden wird
                    # Das ist eine Notlösung, wenn die Datenstruktur nicht wie erwartet ist
                    if isinstance(vectors_dict, dict) and len(vectors_dict) > 0:
                        first_key = list(vectors_dict.keys())[0]
                        vectors = vectors_dict[first_key]
                        print(f"Warnung: Iteration {iteration_key} nicht gefunden, verwende {first_key}")
                    else:
                        vectors = loaded_data  # Fallback: Verwende das ganze Array
                        print("Verwende das gesamte Array als Fallback")
            except (ValueError, TypeError) as e:
                # Wenn es kein Dictionary ist, verwende es direkt
                print(f"Fehler beim Verarbeiten des Dictionary: {e}")
                vectors = loaded_data
        else:
            # Wenn es ein einfaches Array ist, verwende es direkt
            print("Vektordatei enthält ein einfaches Array")
            vectors = loaded_data
    else:
        # .npz Datei - mehrere Arrays mit Schlüsseln
        npz_data = np.load(vectors_path, allow_pickle=True)
        if iteration_key in npz_data:
            vectors = npz_data[iteration_key]
        else:
            # Wenn der erwartete Schlüssel nicht existiert, versuche den ersten Schlüssel
            if len(npz_data.files) > 0:
                vectors = npz_data[npz_data.files[0]]
            else:
                raise ValueError(f"Keine Vektoren für Iteration {iteration_key} in der Datei gefunden.")
    
    # Test
    print(f"Bewertungen vor Rückgabe: {ratings}")
    print(f"Typ der Vektoren: {type(vectors)}")
    if hasattr(vectors, 'shape'):
        print(f"Form der Vektoren: {vectors.shape}")
    elif isinstance(vectors, list):
        print(f"Länge der Vektorliste: {len(vectors)}")
    
    # Ratings not empty check
    if not ratings and iteration_key == f"it{max_iteration}" and max_iteration > 0:
        # Load ratings from the previous iteration if available
        prev_iteration = max_iteration - 1
        prev_iteration_key = f"it{prev_iteration}"
        if prev_iteration_key in task_data:
            ratings = task_data[prev_iteration_key].get("rating", [])
            print(f"Keine Bewertungen in {iteration_key} gefunden, verwende stattdessen {prev_iteration_key}: {ratings}")
    
    result = {
        "rating": ratings,
        "vectors": vectors,
        "current_iteration": max_iteration
    }
    
    print(f"Loaded Values: {ratings}")
    print(f"Amount vectors: {len(vectors) if isinstance(vectors, list) or (hasattr(vectors, 'shape') and len(vectors.shape) > 0) else 'nicht zählbar (kein Array)'}")
    
    return result


def collect_last_images_per_task(images_dir):
    """
    Liefert für jeden Task das zuletzt (höchste Iteration, dann höchster Index) erzeugte Bild.
    Rückgabe: Liste von Dateinamen (nach Task-ID aufsteigend sortiert).
    """
    import re, os

    if not os.path.isdir(images_dir):
        raise FileNotFoundError(f"Verzeichnis nicht gefunden: {images_dir}")

    files = [f for f in os.listdir(images_dir)
             if f.lower().endswith(('.png', '.jpg', '.jpeg'))]

    pattern_it = re.compile(r'it(\d+)')
    number_pattern = re.compile(r'(\d+)')

    per_task = {}  # task_id -> (iteration, index, filename)

    for fname in files:
        numbers = number_pattern.findall(fname)
        if not numbers:
            continue

        task_id = int(numbers[0])

        it_match = pattern_it.search(fname)
        if it_match:
            iteration = int(it_match.group(1))
        else:
            iteration = int(numbers[1]) if len(numbers) >= 3 else 0

        img_index = int(numbers[-1]) if len(numbers) >= 2 else 0

        current = per_task.get(task_id)
        if current is None:
            per_task[task_id] = (iteration, img_index, fname)
        else:
            cur_it, cur_idx, _ = current
            if iteration > cur_it or (iteration == cur_it and img_index > cur_idx):
                per_task[task_id] = (iteration, img_index, fname)
            

    # Liste der Dateinamen nach Task-ID sortiert
    names = [data[2] for task_id, data in sorted(per_task.items())]
    print(names)
    return names

images_dir = "./task-data/images"
collect_last_images_per_task(images_dir)