import numpy as np
from PIL import Image
import os
import random
import requests
import base64
from io import BytesIO
from utils import ensure_directories, load_task_vectors, save_task_vectors, get_current_task_id
import re

def generate_new_images_for_iteration_from_gen_server(task_id, iteration, num_images=4):

    images_dir = ensure_directories()
    print(f"Bildverzeichnis: {images_dir}")
    
    new_vectors = []
    filenames = []
    model_loaded = False
    
    print("Lade model")
    # Server erreichbar?
    gen_server_url = 'http://jupyter.medien.ifi.lmu.de:50010'
    resp_check = requests.get(gen_server_url, timeout=5)
    print(f"Server-Status: {resp_check.status_code}")
    
    # Lade Model
    resp_load = requests.get(f'{gen_server_url}/load_model', timeout=15)
    resp_load.raise_for_status()
    result_load = resp_load.json()
    
    
    if result_load.get("status") != "success":
        print(f"Warnung: Modell konnte nicht geladen werden: {result_load.get('message', 'Unbekannter Fehler')}")
        
    else:

        model_name = result_load.get('model_name', 'Nicht verfügbar')
        model_path = result_load.get('model_path', 'Nicht verfügbar')

        try:
            resp_info = requests.get(f'{gen_server_url}/model_info', timeout=10)
            if resp_info.status_code == 200:
                info_result = resp_info.json()
                actual_path = info_result.get('model_path', 'UNKNOWN')
                actual_name = info_result.get('model_name', 'UNKNOWN')
            else:
                print(f" Model Info Endpoint nicht verfügbar: {resp_info.status_code}")
        except Exception as e:
            print(f"Fehler beim Abrufen der Model-Info: {str(e)}")
        
        print(f"Verwendetes Model: {model_path if model_path != 'Nicht verfügbar' else model_name}")
        model_loaded = True
        
        z_send = None
        
        if iteration > 0:
            try:
                print(f"Debug: Starte Bayesian Optimization für task {task_id} (Typ: {type(task_id)}), Iteration {iteration}")
                if isinstance(task_id, str):
                    task_id = int(task_id)
                   
                import bo
                z_optimized_list = bo.optimize(task_id) 
                print(f"Optimierte Vektoren erfolgreich generiert für task {task_id}, Iteration {iteration}")
                
                if z_optimized_list:
                    print(f"Debug: Typ der optimierten Vektoren: {type(z_optimized_list)}")
                    print(f"Debug: Anzahl der optimierten Vektoren: {len(z_optimized_list)}")
                    if len(z_optimized_list) > 0:
                        print(f"Debug: Form des ersten optimierten Vektors: {z_optimized_list[0].shape if hasattr(z_optimized_list[0], 'shape') else 'keine Form'}")
                
                # Überprüfe, ob genügend Vektoren generiert wurden   if not z_optimized_list or len(z_optimized_list) < num_images:
                    print(f"Warnung: Nicht genügend optimierte Vektoren erhalten (Erwartet: {num_images}, Erhalten: {len(z_optimized_list) if z_optimized_list else 0})")
                    # Ergänze fehlende Vektoren
                    additional_vectors = [np.random.randn(1, 512) for _ in range(num_images - (len(z_optimized_list) if z_optimized_list else 0))]
                    z_optimized_list = (z_optimized_list or []) + additional_vectors
                    print(f"Ergänzt mit {len(additional_vectors)} zufälligen Vektoren")
                    
            except Exception as e:
                print(f"Fehler bei der Bayesschen Optimierung: {str(e)}")
                print("Verwende zufällige Vektoren als Fallback")
                # Fallback: Generiere 4 zufällige Vektoren
                z_optimized_list = [np.random.randn(1, 512) for _ in range(num_images)]
        
        for i in range(num_images):
            try:
                print(f"Generiere Bild {i+1} von {num_images}")
                
                if iteration > 0:
                    z_send = z_optimized_list[i].tolist()
                else:
                    # Zufälliger 512 dimensionaler Vektor 
                    z_send = np.random.randn(1, 512).tolist()
                  

                # Gen-Server -> sende Vektor
                print(f"Sende Anfrage an {gen_server_url}/generate...")
                resp_gen = requests.post(
                    f'{gen_server_url}/generate',
                    json={'latent_vector': z_send},
                    timeout=30  # Timeout für Bildgenerierung
                )
                resp_gen.raise_for_status()
                result_gen = resp_gen.json()
                print(f"Antwort erhalten: {result_gen.get('status', 'unbekannt')}")

                # Überprüfe, ob die Antwort erfolgreich war
                if result_gen.get("status") != "success":
                    raise Exception(f"Gen-Server-Fehler: {result_gen.get('message', 'Unbekannter Fehler')}")
                
                if "image" not in result_gen:
                    raise Exception("Keine Bilddaten in der Antwort")
                
                # decodierung des zurückgegebenen Bildes in png
                print("Dekodiere Bild aus Base64...")
                encoded = result_gen["image"].split(",", 1)[1]
                image_data = base64.b64decode(encoded)
                image = Image.open(BytesIO(image_data))
                
                # Größe des Bildes überprüfen
                print(f"Bild erfolgreich dekodiert! Größe: {image.width}x{image.height}")
                
                filename = f"task{task_id}_it{iteration}_img{i}.png"
                filepath = os.path.join(images_dir, filename)
                print(f"Speichere Bild unter {filepath}...")
                image.save(filepath)
                
                # Prüfen, ob die Datei tatsächl
                #ich existiert und wie groß sie ist
                if os.path.exists(filepath):
                    file_size = os.path.getsize(filepath)
                    print(f"Bild erfolgreich gespeichert: {filepath} (Größe: {file_size} Bytes)")
                    # Den Dateipfad vom Server-Root aus angeben für das Frontend
                    filenames.append(filename)
                else:
                    print(f"FEHLER: Bild konnte nicht gespeichert werden: {filepath}")
                    raise Exception(f"Fehler beim Speichern der Bilddatei: {filepath}")
            except requests.exceptions.Timeout:
                return {'error': 'Generation server timed out'}
            except requests.exceptions.HTTPError as errh:
                return {'error': f'HTTP error from generator: {str(errh)}'}
            except requests.exceptions.ConnectionError as errc:
                return {'error': f'Connection error: {str(errc)}'}
            except ValueError:
                return {'error': 'Invalid JSON response from generator'}        
            except Exception as e:
                print(f"Fehler bei Bild {i+1}: {str(e)}")
                # Fallback-Bild erstellen
                color = (255, 0, 0)  # Rot für Fehler
                img = Image.new("RGB", (512, 512), color)
                filename = f"task{task_id}_it{iteration}_img{i}.png"
                filepath = os.path.join(images_dir, filename)
                img.save(filepath)
                print(f"Fallback-Bild erstellt: {filepath}")
                filenames.append(filename)

            # save vecs
            if "latent_vector" in result_gen:
                z_receive = np.array(result_gen["latent_vector"])
            else:
                z_receive = np.array(z_send[0])  
            new_vectors.append(z_receive)
                
   
        # Vektoren für später speichern
        if filenames:  
            all_vectors = load_task_vectors(task_id)
            iteration_key = f"it{iteration}"
            all_vectors[iteration_key] = np.array(new_vectors)
            vectors_filename = save_task_vectors(task_id, all_vectors)

            return {
                "filenames": filenames,
                "vectors": new_vectors,
                "vectors_file": vectors_filename,
                "iteration": iteration,
                "task_id": task_id,
                "error": ""
            }
        else:
            return {
                "filenames": None,
                "vectors": None,
                "vectors_file": None,
                "iteration": iteration,
                "task_id": task_id,
                "error": "Cound not generate any images."
            }
            
def generate_umap():
    gen_server_url = 'http://jupyter.medien.ifi.lmu.de:50010'
    resp_check = requests.get(gen_server_url, timeout=5)
    print(f"Server-Status: {resp_check.status_code}")
    
    resp_load = requests.get(f'{gen_server_url}/load_model', timeout=15)
    resp_load.raise_for_status()
    result_load = resp_load.json()
    if result_load.get("status") != "success":
        raise Exception(f"Gen-Server-Fehler: {result_load.get('message', 'Unbekannter Fehler')}")
    print("Modell erfolgreich geladen.")

    # UMAP-Visualisierung anfordern
    resp_umap = requests.get(f'{gen_server_url}/umap', timeout=15)
    resp_umap.raise_for_status()
    result_umap = resp_umap.json()
    if result_umap.get("status") != "success":
        raise Exception(f"Gen-Server-Fehler: {result_umap.get('message', 'Unbekannter Fehler')}")
    print("UMAP-Visualisierung erfolgreich generiert.") 
    
def gen_rand_img_save_vectors_npy(num_images=200):
    """
    Generiert eine Anzahl von zufälligen Bildern und speichert sowohl die Bilder
    als auch die dazugehörigen Vektoren in festgelegten Verzeichnissen.
    
    Args:
        num_images: Anzahl zu generierender Bilder (Standard: 200)
    
    Returns:
        dict: Dictionary mit Dateinamen und Vektorpfad
    """
    
    save_here_images = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'new_img_inits')
    save_here_vectors = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'new_vec_inits')
    
    if not os.path.exists(save_here_images):
        os.makedirs(save_here_images)
        print(f"Verzeichnis erstellt: {save_here_images}")
        
    if not os.path.exists(save_here_vectors):
        os.makedirs(save_here_vectors)
        print(f"Verzeichnis erstellt: {save_here_vectors}")
    
    filenames = []
    all_vectors = []
    
    print(f"Starte Generierung von {num_images} zufälligen Bildern...")
    
 
    gen_server_url = 'http://jupyter.medien.ifi.lmu.de:50010'
    try:
        resp_check = requests.get(gen_server_url, timeout=5)
        print(f"Server-Status: {resp_check.status_code}")
        
        # load model
        resp_load = requests.get(f'{gen_server_url}/load_model', timeout=15)
        resp_load.raise_for_status()
        result_load = resp_load.json()
        
        if result_load.get("status") != "success":
            print(f"Warnung: Modell konnte nicht geladen werden: {result_load.get('message', 'Unbekannter Fehler')}")
        else:
            print("Modell erfolgreich geladen")
    except Exception as e:
        print(f"Fehler beim Verbinden mit Gen-Server: {str(e)}")
        return {"error": str(e)}

    for i in range(num_images):
        try:
            print(f"Generiere zufälliges Bild {i+1} von {num_images}")
           
            z_vector = np.random.randn(1, 512)
            z_send = z_vector.tolist()
            
            #send vecs to server
            resp_gen = requests.post(
                f'{gen_server_url}/generate',
                json={'latent_vector': z_send},
                timeout=30 
            )
            resp_gen.raise_for_status()
            result_gen = resp_gen.json()
            
            if result_gen.get("status") != "success":
                raise Exception(f"Gen-Server-Fehler: {result_gen.get('message', 'Unbekannter Fehler')}")
            
            if "image" not in result_gen:
                raise Exception("Keine Bilddaten in der Antwort")
            
            # decode img
            encoded = result_gen["image"].split(",", 1)[1]
            image_data = base64.b64decode(encoded)
            image = Image.open(BytesIO(image_data))
            
            task_id = get_current_task_id() 
            #save img
            
            filename = f"{i}_img_vec_{i}.png"
            filepath = os.path.join(save_here_images, filename)
            image.save(filepath)
            print(f"Bild gespeichert: {filepath}")
            
            # save vec
            all_vectors.append(z_vector)
            filenames.append(filename)
        except Exception as e:
            print(f"Fehler bei Bild {i+1}: {str(e)}")
    
    # save all vecs as np
    if all_vectors:
        vectors_array = np.vstack(all_vectors) 
        vectors_file = os.path.join(save_here_vectors, f"random_vectors_{num_images}.npy")
        np.save(vectors_file, vectors_array)
        print(f"Vektoren gespeichert in: {vectors_file}")
    
    return {
        "filenames": filenames,
        "vector_file": vectors_file if all_vectors else None,
        "num_images_generated": len(filenames),
        "path_images": save_here_images,
        "path_vectors": save_here_vectors
    }


def copy_folder_change_filename(src_folder, dest_folder, overwrite=False):
    import shutil
    import re

    if not os.path.isdir(src_folder):
        print(f"Quellordner nicht gefunden: {src_folder}")
        return []

    os.makedirs(dest_folder, exist_ok=True)

    results = []
    for fname in sorted(os.listdir(src_folder)):
        src_path = os.path.join(src_folder, fname)
        if not os.path.isfile(src_path):
            continue

        match = re.search(r'(\d+)', fname)
        if not match:
            print(f"Übersprungen (keine Zahl gefunden): {fname}")
            continue

        new_filename = f"{match.group(1)}.png"
        dest_path = os.path.join(dest_folder, new_filename)

        if os.path.exists(dest_path) and not overwrite:
            print(f"Übersprungen (bereits vorhanden): {new_filename}")
            continue

        try:
            shutil.copy2(src_path, dest_path)
            print(f"{fname} -> {new_filename}")
            results.append((fname, new_filename))
        except Exception as e:
            print(f"Fehler bei {fname}: {e}")

    return results



if __name__ == "__main__":
    #generate_new_images_for_iteration_from_gen_server(1, 1, 4)
    #gen_rand_img_save_vectors_npy(12) #initial image generation
    base_dir = os.path.dirname(os.path.abspath(__file__))
    src = os.path.join(base_dir, "new_img_inits")
    dst = os.path.join(base_dir, "new_img_inits_copied")
    res = copy_folder_change_filename(src, dst, overwrite=True)
    print(f"Kopiert: {len(res)} Dateien")
    