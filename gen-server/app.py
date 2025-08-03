from flask import Flask, jsonify, request
import model
import base64
from io import BytesIO
import numpy as np
import os
import requests
import umap
import matplotlib
matplotlib.use('Agg')  # Verwende Agg backend für headless server
import matplotlib.pyplot as plt

from datetime import datetime

app = Flask(__name__)
gen_model = None

local_model='../model/network-snapshot-010000.pkl'
non_local_model = 'http://sven-mayer.com/share/network-snapshot-010000.pkl'

# Gen-Server URL Configuration
GEN_SERVER_URL = "http://localhost:50010"  # Definiere die URL

# ...existing code...

@app.route('/generate', methods=['GET', 'POST'])
def generate_image():
    global gen_model
    time_start = datetime.now().timestamp()
    
    try:
        if gen_model is None:
            return jsonify({
                "status": "error",
                "message": "Model not loaded. Please load the model first using /load_model."
            }), 400

        if request.method == 'GET':
            z = np.random.randn(1, 512)
            
        else:
            data = request.get_json()
            z = np.array(data.get('latent_vector', np.random.randn(1, 512)))
            if z.shape != (1, 512):
                return jsonify({
                    "status": "error",
                    "message": "latent_vector must be a (1, 512) array"
                }), 400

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
        return jsonify({"status": "error", "message": str(e)}), 500

# ...existing code for UMAP...

            return jsonify({
                "status": "success",
                "message": "UMAP visualization generated successfully.",
                "image": f"data:image/png;base64,{encoded_image}",
                "path": UMAP_IMAGE_PATH,
                "cached": False
            })
            
        except Exception as e:
            return jsonify({"status": "error", "message": f"Fehler bei der UMAP-Visualisierung: {str(e)}"}), 500
            
    except ImportError as e:
        return jsonify({
            "status": "error",
            "message": f"Benötigte Module nicht verfügbar: {str(e)}"
        }), 500

if __name__ == "__main__":
    app.run(host='0.0.0.0', port=50010, debug=True)