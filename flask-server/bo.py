import torch
import numpy as np
from botorch.models import SingleTaskGP
from botorch.fit import fit_gpytorch_mll
from gpytorch.mlls import ExactMarginalLogLikelihood
from botorch.optim import optimize_acqf
from botorch.acquisition.monte_carlo import qNoisyExpectedImprovement
from botorch.sampling import SobolQMCNormalSampler
from botorch.models.transforms import Normalize, Standardize
from utils import get_vectors_and_ratings


last_task_id = None
latent_vectors = []
ratings = []
    
def optimize(taskID):
    global last_task_id, latent_vectors, ratings
    
    # Reset 
    if last_task_id != taskID:
        latent_vectors.clear()
        ratings.clear()
        last_task_id = taskID
    
    # load data 
    task_data = get_vectors_and_ratings(taskID)
    vectors = task_data.get("vectors")
    task_ratings = task_data.get("rating")
    
    if not task_ratings or vectors is None:
        return [np.random.randn(1, 20) for _ in range(4)]  # Fallback
    
    # 3D to 2D reshape
    if hasattr(vectors, 'shape') and len(vectors.shape) == 3 and vectors.shape[1] == 1:
        vectors = vectors.reshape(vectors.shape[0], vectors.shape[2])
    
    # check for duplicates
    for idx, rating_value in enumerate(task_ratings):
        if rating_value is not None and rating_value != "NaN":
            try:
                vector = torch.tensor(vectors[idx], dtype=torch.float)
                rating = float(rating_value)
                latent_vectors.append(vector)
                ratings.append(rating)
            except (ValueError, IndexError):
                continue
    
    if len(latent_vectors) < 2:  # Minimum für GP
        return [np.random.randn(1, 20) for _ in range(4)]
    
    
    train_x = torch.stack(latent_vectors)
    train_y = torch.tensor(ratings, dtype=torch.float).unsqueeze(-1)
    
    # conditioned bounds with std_factor
    best_rating = max(ratings) if ratings else 0
    iteration = len(latent_vectors)

    if best_rating >= 7.5 and best_rating <= 10.0:
        std_factor = 0.5  # less with higher ratings
    elif best_rating >= 5.0 and best_rating <= 7.5:
        std_factor = 2.5  
    elif best_rating >= 2.5 and best_rating <= 5.0:
        std_factor = 5.0 
    else:
        std_factor = 7.5  # more with lower ratings

    x_min = torch.clamp(train_x.min(dim=0)[0] - std_factor * train_x.std(dim=0), min=-3.0)
    x_max = torch.clamp(train_x.max(dim=0)[0] + std_factor * train_x.std(dim=0), max=3.0)
    bounds = torch.stack([x_min, x_max])
    
    # GP Model
    model = SingleTaskGP(train_x, train_y, input_transform=Normalize(d=train_x.shape[1]))
    mll = ExactMarginalLogLikelihood(model.likelihood, model)
    fit_gpytorch_mll(mll)
    
    # AQ
    sampler = SobolQMCNormalSampler(torch.Size([8]))
    acq_function = qNoisyExpectedImprovement(model=model, X_baseline=train_x, sampler=sampler)
    
    # 4 new vecs
    candidates, _ = optimize_acqf(
        acq_function=acq_function,
        bounds=bounds,
        q=4,  # batch
        num_restarts=5,
        raw_samples=20,
        options={"maxiter": 250},
        sequential=True,
    )
    
    # to numpy
    result = [vec.detach().numpy()[np.newaxis, :] for vec in candidates]
    
    return result

#optimize(1)