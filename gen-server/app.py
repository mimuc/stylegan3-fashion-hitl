from flask import Flask, jsonify, request
import model
import base64
from io import BytesIO
import numpy as np

from datetime import datetime
import logging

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
                try:
                    gen_model_new = model.Model()
                    gen_model_new.load_model(model_path=data['model_path'])

                    # Only overwrite the old model when the new one is loaded. 
                    # This prevents models from being unloaded when the new model fails to load.
                    gen_model = gen_model_new
                    loaded_model = data['model_path']
                    zdim = data['zdim']
                    
                    return jsonify({"status": "success",
                                    "message": "Model loaded successfully.",
                                    "model": loaded_model,
                                    "zdim": zdim})
                except Exception as e:
                    app.logger.info(f"Model was not correclty loaded with POST: {data}")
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

if __name__ == "__main__":
    app.run(host='0.0.0.0', port=50010, debug=True)