#!/usr/bin/env python3
"""
Performance-Report-Generator für GAN und Bayesianischen Optimierer.
Erstellt verschiedene Diagramme zur Bewertung der Leistung des Systems.
"""

import os
import json
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from datetime import datetime
import torch
from sklearn.manifold import TSNE
# from utils import get_task_data_dir

# Pfade definieren
uuid = None # TODO
# TASK_DATA_DIR = get_task_data_dir()
# New: 
#TASK_DATA_DIR = get_user_data_dir(uuid)
REPORT_DIR = os.path.join(TASK_DATA_DIR, "performance_reports")
os.makedirs(REPORT_DIR, exist_ok=True)

# Report-ID generieren
REPORT_ID = datetime.now().strftime("%Y%m%d_%H%M%S")

# ---- Hilfsfunktionen ----

def load_task_data(task_id):
    """Lädt die Daten einer Task aus der JSON-Datei."""
    task_file = os.path.join(TASK_DATA_DIR, f"task{task_id}.json")
    if not os.path.exists(task_file):
        print(f"Task-Datei {task_file} nicht gefunden.")
        return None
        
    with open(task_file, 'r') as f:
        return json.load(f)

def extract_ratings_per_iteration(task_data):
    """Extrahiert Bewertungen pro Iteration aus den Task-Daten."""
    iterations = []
    avg_ratings = []
    max_ratings = []
    min_ratings = []
    
    for key in sorted(task_data.keys()):
        if key.startswith("it") and 'rating' in task_data[key]:
            it_num = int(key[2:])  # Extrahiere Iterationsnummer
            ratings = [r for r in task_data[key]['rating'] if r is not None and r != "NaN"]
            
            if ratings:
                iterations.append(it_num)
                avg_ratings.append(sum(ratings) / len(ratings))
                max_ratings.append(max(ratings))
                min_ratings.append(min(ratings))
    
    return {
        'iterations': iterations,
        'avg_ratings': avg_ratings,
        'max_ratings': max_ratings,
        'min_ratings': min_ratings
    }

# ---- Diagramm-Funktionen ----

def plot_rating_convergence(task_ids):
    """Zeichnet die Konvergenz der Bewertungen über Iterationen für mehrere Tasks."""
    plt.figure(figsize=(12, 7))
    
    for task_id in task_ids:
        task_data = load_task_data(task_id)
        if not task_data:
            continue
            
        rating_data = extract_ratings_per_iteration(task_data)
        
        plt.plot(rating_data['iterations'], rating_data['max_ratings'], 
                 marker='o', label=f'Task {task_id} (Max)')
        plt.plot(rating_data['iterations'], rating_data['avg_ratings'], 
                 marker='x', linestyle='--', label=f'Task {task_id} (Avg)')
    
    plt.xlabel('Iteration')
    plt.ylabel('Rating')
    plt.title('Rating-Konvergenz über Iterationen')
    plt.legend()
    plt.grid(True, alpha=0.3)
    
    # Speichere das Diagramm
    plot_path = os.path.join(REPORT_DIR, f"rating_convergence_{REPORT_ID}.png")
    plt.savefig(plot_path, dpi=300, bbox_inches='tight')
    plt.close()
    
    return plot_path

def plot_rating_distribution(task_ids):
    """Zeichnet die Verteilung der Ratings für jede Task als Violin-Plot."""
    all_ratings = []
    all_task_labels = []
    
    plt.figure(figsize=(12, 7))
    
    for task_id in task_ids:
        task_data = load_task_data(task_id)
        if not task_data:
            continue
        
        # Sammle alle Ratings aus allen Iterationen
        task_ratings = []
        for key in task_data:
            if key.startswith("it") and 'rating' in task_data[key]:
                ratings = [r for r in task_data[key]['rating'] if r is not None and r != "NaN"]
                task_ratings.extend(ratings)
        
        all_ratings.extend(task_ratings)
        all_task_labels.extend([f"Task {task_id}"] * len(task_ratings))
    
    # Erstelle einen DataFrame für seaborn
    df = pd.DataFrame({
        'Task': all_task_labels,
        'Rating': all_ratings
    })
    
    # Zeichne Violin-Plot
    sns.violinplot(x='Task', y='Rating', data=df)
    plt.title('Verteilung der Ratings pro Task')
    plt.grid(True, alpha=0.3)
    
    # Speichere das Diagramm
    plot_path = os.path.join(REPORT_DIR, f"rating_distribution_{REPORT_ID}.png")
    plt.savefig(plot_path, dpi=300, bbox_inches='tight')
    plt.close()
    
    return plot_path

def plot_rating_improvement(task_ids):
    """Zeigt die Verbesserung der Ratings von der ersten bis zur letzten Iteration."""
    plt.figure(figsize=(10, 6))
    
    improvements = []
    task_labels = []
    
    for task_id in task_ids:
        task_data = load_task_data(task_id)
        if not task_data:
            continue
        
        rating_data = extract_ratings_per_iteration(task_data)
        
        if len(rating_data['iterations']) >= 2:
            first_max = rating_data['max_ratings'][0]
            last_max = rating_data['max_ratings'][-1]
            improvement = last_max - first_max
            
            improvements.append(improvement)
            task_labels.append(f"Task {task_id}")
    
    # Plot erstellen
    plt.bar(task_labels, improvements)
    plt.axhline(y=0, color='k', linestyle='--', alpha=0.3)
    plt.ylabel('Verbesserung im Rating (letzte vs. erste Iteration)')
    plt.title('Rating-Verbesserung durch Bayesian Optimization')
    
    # Füge Werte über den Balken hinzu
    for i, v in enumerate(improvements):
        plt.text(i, v + 0.1, f"{v:.1f}", ha='center')
    
    # Speichere das Diagramm
    plot_path = os.path.join(REPORT_DIR, f"rating_improvement_{REPORT_ID}.png")
    plt.savefig(plot_path, dpi=300, bbox_inches='tight')
    plt.close()
    
    return plot_path

def generate_full_report(task_ids):
    """Generiert einen vollständigen Bericht mit allen Diagrammen."""
    print(f"Erstelle Performance-Bericht für Tasks: {task_ids}")
    
    # Erstelle die einzelnen Diagramme
    convergence_plot = plot_rating_convergence(task_ids)
    distribution_plot = plot_rating_distribution(task_ids)
    improvement_plot = plot_rating_improvement(task_ids)
    
    # Erstelle eine HTML-Berichtsdatei
    report_html = os.path.join(REPORT_DIR, f"bo_analysis_report_{REPORT_ID}.html")
    
    with open(report_html, 'w') as f:
        f.write(f"""
        <!DOCTYPE html>
        <html>
        <head>
            <title>Bayesian Optimization Performance Report</title>
            <style>
                body {{ font-family: Arial, sans-serif; margin: 20px; }}
                h1, h2 {{ color: #333; }}
                .plot-container {{ margin: 20px 0; }}
                img {{ max-width: 100%; border: 1px solid #ddd; }}
            </style>
        </head>
        <body>
            <h1>Bayesian Optimization Performance Report</h1>
            <p>Report ID: {REPORT_ID}</p>
            <p>Tasks analyzed: {', '.join([f'Task {t}' for t in task_ids])}</p>
            
            <h2>Rating Konvergenz</h2>
            <div class="plot-container">
                <img src="{os.path.basename(convergence_plot)}" alt="Rating Convergence Plot">
                <p>Dieses Diagramm zeigt die Entwicklung der Ratings (Maximum und Durchschnitt) über alle Iterationen für jede Task.</p>
            </div>
            
            <h2>Rating Verteilung</h2>
            <div class="plot-container">
                <img src="{os.path.basename(distribution_plot)}" alt="Rating Distribution Plot">
                <p>Dieses Diagramm zeigt die Verteilung aller Ratings für jede Task als Violin-Plot.</p>
            </div>
            
            <h2>Rating Verbesserung</h2>
            <div class="plot-container">
                <img src="{os.path.basename(improvement_plot)}" alt="Rating Improvement Plot">
                <p>Dieses Diagramm zeigt die Gesamtverbesserung vom ersten zum letzten Durchlauf für jede Task.</p>
            </div>
            
            <h2>Zusammenfassung</h2>
            <p>Die Bayesian Optimization zeigt [Ihre Schlussfolgerung hier...]</p>
            
            <footer>
                <p>Generiert am: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}</p>
            </footer>
        </body>
        </html>
        """)
    
    print(f"Bericht wurde erstellt: {report_html}")
    return report_html

if __name__ == "__main__":
    # Verfügbare Tasks erkennen
    available_tasks = []
    for file in os.listdir(TASK_DATA_DIR):
        if file.startswith("task") and file.endswith(".json"):
            task_id = file.replace("task", "").replace(".json", "")
            if task_id.isdigit():
                available_tasks.append(int(task_id))
    
    if available_tasks:
        print(f"Gefundene Tasks: {available_tasks}")
        report = generate_full_report(available_tasks)
        print(f"Bericht erstellt: {report}")
    else:
        print("Keine Task-Dateien gefunden.")
