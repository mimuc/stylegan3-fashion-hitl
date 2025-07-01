import json 
import os
import numpy as np
import re


'''Utility functions for managing user data and ratings in a Flask server application.
This module provides functions to handle user ratings, load and save user data, and manage user directories.
'''

def get_user_data_dir():
    '''Returns the directory where user data is stored.
    If the directory does not exist, it will be created.

    Returns:
        str: The path to the user data directory.
    '''
    server_dir = os.path.dirname(os.path.abspath(__file__))
    user_data_dir = os.path.join(server_dir, "user-data")
    
    # Create user-data directory if it doesn't exist
    if not os.path.exists(user_data_dir):
        os.makedirs(user_data_dir)
    
    return user_data_dir


# gibt directory zurück in Form userX.json
def get_user_ratings_file(user_id):
  
    USER_RATINGS_PREFIX = 'user'
    USER_RATINGS_SUFFIX = '.json'
    
    server_dir = get_user_data_dir()
    return os.path.join(server_dir, f"{USER_RATINGS_PREFIX}{user_id}{USER_RATINGS_SUFFIX}")

#  Laden der Bewertungen, für userX
def load_user_ratings(user_id):
    ratings_file = get_user_ratings_file(user_id)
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
                print(f"Fehler beim Laden der JSON-Datei für User {user_id}, erstelle neue Struktur")
                return {}
    else:
        print(f"Datei {ratings_file} existiert nicht, erstelle neue")
        # Datei mit Grundstruktur
        data = {}
        with open(ratings_file, 'w') as f:
            # Leere Struktur als json geschrieben mit zwei Einrückungen für bessere Lesbarkeit
            json.dump(data, f, indent=2)
        return data

# Speicher Bewertungen für UserX
def save_user_ratings(user_id, ratings):
    ratings_file = get_user_ratings_file(user_id)
    with open(ratings_file, 'w') as f:
        json.dump(ratings, f, indent=2)
        

def get_current_user_id():
    server_dir = get_user_data_dir()

    # Alle JSON-Dateien im Verzeichnis finden
    json_files = [f for f in os.listdir(server_dir) if f.endswith('.json')]

    # Regulärer Ausdruck, um Dateien im Format "userX.json" zu finden und X zu extrahieren
    user_ids = []
    pattern = re.compile(r'user(\d+)\.json')

    for filename in json_files:
        match = pattern.match(filename)
        if match:
            user_id = int(match.group(1))
            user_ids.append(user_id)
            
    return max(user_ids) if user_ids else 0


def get_vectors_and_ratings(userID):
    # acces user data dir
    server_dir = get_user_data_dir()
    #suche user data 
    json_path = os.path.join(server_dir, f"user{userID}.json")
    if not os.path.exists(json_path):
        raise FileNotFoundError(f"Benutzerdatei nicht gefunden: {json_path}")
    
    with open(json_path,'r') as f:
        #user data = json inhalt
        user_data = json.load(f)
        
    iterations = [int(key.replace("it", "")) for key in user_data.keys() 
                  if key.startswith("it")]
    max_iteration = max(iterations) if iterations else 0
    iteration_key=f"it{max_iteration}"
    if iteration_key not in user_data:
        raise ValueError(f"No data for {max_iteration} found.")
    
    ratings = user_data[iteration_key].get("rating", [])

    iteration_key = f"it{user_data.get('current_iteration', 0)}"
    vectors_filename = user_data.get("vectors_file", f"user{userID}_vectors.npz")
    vectors_dir = os.path.join(get_user_data_dir(), "vectors")
    vectors_path = os.path.join(vectors_dir, vectors_filename)

    if os.path.exists(vectors_path):
        npz_data = np.load(vectors_path, allow_pickle=True)
        if iteration_key in npz_data:
            vectors = npz_data[iteration_key]
        else:
            raise ValueError(f"Keine Vektoren für Iteration {iteration_key} in der Datei gefunden.")
    else:
        raise ValueError(f"Vektordatei {vectors_filename} nicht gefunden.")
        
    result = {
        "rating": ratings,
        "vectors": vectors,
        "current_iteration": max_iteration
    }
    
    return result
    
    
# def model_fake_data():
       
#     #to test optimization until server runs
#     ratings=[20,40,79,80]
    
#     latent_vector_1 = np.random.rand(512)
#     latent_vector_2 = np.random.rand(512)
#     latent_vector_3 = np.random.rand(512)
#     latent_vector_4 = np.random.rand(512)

#     latent_vectors = np.array([
#         latent_vector_1,
#         latent_vector_2,
#         latent_vector_3,
#         latent_vector_4
#     ])
    
#     values_for_optimization = {ratings[i]:latent_vectors[i] for i in range(len(ratings))}
#     return values_for_optimization