import numpy as np
from PIL import Image
import os
import random
import requests
import base64
from io import BytesIO
from utils import ensure_directories, load_task_vectors, save_task_vectors, get_current_task_id, load_task_ratings, load_latent_space
from config import IMAGES_PER_ITERATION, Z_DIM, W_DIM, W_TRUNCATION_PSI
import re
import bo
from version import VERSION, client_version


import logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

gen_server_url = 'http://jupyter.medien.ifi.lmu.de:50010' 
model_path = "models/00040-network-snapshot-010000.pkl" 
z_dim = Z_DIM  # Input latent dimension
w_dim = W_DIM  # Intermediate latent dimension (W-space)

def generate_new_images_for_iteration_from_gen_server(uuid, task_id, iteration, num_images=IMAGES_PER_ITERATION):
    global model_path
    global z_dim
    
    images_dir = ensure_directories(uuid)
    latent_space = load_latent_space(uuid)
    filenames = []

    # Respect satisfaction flag: do not generate if task marked satisfied
    try:
        task_ratings = load_task_ratings(uuid, task_id)
        if task_ratings.get("_satisfied", False):
            return {
                "status": "success",
                "message": "Task marked satisfied; generation skipped",
                "uuid": uuid,
                "filenames": [],
                "vectors": [],
                "vectors_file": None,
                "iteration": iteration,
                "task_id": task_id
            }
    except Exception:
        pass

    logging.info("Load model")
    # Determine the latent dimension based on the working space
    latent_dim = w_dim if latent_space == "w" else z_dim
    resp_load = requests.post(f'{gen_server_url}/load_model', json={
        "model_path": model_path, 
        "z_dim": z_dim,
        "w_dim": w_dim
    }, timeout=15)
    resp_load.raise_for_status()
    result_load = resp_load.json()
    
    
    if result_load.get("status") != "success":
        logging.warning(f"Warning: Model could not be loaded: {result_load}")
        raise RuntimeError(f"Model could not be loaded: {result_load.get('message', 'Unknown error')}")
    
    logging.info(f"Model loading was successful: {result_load}")
    if latent_space == "w" and "w_range" not in result_load:
        raise RuntimeError('w-space needs a gen-server with w-space support; this one would read the vectors as z.')
    model_name = result_load.get('model_name')
    model_path = result_load.get('model_path')

    w_optimized_list = []
    if iteration == 0:
        # Generate initial vectors
        for i in range(num_images):
            # Always start with random Z vectors; for w-space, the gen-server returns the matching W vectors
            w_optimized_list.append(np.random.randn(1, z_dim))
    else:
        logging.info(f"Debug: Starte Bayesian Optimization für task {task_id} (Typ: {type(task_id)}), Iteration {iteration}")

        # Use appropriate dimension for optimization
        opt_dim = w_dim if latent_space == "w" else z_dim
        w_optimized_list = bo.optimize(uuid, task_id, latent_dim=opt_dim, num_return=num_images, decay_rate=0.2,
                                       w_range=result_load["w_range"] if latent_space == "w" else None)
        logging.info(f"Optimierte Vektoren erfolgreich generiert für task {task_id}, Iteration {iteration}")

        if len(w_optimized_list) != num_images:
            logging.error(f"Fehler bei der Bayesschen Optimierung: {str(e)}")
            return {
                "success": "error",
                "message": f"Error while performing Bayesian Optimization {str(e)}",
                "filenames": None,
                "vectors": None,
                "vectors_file": None,
                "iteration": iteration,
                "task_id": task_id
            }

    images = []
    return_vectors_from_server = []
    for i in range(num_images):
        filename = f"task{task_id}_it{iteration}_img{i}.png"
        try:
            logging.info(f"Generating image {filename}")

            # Convert latent vector to list format safely
            latent_vec = w_optimized_list[i]
            if isinstance(latent_vec, np.ndarray):
                latent_send = latent_vec.tolist()
            else:
                latent_send = latent_vec
            
            # Gen-Server -> sende Vektor (W-space oder Z-space)
            print(f"Send generate request to {gen_server_url}/generate...")
            gen_request = {
                'latent_vector': latent_send,
                'latent_space': 'z' if iteration == 0 else latent_space
            }
            if latent_space == "w":
                gen_request['truncation_psi'] = W_TRUNCATION_PSI
            resp_gen = requests.post(
                f'{gen_server_url}/generate',
                json=gen_request,
                timeout=30  # Timeout für Bildgenerierung
            )
            resp_gen.raise_for_status()
            result_gen = resp_gen.json()
            # print(f"Received response from generator: {result_gen}")

            # Überprüfe, ob die Antwort erfolgreich war
            if result_gen.get("status") != "success":
                raise Exception(f"Gen-Server-Fehler: {result_gen.get('message', 'Unbekannter Fehler')}")
            elif "image" not in result_gen:
                raise Exception("Keine Bilddaten in der Antwort")
            else:
                # decodierung des zurückgegebenen Bildes in png
                print("Dekodiere Bild aus Base64...")
                encoded = result_gen["image"].split(",", 1)[1]
                image_data = base64.b64decode(encoded)
                image = Image.open(BytesIO(image_data))
                
                images.append((filename, image))

                if latent_space == "w":
                    return_vectors_from_server.append(np.array(result_gen["w"]))
                elif "latent_vector" in result_gen:
                    return_vectors_from_server.append(np.array(result_gen["latent_vector"]))
                else:
                    # Fallback: use the original sent vector if response doesn't contain it
                    return_vectors_from_server.append(np.array(latent_send))
                    print(f"Warning: No latent_vector in response, using sent vector for {filename}")
        except Exception as e:
            # No placeholder: it would be rated and used for the optimization like a real image
            raise RuntimeError(f"Image {i+1} of {num_images} could not be generated: {e}") from e

    # Save only when all images worked, so that images and vectors always belong together
    for filename, image in images:
        image.save(os.path.join(images_dir, filename))
        filenames.append(filename)

    all_vectors = load_task_vectors(uuid, task_id)
    # Add new Vectors
    iteration_key = f"it{iteration}"
    all_vectors[iteration_key] = np.array(return_vectors_from_server)
    # Save vectors to disk
    vectors_filename = save_task_vectors(uuid, task_id, all_vectors)

    return {
        "status":"success",
        "message": "Images generated successfully.",
        "uuid": uuid,
        "filenames": filenames,
        "vectors": return_vectors_from_server,
        "vectors_file": vectors_filename,
        # Saved with each iteration in the task file
        "generation": {
            "latent_space": latent_space,
            "truncation_psi": W_TRUNCATION_PSI if latent_space == "w" else 1.0,
            "gen_version": result_load.get("gen_version"),
            "server_version": VERSION,
            "client_version": client_version()
        },
        "iteration": iteration,
        "task_id": task_id
    }
    

# PLEASE DO NOT DELETE!
def generate_initial_images_batch(num_images=13):
    """
    Generate initial imgs
    """
    global model_path, z_dim, w_dim, gen_server_url
    
    # Erstelle Ordner
    img_dir = "./new_img_inits"
    vec_dir = "./new_vec_inits"
    os.makedirs(img_dir, exist_ok=True)
    os.makedirs(vec_dir, exist_ok=True)
    
    # Lade Modell
    requests.post(f'{gen_server_url}/load_model', 
                  json={
                      "model_path": model_path, 
                      "z_dim": z_dim,
                      "w_dim": w_dim
                  })
    
    # Generiere Bilder
    for i in range(num_images):
            # Zufälliger Z Vektor
            latent_random = np.random.randn(1, z_dim).tolist()

            # Generiere Bild
            resp = requests.post(f'{gen_server_url}/generate',
                               json={
                                   'latent_vector': latent_random,
                                   'latent_space': 'z'
                               })
            result = resp.json()
            
            # Speichere Bild
            encoded = result["image"].split(",", 1)[1]
            image_data = base64.b64decode(encoded)
            image = Image.open(BytesIO(image_data))
            image.save(f"{img_dir}/{i}_img_vec_{i}.png")
            
            # Speichere Vektor
            latent_received = np.array(result["latent_vector"])
            np.save(f"{vec_dir}/{i}_img_vec_{i}.npy", latent_received)
            

#generate_initial_images_batch(13)  # Generate 12 initial images