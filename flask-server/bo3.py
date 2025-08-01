import os
import torch
import numpy as np
from botorch import fit_fully_bayesian_model_nuts
from botorch.acquisition.logei import qLogExpectedImprovement
from botorch.models.fully_bayesian import SaasFullyBayesianSingleTaskGP
from botorch.models.transforms import Standardize
from botorch.optim import optimize_acqf
from sklearn.decomposition import PCA
from utils import get_vectors_and_ratings  


WARMUP_STEPS = 128
NUM_SAMPLES = 128
THINNING = 8
MIN_OBS = 4
REDUCED_DIM = 128
NUM_NEW = 4  

latent_vectors = []
ratings = []
last_task_id = None

def optimize(task_id):
    global last_task_id, latent_vectors, ratings

    print(f"[BO3] Bayesian Optimization for Task {task_id} started")

    if last_task_id != task_id:
        latent_vectors.clear()
        ratings.clear()
        last_task_id = task_id
        print("[BO3] Task switch detected. Memory reset.")

 
    data = get_vectors_and_ratings(task_id)
    vectors = np.array(data.get("vectors"))
    task_ratings = data.get("rating")

    if vectors is None or task_ratings is None:
        raise ValueError("[BO3] Missing vectors or ratings in task data")


    if vectors.ndim == 3 and vectors.shape[1] == 1:
        vectors = vectors[:, 0, :]


    for vec, rating in zip(vectors, task_ratings):
        if rating is None or rating == "NaN":
            continue
        vec_tensor = torch.tensor(vec, dtype=torch.float32)
        score = float(rating)

        if not any(torch.allclose(vec_tensor, existing, rtol=1e-4, atol=1e-4) for existing in latent_vectors):
            latent_vectors.append(vec_tensor)
            ratings.append(score)

    print(f"[BO3] Total unique data points: {len(latent_vectors)}")

    if len(latent_vectors) < MIN_OBS:
        raise ValueError(f"[BO3] At least {MIN_OBS} points required")

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

    # PCA 
    latent_array = torch.stack(latent_vectors).numpy()
    pca_dim = min(REDUCED_DIM, latent_array.shape[1], len(latent_array))
    pca = PCA(n_components=pca_dim)
    latent_reduced = pca.fit_transform(latent_array)

    # Convert to torch
    train_x = torch.tensor(latent_reduced, dtype=torch.float32, device=device)
    train_y = torch.tensor(ratings, dtype=torch.float32, device=device).unsqueeze(-1)
    train_yvar = torch.full_like(train_y, 1e-6)

    # Fit GP model
    gp = SaasFullyBayesianSingleTaskGP(train_X=train_x, train_Y=train_y, train_Yvar=train_yvar,
                                       outcome_transform=Standardize(m=1))
    fit_fully_bayesian_model_nuts(gp, warmup_steps=WARMUP_STEPS, num_samples=NUM_SAMPLES,
                                  thinning=THINNING, disable_progbar=True)

    # ACQ
    best_f = train_y.max().item()
    acq_func = qLogExpectedImprovement(model=gp, best_f=best_f)
    
    #optimize the acquisition function
    bounds = torch.stack([
        torch.zeros(train_x.shape[1], device=device),
        torch.ones(train_x.shape[1], device=device)
    ])

    new_points, _ = optimize_acqf(
        acq_function=acq_func,
        bounds=bounds,
        q=NUM_NEW,
        num_restarts=10,
        raw_samples=50,
        options={"batch_limit": 5, "maxiter": 200},
        sequential=True,
    )

    # Inverse PCA 
    new_points_np = new_points.detach().cpu().numpy()
    new_latents_full = pca.inverse_transform(new_points_np)

    print(f"[BO3] Proposed {NUM_NEW} new latent vectors")

    return new_latents_full  
