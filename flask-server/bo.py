import torch
import numpy as np
from botorch.models import SingleTaskGP
from botorch.fit import fit_gpytorch_mll
from gpytorch.mlls import ExactMarginalLogLikelihood
from botorch.optim import optimize_acqf
from botorch.acquisition.monte_carlo import qExpectedImprovemen
from botorch.acquisition.monte_carlo import qNoisyExpectedImprovementt
from botorch.acquisition import qUpperConfidenceBound
from botorch.sampling import SobolQMCNormalSampler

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
    sampler = SobolQMCNormalSampler(torch.Size([1])) 

    # find best
    current_best_rating = train_y.max().item() # item() -> in python zahl

    # Aquisition function - how promising is the new point? Rating of new point by exploitation and exploration 
    # either probaliy better points will be choosen or uncertain ones which could be therefore surprisingly good
    acq_function = qNoisyExpectedImprovementt (
        model=model,
        X_baseline=train_x,
        sampler=sampler
    )

    # Optimize Acquisition Function to find the next batch
    #heart of code
    # acq_value-> expected improvement of vectors 
    new_latent_tensor, acq_value = optimize_acqf(
        acq_function=acq_function, # how promising nw value
        bounds=bounds, # make sure values stay in sense making part of the room
        q=num_new_vectors_to_find, #4
        num_restarts=15,# how often we restart, more might be more likely to find best
        raw_samples=20, # samples on initialisation 
        options={"batch_limit": 5, "maxiter": 200, "trace_samples": 128}, 
        return_best_only=True # We want the single best batch of 4
    )

    print(f"\n We have now {new_latent_tensor.shape[0]} that we can generate new images from:")
    print(new_latent_tensor)
    print(f"Shape vec: {new_latent_tensor.shape}")
    print(f"Ratings: {ratings}")
    
   
        
    vektoren_liste_numpy = []
    for i, vector_tensor_1d in enumerate(new_latent_tensor):

        numpy_array_1d = vector_tensor_1d.numpy()
        numpy_array_row_vector = numpy_array_1d[np.newaxis, :]
        vektoren_liste_numpy.append(numpy_array_row_vector)
        
    return vektoren_liste_numpy

