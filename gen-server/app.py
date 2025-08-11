from flask import Flask, jsonify, request
import model
import base64
from io import BytesIO
import numpy as np

from datetime import datetime

app = Flask(__name__)

gen_model = None
loaded_model = None
zdim = None

@app.route('/')
def index():
    global gen_model
    global zdim
    if gen_model is None:
        return jsonify({
            "status": "success",
            "model_name": None,
            "zdim": None,
            "message": "Model not loaded."
        })

    model_name = gen_model.get_model_name()
    return jsonify({
        "status": "success",
        "model_name": model_name,
        "zdim": zdim,
        "message": "Model is loaded and ready."
    })

@app.route('/load_model', methods=['GET', 'POST'])
def load_model():
    global gen_model
    global loaded_model
    global zdim

    if request.method == 'GET':
        if gen_model is not None:
            return jsonify({
                "status": "loaded",
                "message": "Model already loaded."
            })
        else:
            return jsonify({
                "status": "missing",
                "message": "No model loaded. Please use POST to load a model with 'model_path' and 'zdim'."
            })
    elif request.method == 'POST':
        data = request.get_json()
        if not data:
            return jsonify({
                "status": "error",
                "message": "Request body is required with 'model_path' and 'zdim'."
            })
        elif 'model_path' in data and 'zdim' in data:

            if loaded_model != data['model_path'] or zdim != data['zdim'] or gen_model is None:
                loaded_model = data['model_path']
                zdim = data['zdim']
                try:
                    gen_model = model.Model()
                    gen_model.load_model(model_path=loaded_model)
                    
                    return jsonify({"status": "success",
                                    "message": "Model loaded successfully.",
                                    "model": loaded_model,
                                    "zdim": zdim})
                except Exception as e:
                    loaded_model = None
                    gen_model = None
                    zdim = None
                    return jsonify({"status": "error", "message": str(e)})
            else:
                return jsonify({
                    "status": "success",
                    "message": "Model already loaded with the same parameters.",
                    "model": loaded_model,
                    "zdim": zdim
                })
        else:
            return jsonify({
                "status": "error",
                "message": "Invalid request. Please provide 'model_path' and 'zdim'."
            })
            
    return jsonify({
        "status": "error",
        "message": "Invalid request. Use GET to check model status or POST to load a model with 'model_path' and 'zdim'."
    })

@app.route('/generate', methods=['GET','POST'])
def generate_image():
    global gen_model
    global zdim
    time_start = datetime.now().timestamp()
    
    try:
        if gen_model is None:
            return jsonify({
                "status": "error",
                "message": "Model not loaded. Please load the model first using /load_model."
            })

        if request.method == 'GET':
            z = np.random.randn(1, zdim)
            
        else:
            data = request.get_json()
            z = np.array(data.get('latent_vector', np.random.randn(1, zdim)))
            if z.shape != (1, zdim):
                return jsonify({
                    "status": "error",
                    "message": f"latent_vector must be a (1, {zdim}) array"
                })

        image = gen_model.generate_image(z)
        buffer = BytesIO()
        image.save(buffer, format="PNG")
        encoded_image = base64.b64encode(buffer.getvalue()).decode('utf-8')

        generation_time = datetime.now().timestamp() - time_start
        return jsonify({
            "status": "success",
            "message": "Image generated successfully.",
            "image": f"data:image/png;base64,{encoded_image}",
            "latent_vector": z.tolist(),
            "generation_time": generation_time
        })
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)})
    
    

@app.route('/unload_model', methods=['GET'])
def unload_model():
    global gen_model
    try:
        if gen_model is None:
            return jsonify({"status": "error", "message": "No model is currently loaded."})
        gen_model.unload_model()
        gen_model = None
        return jsonify({"status": "success", "message": "Model unloaded successfully."})
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)})


# UMAP-Endpunkt - wird nur einmal ausgeführt und speichert das Ergebnis
# UMAP_RESULT_PATH = "umap_visualization"
# UMAP_IMAGE_PATH = os.path.join(UMAP_RESULT_PATH, "stylegan3_latent_space_umap.png")
# UMAP_DATA_PATH = os.path.join(UMAP_RESULT_PATH, "reduced_vectors.npy")

# @app.route('/api/umap', methods=['GET'])
# def get_umap_visualization():
#     """
#     Visualisiert den latenten Raum des StyleGAN3-Modells mit UMAP.
#     Die Visualisierung wird nur einmal berechnet und dann zwischengespeichert.
#     """
#     # Ausgabeverzeichnis erstellen, falls es nicht existiert
#     os.makedirs(UMAP_RESULT_PATH, exist_ok=True)
    
#     # Prüfen, ob die Visualisierung bereits existiert
#     if os.path.exists(UMAP_IMAGE_PATH) and os.path.exists(UMAP_DATA_PATH):
#         print(f"UMAP-Visualisierung existiert bereits unter {UMAP_IMAGE_PATH}")
        
#         # Lese das vorhandene Bild ein
#         with open(UMAP_IMAGE_PATH, "rb") as img_file:
#             encoded_image = base64.b64encode(img_file.read()).decode('utf-8')
        
#         return jsonify({
#             "status": "success",
#             "message": "UMAP visualization loaded from cache.",
#             "image": f"data:image/png;base64,{encoded_image}",
#             "path": UMAP_IMAGE_PATH,
#             "cached": True
#         })
    
#     # UMAP-Visualisierung erstellen, wenn sie noch nicht existiert
#     try:
#         import umap
#         import matplotlib.pyplot as plt
#         from io import BytesIO
#         from datetime import datetime
        
#         print("UMAP-Visualisierung wird erstellt...")
        
#         # Modell laden vom Gen-Server
#         try:
#             print("Lade Modell vom Gen-Server...")
#             response = requests.get(f"{GEN_SERVER_URL}/load_model")
#             if response.status_code != 200:
#                 return jsonify({"status": "error", "message": "Fehler beim Laden des Modells"}), 500
#         except Exception as e:
#             return jsonify({"status": "error", "message": f"Fehler beim Laden des Modells: {str(e)}"}), 500
        
#         # Generiere Latent Vectors vom Gen-Server
#         try:
#             print("Generiere Latent Vectors...")
#             num_vecs = 5000  # Reduzierte Anzahl für schnellere Verarbeitung
            
#             # Generiere Vektoren in Batches
#             batch_size = 100
#             num_batches = num_vecs // batch_size
#             all_w_vectors = []
            
#             for i in range(num_batches):
#                 print(f"Verarbeite Batch {i+1}/{num_batches}...")
#                 # Generiere zufällige Z-Vektoren
#                 z_vectors = np.random.randn(batch_size, 512).tolist()
                
#                 # Generiere W-Vektoren über den Gen-Server
#                 response = requests.post(
#                     f"{GEN_SERVER_URL}/mapping",
#                     json={'latent_vectors': z_vectors},
#                     timeout=30
#                 )
                
#                 if response.status_code == 200:
#                     w_vectors = np.array(response.json().get('w_vectors', []))
#                     all_w_vectors.append(w_vectors)
#                 else:
#                     return jsonify({
#                         "status": "error", 
#                         "message": f"Fehler beim Generieren der W-Vektoren: {response.text}"
#                     }), 500
            
#             # Kombiniere alle W-Vektoren
#             w_np = np.vstack(all_w_vectors)
#             print(f"W-Vektoren generiert mit Shape: {w_np.shape}")
            
#             # UMAP-Dimensionsreduktion
#             print("Führe UMAP-Dimensionsreduktion durch...")
#             reducer = umap.UMAP(n_neighbors=15, min_dist=0.1, n_components=2, random_state=42)
#             reduced_vectors = reducer.fit_transform(w_np)
            
#             # Speichere reduzierte Vektoren
#             np.save(UMAP_DATA_PATH, reduced_vectors)
            
#             # Erstelle Visualisierung
#             plt.figure(figsize=(12, 10))
#             plt.scatter(reduced_vectors[:, 0], reduced_vectors[:, 1], s=3, alpha=0.7)
#             plt.title("UMAP-Projektion des StyleGAN3-Latent Space")
#             plt.xlabel("UMAP 1")
#             plt.ylabel("UMAP 2")
            
#             # Speichere Plot als Bild
#             plt.savefig(UMAP_IMAGE_PATH, dpi=300, bbox_inches="tight")
            
#             # Speichere Plot als Base64 für Rückgabe
#             buffer = BytesIO()
#             plt.savefig(buffer, format='png', dpi=300, bbox_inches="tight")
#             plt.close()
#             buffer.seek(0)
            
#             # Base64-Kodierung des Bildes
#             encoded_image = base64.b64encode(buffer.getvalue()).decode('utf-8')
            
#             # Erstelle Metadaten-Datei
#             with open(os.path.join(UMAP_RESULT_PATH, "metadata.txt"), "w") as f:
#                 f.write(f"Anzahl der Vektoren: {num_vecs}\n")
#                 f.write(f"UMAP-Parameter: n_neighbors=15, min_dist=0.1\n")
#                 f.write(f"Erstellungsdatum: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            
#             return jsonify({
#                 "status": "success",
#                 "message": "UMAP visualization generated successfully.",
#                 "image": f"data:image/png;base64,{encoded_image}",
#                 "path": UMAP_IMAGE_PATH,
#                 "cached": False
#             })
            
#         except Exception as e:
#             return jsonify({"status": "error", "message": f"Fehler bei der UMAP-Visualisierung: {str(e)}"}), 500
            
#     except ImportError as e:
#         return jsonify({
#             "status": "error",
#             "message": f"Benötigte Module nicht verfügbar: {str(e)}"
#         }), 500
#         return jsonify({"status": "error", "message": str(e)}), 500
    
if __name__ == "__main__":
    app.run(host='0.0.0.0', port=50010, debug=True)