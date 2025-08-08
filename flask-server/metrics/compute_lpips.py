import os
import torch
import lpips  # third-party package
from PIL import Image
import torchvision.transforms as transforms
import re
import matplotlib.pyplot as plt

start_dir = "../../client/public/initial_images"
target_dir = "../task-data/images"

print("LOAD LPIPS-model...")
# alex network
lpips_model = lpips.LPIPS(net='alex').eval()
print("LPIPS MODEL LOADED.")

def lade_und_verarbeite_bild(image_path):
    img = Image.open(image_path).convert('RGB')
    preprocess = transforms.Compose([
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.5, 0.5, 0.5], std=[0.5, 0.5, 0.5])
    ])
    return preprocess(img).unsqueeze(0)

def extract_id(filename):
    basename = os.path.basename(filename)
    match = re.match(r'^(\d+)', basename)
    return int(match.group(1)) if match else None

if not os.path.isdir(start_dir) or not os.path.isdir(target_dir):
    print(f"Fehler: Bitte stellen Sie sicher, dass die Ordner '{start_dir}' und '{target_dir}' existieren.")
    raise SystemExit(1)

try:
    start_images = [f for f in os.listdir(start_dir) if f.lower().endswith(('.png', '.jpg', '.jpeg'))]
    start_images_with_ids = [(f, extract_id(f)) for f in start_images]
    start_images_with_ids = [(f, id_) for f, id_ in start_images_with_ids if id_ is not None]
    start_images_with_ids.sort(key=lambda x: x[1])
except FileNotFoundError:
    print(f"Fehler: Der Ordner '{start_dir}' wurde nicht gefunden.")
    raise SystemExit(1)

try:
    target_images = [f for f in os.listdir(target_dir) if f.lower().endswith(('.png', '.jpg', '.jpeg'))]
except FileNotFoundError:
    print(f"Fehler: Der Ordner '{target_dir}' wurde nicht gefunden.")
    raise SystemExit(1)

traget_by_task = {}
task_iterations = {}
for img in target_images:
    it_match = re.search(r'task(\d+)_it(\d+)', img)
    if it_match:
        task_id = int(it_match.group(1))
        iteration = int(it_match.group(2))
        if task_id not in traget_by_task:
            traget_by_task[task_id] = []
            task_iterations[task_id] = set()
        traget_by_task[task_id].append(img)
        task_iterations[task_id].add(iteration)

results = {}
total_lpips = 0.0
comparison_count = 0
lpips_per_iteration = {}
lpips_by_task_and_iteration = {}

with torch.no_grad():
    for start_filename, start_id in start_images_with_ids:
        start_image_path = os.path.join(start_dir, start_filename)
        task_id = start_id
        if task_id not in traget_by_task or not traget_by_task[task_id]:
            print(f"WARNUNG: Keine Zielbilder für Task {task_id} (Startbild {start_filename}) gefunden. Überspringe.")
            continue
        try:
            start_tensor = lade_und_verarbeite_bild(start_image_path)
            print(f"\n--- Vergleiche Startbild {start_filename} (ID: {start_id}) mit Task {task_id} Zielbildern ---")
            task_results = {}
            for target_filename in traget_by_task[task_id]:
                target_image_path = os.path.join(target_dir, target_filename)
                try:
                    target_tensor = lade_und_verarbeite_bild(target_image_path)
                    distance = lpips_model(start_tensor, target_tensor).item()
                    it_match = re.search(r'task\d+_it(\d+)', target_filename)
                    if it_match:
                        iteration = int(it_match.group(1))
                        lpips_per_iteration.setdefault(iteration, []).append(distance)
                        lpips_by_task_and_iteration.setdefault(task_id, {}).setdefault(iteration, []).append(distance)
                    result_key = f"{start_filename} -> {target_filename}"
                    results[result_key] = distance
                    task_results[target_filename] = distance
                    total_lpips += distance
                    comparison_count += 1
                    print(f"  -> Zielbild: {target_filename:<30} | LPIPS-Distanz: {distance:.4f}")
                except Exception as e:
                    print(f"  -> Fehler bei der Verarbeitung von Zielbild '{target_filename}': {e}")
            if task_results:
                best_target = min(task_results.items(), key=lambda x: x[1])
                print(f"  Bestes Zielbild für {start_filename}: {best_target[0]} (LPIPS: {best_target[1]:.4f})")
        except Exception as e:
            print(f"Fehler bei der Verarbeitung von Startbild '{start_filename}': {e}")

if results:
    average_lpips = total_lpips / comparison_count
    sorted_results = sorted(results.items(), key=lambda item: item[1])
    print("\n" + "="*60)
    print("             ZUSAMMENFASSUNG DER BEWERTUNG")
    print("="*60)
    print(f"Anzahl der erfolgreich bewerteten Bildpaare: {comparison_count}")
    print(f"Durchschnittlicher LPIPS-Wert: {average_lpips:.4f}")
    print("-" * 60)
    print("Beste Übereinstimmung (niedrigster LPIPS):")
    print(f"  -> {sorted_results[0][0]}, Wert: {sorted_results[0][1]:.4f}")
    print("Schlechteste Übereinstimmung (höchster LPIPS):")
    print(f"  -> {sorted_results[-1][0]}, Wert: {sorted_results[-1][1]:.4f}")
    print("="*60)
    print("\nDurchschnittliche LPIPS-Werte pro Iteration:")
    for iteration in sorted(lpips_per_iteration.keys()):
        values = lpips_per_iteration[iteration]
        avg = sum(values) / len(values)
        print(f"  Iteration {iteration:>2}: Durchschnitt = {avg:.4f} über {len(values)} Vergleiche")
    print("\nErstelle Plots pro Task...")
    for task_id, iteration_dict in lpips_by_task_and_iteration.items():
        iterations = sorted(iteration_dict.keys())
        averages = [sum(vals) / len(vals) for it, vals in sorted(iteration_dict.items())]
        plt.figure()
        plt.plot(iterations, averages, marker='o')
        plt.title(f"LPIPS pro Iteration – Task {task_id}")
        plt.xlabel("Iteration")
        plt.ylabel("LPIPS (avg)")
        plt.grid(True)
        plt.tight_layout()
        os.makedirs("./task-data/lpips", exist_ok=True)
        plot_path = f"./quantitative_outputs/task_{task_id}_lpips.png"
        os.makedirs(os.path.dirname(plot_path), exist_ok=True)
        plt.savefig(plot_path)
        plt.close()
        print(f"  Plot gespeichert: {plot_path}")
else:
    print("\nKeine Bilder zur Bewertung gefunden oder verarbeitet.")
