import torch
import numpy as np
from botorch.models import SingleTaskGP
from botorch.fit import fit_gpytorch_mll
from gpytorch.mlls import ExactMarginalLogLikelihood
from botorch.optim import optimize_acqf
from botorch.acquisition.monte_carlo import qExpectedImprovement
from botorch.acquisition.monte_carlo import qNoisyExpectedImprovement
from botorch.acquisition import qUpperConfidenceBound
from botorch.sampling import SobolQMCNormalSampler
import json
import os

from utils import get_vectors_and_ratings, get_current_task_id


def optimize(taskID):

    print(f"Aktuelle Benutzer-ID: {taskID}")

    task_data = get_vectors_and_ratings(taskID)

    latent_vectors = []
    ratings = []

    print("task-Daten aus utils.py:", task_data)
    print("Verfügbare Schlüssel in task_data:", task_data.keys())

    latent_dim = 512

    # bounds for latent space, ensure no extrem values
    bounds = torch.tensor([[-3.0] * latent_dim, [3.0] * latent_dim])

    vectors = task_data.get("vectors")
    if vectors is None:
        raise ValueError("Keine Vektoren für den Benutzer gefunden.")
    print(f"Typ der geladenen Vektoren: {type(vectors)}")
    print(f"Form der Vektoren: {np.array(vectors).shape if hasattr(vectors, 'shape') else 'keine Form bestimmbar'}")

    task_ratings = task_data.get("rating")
    if not task_ratings:
        raise ValueError("Keine Bewertungen für den Benutzer gefunden.")
    print(f"Geladene Bewertungen: {task_ratings}")

    latent_vectors = []
    ratings = []

    print(f"Form der Vektoren: {np.array(vectors).shape}")

    if hasattr(vectors, 'shape') and len(vectors.shape) == 3 and vectors.shape[1] == 1:
        vectors = vectors.reshape(vectors.shape[0], vectors.shape[2])
        print(f"Geänderte Form der Vektoren: {vectors.shape}")

    for idx, rating_value in enumerate(task_ratings):
        if rating_value is not None and rating_value != "NaN":  
            try:
                latent_vectors.append(torch.tensor(vectors[idx], dtype=torch.float))
                ratings.append(float(rating_value))
            except (ValueError, IndexError) as e:
                print(f"Fehler beim Verarbeiten Ratings {idx}: {e}")
                continue

    if not latent_vectors:
        raise ValueError("Keine gültigen Vektor-Bewertungs-Paare.")

    # data
    num_initial_points = 4
    num_new_vectors_to_find = 4 # The 'k' - currently 4, because we need 4 next images

    rating_current_index = len(ratings)-1
    rating_current = ratings[rating_current_index]
    train_x = torch.stack(latent_vectors)  # Form [4, 512]
    # Sicherstellen, dass train_y die richtige Form hat
    train_y = torch.tensor(ratings, dtype=torch.float).unsqueeze(-1)  # Form [4, 1]
    print(f"Form von train_x: {train_x.shape}")
    print(f"Form von train_y: {train_y.shape}")

    print("\n### Next 4 best vectors, search process ###")

    # Gaussian Process 
    model = SingleTaskGP(train_x, train_y)
    #how good does model describe data? like grading system kind of
    mll = ExactMarginalLogLikelihood(model.likelihood, model)
    #"grades" will be maximized
    fit_gpytorch_mll(mll)
    print("GP fitted")

    # generates random stichporben also samples - algorithm that covers room better than total random samples 
    #128 samples per run
    sampler = SobolQMCNormalSampler(torch.Size([32])) 

   
    # Finde die höchste Bewertung und den entsprechenden Index
    best_idx = torch.argmax(train_y).item()
    current_best_rating = train_y[best_idx].item()
    best_vector = train_x[best_idx]
    
    print(f"Beste Bewertung: {current_best_rating:.4f} für Vektor-Index {best_idx}")
    
    # Dynamische Anpassung des Suchradius basierend auf der Bewertungshöhe
    # Je höher das Rating, desto kleiner der Suchradius
    # if current_best_rating >= 9.0:
    #     search_radius = 0.6  # Sehr eng für sehr hohe Bewertungen
    #     print(f"Sehr hohe Bewertung gefunden! Verwende engen Suchradius: {search_radius:.2f}")
    # elif current_best_rating >= 7.5:
    #     search_radius = 1.3  # Eng für gute Bewertungen
    #     print(f"Hohe Bewertung gefunden! Verwende engeren Suchradius: {search_radius:.2f}")
    # else:
    #     search_radius = 1.7  # Standardwert für niedrigere Bewertungen
    #     print(f"Verwende Standardsuchradius: {search_radius:.2f}")
    
    print(f"Aktueller Suchradius für Task {taskID}: {search_radius:.2f}")
    # Berechne effizient die neuen Bounds um den besten Vektor
    # lower_bounds = torch.max(torch.tensor([-3.0] * latent_dim), best_vector - search_radius)
    # upper_bounds = torch.min(torch.tensor([3.0] * latent_dim), best_vector + search_radius)
    # # Aktualisiere die Bounds
    # bounds = torch.stack([lower_bounds, upper_bounds])
    
    # Aquisition function - how promising is the new point? Rating of new point by exploitation and exploration 
    # either probaliy better points will be choosen or uncertain ones which could be therefore surprisingly good
    # Ersetze die aktuelle Akquisitionsfunktion mit dieser:
   # Ändern Sie von qNoisyExpectedImprovement zu qExpectedImprovement
#    if len(ratings) % 3 == 0:
#     acq_function = qUpperConfidenceBound(
#         model=model,
#         beta=2.0,  # Höherer Wert = mehr Exploration
#         sampler=sampler
#     )
#     print("Verwende UCB für mehr Diversität in dieser Iteration")
#     else:
    acq_function = qExpectedImprovement(
        model=model,
        best_f=current_best_rating,
        sampler=sampler
    )
    # Optimize Acquisition Function to find the next batch
    #heart of code
    # acq_value-> expected improvement of vectors 
    new_latent_tensor, acq_value = optimize_acqf(
    acq_function=acq_function,
    bounds=bounds,
    q=num_new_vectors_to_find,
    num_restarts=15,    # Erhöhen für bessere lokale Optimierung
    raw_samples=20,     # Erhöhen für bessere Startpunkte
    options={
        "batch_limit": 5, 
        "maxiter": 300,  
        "trace_samples": 64,  # Reduzieren für weniger Exploration
        "ftol": 1e-5,       # Strengeres Konvergenzkriterium
        "init_batch_limit": 20,  # Höhere Batchgröße am Anfang
    },
    return_best_only=True
)
    #
    print(f"\n We have now {new_latent_tensor.shape[0]} that we can generate new images from:")
    print(f"Acquisition-Wert: {acq_value}")
    print(new_latent_tensor)
    print(f"Shape vec: {new_latent_tensor.shape}")
    print(f"Ratings: {ratings}")
    print(f"Vektor-Statistiken: min={torch.min(train_x).item()}, max={torch.max(train_x).item()}, mean={torch.mean(train_x).item()}")
    print(f"Bewertungs-Statistiken: min={torch.min(train_y).item()}, max={torch.max(train_y).item()}, mean={torch.mean(train_y).item()}")
    print(f"Beste Bewertung: {current_best_rating} für Vektor-Index {best_idx}")
   
        
    vektoren_liste_numpy = []
    for i, vector_tensor_1d in enumerate(new_latent_tensor):

        numpy_array_1d = vector_tensor_1d.numpy()
        numpy_array_row_vector = numpy_array_1d[np.newaxis, :]
        vektoren_liste_numpy.append(numpy_array_row_vector)
        
    return vektoren_liste_numpy

optimized_vectors = optimize(get_current_task_id())