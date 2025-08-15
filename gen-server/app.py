from flask import Flask, jsonify, request
import model
import base64
from io import BytesIO
import numpy as np

from datetime import datetime
import logging

app = Flask(__name__)

gen_model = None
model_path = None
z_dim = None

@app.route('/')
def index():
    global gen_model
    global model_path
    global z_dim
    if gen_model is None:
        return jsonify({
            "status": "success",
            "model_name": None,
            "model_path": None,
            "z_dim": None,
            "message": "Model not loaded."
        })

    model_name = gen_model.get_model_name()
    return jsonify({
        "status": "success",
        "model_name": model_name,
        "model_path": model_path,
        "z_dim": z_dim,
        "message": "Model is loaded and ready."
    })

@app.route('/load_model', methods=['GET', 'POST'])
def load_model():
    global gen_model
    global model_path
    global z_dim

    if request.method == 'GET':
        if gen_model is not None:
            return jsonify({
                "status": "loaded",
                "message": "Model already loaded."
            })
        else:
            return jsonify({
                "status": "missing",
                "message": "No model loaded. Please use POST to load a model with 'model_path' and 'z_dim'."
            })
    elif request.method == 'POST':
        data = request.get_json()
        if not data:
            return jsonify({
                "status": "error",
                "message": "Request body is required with 'model_path' and 'z_dim'."
            })
        elif 'model_path' in data and 'z_dim' in data:

            if model_path != data['model_path'] or z_dim != data['z_dim'] or gen_model is None:
                try:
                    gen_model_new = model.Model()
                    gen_model_new.load_model(model_path=data['model_path'])

                    # Only overwrite the old model when the new one is loaded. 
                    # This prevents models from being unloaded when the new model fails to load.
                    gen_model = gen_model_new
                    model_path = data['model_path']
                    z_dim = data['z_dim']
                    
                    return jsonify({"status": "success",
                                    "message": "Model loaded successfully.",
                                    "model_path": model_path,
                                    "model_name": gen_model.get_model_name(),
                                    "z_dim": z_dim})
                except Exception as e:
                    app.logger.info(f"Model was not correclty loaded with POST: {data}")
                    return jsonify({"status": "error", "message": str(e)})
            else:
                return jsonify({
                    "status": "success",
                    "message": "Model already loaded with the same parameters.",
                    "model_path": model_path,
                    "model_name": gen_model.get_model_name(),
                    "z_dim": z_dim
                })
        else:
            return jsonify({
                "status": "error",
                "message": "Invalid request. Please provide 'model_path' and 'z_dim'."
            })
            
    return jsonify({
        "status": "error",
        "message": "Invalid request. Use GET to check model status or POST to load a model with 'model_path' and 'z_dim'."
    })

@app.route('/generate', methods=['GET','POST'])
def generate_image():
    global gen_model
    global z_dim
    global model_path
    time_start = datetime.now().timestamp()
    
    try:
        if gen_model is None:
            return jsonify({
                "status": "error",
                "message": "Model not loaded. Please load the model first using /load_model."
            })

        if request.method == 'GET':
            z = np.random.randn(1, z_dim)
            
        else:
            data = request.get_json()
            # ToDo: Fix to not do random but return an error.
            z = np.array(data.get('latent_vector', np.random.randn(1, z_dim)))
            if z.shape != (1, z_dim):
                return jsonify({
                    "status": "error",
                    "message": f"latent_vector must be a (1, {z_dim}) array"
                })

        image = gen_model.generate_image(z)
        buffer = BytesIO()
        image.save(buffer, format="PNG")
        encoded_image = base64.b64encode(buffer.getvalue()).decode('utf-8')

        generation_time = datetime.now().timestamp() - time_start
        return jsonify({
            "status": "success",
            "model_path": model_path,
            "model_name": gen_model.get_model_name(),
            "z_dim": z_dim,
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

if __name__ == "__main__":
    app.run(host='0.0.0.0', port=50010, debug=True)