import numpy as np
from PIL import Image
import os
import random
import requests
import base64
from io import BytesIO

# Verzeichnis für Bilder 
def ensure_directories():
    from utils import get_user_data_dir
    user_data_dir = get_user_data_dir()
    images_dir = os.path.join(user_data_dir, "images")
    os.makedirs(images_dir, exist_ok=True)
    return images_dir

#  vorhandene Vektoren 
def load_user_vectors(user_id):
    server_dir = os.path.dirname(os.path.abspath(__file__))
    vectors_dir = os.path.join(server_dir, "vectors")
    os.makedirs(vectors_dir, exist_ok=True)
    
    vectors_filename = f"user{user_id}_vectors.npy"
    vectors_filepath = os.path.join(vectors_dir, vectors_filename)
    
  
    if os.path.exists(vectors_filepath):
       
        vectors_data = np.load(vectors_filepath, allow_pickle=True).item()
        return vectors_data
       
    else:
       
        return {}

def save_user_vectors(user_id, vectors_data):
    server_dir = os.path.dirname(os.path.abspath(__file__))
    vectors_dir = os.path.join(server_dir, "vectors")
    os.makedirs(vectors_dir, exist_ok=True)
    
    vectors_filename = f"user{user_id}_vectors.npy"
    vectors_filepath = os.path.join(vectors_dir, vectors_filename)
    
    np.save(vectors_filepath, vectors_data)
    return vectors_filename

def generate_new_images_for_iteration_from_gen_server(user_id, iteration, num_images=4):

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
        print("Modell erfolgreich geladen")
        model_loaded = True

        
        
        for i in range(num_images):
            try:
                print(f"Generiere Bild {i+1} von {num_images}")
                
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
                
                filename = f"user{user_id}_it{iteration}_img{i}.png"
                filepath = os.path.join(images_dir, filename)
                print(f"Speichere Bild unter {filepath}...")
                image.save(filepath)
                
                # Prüfen, ob die Datei tatsächlich existiert und wie groß sie ist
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
                filename = f"user{user_id}_it{iteration}_img{i}.png"
                filepath = os.path.join(images_dir, filename)
                img.save(filepath)
                print(f"Fallback-Bild erstellt: {filepath}")
                filenames.append(filename)

            # Speicherung des zurückgegebenen latenten Vektors
            if "latent_vector" in result_gen:
                z_receive = np.array(result_gen["latent_vector"])
            else:
                z_receive = np.array(z_send[0])  
            new_vectors.append(z_receive)
                
        
        # Vektoren für später speichern
        if filenames:  
            all_vectors = load_user_vectors(user_id)
            iteration_key = f"it{iteration}"
            all_vectors[iteration_key] = np.array(new_vectors)
            vectors_filename = save_user_vectors(user_id, all_vectors)

            return {
                "filenames": filenames,
                "vectors": new_vectors,
                "vectors_file": vectors_filename,
                "iteration": iteration,
                "user_id": user_id,
                "error": ""
            }
        else:
            return {
                "filenames": None,
                "vectors": None,
                "vectors_file": None,
                "iteration": iteration,
                "user_id": user_id,
                "error": "Cound not generate any images."
            }
            
  


def get_vectors_for_iteration(user_id, iteration):
    # Lade alle Vektoren
    all_vectors = load_user_vectors(user_id)
    
    # Erstelle Iterationsschlüssel
    iteration_key = f"it{iteration}"
    
    # Wenn diese Iteration existiert, gebe die Vektoren zurück
    if iteration_key in all_vectors:
        return all_vectors[iteration_key]
    else:
        print(f"Keine Vektoren für Benutzer {user_id}, Iteration {iteration} gefunden.")
        return None

    


######### SPÄTER, WENNS MIT GPU GEHT ###################

# ---- Helper ---- #

# def seed2vec(G, seed):
#   return np.random.RandomState(seed).randn(1, G.z_dim)

# def display_image(image):
#   plt.axis('off')
#   plt.imshow(image)
#   plt.show()

# def generate_image(G, z, truncation_psi):
#     # render imgs
#     Gs_kwargs = {
#         'output_transform': dict(func=tflib.convert_images_to_uint8,
#         nchw_to_nhwc=True),
#         'randomize_noise': False
#     }
#     if truncation_psi is not None:
#         Gs_kwargs['truncation_psi'] = truncation_psi

#     label = np.zeros([1] + G.input_shapes[1][1:])

#     images = G.run(z, label, **G_kwargs)
#     return images[0]

# def get_label(G, device, class_idx):
#   label = torch.zeros([1, G.c_dim], device=device)
#   if G.c_dim != 0:
#       if class_idx is None:
#           ctx.fail('Must specify class label with --class'\
#                    'when using a conditional network')
#       label[:, class_idx] = 1
#   else:
#       if class_idx is not None:
#           print ('warn: --class=lbl ignored when running '\
#             'on an unconditional network')
#   return label

# def generate_image(device, G, z, truncation_psi=1.0,
#                    noise_mode='const', class_idx=None):
#   z = torch.from_numpy(z).to(device)
#   label = get_label(G, device, class_idx)
#   img = G(z, label, truncation_psi=truncation_psi,
#           noise_mode=noise_mode)
#   img = (img.permute(0, 2, 3, 1) * 127.5 + 128)\
#     .clamp(0, 255).to(torch.uint8)
#   return PIL.Image.fromarray(img[0].cpu().numpy(), 'RGB')

# ########### LOAD MODEL & GENERATE IMAGES ###############
# MODEL_PATH = "/home/l/lauf/thesis/Generative_fashion_eeg/model/network-snapshot-005000.pkl"


# print(f'Loading networks from" {MODEL_PATH}"...' )
# device = torch.device('cuda')

# with open(MODEL_PATH, 'rb') as f:
#     G = legacy.load_network_pkl(f)['G_ema']\
#       .requires_grad_(False).to(device)
      
# def load_ratings():
#     try:
#         with open(RATINGS_FILE, 'r') as f:
#             return json.load(f)
#     except (FileNotFoundError, json.JSONDecodeError):
#         return []

# def print_ratings():
#     ratings = load_ratings()
#     if not ratings:
#         print("Keine Bewertungen gefunden.")
#     else:
#         for i, rating in enumerate(ratings):
#             print(f"Bewertung {i+1}: {rating}")


# ############## note book ######

# def seed2vec(G, seed):
#   return np.random.RandomState(seed).randn(1, G.z_dim)

# def display_image(image):
#   plt.axis('off')
#   plt.imshow(image)
#   plt.show()

# def generate_image(G, z, truncation_psi):
#     # render imgs
#     Gs_kwargs = {
#         'output_transform': dict(func=tflib.convert_images_to_uint8,
#         nchw_to_nhwc=True),
#         'randomize_noise': False
#     }
#     if truncation_psi is not None:
#         Gs_kwargs['truncation_psi'] = truncation_psi

#     label = np.zeros([1] + G.input_shapes[1][1:])

#     images = G.run(z, label, **G_kwargs)
#     return images[0]

# def get_label(G, device, class_idx):
#   label = torch.zeros([1, G.c_dim], device=device)
#   if G.c_dim != 0:
#       if class_idx is None:
#           ctx.fail('Must specify class label with --class'\
#                    'when using a conditional network')
#       label[:, class_idx] = 1
#   else:
#       if class_idx is not None:
#           print ('warn: --class=lbl ignored when running '\
#             'on an unconditional network')
#   return label

# def generate_image(device, G, z, truncation_psi=1.0,
#                    noise_mode='const', class_idx=None):
#   z = torch.from_numpy(z).to(device)
#   label = get_label(G, device, class_idx)
#   img = G(z, label, truncation_psi=truncation_psi,
#           noise_mode=noise_mode)
#   img = (img.permute(0, 2, 3, 1) * 127.5 + 128)\
#     .clamp(0, 255).to(torch.uint8)
#   return PIL.Image.fromarray(img[0].cpu().numpy(), 'RGB')

# ########### LOAD MODEL ###############
# MODEL_PATH = "/home/l/lauf/thesis/Generative_fashion_eeg/model/network-snapshot-005000.pkl"


# print(f'Loading networks from" {MODEL_PATH}"...' )
# device = torch.device('cuda')

# with open(MODEL_PATH, 'rb') as f:
#     G = legacy.load_network_pkl(f)['G_ema']\
#       .requires_grad_(False).to(device)
      
      
# ############## Generate Image ##############

# random_seed = random.randint(0,10000)
# START_SEED_RANDOM = random.randint(0,random_seed)
# START_SEED_MANUAL = 3479

# print(START_SEED_RANDOM)

# current = seed2vec(G, START_SEED_RANDOM)
# print(current)


# img = generate_image(device, G, current)
# SCALE = 0.5
# display_image(img)
# img.save("/home/l/lauf/thesis/Generative_fashion_eeg/new_output_images/generated_image.png")



# if __name__ == "__main__":
#   print_ratings()

      
# ############## Generate Image ##############

# random_seed = random.randint(0,10000)
# START_SEED_RANDOM = random.randint(0,random_seed)
# START_SEED_MANUAL = 3479

# print(START_SEED_RANDOM)

# current = seed2vec(G, START_SEED_RANDOM)
# print(current)


# img = generate_image(device, G, current)
# SCALE = 0.5
# display_image(img)
# img.save("/home/l/lauf/thesis/Generative_fashion_eeg/new_output_images/generated_image.png")



# if __name__ == "__main__":
#     print_ratings()