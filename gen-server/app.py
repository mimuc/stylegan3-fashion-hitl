from flask import Flask, jsonify, request
import model
import base64
from io import BytesIO
import numpy as np

from datetime import datetime

app = Flask(__name__)
gen_model = None

@app.route('/')
def index():
    global gen_model
    if gen_model is None:
        return jsonify({
            "status": "success",
            "model_name": None,
            "message": "Model not loaded."
        })

    model_name = gen_model.get_model_name()
    return jsonify({
        "status": "success",
        "model_name": model_name,
        "message": "Model is loaded and ready."
    })

@app.route('/load_model', methods=['GET', 'POST'])
def load_model():
    global gen_model
    try:
        gen_model = model.Model()
        gen_model.load_model(model_path='http://sven-mayer.com/share/network-snapshot-010000.pkl')
        return jsonify({"status": "success", "message": "Model loaded successfully."})
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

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
            z_list = z.tolist()
            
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
            "latent_vector": z_list,
            "generation_time": generation_time
        })
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500
    
    

@app.route('/unload_model', methods=['GET'])
def unload_model():
    global gen_model
    try:
        if gen_model is None:
            return jsonify({"status": "error", "message": "No model is currently loaded."}), 400
        gen_model.unload_model()
        gen_model = None
        return jsonify({"status": "success", "message": "Model unloaded successfully."})
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

if __name__ == "__main__":
    app.run(host='0.0.0.0', port=50010, debug=True)
