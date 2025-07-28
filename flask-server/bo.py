import torch
import numpy as np
from botorch.models import SingleTaskGP
from botorch.fit import fit_gpytorch_mll
from gpytorch.mlls import ExactMarginalLogLikelihood
from botorch.optim import optimize_acqf
#from botorch.models.fully_bayesian import SAASFullyBayesianSingleTaskGP
from botorch.fit import fit_fully_bayesian_model_nuts
from botorch.acquisition.monte_carlo import qExpectedImprovement
from botorch.acquisition.monte_carlo import qNoisyExpectedImprovement
from botorch.acquisition import qUpperConfidenceBound
from botorch.sampling import SobolQMCNormalSampler
import json
import os
from botorch.models.transforms import Normalize, Standardize
from utils import get_vectors_and_ratings, get_current_task_id

# Globale Variablen
previous_best_rating = None
count_bad_rating = 0
goodness_counter = 0
high_rating_achieved = False 
last_task_id = None  # Speichert die letzte Task-ID
latent_vectors = []  # Speichert alle Vektoren über alle Iterationen einer Task
ratings = []  # Speichert alle Ratings über alle Iterationen einer Task
elite_vectors = {}  # Speichert die besten Vektoren pro Task-ID mit ihren Ratings
    
def optimize(taskID):
    global previous_best_rating, count_bad_rating, goodness_counter, high_rating_achieved, last_task_id
    global latent_vectors, ratings, elite_vectors
    
    # Debug: Ausgabe der aktuellen Werte vor dem Zurücksetzen
    print(f"[BO] Debug - Vor Task-Prüfung: previous_best_rating={previous_best_rating}, count_bad_rating={count_bad_rating}, goodness_counter={goodness_counter}, high_rating_achieved={high_rating_achieved}, last_task_id={last_task_id}")
    print(f"[BO] Aktuelle Anzahl gespeicherter Vektoren/Ratings: {len(latent_vectors)}/{len(ratings)}")
    
    # Task-Wechsel erkennen und Variablen zurücksetzen
    # Auch zurücksetzen, wenn last_task_id None ist (beim ersten Aufruf)
    if last_task_id is None or last_task_id != taskID:
        latent_vectors.clear()
        ratings.clear()
        print(f"[BO] Task-Wechsel erkannt: {last_task_id} -> {taskID}, Listen geleert")
        print("[BO] Zurücksetzen aller Optimierungsvariablen für neue Task")
        previous_best_rating = None
        count_bad_rating = 0
        goodness_counter = 0
        high_rating_achieved = False
        print(f"[BO] Debug - Nach Zurücksetzen: previous_best_rating={previous_best_rating}, count_bad_rating={count_bad_rating}, goodness_counter={goodness_counter}, high_rating_achieved={high_rating_achieved}")
    
    # Aktuelle Task-ID speichern
    last_task_id = taskID

    # Lade aktuelle Daten für diese Iteration
    task_data = get_vectors_and_ratings(taskID)

    # Debug: Zeige die geladenen Ratings und Vektoren
    print(f"[BO] Geladene Daten für Task {taskID}:")
    print(f"  - Aktuelle Iteration: {task_data.get('current_iteration')}")
    print(f"  - Ratings: {task_data.get('rating')}")
    vectors_dbg = task_data.get('vectors')
    if hasattr(vectors_dbg, 'shape'):
        print(f"  - Vektoren-Shape: {vectors_dbg.shape}")
    elif isinstance(vectors_dbg, list):
        print(f"  - Vektoren-Länge: {len(vectors_dbg)}")
    else:
        print(f"  - Vektoren-Typ: {type(vectors_dbg)}")

    
    noise = 1e-4

    print("task-Daten aus utils.py:", task_data)
    print("Verfügbare Schlüssel in task_data:", task_data.keys())

    latent_dim = 512
    
    bounds = torch.stack([torch.zeros(latent_dim), torch.ones(latent_dim)])
    # Nach dem Laden der Vektoren aus task_data
    vectors = task_data.get("vectors")
    print(f"[BO] DEBUG Vektorformat: Typ={type(vectors)}")
    if hasattr(vectors, 'shape'):
        print(f"[BO] DEBUG Vektorshape: {vectors.shape}")
    if vectors is not None and len(vectors) > 0:
        print(f"[BO] DEBUG Erster Vektor: Typ={type(vectors[0])}, Werte (Beispiel)={vectors[0][:5]} ...")
    
    task_ratings = task_data.get("rating")
    if not task_ratings:
        raise ValueError("Keine Bewertungen für den Benutzer gefunden.")
    
    if hasattr(vectors, 'shape') and len(vectors.shape) == 3 and vectors.shape[1] == 1:
        vectors = vectors.reshape(vectors.shape[0], vectors.shape[2])
        
    for idx, rating_value in enumerate(task_ratings):
        if rating_value is not None and rating_value != "NaN":  
            try:
             
                vector = torch.tensor(vectors[idx], dtype=torch.float)
                rating = float(rating_value)
                
                #vector in list?
                is_duplicate = False
                for existing_vector in latent_vectors:
                    # Tolerantere Gleichheitsprüfung mit höherem atol-Wert
                    if torch.all(torch.isclose(existing_vector, vector, rtol=1e-4, atol=1e-4)):
                        is_duplicate = True
                        print(f"[BO] DEBUG Duplikat gefunden: Differenz={torch.mean(torch.abs(existing_vector - vector)).item()}")
                        break
                # add just when vector is not already in list
                if not is_duplicate:
                    latent_vectors.append(vector)
                    ratings.append(rating)
                    print(f"[BO] Neuer Vektor mit Rating {rating} hinzugefügt")
                
            except (ValueError, IndexError) as e:
                print(f"Fehler beim Verarbeiten Ratings {idx}: {e}")
                continue
    
    print(f"[BO] Gesamtzahl der gespeicherten Vektoren/Ratings nach Update: {len(latent_vectors)}/{len(ratings)}")
            
    num_new_vectors_to_find = 4
    
    if len(latent_vectors) < num_new_vectors_to_find:
        raise ValueError(f"Zu wenige Datenpunkte ({len(latent_vectors)}), mindestens {num_new_vectors_to_find} benötigt")

    train_x = torch.stack(latent_vectors)  
    train_y = torch.tensor(ratings, dtype=torch.float).unsqueeze(-1)  
    
    x_min = train_x.min(dim=0)[0] - 0.2 * train_x.std(dim=0) 
    x_max = train_x.max(dim=0)[0] + 0.2 * train_x.std(dim=0)
    bounds = torch.stack([x_min, x_max])

    model = SingleTaskGP(
        train_x, 
        train_y,
        input_transform=Normalize(d=latent_dim),
        outcome_transform=Standardize(m=1)
    )
    
    best_f = train_y.max().item()
    print("best_f:", best_f)
    

    print(f"[BO] DEBUG Original task_ratings: {task_ratings}")
    print(f"[BO] DEBUG Konvertierte ratings: {ratings}")
    print(f"[BO] DEBUG Rating-Bereich: Min={min(ratings) if ratings else 'N/A'}, Max={max(ratings) if ratings else 'N/A'}")
    print(f"[BO] DEBUG Rating-Format bestätigen: best_f={best_f}, Typ={type(best_f)}")
    
    #how good does model describe data? like grading system kind of
    mll = ExactMarginalLogLikelihood(model.likelihood, model)
  
    fit_gpytorch_mll(mll)
    print("GP fitted")

    
    sampler = SobolQMCNormalSampler(torch.Size([16])) 
    
    beta = 0.8  
    magic_num=3
    
   
    print(f"Debug - Alle Bewertungen: {ratings}")
    print(f"Debug - Maximale Bewertung (best_f): {best_f}")
    
   

    if best_f >= 8.0:
        # Sehr gute Bewertungen -> starke Exploitation
        beta = 0.05
        high_rating_achieved = True
        print(f"Hohe Bewertung {best_f}: Beta={beta} (starke Exploitation)")
    elif best_f >= 7.0:
        # Gute Bewertungen -> moderate Exploitation
        beta = 0.2
        high_rating_achieved = True
        print(f"Gute Bewertung {best_f}: Beta={beta} (Exploitation)")
    elif previous_best_rating is not None:
        # Vergleich mit der vorherigen Bewertung
        diff = best_f - previous_best_rating
        
        if diff > 0: 
            # Bei Verbesserung: Counter zurücksetzen und Exploitation erhöhen
            beta = 0.1 if diff >= 2.0 else 0.3
            count_bad_rating = 0
            goodness_counter += 1
            print(f"Verbesserung +{diff:.1f}: Beta={beta}, GoodCounter={goodness_counter}")
        elif diff < 0:  # Verschlechterung
            # Bei Verschlechterung: Bad-Counter erhöhen
            count_bad_rating += 1
            
            # Entscheidung basierend auf Countern
            if count_bad_rating >= 3:  # Mehrere schlechte Ergebnisse
                beta = 1.2  # Starke Exploration
                count_bad_rating = 0
            elif goodness_counter >= 3:  
                beta = 0.2  # Weiter exploitieren
                goodness_counter = 0
            else:
                beta = 1.0  # Standard-Exploration
            print(f"Verschlechterung {diff:.1f}: Beta={beta}, BadCounter={count_bad_rating}")
        else:  
            beta = 0.6 if best_f >= 6.0 else 0.9
            print(f"Gleiches Rating {best_f}: Beta={beta}")
    else:
        # Erster Durchlauf: Standard-Beta
        beta = 0.8
        print(f"Erster Durchlauf: Beta={beta}")
    
    # Speichere die beste Bewertung für den nächsten Durchlauf
    previous_best_rating = best_f
    print(f"[BO] Aktuelle beste Bewertung {best_f} für task {taskID} gespeichert")
    print(f"[BO] Verwende beta={beta} für die Akquisitionsfunktion")


    #if method == "qNEI":
    # acq_function = qNoisyExpectedImprovement(
    #     model=model,
    #     X_baseline=train_x,
    #     sampler=sampler
    # )
    #beta = 2.0
    acq_function = qUpperConfidenceBound(
        model=model,
        beta=beta,
        sampler=sampler
    )
    #elif method == "qExpectedImprovement":
        
    # acq_function = qExpectedImprovement(
    #     model=model,
    #     best_f=best_f,  # Das beste bisherige Rating
    #     sampler=sampler
    # )
    #else:
        #raise ValueError(f"Unbekannte Methode: {method}")

    new_latent_tensor, acq_value = optimize_acqf(
        acq_function=acq_function,
        bounds=bounds,
        q=num_new_vectors_to_find,
        num_restarts=5,
        raw_samples=20,
        options={"batch_limit": 5, "maxiter": 200},
        sequential=True,
    )
    print(f"\n We have now {new_latent_tensor.shape[0]} that we can generate new images from:")
    print(f"Acquisition-Wert: {acq_value}")
    print(new_latent_tensor)
    print(f"Shape vec: {new_latent_tensor.shape}")
    print(f"Ratings: {ratings}")
    print(f"Vektor-Statistiken: min={torch.min(train_x).item()}, max={torch.max(train_x).item()}, mean={torch.mean(train_x).item()}")
    print(f"Bewertungs-Statistiken: min={torch.min(train_y).item()}, max={torch.max(train_y).item()}, mean={torch.mean(train_y).item()}")
    #print(f"Beste Bewertung: {current_best_rating} für Vektor-Index {best_idx}")

    vektoren_liste_numpy = []
    for i, vector_tensor_1d in enumerate(new_latent_tensor):
        numpy_array_1d = vector_tensor_1d.numpy()
        numpy_array_row_vector = numpy_array_1d[np.newaxis, :]
        vektoren_liste_numpy.append(numpy_array_row_vector)
        
    return vektoren_liste_numpy


