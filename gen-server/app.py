"""
Generation server: creates dress images with a StyleGAN3 model.

The flask-server calls this server. It holds one model in memory, which has to be loaded with
/load_model before images can be generated.

Routes
------
GET  /              Server information, no image
GET  /load_model    Check whether a model is loaded
POST /load_model    Load a model
GET  /generate      Generate an image from a random z vector
POST /generate      Generate an image from a given z or w vector
POST /map           Convert z vectors to w vectors
GET  /unload_model  Remove the model from memory

Every call needs the header X-Generator-Key with the key from the file .env, see .env.example. Without a key in .env, all calls are refused.
Only the flask-server knows the key. Other computers use its jump server, see flask-server/generator.py.

All routes return JSON with "status". If it is "error", "message" contains the reason. Errors that the
routes handle themselves are returned with HTTP status 200, so check "status" and not the HTTP code.

Latent spaces
-------------
z : Input of the model, random normal values. Only the direction of the vector matters, not its length.
    Used in the user study.
w : Output of the mapping network of the model. Only part of this space gives proper dresses, see
    "w_range" in /load_model. A z vector can be converted to w, but not back.
"""
from flask import Flask, jsonify, request
import model
import base64
from io import BytesIO
import numpy as np

from datetime import datetime
import hmac
import logging
import os
import threading

from version import VERSION

app = Flask(__name__)

# Current model, set by /load_model
gen_model = None
model_path = None
z_dim = None
w_dim = None
w_range = None  # 1% and 99% quantile of each w dimension

load_lock = threading.Lock()  # prevents loading the model twice at the same time

gen_version = VERSION  # number in version.py and Git commit

def read_key():
    """Returns GEN_SERVER_KEY from the file .env, "" if it is missing. Read for every call, so a new key needs no restart."""
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            for line in f:
                name, _, value = line.strip().partition("=")
                if name.strip() == "GEN_SERVER_KEY":
                    return value.strip().strip("\"'")
    return ""


@app.before_request
def check_key():
    key = read_key()
    if not key:
        return jsonify({"status": "error", "message": "GEN_SERVER_KEY is missing in gen-server/.env"}), 503
    if not hmac.compare_digest(request.headers.get("X-Generator-Key", "").encode(), key.encode()):
        return jsonify({"status": "error", "message": "GEN_SERVER_KEY in flask-server/.env and gen-server/.env must be the same"}), 401


@app.route('/')
def index():
    """
    Server information. Never returns an image.

    Returns
    -------
    dict
        status : "success", also if no model is loaded
        model_name, model_path, z_dim, w_dim : information about the model, None if no model is loaded
        gen_version : version of this server
        message : whether a model is loaded
    """
    global gen_model
    global model_path
    global z_dim
    global w_dim
    if gen_model is None:
        return jsonify({
            "status": "success",
            "model_name": None,
            "model_path": None,
            "z_dim": None,
            "w_dim": None,
            "gen_version": gen_version,
            "message": "Model not loaded."
        })

    model_name = gen_model.get_model_name()
    return jsonify({
        "status": "success",
        "model_name": model_name,
        "model_path": model_path,
        "z_dim": z_dim,
        "w_dim": w_dim,
        "gen_version": gen_version,
        "message": "Model is loaded and ready."
    })

@app.route('/load_model', methods=['GET', 'POST'])
def load_model():
    """
    GET: check whether a model is loaded. "status" is "loaded" or "missing".

    POST: load a model. If the same model is already loaded, it is kept. If loading fails, the previous
    model stays available.

    Parameters (POST, JSON)
    -----------------------
    model_path : str
        Path relative to the gen-server folder, or a URL. Files from a URL are saved in ./models.

    Other parameters, such as "z_dim" from older versions of the flask-server, are ignored.

    Returns (POST)
    --------------
    dict
        status : "success" or "error"
        message : result, or the reason for the error
        model_path, model_name : the loaded model
        z_dim, w_dim : number of dimensions of z and w, read from the model
        w_range : [lowest, highest], each a list with one value per w dimension. 98% of the w values of
            2000 random z vectors are in this range. Outside of it, images are often distorted.
        gen_version : version of this server
    """
    global gen_model
    global model_path
    global z_dim
    global w_dim
    global w_range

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
                "message": "Request body is required with 'model_path'."
            })
        elif 'model_path' in data:

            # Requests that arrive while the model is loading wait here and then find it loaded
            with load_lock:
                if model_path != data['model_path'] or gen_model is None:
                    try:
                        gen_model_new = model.Model()
                        gen_model_new.load_model(model_path=data['model_path'])
                        z_samples = np.random.default_rng(0).standard_normal((2000, gen_model_new.G.z_dim))
                        w_samples = gen_model_new.map_z_to_w(z_samples)[:, 0]

                        # Only overwrite the old model when the new one is loaded.
                        # This prevents models from being unloaded when the new model fails to load.
                        gen_model = gen_model_new
                        model_path = data['model_path']
                        z_dim = gen_model.G.z_dim
                        w_dim = gen_model.G.w_dim
                        w_range = np.quantile(w_samples, [0.01, 0.99], axis=0).tolist()
                    
                        return jsonify({"status": "success",
                                        "message": "Model loaded successfully.",
                                        "model_path": model_path,
                                        "model_name": gen_model.get_model_name(),
                                        "z_dim": z_dim,
                                        "w_dim": w_dim,
                                        "w_range": w_range,
                                        "gen_version": gen_version})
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
                        "w_range": w_range,
                        "gen_version": gen_version
                    })
        else:
            return jsonify({
                "status": "error",
                "message": "Invalid request. Please provide 'model_path'."
            })
            
    return jsonify({
        "status": "error",
        "message": "Invalid request. Use GET to check model status or POST to load a model with 'model_path'."
    })

@app.route('/generate', methods=['GET','POST'])
def generate_image():
    """
    Generate one image.

    GET: from a random z vector.
    POST: from the given vector.

    Parameters (POST, JSON)
    -----------------------
    latent_vector : list
        One vector of shape (1, z_dim) or (1, w_dim).
    latent_space : str, optional
        "z" (default) or "w": the space of latent_vector.
    truncation_psi : float, optional
        Moves w towards the average dress. 1 (default) means no truncation. Lower values give fewer
        distorted, but more similar images. Also works for z, because the model converts z to w first.

    Returns
    -------
    dict
        status : "success" or "error"
        message : result, or the reason for the error
        image : PNG as data URL ("data:image/png;base64,...")
        latent_space : space of the given vector
        latent_vector : the given or random vector
        z : z vector, None if the image was generated from w
        w : w vector before truncation. To get the same image again, send it with the same truncation_psi.
        truncation_psi : the truncation that was used
        model_path, model_name, z_dim, w_dim : the loaded model
        gen_version : version of this server
        generation_time : duration in seconds
    """
    global gen_model
    global z_dim
    global w_dim
    global model_path
    time_start = datetime.now().timestamp()
    
    try:
        if gen_model is None:
            return jsonify({
                "status": "error",
                "message": "Model not loaded. Please load the model first using /load_model."
            })

        if request.method == 'GET':
            latent_vec = np.random.randn(1, z_dim)
            latent_space = 'z'
            truncation_psi = 1.0
            
        else:
            data = request.get_json()
            latent_space = data.get('latent_space', 'z')  # Default to z-space 
            if latent_space not in ('z', 'w'):
                return jsonify({"status": "error", "message": "latent_space must be 'z' or 'w'"})
            if 'latent_vector' not in data:
                return jsonify({"status": "error", "message": "latent_vector is required"})
            truncation_psi = float(data.get('truncation_psi', 1.0))  # 1 = no truncation
            
            # Determine expected dimension based on latent space
            expected_dim = w_dim if latent_space == 'w' else z_dim
            
            # Get latent vector
            latent_vec = np.array(data['latent_vector'])
            if latent_vec.shape != (1, expected_dim):
                return jsonify({
                    "status": "error",
                    "message": f"latent_vector must be a (1, {expected_dim}) array for {latent_space}-space"
                })

        # Generate image based on latent space
        if latent_space == 'w':
            # Working in W-space: latent_vec is already in W-space
            z, w = None, latent_vec
            image = gen_model.generate_image_from_w(w, truncation_psi=truncation_psi)
        else:
            # Working in Z-space: latent_vec needs to be mapped through the network
            z, w = latent_vec, gen_model.map_z_to_w(latent_vec)[:, 0]
            image = gen_model.generate_image(z, truncation_psi=truncation_psi)
            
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
            "z": None if z is None else z.tolist(),
            "w": w.tolist(),  # before truncation
            "truncation_psi": truncation_psi,
            "gen_version": gen_version,
            "generation_time": generation_time
        })
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)})
    
    

@app.route('/map', methods=['POST'])
def map_z_to_w():
    """
    Convert z vectors to w vectors, without generating images.

    Parameters (POST, JSON)
    -----------------------
    latent_vectors : list
        z vectors of shape (n, z_dim).

    Returns
    -------
    dict
        status : "success" or "error"
        message : only for errors, the reason
        latent_vectors : w vectors of shape (n, w_dim), in the same order, without truncation
    """
    try:
        if gen_model is None:
            return jsonify({"status": "error", "message": "Model not loaded. Please load the model first using /load_model."})
        z = np.array(request.get_json()['latent_vectors'])
        return jsonify({"status": "success", "latent_vectors": gen_model.map_z_to_w(z)[:, 0].tolist()})
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)})

@app.route('/unload_model', methods=['GET'])
def unload_model():
    """
    Remove the model from memory. Load it again with /load_model before generating images.

    Returns
    -------
    dict
        status : "success", or "error" if no model is loaded
        message : result, or the reason for the error
    """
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
    app.run(host='0.0.0.0', port=50010)