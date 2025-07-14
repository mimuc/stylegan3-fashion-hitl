import os
import torch
import lpips
from PIL import Image
import torchvision.transforms as transforms
import re

'''Quantitative Evaluation of StyleGAN3 Fashion HITL Results using LPIPS, 
which is a perceptual similarity metric.'''

start_dir = "/client/public/initial_images"
target_dir = "/flask-server/task-data/images"

print("LOAD LPIPS-model...")
lpips_model = lpips.LPIPS(net='alex').eval()
print("LPIPS MODEL LOADED.")

def lade_und_verarbeite_bild(image_path):
    """Bild -> Tensor -> normalize to [-1, 1]."""
    
    img = Image.open(image_path).convert('RGB')
    
    # Define transformation pipeline
    #1 Convert image to a PyTorch tensor (pixel values become [0, 1])
    # 2. normalise pixel values to the range [-1, 1] that LPIPS expects
    preprocess = transforms.Compose([
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.5, 0.5, 0.5], std=[0.5, 0.5, 0.5])
    ])
    
    # Apply transformation and add a batch dimension (required for the model)
    return preprocess(img).unsqueeze(0)

# extract ID from filename
def extract_id(filename):
    # Extracts the first number from the filename (e.g. "1.png" results in 1)
    match = re.search(r'(\d+)', filename)
    if match:
        return int(match.group(1))
    return None

# LPIPS calculation
if not os.path.isdir(start_dir) or not os.path.isdir(target_dir):
    print(f"Fehler: Bitte stellen Sie sicher, dass die Ordner '{start_dir}' und '{target_dir}' existieren.")
    exit()

# take list of start images and extract IDs
try:
    start_images = [f for f in os.listdir(start_dir) if f.endswith(('.png', '.jpg', '.jpeg'))]
    start_images_with_ids = [(f, extrahiere_id(f)) for f in start_images]
    start_images_with_ids = [(f, id_) for f, id_ in start_images_with_ids if id_ is not None]
    start_images_with_ids.sort(key=lambda x: x[1])  # Sortiere nach ID
    
except FileNotFoundError:
    print(f"Fehler: Der Ordner '{start_dir}' wurde nicht gefunden.")
    exit()

# Take all image files in the target directory
try:
    target_images = [f for f in os.listdir(target_dir) if f.endswith(('.png', '.jpg', '.jpeg'))]
except FileNotFoundError:
    print(f"Fehler: Der Ordner '{target_dir}' wurde nicht gefunden.")
    exit()

#  Group target images by task ID
traget_by_task = {}
for img in target_images:
    it_match = re.search(r'task(\d+)', img)
    if it_match:
        task_id = int(it_match.group(1))
        if task_id not in traget_by_task:
            traget_by_task[task_id] = []
        traget_by_task[task_id].append(img)

results = {}
total_lpips = 0.0
comparison_count = 0

# Deactivate gradient calculation for efficiency
with torch.no_grad():
    for start_filename, start_id in start_images_with_ids:
        start_image_path = os.path.join(start_dir, start_filename)
        
        
        task_id = start_id 
        
        # Test if the task ID exists in the traget_by_task dictionary
        if task_id not in traget_by_task or not traget_by_task[task_id]:
            print(f"WARNUNG: Keine Zielbilder für Task {task_id} (Startbild {start_filename}) gefunden. Überspringe.")
            continue
        
        # Load start image and process it
        try:
            start_tensor = lade_und_verarbeite_bild(start_image_path)
            
            print(f"\n--- Vergleiche Startbild {start_filename} (ID: {start_id}) mit Task {task_id} Zielbildern ---")
            task_results = {}
            
            for target_filename in traget_by_task[task_id]:
                target_image_path = os.path.join(target_dir, target_filename)
                
                try:
              
                    target_tensor = lade_und_verarbeite_bild(target_image_path)
                    
                    # calculate LPIPS distance
                    distance = lpips_model(start_tensor, target_tensor).item()
                    
                    # Save the result
                    result_key = f"{start_filename} -> {target_filename}"
                    results[result_key] = distance
                    task_results[target_filename] = distance
                    total_lpips += distance
                    comparison_count += 1
                    
                    print(f"  -> Zielbild: {target_filename:<30} | LPIPS-Distanz: {distance:.4f}")
                
                except Exception as e:
                    print(f"  -> Fehler bei der Verarbeitung von Zielbild '{target_filename}': {e}")
            
            # Find best target for this start image
            if task_results:
                best_target = min(task_results.items(), key=lambda x: x[1])
                print(f"  Bestes Zielbild für {start_filename}: {best_target[0]} (LPIPS: {best_target[1]:.4f})")
                
        except Exception as e:
            print(f"Fehler bei der Verarbeitung von Startbild '{start_filename}': {e}")

if results:
    average_lpips = total_lpips / comparison_count
    
    # Sort results by LPIPS value
    sorted_results = sorted(results.items(), key=lambda item: item[1])
    
    print("\n" + "="*60)
    print("             ZUSAMMENFASSUNG DER BEWERTUNG")
    print("="*60)
    print(f"Anzahl der erfolgreich bewerteten Bildpaare: {comparison_count}")
    print(f"Durchschnittlicher LPIPS-Wert: {average_lpips:.4f}")
    print("-" * 60)
    print(f"Beste Übereinstimmung (niedrigster LPIPS):")
    print(f"  -> {sorted_results[0][0]}, Wert: {sorted_results[0][1]:.4f}")
    print(f"Schlechteste Übereinstimmung (höchster LPIPS):")
    print(f"  -> {sorted_results[-1][0]}, Wert: {sorted_results[-1][1]:.4f}")
    print("="*60)
else:
    print("\nKeine Bilder zur Bewertung gefunden oder verarbeitet.")