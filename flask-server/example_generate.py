"""
Example for your own scripts: generates one random dress with the generator and saves it.

On your own computer, set GEN_SERVER_URL, GEN_SERVER_USER and GEN_SERVER_PASSWORD in .env first, see .env.example.
Needs only the package requests. Usage: python example_generate.py dress.png
"""
import base64
import random
import sys

import generator

if len(sys.argv) != 2:
    sys.exit("Usage: python example_generate.py dress.png")

model = generator.post("/load_model", json={"model_path": generator.MODEL_PATH}, timeout=60).json()
if model["status"] != "success":
    sys.exit(model["message"])

z = [[random.gauss(0, 1) for _ in range(model["z_dim"])]]
result = generator.post("/generate", json={"latent_vector": z, "latent_space": "z"}, timeout=30).json()
if result["status"] != "success":
    sys.exit(result["message"])

with open(sys.argv[1], "wb") as f:
    f.write(base64.b64decode(result["image"].split(",", 1)[1]))
print(f"Saved {sys.argv[1]}, generated in {result['generation_time']:.2f} s by gen-server {result['gen_version']}")
