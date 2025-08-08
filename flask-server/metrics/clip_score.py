import torch
from transformers import CLIPProcessor, CLIPModel
from PIL import Image
import requests

model_name = "openai/clip-vit-base-patch32"
model = CLIPModel.from_pretrained(model_name)
processor = CLIPProcessor.from_pretrained(model_name)

def calculate_clip_score(text_prompt: str, image_path_or_url: str) -> float:
    """
    Berechnet den CLIP Score (Kosinus-Ähnlichkeit) zwischen einem Text und einem Bild.
    Je höher der Score, desto besser passt das Bild zum Text.
    """
    try:
        if image_path_or_url.startswith("http"):
            image = Image.open(requests.get(image_path_or_url, stream=True).raw)
        else:
            image = Image.open(image_path_or_url)
    except Exception as e:
        print(f"Fehler beim Laden des Bildes: {e}")
        return 0.0

    # Verarbeite Text und Bild
    inputs = processor(text=text_prompt, images=image, return_tensors="pt", padding=True)

    with torch.no_grad():
        outputs = model(**inputs)

    # Extrahiere die Embeddings und berechne die Kosinus-Ähnlichkeit
    text_embedding = outputs.text_embeds
    image_embedding = outputs.image_embeds
    
    cosine_similarity = torch.nn.functional.cosine_similarity(text_embedding, image_embedding, dim=1)

    return cosine_similarity.item()

# --- Beispielverwendung ---
if __name__ == "__main__":
    # Pfade zu Ihrer Text- und Bilddatei
    text_file_path = "./texts_clip_score/beschreibung.txt"
    image_file_path = "../../client/public/initial_images/3.png"

    # Schritt 1: Text aus der .txt-Datei einlesen
    try:
        with open(text_file_path, 'r', encoding='utf-8') as f:
            prompt_text = f.read().strip()
    except FileNotFoundError:
        print(f"Fehler: Die Datei '{text_file_path}' wurde nicht gefunden.")
        prompt_text = None
    
    if prompt_text:
        # Schritt 2: Den CLIP Score berechnen
        clip_score = calculate_clip_score(prompt_text, image_file_path)

        # Schritt 3: Ergebnis ausgeben
        print(f"Text aus Datei '{text_file_path}':")
        print("---")
        print(prompt_text)
        print("---")
        print(f"Bild: '{image_file_path}'")
        print(f"CLIP Score: {clip_score:.4f}")