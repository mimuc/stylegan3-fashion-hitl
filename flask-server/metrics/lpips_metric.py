import os
import torch
import lpips
from PIL import Image
import torchvision.transforms as transforms
import re
import matplotlib.pyplot as plt  

start_dir = "../img_targets"  
task_data_dir = "../task-data" 

print("LOAD LPIPS-model...")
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
    match = re.match(r'^(\d+)_img_vec_(\d+)', basename)
    return int(match.group(1)) if match else None

if not os.path.isdir(start_dir) or not os.path.isdir(task_data_dir):
    print(f"Fehler: Bitte stellen Sie sicher, dass die Ordner '{start_dir}' und '{task_data_dir}' existieren.")
    exit()

# Lade Start-Bilder einmal
try:
    start_images = [f for f in os.listdir(start_dir) if f.endswith(('.png', '.jpg', '.jpeg'))]
    start_images_with_ids = [(f, extract_id(f)) for f in start_images]
    start_images_with_ids = [(f, id_) for f, id_ in start_images_with_ids if id_ is not None]
    start_images_with_ids.sort(key=lambda x: x[1])
    print(f"Gefundene Startbilder: {len(start_images_with_ids)}")
except FileNotFoundError:
    print(f"Fehler: Der Ordner '{start_dir}' wurde nicht gefunden.")
    exit()

# Iteriere durch alle UUID-Ordner
uuid_folders = [f for f in os.listdir(task_data_dir) if os.path.isdir(os.path.join(task_data_dir, f))]
print(f"Gefundene UUID-Ordner: {len(uuid_folders)}")

# Erstelle Basis-Output-Ordner
base_output_dir = "./task-data/lpips"
os.makedirs(base_output_dir, exist_ok=True)

for uuid in uuid_folders:
    uuid_path = os.path.join(task_data_dir, uuid)
    # Look for images in the 'image' subfolder within each UUID folder
    uuid_image_path = os.path.join(uuid_path, "images")
    print(f"\n{'='*80}")
    print(f"VERARBEITE UUID: {uuid}")
    print(f"{'='*80}")
    
    # Erstelle UUID-spezifischen Output-Ordner
    uuid_output_dir = os.path.join(base_output_dir, uuid)
    os.makedirs(uuid_output_dir, exist_ok=True)
    
    # Finde alle generierten Bilder in diesem UUID-Ordner (im image Unterordner)
    try:
        target_images = []
        # Check if the image folder exists
        if os.path.exists(uuid_image_path):
            for root, dirs, files in os.walk(uuid_image_path):
                for file in files:
                    if file.endswith(('.png', '.jpg', '.jpeg')) and ('task' in file and 'it' in file):
                        target_images.append(os.path.join(root, file))
        else:
            print(f"  Image-Ordner nicht gefunden: {uuid_image_path}")
            continue
        
        if not target_images:
            print(f"Keine Zielbilder in UUID {uuid} gefunden. Überspringe.")
            continue
            
        print(f"Gefundene Zielbilder für {uuid}: {len(target_images)}")
        
    except Exception as e:
        print(f"Fehler beim Durchsuchen von UUID {uuid}: {e}")
        continue

    # Gruppiere Bilder nach Tasks
    traget_by_task = {}
    task_iterations = {}
    
    for img_path in target_images:
        img_filename = os.path.basename(img_path)
        it_match = re.search(r'task(\d+)_it(\d+)', img_filename)
        if it_match:
            task_id = int(it_match.group(1))
            iteration = int(it_match.group(2))
            if task_id not in traget_by_task:
                traget_by_task[task_id] = []
                task_iterations[task_id] = set()
            traget_by_task[task_id].append(img_path)
            task_iterations[task_id].add(iteration)

    # Berechne LPIPS für diese UUID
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
                print(f"  WARNUNG: Keine Zielbilder für Task {task_id} in UUID {uuid} gefunden.")
                continue

            try:
                start_tensor = lade_und_verarbeite_bild(start_image_path)
                print(f"\n  --- Task {task_id}: Startbild {start_filename} ---")
                task_results = {}

                for target_image_path in traget_by_task[task_id]:
                    target_filename = os.path.basename(target_image_path)

                    try:
                        target_tensor = lade_und_verarbeite_bild(target_image_path)
                        distance = lpips_model(start_tensor, target_tensor).item()

                        # Iteration extrahieren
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

                        print(f"    -> {target_filename:<25} | LPIPS: {distance:.4f}")

                    except Exception as e:
                        print(f"    -> Fehler bei {target_filename}: {e}")

                if task_results:
                    best_target = min(task_results.items(), key=lambda x: x[1])
                    print(f"    Bestes Bild: {os.path.basename(best_target[0])} (LPIPS: {best_target[1]:.4f})")

            except Exception as e:
                print(f"  Fehler bei Startbild {start_filename}: {e}")

    # Speichere Ergebnisse für diese UUID
    if results:
        average_lpips = total_lpips / comparison_count
        
        print(f"\n  ZUSAMMENFASSUNG FÜR UUID {uuid}:")
        print(f"  Bildpaare bewertet: {comparison_count}")
        print(f"  Durchschnittlicher LPIPS: {average_lpips:.4f}")
        
        # Print average LPIPS for each task and iteration
        print(f"\n  DURCHSCHNITTLICHE LPIPS-WERTE PRO TASK UND ITERATION:")
        for task_id in sorted(lpips_by_task_and_iteration.keys()):
            print(f"    Task {task_id}:")
            iteration_dict = lpips_by_task_and_iteration[task_id]
            for iteration in sorted(iteration_dict.keys()):
                values = iteration_dict[iteration]
                avg = sum(values) / len(values)
                print(f"      Iteration {iteration:>2}: {avg:.4f} (über {len(values)} Vergleiche)")

        # Speichere Textresultate
        results_file = os.path.join(uuid_output_dir, "lpips_results.txt")
        with open(results_file, 'w') as f:
            f.write(f"LPIPS Ergebnisse für UUID: {uuid}\n")
            f.write(f"{'='*50}\n\n")
            f.write(f"Bildpaare bewertet: {comparison_count}\n")
            f.write(f"Durchschnittlicher LPIPS: {average_lpips:.4f}\n\n")
            
            f.write("Durchschnittliche LPIPS-Werte pro Task und Iteration:\n")
            for task_id in sorted(lpips_by_task_and_iteration.keys()):
                f.write(f"  Task {task_id}:\n")
                iteration_dict = lpips_by_task_and_iteration[task_id]
                for iteration in sorted(iteration_dict.keys()):
                    values = iteration_dict[iteration]
                    avg = sum(values) / len(values)
                    f.write(f"    Iteration {iteration:>2}: {avg:.4f} (über {len(values)} Vergleiche)\n")
                f.write("\n")
            
            f.write("Durchschnittliche LPIPS-Werte pro Iteration (alle Tasks):\n")
            for iteration in sorted(lpips_per_iteration.keys()):
                values = lpips_per_iteration[iteration]
                avg = sum(values) / len(values)
                f.write(f"  Iteration {iteration:>2}: {avg:.4f} über {len(values)} Vergleiche\n")
            
            f.write("\nDetailierte Ergebnisse:\n")
            sorted_results = sorted(results.items(), key=lambda item: item[1])
            for result_key, distance in sorted_results:
                f.write(f"  {result_key}: {distance:.4f}\n")
        
        print(f"    Textresultate gespeichert: {results_file}")
        
        # Erstelle Plots pro Task für diese UUID
        for task_id, iteration_dict in lpips_by_task_and_iteration.items():
            iterations = sorted(iteration_dict.keys())
            averages = [sum(vals) / len(vals) for it, vals in sorted(iteration_dict.items())]

            plt.figure(figsize=(10, 6))
            plt.plot(iterations, averages, marker='o', linewidth=2, markersize=6)
            plt.title(f"LPIPS Verlauf - UUID: {uuid}, Task: {task_id}")
            plt.xlabel("Iteration")
            plt.ylabel("LPIPS Distanz (Durchschnitt)")
            plt.grid(True, alpha=0.3)
            plt.tight_layout()
            
            plot_path = os.path.join(uuid_output_dir, f"task_{task_id}_lpips.png")
            plt.savefig(plot_path, dpi=300, bbox_inches='tight')
            plt.close()
            print(f"    Plot gespeichert: {plot_path}")

        # Gesamtplot für alle Tasks dieser UUID
        if lpips_by_task_and_iteration:
            plt.figure(figsize=(12, 8))
            for task_id, iteration_dict in sorted(lpips_by_task_and_iteration.items()):
                iterations = sorted(iteration_dict.keys())
                averages = [sum(vals) / len(vals) for it, vals in sorted(iteration_dict.items())]
                plt.plot(iterations, averages, marker='o', label=f'Task {task_id}', linewidth=2)
            
            plt.title(f"LPIPS Verlauf - Alle Tasks für UUID: {uuid}")
            plt.xlabel("Iteration")
            plt.ylabel("LPIPS Distanz (Durchschnitt)")
            plt.legend()
            plt.grid(True, alpha=0.3)
            plt.tight_layout()
            
            overview_path = os.path.join(uuid_output_dir, f"all_tasks_overview.png")
            plt.savefig(overview_path, dpi=300, bbox_inches='tight')
            plt.close()
            print(f"    Übersichtsplot gespeichert: {overview_path}")

    else:
        print(f"  Keine auswertbaren Bilder für UUID {uuid} gefunden.")

print(f"\n{'='*80}")
print("ALLE UUIDs VERARBEITET!")
print(f"Ergebnisse gespeichert in: {base_output_dir}")

# Erstelle eine Gesamtübersicht aller UUIDs, Tasks und Iterationen
print(f"\n{'='*80}")
print("GESAMTÜBERSICHT: LPIPS-PROGRESSION PRO UUID, TASK UND ITERATION")
print(f"{'='*80}")

# Sammle alle Daten aus den gespeicherten Ergebnissen
summary_data = {}
for uuid in uuid_folders:
    results_file = os.path.join(base_output_dir, uuid, "lpips_results.txt")
    if os.path.exists(results_file):
        print(f"\nUUID: {uuid}")
        print("-" * 60)
        
        # Lese die Ergebnisse aus der Datei
        with open(results_file, 'r') as f:
            content = f.read()
            
        # Suche nach Task-Iteration-Daten
        in_task_section = False
        current_task = None
        
        for line in content.split('\n'):
            if 'Durchschnittliche LPIPS-Werte pro Task und Iteration:' in line:
                in_task_section = True
                continue
            elif 'Durchschnittliche LPIPS-Werte pro Iteration (alle Tasks):' in line:
                in_task_section = False
                continue
                
            if in_task_section and line.strip():
                if line.startswith('  Task '):
                    current_task = line.split('Task ')[1].split(':')[0]
                    print(f"  Task {current_task}:")
                elif line.startswith('    Iteration ') and current_task:
                    # Parse: "    Iteration  0: 0.3474 (über 4 Vergleiche)"
                    parts = line.split(':')
                    iteration = parts[0].split('Iteration')[1].strip()
                    lpips_part = parts[1].split('(')[0].strip()
                    comparison_part = parts[1].split('(')[1].split(')')[0] if '(' in parts[1] else ""
                    
                    print(f"    Iteration {iteration:>2}: {lpips_part} ({comparison_part})")
                    
                    # Speichere für Trend-Analyse
                    key = f"{uuid}_task{current_task}"
                    if key not in summary_data:
                        summary_data[key] = {}
                    summary_data[key][int(iteration)] = float(lpips_part)

# Analysiere Trends für jede Task in jeder UUID
print(f"\n{'='*80}")
print("TREND-ANALYSE: VERBESSERT SICH DIE LPIPS ÜBER ITERATIONEN?")
print(f"{'='*80}")

for key in sorted(summary_data.keys()):
    uuid_part, task_part = key.split('_task')
    iterations = sorted(summary_data[key].keys())
    
    if len(iterations) > 1:  # Nur analysieren wenn mehrere Iterationen vorhanden
        values = [summary_data[key][it] for it in iterations]
        
        print(f"\n{uuid_part} - Task {task_part}:")
        print("  Iterationen:", " -> ".join([f"It{it}: {summary_data[key][it]:.4f}" for it in iterations]))
        
        # Berechne Trend
        first_value = values[0]
        last_value = values[-1]
        improvement = first_value - last_value
        improvement_percent = (improvement / first_value) * 100 if first_value != 0 else 0
        
        if improvement > 0:
            print(f"  ✓ VERBESSERT: -{improvement:.4f} ({improvement_percent:+.1f}%)")
        elif improvement < 0:
            print(f"  ✗ VERSCHLECHTERT: {abs(improvement):.4f} ({improvement_percent:+.1f}%)")
        else:
            print(f"  = UNVERÄNDERT")
            
        # Finde beste Iteration
        best_iteration = min(summary_data[key].items(), key=lambda x: x[1])
        print(f"  Beste Iteration: {best_iteration[0]} (LPIPS: {best_iteration[1]:.4f})")

print(f"\n{'='*80}")