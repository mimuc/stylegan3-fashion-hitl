import requests
import numpy as np
import base64
from io import BytesIO
from PIL import Image
import os

print("Starte direkten Test des Gen-Servers...")

# Erstelle einen zufälligen latenten Vektor mit der richtigen Dimension (1, 512)
z = np.random.randn(1, 512).tolist()

# Sende Anfrage an den Gen-Server
try:
    print("Sende Anfrage an den Gen-Server...")
    resp = requests.post(
        "http://jupyter.medien.ifi.lmu.de:50010/generate",
        json={"latent_vector": z},
        timeout=30
    )
    resp.raise_for_status()
    result = resp.json()
    print(f"Status: {result.get('status')}")
    
    if result.get("status") == "success" and "image" in result:
        # Dekodiere das Base64-Bild
        print("Bild erfolgreich erhalten, dekodiere...")
        encoded = result["image"].split(",", 1)[1]
        image_data = base64.b64decode(encoded)
        image = Image.open(BytesIO(image_data))
        
        # Speichere das Bild
        filename = "test_direct_image.png"
        image.save(filename)
        print(f"Bild erfolgreich gespeichert als {os.path.abspath(filename)}")
    else:
        print(f"Fehler bei der Bildgenerierung: {result.get('message', 'Unbekannter Fehler')}")
        
except Exception as e:
    print(f"Fehler bei der Anfrage: {str(e)}")
