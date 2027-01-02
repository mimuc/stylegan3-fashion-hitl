import json 
import shutil
import os
import glob
import re
import fcntl
from contextlib import contextmanager
from datetime import datetime

import numpy as np
import pandas

import logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

"""
Utility functions for managing task data and ratings in a Flask server application.
This module provides functions to handle task ratings, load and save task data, and manage task directories.
"""

def randomize_target_images(uuid, user_data_dir=None):
    """
    Randomizes the target images for a user by copying them to their user data directory
    with new filenames.

    Parameters
    ----------
    uuid : str
        The UUID of the user.
    user_data_dir : str, optional
        The path to the user data directory. If not provided, it will be determined based on the UUID.

    """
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

def load_task_vectors(uuid, task_id):
    """
    Loads the task vectors from a NumPy file for a specific user, task.

    Parameters
    ----------
    uuid : str
        The UUID of the user.
    task_id : int
        The ID of the task.

    Returns
    -------
    dict
        The task vectors data.
    """
    user_data_dir = get_user_data_dir(uuid, task_id)

    vectors_filename = f"task{task_id}_vectors.npy"
    vectors_filepath = os.path.join(user_data_dir, "vectors", vectors_filename)

    if os.path.exists(vectors_filepath):
        vectors_data = np.load(vectors_filepath, allow_pickle=True).item()
        return vectors_data
    else:
        return {}

def save_task_vectors(uuid, task_id, vectors_data):
    """
    Saves the task vectors to a NumPy file for a specific user and task.

    Parameters
    ----------
    uuid : str
        The UUID of the user.
    task_id : int
        The ID of the task.
    vectors_data : dict
        The task vectors data to save.
    """

    user_data_dir = get_user_data_dir(uuid, task_id)
    vectors_dir = os.path.join(user_data_dir, "vectors")
    os.makedirs(vectors_dir, exist_ok=True)
    
    vectors_filename = f"task{task_id}_vectors.npy"
    vectors_filepath = os.path.join(vectors_dir, vectors_filename)
    
    np.save(vectors_filepath, vectors_data)
    return vectors_filename

@contextmanager
def session_lock(uuid):
    """
    Lets only one request at a time generate images for a user, others wait. Two requests at once would
    overwrite each other's images and vectors. A file lock, because gunicorn runs several processes.
    """
    with open(os.path.join(get_user_data_dir(uuid), "session.lock"), "w") as f:
        fcntl.flock(f, fcntl.LOCK_EX)  # released when the file is closed
        yield

def save_mode(uuid, mode):
    """Saves which page started the session: "study", "rate" or "free"."""
    with open(os.path.join(get_user_data_dir(uuid), "mode.txt"), "w") as f:
        f.write(mode)

def save_study(uuid, content):
    """Saves the study settings that a session of /study started with. "name" is empty for visitors of the website."""
    with open(os.path.join(get_user_data_dir(uuid), "study.json"), "w", encoding="utf-8") as f:
        json.dump(content, f, indent=2, ensure_ascii=False)

def save_start_time(uuid):
    """Saves when the session started."""
    with open(os.path.join(get_user_data_dir(uuid), "started.txt"), "w") as f:
        f.write(datetime.now().astimezone().isoformat(timespec="seconds"))

def save_latent_space(uuid, latent_space):
    """Saves which latent space ("z" or "w") is used for a user."""
    with open(os.path.join(get_user_data_dir(uuid), "latent_space.txt"), "w") as f:
        f.write(latent_space)

def load_latent_space(uuid):
    """Returns the latent space of a user, "z" (as in the user study) if none was saved."""
    path = os.path.join(get_user_data_dir(uuid), "latent_space.txt")
    if not os.path.exists(path):
        return "z"
    with open(path) as f:
        return f.read()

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

def get_user_data_dir(uuid, task_id=None):
    """
    Returns the directory where user data is stored for a specific user.
    If the directory does not exist, it will be created.
    
    For tutorial mode (taskId=0), data is stored in tutorial-uuid/{uuid}/
    For regular mode, data is stored in task-data/{uuid}/

    Parameters
    ----------
    uuid : str
        The UUID of the user.
    task_id : int, optional
        The task ID. If 0, uses tutorial-uuid folder structure.

    Returns
    -------
        str: The path to the user data directory.
    """
    task_data_dir = get_task_data_dir()
    
    # Check if this is tutorial mode (taskId = 0)
    if task_id == 0 or task_id == "0":
        # Use tutorial-uuid folder structure: tutorial-uuid/{uuid}/
        tutorial_base_dir = os.path.join(os.path.dirname(task_data_dir), "tutorial-uuid")
        user_data_dir = os.path.join(tutorial_base_dir, uuid)
    else:
        # Use regular folder structure: task-data/{uuid}/
        user_data_dir = os.path.join(task_data_dir, uuid)

    ensure_directories(uuid, user_data_dir)
    return user_data_dir

def get_user_data_dir_legacy(uuid):
    """
    Legacy version for backwards compatibility where task_id is not available.
    Always uses regular task-data directory.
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

    user_data_dir = get_user_data_dir(uuid, task_id)  # Pass task_id for directory selection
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
                data = json.load(f)
                
                if not data:
                    return {}
                else:
                    return data
            except json.JSONDecodeError:
                logger.error(f"Error decoding JSON from {ratings_file}")
                return {}
    else:
        logger.info(f"File {ratings_file} does not exist, creating new one")
        # Create file with basic structure
        data = {}
        with open(ratings_file, 'w') as f:
            # Write empty structure as json with two indentations for better readability
            json.dump(data, f, indent=2)
        return data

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
        
def get_current_task_id(uuid):
    """
    Get the current task ID for a user.

    Parameters
    ----------
    uuid : str
        The UUID of the user.

    Returns
    -------
    int
        The current task ID for the user.
    """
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
    """
    Get the vectors and ratings for a specific task from one user.

    Parameters
    ----------
    uuid : str
        The UUID of the user.
    taskId : int
        The ID of the task.

    Returns
    -------
    dict
        A dictionary containing the vectors and ratings for the specified task.
    """
    user_data_dir = get_user_data_dir(uuid, taskId)
    
    # Get Task Information
    json_path = os.path.join(user_data_dir, f"task{taskId}.json")
    if not os.path.exists(json_path):
        logger.error(f"task file of user {uuid} not found: {json_path} ")
        return None

    with open(json_path,'r') as f:
        task_data = json.load(f)

    all_iterations = [int(key.replace("it", "")) for key in task_data.keys() if key.startswith("it")]
    all_iterations.sort()
    logger.info(f"Current Iterations for taskId {taskId}: {all_iterations}")

    raw_vectors = load_task_vectors(uuid, taskId)

    all_ratings = []
    all_vectors = []
    for iteration in all_iterations:
        key = f"it{iteration}"
        data = task_data.get(key, None)
        if data is None:
            logger.warning(f"Data found of iteration {iteration} in task {taskId} is None")
            continue

        if key not in raw_vectors:
            logger.warning(f"No raw vector found for iteration {iteration} in task {taskId}")
            continue

        if "rating" in data:
            for i in range(len(data["rating"])):
                v = raw_vectors[key][i]
                all_ratings.append(data["rating"][i])
                all_vectors.append(v)
        else:
            logger.warning(f"No data found for iteration {iteration} in task {taskId} which should exist")

    return {
        "rating": all_ratings,
        "vectors": all_vectors,
        "current_iteration": max(all_iterations)
    }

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