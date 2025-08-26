import numpy as np
from PIL import Image
import os
import random
import requests
import base64
from io import BytesIO
from utils import ensure_directories, load_task_vectors, save_task_vectors, get_current_task_id
import re
import bo
import bo1

import logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

gen_server_url = 'http://jupyter.medien.ifi.lmu.de:50010' 
model_path = "models/00040-network-snapshot-010000.pkl" 
z_dim = 20  # This depends on the model specified in model_path

def generate_new_images_for_iteration_from_gen_server(uuid, task_id, iteration, num_images=4):
    global model_path
    global z_dim
    
    images_dir = ensure_directories(uuid)
    filenames = []

    logging.info("Load model")
    resp_load = requests.post(f'{gen_server_url}/load_model', json={"model_path": model_path, "z_dim": z_dim}, timeout=15)
    resp_load.raise_for_status()
    result_load = resp_load.json()
    
    
    if result_load.get("status") != "success":
        logging.warning(f"Warning: Model could not be loaded: {result_load}")
        return {
            "success": "error",
            "message": result_load.get("message", "Unknown error loading model"),
            "filenames": None,
            "vectors": None,
            "vectors_file": None,
            "iteration": iteration,
            "task_id": task_id
        }
    
    logging.info(f"Model loading was successful: {result_load}")
    model_name = result_load.get('model_name')
    model_path = result_load.get('model_path')

    z_optimized_list = []
    if iteration == 0:
        for i in range(num_images):
            z_optimized_list.append(np.random.randn(1, z_dim))
    else:
        logging.info(f"Debug: Starte Bayesian Optimization für task {task_id} (Typ: {type(task_id)}), Iteration {iteration}")
        
        z_optimized_list = bo1.optimize(uuid, task_id, z_dim=z_dim, num_return=num_images, decay_rate=0.7)
        logging.info(f"Optimierte Vektoren erfolgreich generiert für task {task_id}, Iteration {iteration}")

        if len(z_optimized_list) != num_images:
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

    return_vectors_from_server = []
    for i in range(num_images):
        filename = f"task{task_id}_it{iteration}_img{i}.png"
        try:
            logging.info(f"Generating image {filename}")

            z_send = z_optimized_list[i].tolist()
            
            # Gen-Server -> sende Vektor
            print(f"Send genrerate request to {gen_server_url}/generate...")
            resp_gen = requests.post(
                f'{gen_server_url}/generate',
                json={'latent_vector': z_send},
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
                
                filepath = os.path.join(images_dir, filename)
                image.save(filepath)

                # Check if image really exists and is saved correctly
                if os.path.exists(filepath):
                    file_size = os.path.getsize(filepath)
                    filenames.append(filename)
                else:
                    print(f"Error while saving image: {filepath}")
                    raise Exception(f"Error while saving image: {filepath}")
        except requests.exceptions.Timeout:
            return {'error': 'Generation server timed out'}
        except requests.exceptions.HTTPError as errh:
            return {'error': f'HTTP error from generator: {str(errh)}'}
        except requests.exceptions.ConnectionError as errc:
            return {'error': f'Connection error: {str(errc)}'}
        except ValueError:
            return {'error': 'Invalid JSON response from generator'}        
        except Exception as e:
            print(f"Error while generating image {i+1}: {str(e)}")
            color = (255, 0, 0)
            img = Image.new("RGB", (20, 20), color)
            filepath = os.path.join(images_dir, filename)
            img.save(filepath)
            filenames.append(filename)

        # save vecs
        z_receive = np.array(result_gen["latent_vector"])
        return_vectors_from_server.append(z_receive)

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
        "iteration": iteration,
        "task_id": task_id
    }
    

# PLEASE DO NOT DELETE!
def generate_initial_images_batch(num_images=13):
    """
    Generate initial imgs
    """
    global model_path, z_dim, gen_server_url
    
    # Erstelle Ordner
    img_dir = "./new_img_inits"
    vec_dir = "./new_vec_inits"
    os.makedirs(img_dir, exist_ok=True)
    os.makedirs(vec_dir, exist_ok=True)
    
    # Lade Modell
    requests.post(f'{gen_server_url}/load_model', 
                  json={"model_path": model_path, "z_dim": z_dim})
    
    # Generiere Bilder
    for i in range(num_images):
            # Zufälliger Vektor
            z_random = np.random.randn(1, z_dim).tolist()
            
            # Generiere Bild
            resp = requests.post(f'{gen_server_url}/generate',
                               json={'latent_vector': z_random})
            result = resp.json()
            
            # Speichere Bild
            encoded = result["image"].split(",", 1)[1]
            image_data = base64.b64decode(encoded)
            image = Image.open(BytesIO(image_data))
            image.save(f"{img_dir}/{i}_img_vec_{i}.png")
            
            # Speichere Vektor
            z_received = np.array(result["latent_vector"])
            np.save(f"{vec_dir}/{i}_img_vec_{i}.npy", z_received)
            

#generate_initial_images_batch(13)  # Generate 12 initial images