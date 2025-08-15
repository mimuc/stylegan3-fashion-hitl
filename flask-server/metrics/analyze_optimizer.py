#!/usr/bin/env python3
"""
Bayesian Optimization Analyse-Tool

Dieses Skript analysiert die Performance der Bayesian Optimization in bo.py,
visualisiert wichtige Metriken und erstellt Berichte für verschiedene Tasks.
"""

import os
import json
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from utils import get_vectors_and_ratings, get_current_task_id
from datetime import datetime
import argparse
from collections import defaultdict
import glob


class BOAnalyzer:
    def __init__(self, output_dir=None):
        """Initialisiert den Bayesian Optimization Analyzer.
        
        Args:
            output_dir: Verzeichnis für Ausgabedateien (optional)
        """
        self.tasks_data = {}  #
        
        if output_dir is None:
            self.output_dir = os.path.join(os.path.dirname(__file__), "bo-performance")
        else:
            self.output_dir = output_dir
            
        os.makedirs(self.output_dir, exist_ok=True)
        self.timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        
        self.aggregated_metrics = {
            "improvement_rates": [],         
            "convergence_speeds": [],         
            "exploration_exploitation": 
            "rating_distributions": [],       
            "best_ratings": [],               
            "mean_ratings": []                
        }

    def load_task_data(self, uuid, task_id):
        """Lädt die Daten für eine bestimmte Task.
        
        Args:
            task_id: ID der zu analysierenden Task
            
        Returns:
            bool: True wenn Daten erfolgreich geladen wurden, sonst False
        """
        print(f"Lade Daten für Task {task_id}...")
        task_data = get_vectors_and_ratings(uuid, task_id)

        if not task_data or "vectors" not in task_data or "rating" not in task_data:
            print(f"Keine gültigen Daten für Task {task_id} gefunden.")
            return False
            
      
        all_ratings = []
        ratings_per_iteration = defaultdict(list)
        
        current_iteration = task_data.get("current_iteration", 0)
        ratings = task_data.get("rating", [])
    
        for i, rating in enumerate(ratings):
            if rating is not None and rating != "NaN":
                try:
                    rating_float = float(rating)
                    all_ratings.append(rating_float)
           
                    iteration = i // 4
                    if iteration <= current_iteration:
                        ratings_per_iteration[iteration].append(rating_float)
                except (ValueError, TypeError):
                    pass
                    
        #  statistische Daten pro Iteration
        iterations_stats = []
        for iteration, iter_ratings in ratings_per_iteration.items():
            if iter_ratings:
                stats = {
                    "iteration": iteration,
                    "ratings": iter_ratings,
                    "mean": np.mean(iter_ratings),
                    "max": max(iter_ratings),
                    "min": min(iter_ratings),
                    "std": np.std(iter_ratings),
                    "count": len(iter_ratings)
                }
                iterations_stats.append(stats)
        
        # Sortiere nach Iteration
        iterations_stats.sort(key=lambda x: x["iteration"])
        
        # Speichere die verarbeiteten Daten
        self.tasks_data[task_id] = {
            "all_ratings": all_ratings,
            "iterations_stats": iterations_stats,
            "current_iteration": current_iteration,
            "total_ratings": len(all_ratings)
        }
        
        print(f"Daten für Task {task_id} erfolgreich geladen: {len(all_ratings)} Bewertungen über {len(iterations_stats)} Iterationen.")
        return True

    def calculate_metrics(self, task_id):
        """Berechnet wichtige Metriken für die angegebene Task.
        
        Args:
            task_id: ID der zu analysierenden Task
            
        Returns:
            dict: Berechnete Metriken
        """
        if task_id not in self.tasks_data:
            print(f"Keine Daten für Task {task_id} vorhanden.")
            return {}
            
        task_data = self.tasks_data[task_id]
        iterations_stats = task_data["iterations_stats"]
        
        if not iterations_stats:
            print(f"Keine Iterations-Daten für Task {task_id}.")
            return {}
            
        metrics = {}
        
        # 1. Konvergenzgeschwindigkeit: wie schnell erreicht der Algorithmus hohe Ratings?
        # Definition: Iteration, in der erstmals ein Rating über 7.0 erreicht wurde
        convergence_iter = None
        for i, stats in enumerate(iterations_stats):
            if stats["max"] >= 7.0:
                convergence_iter = stats["iteration"]
                break
        metrics["convergence_iteration"] = convergence_iter
        
        # 2. Verbesserungsrate: mittlere Veränderung der maximalen Bewertung zwischen Iterationen
        improvements = []
        for i in range(1, len(iterations_stats)):
            improvement = iterations_stats[i]["max"] - iterations_stats[i-1]["max"]
            improvements.append(improvement)
        
        metrics["mean_improvement"] = np.mean(improvements) if improvements else 0
        metrics["improvements"] = improvements
        
        # 3. Exploration-Exploitation-Balance: Varianz der Bewertungen pro Iteration
        # Hohe Varianz deutet auf mehr Exploration hin, niedrige auf mehr Exploitation
        exploration_exploitation = [stats["std"] for stats in iterations_stats]
        metrics["exploration_exploitation"] = exploration_exploitation
        
        # 4. Regret: Unterschied zwischen theoretischem Maximum  und erreichten Werten
        # Simple regret: Unterschied zum besten erreichten Wert
        best_rating = max([stats["max"] for stats in iterations_stats])
        metrics["simple_regret"] = 10.0 - best_rating
        
        # Cumulative regret: Summe aller Unterschiede zum theoretischen Maximum
        metrics["cumulative_regret"] = sum(10.0 - rating for rating in task_data["all_ratings"])
        
        # 5. Rating-Entwicklung
        metrics["max_ratings_per_iter"] = [stats["max"] for stats in iterations_stats]
        metrics["mean_ratings_per_iter"] = [stats["mean"] for stats in iterations_stats]
        metrics["std_ratings_per_iter"] = [stats["std"] for stats in iterations_stats]
        
        # 6. Gesamtstatistiken
        metrics["best_rating"] = best_rating
        metrics["mean_rating"] = np.mean(task_data["all_ratings"])
        metrics["rating_std"] = np.std(task_data["all_ratings"])
        
        # Speichere die berechneten Metriken in den Task-Daten
        self.tasks_data[task_id]["metrics"] = metrics
        
        # Füge Metriken zu den aggregierten Daten hinzu
        if metrics.get("mean_improvement") is not None:
            self.aggregated_metrics["improvement_rates"].append(metrics["mean_improvement"])
        
        if metrics.get("convergence_iteration") is not None:
            self.aggregated_metrics["convergence_speeds"].append(metrics["convergence_iteration"])
            
        self.aggregated_metrics["exploration_exploitation"].append(exploration_exploitation)
        self.aggregated_metrics["best_ratings"].append(best_rating)
        self.aggregated_metrics["mean_ratings"].append(metrics["mean_rating"])
        
        return metrics

    def visualize_task(self, task_id):
        """Erstellt Visualisierungen für eine bestimmte Task.
        
        Args:
            task_id: ID der zu visualisierenden Task
            
        Returns:
            str: Pfad zur gespeicherten Visualisierungsdatei
        """
        if task_id not in self.tasks_data or "metrics" not in self.tasks_data[task_id]:
            print(f"Keine Metriken für Task {task_id} vorhanden.")
            return None
            
        task_data = self.tasks_data[task_id]
        metrics = task_data["metrics"]
        
        # Erstelle eine Abbildung mit mehreren Unterdiagrammen
        fig = plt.figure(figsize=(15, 12))
        fig.suptitle(f"Bayesian Optimization Analyse - Task {task_id}", fontsize=16)
        
        # 1. Rating-Entwicklung über Iterationen
        ax1 = plt.subplot(2, 2, 1)
        iterations = range(len(metrics["max_ratings_per_iter"]))
        ax1.plot(iterations, metrics["max_ratings_per_iter"], 'ro-', label='Maximum')
        ax1.plot(iterations, metrics["mean_ratings_per_iter"], 'bo-', label='Mittelwert')
        ax1.fill_between(iterations, 
                         np.array(metrics["mean_ratings_per_iter"]) - np.array(metrics["std_ratings_per_iter"]),
                         np.array(metrics["mean_ratings_per_iter"]) + np.array(metrics["std_ratings_per_iter"]),
                         alpha=0.2, color='blue')
        ax1.set_xlabel('Iteration')
        ax1.set_ylabel('Rating')
        ax1.set_title('Entwicklung der Ratings über Iterationen')
        ax1.grid(True)
        ax1.legend()
        
        # 2. Verbesserungsrate zwischen Iterationen
        ax2 = plt.subplot(2, 2, 2)
        if "improvements" in metrics and metrics["improvements"]:
            improvements_iterations = range(1, len(metrics["improvements"]) + 1)
            ax2.bar(improvements_iterations, metrics["improvements"])
            ax2.axhline(y=0, color='r', linestyle='-', alpha=0.3)
            ax2.set_xlabel('Iteration')
            ax2.set_ylabel('Verbesserung')
            ax2.set_title('Verbesserung des maximalen Ratings pro Iteration')
            ax2.grid(True, axis='y')
        else:
            ax2.text(0.5, 0.5, "Keine Verbesserungsdaten verfügbar", 
                     horizontalalignment='center', verticalalignment='center')
        
        # 3. Exploration-Exploitation-Balance (Standardabweichung pro Iteration)
        ax3 = plt.subplot(2, 2, 3)
        if "exploration_exploitation" in metrics and metrics["exploration_exploitation"]:
            exp_iterations = range(len(metrics["exploration_exploitation"]))
            ax3.plot(exp_iterations, metrics["exploration_exploitation"], 'go-')
            ax3.set_xlabel('Iteration')
            ax3.set_ylabel('Standardabweichung der Ratings')
            ax3.set_title('Exploration-Exploitation-Balance')
            ax3.grid(True)
        else:
            ax3.text(0.5, 0.5, "Keine Exploration-Exploitation-Daten verfügbar", 
                     horizontalalignment='center', verticalalignment='center')
        
        # 4. Zusammenfassung der Metriken als Text
        ax4 = plt.subplot(2, 2, 4)
        ax4.axis('off')
        summary_text = (
            f"Metriken für Task {task_id}:\n\n"
            f"Beste Bewertung: {metrics.get('best_rating', 'N/A'):.2f}\n"
            f"Mittlere Bewertung: {metrics.get('mean_rating', 'N/A'):.2f}\n"
            f"Simple Regret: {metrics.get('simple_regret', 'N/A'):.2f}\n"
            f"Kumulative Regret: {metrics.get('cumulative_regret', 'N/A'):.2f}\n"
            f"Mittlere Verbesserung: {metrics.get('mean_improvement', 'N/A'):.4f}\n"
            f"Konvergenz-Iteration: {metrics.get('convergence_iteration', 'Nicht erreicht')}\n"
            f"Anzahl der Bewertungen: {task_data.get('total_ratings', 'N/A')}\n"
        )
        ax4.text(0.1, 0.5, summary_text, fontsize=12, verticalalignment='center')
        
        plt.tight_layout(rect=[0, 0, 1, 0.95])
        
        # Speichere die Visualisierung
        filename = f"bo_analysis_task{task_id}_{self.timestamp}.png"
        filepath = os.path.join(self.output_dir, filename)
        plt.savefig(filepath)
        plt.close(fig)
        
        print(f"Visualisierung für Task {task_id} gespeichert unter: {filepath}")
        return filepath

    def visualize_aggregate(self, task_ids):
        """Erstellt aggregierte Visualisierungen über mehrere Tasks hinweg.
        
        Args:
            task_ids: Liste der Task-IDs, die in die Aggregation einbezogen werden sollen
            
        Returns:
            str: Pfad zur gespeicherten Visualisierungsdatei
        """
        if not task_ids:
            print("Keine Tasks für die aggregierte Visualisierung angegeben.")
            return None
            
        # Erstelle eine Abbildung mit mehreren Unterdiagrammen
        fig = plt.figure(figsize=(15, 12))
        fig.suptitle(f"Aggregierte Bayesian Optimization Analyse - {len(task_ids)} Tasks", fontsize=16)
        
        # 1. Verteilung der besten Ratings über alle Tasks
        ax1 = plt.subplot(2, 2, 1)
        if self.aggregated_metrics["best_ratings"]:
            sns.histplot(self.aggregated_metrics["best_ratings"], ax=ax1, kde=True)
            ax1.set_xlabel('Beste Bewertung')
            ax1.set_ylabel('Anzahl der Tasks')
            ax1.set_title('Verteilung der besten Bewertungen')
            
            # Markiere den Mittelwert
            mean_best = np.mean(self.aggregated_metrics["best_ratings"])
            ax1.axvline(x=mean_best, color='r', linestyle='--')
            ax1.text(mean_best + 0.1, 0.8 * ax1.get_ylim()[1], f'Mittelwert: {mean_best:.2f}')
        else:
            ax1.text(0.5, 0.5, "Keine Daten verfügbar", 
                     horizontalalignment='center', verticalalignment='center')
        
        # 2. Verteilung der Konvergenzgeschwindigkeiten
        ax2 = plt.subplot(2, 2, 2)
        if self.aggregated_metrics["convergence_speeds"]:
            # Filtere "None"-Werte heraus (Tasks, die nicht konvergiert haben)
            valid_speeds = [s for s in self.aggregated_metrics["convergence_speeds"] if s is not None]
            
            if valid_speeds:
                sns.histplot(valid_speeds, ax=ax2, kde=True)
                ax2.set_xlabel('Konvergenz-Iteration')
                ax2.set_ylabel('Anzahl der Tasks')
                ax2.set_title('Verteilung der Konvergenzgeschwindigkeiten')
                
                # Markiere den Mittelwert
                mean_conv = np.mean(valid_speeds)
                ax2.axvline(x=mean_conv, color='r', linestyle='--')
                ax2.text(mean_conv + 0.1, 0.8 * ax2.get_ylim()[1], f'Mittelwert: {mean_conv:.2f}')
            else:
                ax2.text(0.5, 0.5, "Keine konvergierten Tasks", 
                         horizontalalignment='center', verticalalignment='center')
        else:
            ax2.text(0.5, 0.5, "Keine Daten verfügbar", 
                     horizontalalignment='center', verticalalignment='center')
        
        # 3. Verbesserungsraten über alle Tasks
        ax3 = plt.subplot(2, 2, 3)
        if self.aggregated_metrics["improvement_rates"]:
            sns.histplot(self.aggregated_metrics["improvement_rates"], ax=ax3, kde=True)
            ax3.set_xlabel('Mittlere Verbesserungsrate')
            ax3.set_ylabel('Anzahl der Tasks')
            ax3.set_title('Verteilung der Verbesserungsraten')
            
            # Markiere den Mittelwert
            mean_imp = np.mean(self.aggregated_metrics["improvement_rates"])
            ax3.axvline(x=mean_imp, color='r', linestyle='--')
            ax3.text(mean_imp + 0.01, 0.8 * ax3.get_ylim()[1], f'Mittelwert: {mean_imp:.4f}')
        else:
            ax3.text(0.5, 0.5, "Keine Daten verfügbar", 
                     horizontalalignment='center', verticalalignment='center')
        
        # 4. Zusammenfassung der aggregierten Metriken als Text
        ax4 = plt.subplot(2, 2, 4)
        ax4.axis('off')
        
        # Berechne zusammenfassende Statistiken
        mean_best_rating = np.mean(self.aggregated_metrics["best_ratings"]) if self.aggregated_metrics["best_ratings"] else "N/A"
        mean_rating = np.mean(self.aggregated_metrics["mean_ratings"]) if self.aggregated_metrics["mean_ratings"] else "N/A"
        
        valid_speeds = [s for s in self.aggregated_metrics["convergence_speeds"] if s is not None]
        mean_convergence = np.mean(valid_speeds) if valid_speeds else "N/A"
        convergence_rate = len(valid_speeds) / len(self.aggregated_metrics["convergence_speeds"]) * 100 if self.aggregated_metrics["convergence_speeds"] else 0
        
        mean_improvement = np.mean(self.aggregated_metrics["improvement_rates"]) if self.aggregated_metrics["improvement_rates"] else "N/A"
        
        summary_text = (
            f"Aggregierte Metriken über {len(task_ids)} Tasks:\n\n"
            f"Durchschnittliche beste Bewertung: {mean_best_rating if isinstance(mean_best_rating, str) else mean_best_rating:.2f}\n"
            f"Durchschnittliche mittlere Bewertung: {mean_rating if isinstance(mean_rating, str) else mean_rating:.2f}\n"
            f"Durchschnittliche Konvergenz-Iteration: {mean_convergence if isinstance(mean_convergence, str) else mean_convergence:.2f}\n"
            f"Konvergenzrate: {convergence_rate:.1f}%\n"
            f"Durchschnittliche Verbesserungsrate: {mean_improvement if isinstance(mean_improvement, str) else mean_improvement:.4f}\n"
        )
        ax4.text(0.1, 0.5, summary_text, fontsize=12, verticalalignment='center')
        
        plt.tight_layout(rect=[0, 0, 1, 0.95])
        
        # Speichere die aggregierte Visualisierung
        filename = f"bo_analysis_aggregate_{len(task_ids)}_tasks_{self.timestamp}.png"
        filepath = os.path.join(self.output_dir, filename)
        plt.savefig(filepath)
        plt.close(fig)
        
        print(f"Aggregierte Visualisierung gespeichert unter: {filepath}")
        return filepath

    def create_report(self, task_ids):
        """Erstellt einen HTML-Bericht über die Analyse.
        
        Args:
            task_ids: Liste der Task-IDs, die in den Bericht einbezogen werden sollen
            
        Returns:
            str: Pfad zur HTML-Berichtsdatei
        """
        report_content = []
        report_content.append("<html><head>")
        report_content.append("<style>")
        report_content.append("body { font-family: Arial, sans-serif; margin: 20px; }")
        report_content.append("h1, h2, h3 { color: #333; }")
        report_content.append("table { border-collapse: collapse; width: 100%; margin-bottom: 20px; }")
        report_content.append("th, td { padding: 8px; text-align: left; border-bottom: 1px solid #ddd; }")
        report_content.append("th { background-color: #f2f2f2; }")
        report_content.append(".metric-card { border: 1px solid #ddd; padding: 15px; margin: 10px 0; border-radius: 5px; }")
        report_content.append(".image-container { margin: 20px 0; text-align: center; }")
        report_content.append(".image-container img { max-width: 100%; height: auto; border: 1px solid #ddd; }")
        report_content.append("</style>")
        report_content.append("<title>Bayesian Optimization Analyse-Bericht</title>")
        report_content.append("</head><body>")
        
        # Bericht-Kopf
        report_content.append(f"<h1>Bayesian Optimization Analyse-Bericht</h1>")
        report_content.append(f"<p>Erstellt am: {datetime.now().strftime('%d.%m.%Y, %H:%M:%S')}</p>")
        report_content.append(f"<p>Analysierte Tasks: {', '.join(map(str, task_ids))}</p>")
        
        # Aggregierte Metriken
        report_content.append("<h2>Aggregierte Metriken</h2>")
        
        # Überprüfen, ob es genügend Daten für die Aggregation gibt
        if len(task_ids) >= 2:
            # Verweise auf die aggregierte Visualisierung
            agg_viz_file = os.path.basename(self.visualize_aggregate(task_ids))
            report_content.append("<div class='image-container'>")
            report_content.append(f"<img src='{agg_viz_file}' alt='Aggregierte Visualisierung'>")
            report_content.append("<p><em>Aggregierte Visualisierung über alle Tasks</em></p>")
            report_content.append("</div>")
            
            # Tabelle mit den wichtigsten aggregierten Metriken
            report_content.append("<table>")
            report_content.append("<tr><th>Metrik</th><th>Wert</th><th>Interpretation</th></tr>")
            
            # Durchschnittliche beste Bewertung
            mean_best = np.mean(self.aggregated_metrics["best_ratings"]) if self.aggregated_metrics["best_ratings"] else "N/A"
            if not isinstance(mean_best, str):
                interpretation = "Sehr gut" if mean_best >= 8 else "Gut" if mean_best >= 7 else "Mittelmäßig" if mean_best >= 5 else "Verbesserungswürdig"
                report_content.append(f"<tr><td>Durchschnittliche beste Bewertung</td><td>{mean_best:.2f}</td><td>{interpretation}</td></tr>")
            else:
                report_content.append(f"<tr><td>Durchschnittliche beste Bewertung</td><td>{mean_best}</td><td>Keine Daten</td></tr>")
            
            # Durchschnittliche Konvergenz-Iteration
            valid_speeds = [s for s in self.aggregated_metrics["convergence_speeds"] if s is not None]
            mean_convergence = np.mean(valid_speeds) if valid_speeds else "N/A"
            if not isinstance(mean_convergence, str):
                interpretation = "Sehr schnell" if mean_convergence <= 2 else "Schnell" if mean_convergence <= 3 else "Mittelmäßig" if mean_convergence <= 5 else "Langsam"
                report_content.append(f"<tr><td>Durchschnittliche Konvergenz-Iteration</td><td>{mean_convergence:.2f}</td><td>{interpretation}</td></tr>")
            else:
                report_content.append(f"<tr><td>Durchschnittliche Konvergenz-Iteration</td><td>{mean_convergence}</td><td>Keine Daten</td></tr>")
            
            # Durchschnittliche Verbesserungsrate
            mean_improvement = np.mean(self.aggregated_metrics["improvement_rates"]) if self.aggregated_metrics["improvement_rates"] else "N/A"
            if not isinstance(mean_improvement, str):
                interpretation = "Sehr gut" if mean_improvement >= 0.5 else "Gut" if mean_improvement >= 0.3 else "Mittelmäßig" if mean_improvement >= 0.1 else "Gering"
                report_content.append(f"<tr><td>Durchschnittliche Verbesserungsrate</td><td>{mean_improvement:.4f}</td><td>{interpretation}</td></tr>")
            else:
                report_content.append(f"<tr><td>Durchschnittliche Verbesserungsrate</td><td>{mean_improvement}</td><td>Keine Daten</td></tr>")
                
            report_content.append("</table>")
        else:
            report_content.append("<p>Nicht genügend Tasks für eine aggregierte Analyse.</p>")
        
        # Einzelne Task-Analysen
        report_content.append("<h2>Einzelne Task-Analysen</h2>")
        
        for task_id in task_ids:
            if task_id in self.tasks_data and "metrics" in self.tasks_data[task_id]:
                metrics = self.tasks_data[task_id]["metrics"]
                report_content.append(f"<h3>Task {task_id}</h3>")
                
                # Visualisierung
                viz_file = os.path.basename(self.visualize_task(task_id))
                report_content.append("<div class='image-container'>")
                report_content.append(f"<img src='{viz_file}' alt='Visualisierung für Task {task_id}'>")
                report_content.append(f"<p><em>Visualisierung der Metriken für Task {task_id}</em></p>")
                report_content.append("</div>")
                
                # Metriken-Tabelle
                report_content.append("<table>")
                report_content.append("<tr><th>Metrik</th><th>Wert</th></tr>")
                report_content.append(f"<tr><td>Beste Bewertung</td><td>{metrics.get('best_rating', 'N/A'):.2f}</td></tr>")
                report_content.append(f"<tr><td>Mittlere Bewertung</td><td>{metrics.get('mean_rating', 'N/A'):.2f}</td></tr>")
                report_content.append(f"<tr><td>Simple Regret</td><td>{metrics.get('simple_regret', 'N/A'):.2f}</td></tr>")
                report_content.append(f"<tr><td>Kumulative Regret</td><td>{metrics.get('cumulative_regret', 'N/A'):.2f}</td></tr>")
                report_content.append(f"<tr><td>Mittlere Verbesserung</td><td>{metrics.get('mean_improvement', 'N/A'):.4f}</td></tr>")
                
                conv_iter = metrics.get('convergence_iteration', None)
                if conv_iter is not None:
                    report_content.append(f"<tr><td>Konvergenz-Iteration</td><td>{conv_iter}</td></tr>")
                else:
                    report_content.append(f"<tr><td>Konvergenz-Iteration</td><td>Nicht erreicht</td></tr>")
                
                report_content.append(f"<tr><td>Anzahl der Bewertungen</td><td>{self.tasks_data[task_id].get('total_ratings', 'N/A')}</td></tr>")
                report_content.append("</table>")
            else:
                report_content.append(f"<h3>Task {task_id}</h3>")
                report_content.append("<p>Keine Metrikdaten verfügbar.</p>")
        
        # Schlussfolgerungen und Empfehlungen
        report_content.append("<h2>Schlussfolgerungen und Empfehlungen</h2>")
        
        # Überprüfen, ob genügend Daten für Empfehlungen vorhanden sind
        if len(task_ids) > 0 and any("metrics" in self.tasks_data.get(task_id, {}) for task_id in task_ids):
            # Sammle Erkenntnisse für Empfehlungen
            insights = []
            
            # Beste Bewertungen
            best_ratings = self.aggregated_metrics["best_ratings"]
            if best_ratings:
                mean_best = np.mean(best_ratings)
                if mean_best < 7:
                    insights.append("Die durchschnittliche beste Bewertung liegt unter 7.0, was auf Verbesserungspotenzial hinweist.")
                    insights.append("Empfehlung: Erhöhen Sie die Exploitation (niedrigere Beta-Werte) nach dem Erreichen guter Bewertungen.")
                else:
                    insights.append(f"Die durchschnittliche beste Bewertung von {mean_best:.2f} zeigt gute Ergebnisse der Optimierung.")
            
            # Konvergenzgeschwindigkeit
            valid_speeds = [s for s in self.aggregated_metrics["convergence_speeds"] if s is not None]
            if valid_speeds:
                mean_conv = np.mean(valid_speeds)
                convergence_rate = len(valid_speeds) / len(self.aggregated_metrics["convergence_speeds"]) * 100
                
                if convergence_rate < 80:
                    insights.append(f"Nur {convergence_rate:.1f}% der Tasks erreichen ein Rating von 7.0 oder höher.")
                    insights.append("Empfehlung: Verbessern Sie die frühe Exploration, um schneller gute Bereiche zu finden.")
                
                if mean_conv > 4:
                    insights.append(f"Die durchschnittliche Konvergenz-Iteration von {mean_conv:.2f} ist relativ hoch.")
                    insights.append("Empfehlung: Experimentieren Sie mit adaptiveren Beta-Werten für eine schnellere Konvergenz.")
                else:
                    insights.append(f"Die Konvergenzgeschwindigkeit (Iteration {mean_conv:.2f}) ist gut.")
            
            # Verbesserungsraten
            improvement_rates = self.aggregated_metrics["improvement_rates"]
            if improvement_rates:
                mean_improvement = np.mean(improvement_rates)
                if mean_improvement < 0.2:
                    insights.append(f"Die durchschnittliche Verbesserungsrate von {mean_improvement:.4f} ist niedrig.")
                    insights.append("Empfehlung: Erhöhen Sie die Exploration in frühen Iterationen und verstärken Sie die Exploitation nach guten Ratings.")
                else:
                    insights.append(f"Die durchschnittliche Verbesserungsrate von {mean_improvement:.4f} zeigt eine gute Optimierungsdynamik.")
            
            # Ausgabe der Empfehlungen
            if insights:
                for insight in insights:
                    report_content.append(f"<p>{insight}</p>")
            else:
                report_content.append("<p>Nicht genügend Daten für detaillierte Empfehlungen.</p>")
        else:
            report_content.append("<p>Nicht genügend Daten für Schlussfolgerungen.</p>")
        
        report_content.append("</body></html>")
        
        # Speichere den Bericht
        report_filename = f"bo_analysis_report_{self.timestamp}.html"
        report_filepath = os.path.join(self.output_dir, report_filename)
        
        with open(report_filepath, 'w', encoding='utf-8') as f:
            f.write("\n".join(report_content))
            
        print(f"Analyse-Bericht gespeichert unter: {report_filepath}")
        return report_filepath

    def export_metrics_csv(self, task_ids):
        """Exportiert die berechneten Metriken als CSV-Datei.
        
        Args:
            task_ids: Liste der Task-IDs, deren Metriken exportiert werden sollen
            
        Returns:
            str: Pfad zur CSV-Datei
        """
        rows = []
        
        # Header-Zeile
        header = ["task_id", "beste_bewertung", "mittlere_bewertung", "simple_regret", 
                  "kumulative_regret", "mittlere_verbesserung", "konvergenz_iteration",
                  "anzahl_bewertungen"]
        rows.append(",".join(header))
        
        # Daten-Zeilen
        for task_id in task_ids:
            if task_id in self.tasks_data and "metrics" in self.tasks_data[task_id]:
                metrics = self.tasks_data[task_id]["metrics"]
                task_data = self.tasks_data[task_id]
                
                row = [
                    str(task_id),
                    f"{metrics.get('best_rating', 'N/A')}" if isinstance(metrics.get('best_rating', 'N/A'), str) else f"{metrics.get('best_rating', 'N/A'):.2f}",
                    f"{metrics.get('mean_rating', 'N/A')}" if isinstance(metrics.get('mean_rating', 'N/A'), str) else f"{metrics.get('mean_rating', 'N/A'):.2f}",
                    f"{metrics.get('simple_regret', 'N/A')}" if isinstance(metrics.get('simple_regret', 'N/A'), str) else f"{metrics.get('simple_regret', 'N/A'):.2f}",
                    f"{metrics.get('cumulative_regret', 'N/A')}" if isinstance(metrics.get('cumulative_regret', 'N/A'), str) else f"{metrics.get('cumulative_regret', 'N/A'):.2f}",
                    f"{metrics.get('mean_improvement', 'N/A')}" if isinstance(metrics.get('mean_improvement', 'N/A'), str) else f"{metrics.get('mean_improvement', 'N/A'):.4f}",
                    str(metrics.get('convergence_iteration', 'N/A')),
                    str(task_data.get('total_ratings', 'N/A'))
                ]
                rows.append(",".join(row))
        
        # Speichere die CSV-Datei
        csv_filename = f"bo_metrics_{self.timestamp}.csv"
        csv_filepath = os.path.join(self.output_dir, csv_filename)
        
        with open(csv_filepath, 'w', encoding='utf-8') as f:
            f.write("\n".join(rows))
            
        print(f"Metriken als CSV exportiert: {csv_filepath}")
        return csv_filepath


def run_analysis(task_ids=None, all_tasks=False, output_dir=None):
    """Führt die Analyse für die angegebenen Tasks durch.
    
    Args:
        task_ids: Liste der Task-IDs (optional)
        all_tasks: Wenn True, werden alle verfügbaren Tasks analysiert
        output_dir: Ausgabeverzeichnis (optional)
        
    Returns:
        str: Pfad zum generierten Bericht
    """
    analyzer = BOAnalyzer(output_dir)
    
    if all_tasks:
        # Suche alle verfügbaren Task-Dateien
        task_pattern = os.path.join(os.path.dirname(__file__), "task-data", "task*.json")
        task_files = glob.glob(task_pattern)
        
        if not task_files:
            print("Keine Task-Dateien gefunden.")
            return None
            
        task_ids = []
        for task_file in task_files:
            # Extrahiere die Task-ID aus dem Dateinamen (task123.json -> 123)
            filename = os.path.basename(task_file)
            try:
                task_id = int(filename.replace("task", "").replace(".json", ""))
                task_ids.append(task_id)
            except ValueError:
                continue
    
    if not task_ids:
        # Wenn keine Tasks angegeben wurden und all_tasks False ist,
        # verwende die aktuelle Task
        try:
            current_task = get_current_task_id()
            task_ids = [current_task]
            print(f"Keine Tasks angegeben. Verwende aktuelle Task: {current_task}")
        except:
            print("Konnte keine aktuelle Task ermitteln. Bitte geben Sie Task-IDs an.")
            return None
    
    # Sortiere die Task-IDs
    task_ids = sorted(task_ids)
    print(f"Analysiere {len(task_ids)} Tasks: {task_ids}")
    
    # Lade und analysiere die Daten für jede Task
    for task_id in task_ids:
        if analyzer.load_task_data(task_id):
            analyzer.calculate_metrics(task_id)
    
    # Erstelle Visualisierungen und Bericht
    if task_ids:
        # Erstelle auch einen CSV-Export
        analyzer.export_metrics_csv(task_ids)
        
        # Erstelle den Bericht und gib den Pfad zurück
        return analyzer.create_report(task_ids)
    
    return None


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Analysiere die Performance der Bayesian Optimization.")
    parser.add_argument("--tasks", type=int, nargs="+", help="Liste der zu analysierenden Task-IDs")
    parser.add_argument("--all", action="store_true", help="Alle verfügbaren Tasks analysieren")
    parser.add_argument("--output", type=str, help="Ausgabeverzeichnis")
    
    args = parser.parse_args()
    
    report_path = run_analysis(
        task_ids=args.tasks,
        all_tasks=args.all,
        output_dir=args.output
    )
    
    if report_path:
        print(f"\nAnalyse abgeschlossen. Bericht wurde erstellt: {report_path}")
    else:
        print("\nAnalyse konnte nicht abgeschlossen werden.")
