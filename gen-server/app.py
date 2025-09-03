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
w_dim = None
work_in_w_space = False

@app.route('/')
def index():
    global gen_model
    global model_path
    global z_dim
    global w_dim
    global work_in_w_space
    if gen_model is None:
        return jsonify({
            "status": "success",
            "model_name": None,
            "model_path": None,
            "z_dim": None,
            "w_dim": None,
            "work_in_w_space": None,
            "message": "Model not loaded."
        })

    model_name = gen_model.get_model_name()
    return jsonify({
        "status": "success",
        "model_name": model_name,
        "model_path": model_path,
        "z_dim": z_dim,
        "w_dim": w_dim,
        "work_in_w_space": work_in_w_space,
        "message": "Model is loaded and ready."
    })

@app.route('/load_model', methods=['GET', 'POST'])
def load_model():
    global gen_model
    global model_path
    global z_dim
    global w_dim
    global work_in_w_space

    if request.method == 'GET':
        if gen_model is not None:
            return jsonify({
                "status": "loaded",
                "message": "Model already loaded."
            })
        else:
            return jsonify({
                "status": "missing",
                "message": "No model loaded. Please use POST to load a model with required parameters."
            })
    elif request.method == 'POST':
        data = request.get_json()
        if not data:
            return jsonify({
                "status": "error",
                "message": "Request body is required with 'model_path', 'z_dim', and optional 'w_dim', 'work_in_w_space'."
            })
        elif 'model_path' in data and 'z_dim' in data:

            new_w_dim = data.get('w_dim', 512)  # Default W dimension
            new_work_in_w_space = data.get('work_in_w_space', False)
            
            if (model_path != data['model_path'] or 
                z_dim != data['z_dim'] or 
                w_dim != new_w_dim or 
                work_in_w_space != new_work_in_w_space or 
                gen_model is None):
                try:
                    gen_model_new = model.Model()
                    gen_model_new.load_model(model_path=data['model_path'])

                    # Only overwrite the old model when the new one is loaded. 
                    # This prevents models from being unloaded when the new model fails to load.
                    gen_model = gen_model_new
                    model_path = data['model_path']
                    z_dim = data['z_dim']
                    w_dim = new_w_dim
                    work_in_w_space = new_work_in_w_space
                    
                    return jsonify({"status": "success",
                                    "message": "Model loaded successfully.",
                                    "model_path": model_path,
                                    "model_name": gen_model.get_model_name(),
                                    "z_dim": z_dim,
                                    "w_dim": w_dim,
                                    "work_in_w_space": work_in_w_space})
                except Exception as e:
                    app.logger.info(f"Model was not correctly loaded with POST: {data}")
                    return jsonify({"status": "error", "message": str(e)})
            else:
                return jsonify({
                    "status": "success",
                    "message": "Model already loaded with the same parameters.",
                    "model_path": model_path,
                    "model_name": gen_model.get_model_name(),
                    "z_dim": z_dim,
                    "w_dim": w_dim,
                    "work_in_w_space": work_in_w_space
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
    global w_dim
    global model_path
    global work_in_w_space
    time_start = datetime.now().timestamp()
    
    try:
        if gen_model is None:
            return jsonify({
                "status": "error",
                "message": "Model not loaded. Please load the model first using /load_model."
            })

        if request.method == 'GET':
            # Generate random latent vector based on working space
            if work_in_w_space:
                latent_vec = np.random.randn(1, w_dim)
                latent_space = 'w'
            else:
                latent_vec = np.random.randn(1, z_dim)
                latent_space = 'z'
            
        else:
            data = request.get_json()
            latent_space = data.get('latent_space', 'z')  # Default to z-space 
            
            # Determine expected dimension based on latent space
            expected_dim = w_dim if latent_space == 'w' else z_dim
            
            # Get latent vector
            latent_vec = np.array(data.get('latent_vector', np.random.randn(1, expected_dim)))
            if latent_vec.shape != (1, expected_dim):
                return jsonify({
                    "status": "error",
                    "message": f"latent_vector must be a (1, {expected_dim}) array for {latent_space}-space"
                })

        # Generate image based on latent space
        if latent_space == 'w':
            # Working in W-space: latent_vec is already in W-space
            image = gen_model.generate_image_from_w(latent_vec)
        else:
            # Working in Z-space: latent_vec needs to be mapped through the network
            image = gen_model.generate_image(latent_vec)
            
        buffer = BytesIO()
        image.save(buffer, format="PNG")
        encoded_image = base64.b64encode(buffer.getvalue()).decode('utf-8')

        generation_time = datetime.now().timestamp() - time_start
        return jsonify({
            "status": "success",
            "model_path": model_path,
            "model_name": gen_model.get_model_name(),
            "z_dim": z_dim,
            "w_dim": w_dim,
            "latent_space": latent_space,
            "message": "Image generated successfully.",
            "image": f"data:image/png;base64,{encoded_image}",
            "latent_vector": latent_vec.tolist(),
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