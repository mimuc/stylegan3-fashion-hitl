import json 
import os
import numpy as np
import re



def get_current_user_id():
    server_dir = os.path.dirname(os.path.abspath(__file__))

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

    # Wenn keine Benutzerdateien gefunden wurden, geben Sie None zurück
      
      
def get_vectors_and_ratings(user_id):
    server_dir = os.path.dirname(os.path.abspath(__file__))
    json_path= os.path.join(server_dir, f"user{user_id}.json")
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
    
    data_this_iteration = user_data[iteration_key]
    
    vectors_filename=data_this_iteration.get("vectors_file")
    vectors_path = os.path.join(server_dir, "vectors", vectors_filename)
    vectors = np.load(vectors_path, allow_pickle=True)if os.path.exists(vectors_path) else None
    
    
    result = {
        "ratings": user_data.get("rating", []),
        "vectors": vectors,
        "current_iteration": max_iteration
    }
    
    return result
    
    