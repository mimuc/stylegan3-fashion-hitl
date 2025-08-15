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

def optimize(taskId, latent_dim, num_return: int = 4):
    """
    Optimize the latent space for a given task.

    Parameters
    ----------
    taskId: int
        The ID of the task to optimize.
    latent_dim: int
        The dimensionality of the latent space.
    num_return: int
        The number of optimized latent vectors to return.

    Returns:
    -------
        A list of optimized latent vectors.
    """

    global last_task_id, latent_vectors, ratings
    
    # Reset 
    if last_task_id != taskId:
        latent_vectors.clear()
        ratings.clear()
        last_task_id = taskId
    
    # load data 
    task_data = get_vectors_and_ratings(taskId)
    vectors = task_data.get("vectors")
    task_ratings = task_data.get("rating")

    print(vectors, task_ratings)

    #random for first iteration
    if not task_ratings or vectors is None:
        return [np.random.randn(1, latent_dim) for _ in range(num_return)]

    # fit form (N,1,D)->(N,D), code is expecting it to not have one dummy dimension
    if hasattr(vectors, 'shape') and len(vectors.shape) == 3 and vectors.shape[1] == 1:
        vectors = vectors.reshape(vectors.shape[0], vectors.shape[2])

    # new pairs to avoid duplicates and errors
    for idx, rating_value in enumerate(task_ratings):
        if rating_value is not None and rating_value != "NaN":
            try:
                vec = np.array(vectors[idx])
                if vec.shape[-1] != latent_dim:
                    continue
                tvec = torch.tensor(vec, dtype=torch.float)
                r = float(rating_value)
                latent_vectors.append(tvec)
                ratings.append(r)
            except (ValueError, IndexError):
                continue
    
    #Check for the amount of existing vectors
    if len(latent_vectors) < 2:
        return [np.random.randn(1, latent_dim) for _ in range(num_return)]

    train_x = torch.stack(latent_vectors)
    train_y = torch.tensor(ratings, dtype=torch.float).unsqueeze(-1)

    # Dynamic bounds 
    # Find highest rating 
    best_rating = float(torch.max(train_y))
    if best_rating >= 7.5:
        std_factor = 0.5
    elif best_rating >= 5.0:
        std_factor = 4
    elif best_rating >= 2.5:
        std_factor = 7.0
    else:
        std_factor = 9.0

    x_std = train_x.std(dim=0, unbiased=False)
    x_std[x_std == 0] = 2.0
    x_min = torch.clamp(train_x.min(dim=0)[0] - std_factor * x_std, min=-4.0)
    x_max = torch.clamp(train_x.max(dim=0)[0] + std_factor * x_std, max=4.0)
    bounds = torch.stack([x_min, x_max])

    # GP Model
    model = SingleTaskGP(train_x, train_y, input_transform=Normalize(d=train_x.shape[1]), outcome_transform=Standardize(m=1))
    mll = ExactMarginalLogLikelihood(model.likelihood, model)
    fit_gpytorch_mll(mll)

    # Acquisition Function
    sampler = SobolQMCNormalSampler(torch.Size([128]))
    acq_function = qNoisyExpectedImprovement(model=model, X_baseline=train_x, sampler=sampler)

    # Optimierung
    candidates, _ = optimize_acqf(
        acq_function=acq_function,
        bounds=bounds,
        q=num_return,
        num_restarts=10,
        raw_samples=96,
        options={"maxiter": 300},
        sequential=True,
    )
    
    import random

    # ca every 3rd iteration insert a random vector, for controlled increase ef exploration 
    if random.random() < 0.30:
        rnd = (torch.rand(latent_dim) * (x_max - x_min) + x_min).to(train_x.dtype)
        candidates[-1] = rnd


    result = [c.detach().numpy()[np.newaxis, :] for c in candidates]
    return result