import os
import torch
import numpy as np
from sklearn.decomposition import PCA

from botorch.models import SingleTaskGP
from botorch.models.transforms import Standardize
from botorch.acquisition.monte_carlo import qExpectedImprovement
from botorch.sampling import SobolQMCNormalSampler
from botorch.optim import optimize_acqf
from botorch.fit import fit_gpytorch_model
from gpytorch.mlls import ExactMarginalLogLikelihood

from utils import get_vectors_and_ratings

# Konfiguration
NUM_NEW = 4
LATENT_DIM = 512
PCA_DIM = 20
MIN_OBS = 5
NOISE_LEVEL = 1e-4  # Observation noise
device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

# Globale Variablen
latent_vectors = []
ratings = []
last_task_id = None
pca_model = None

def optimize(task_id):
    global last_task_id, latent_vectors, ratings, pca_model

    print(f"\n[BO] Optimierung für Task {task_id} gestartet")

    # Reset
    if last_task_id != task_id:
        latent_vectors.clear()
        ratings.clear()
        pca_model = None
        last_task_id = task_id
        print("[BO] Neuer Task erkannt – Speicher geleert.")


    data = get_vectors_and_ratings(task_id)
    vectors = data.get("vectors")
    task_ratings = data.get("rating")

    if vectors is None or task_ratings is None:
        raise ValueError("[BO] Daten unvollständig (vectors oder rating fehlt)")

    vectors = np.array(vectors)
    if vectors.ndim == 3 and vectors.shape[1] == 1:
        vectors = vectors[:, 0, :]  # (N, 1, 512) → (N, 512)

 
    for vec, rating in zip(vectors, task_ratings):
        if rating is None or rating == "NaN":
            continue
        vec_tensor = torch.tensor(vec, dtype=torch.float32)
        score = float(rating)

        if not any(torch.allclose(vec_tensor, existing, rtol=1e-4, atol=1e-4) for existing in latent_vectors):
            latent_vectors.append(vec_tensor)
            ratings.append(score)

    print(f"[BO] Gespeicherte Punkte: {len(latent_vectors)}")

    if len(latent_vectors) < MIN_OBS:
        raise ValueError(f"[BO] Zu wenige Datenpunkte (mind. {MIN_OBS})")

    #  PCA 
    latent_np = torch.stack(latent_vectors).cpu().numpy()
    if pca_model is None:
        pca_model = PCA(n_components=PCA_DIM)
        latent_reduced_np = pca_model.fit_transform(latent_np)
        explained = np.sum(pca_model.explained_variance_ratio_)
        print(f"[BO] PCA initialisiert – Varianz erklärt: {explained:.2%}")
    else:
        latent_reduced_np = pca_model.transform(latent_np)

    # To tensor
    train_x = torch.tensor(latent_reduced_np, dtype=torch.float32, device=device)
    train_y = torch.tensor(ratings, dtype=torch.float32, device=device).unsqueeze(-1)
    train_yvar = torch.full_like(train_y, NOISE_LEVEL)

    #  GP-Modell + noise
    gp = SingleTaskGP(train_x, train_y, train_yvar=train_yvar, outcome_transform=Standardize(m=1))
    mll = ExactMarginalLogLikelihood(gp.likelihood, gp)
    fit_gpytorch_model(mll)

    #ACQ
    best_f = train_y.max().item()
    sampler = SobolQMCNormalSampler(num_samples=128)
    acq_func = qExpectedImprovement(model=gp, best_f=best_f, sampler=sampler)

    # BO in reduced room
    bounds = torch.stack([
        torch.zeros(PCA_DIM, device=device),
        torch.ones(PCA_DIM, device=device),
    ])
    candidates, _ = optimize_acqf(
        acq_function=acq_func,
        bounds=bounds,
        q=NUM_NEW,
        num_restarts=10,
        raw_samples=64,
        options={"batch_limit": 5, "maxiter": 100},
        sequential=True,
    )

    # Back to 512
    new_points_np = candidates.detach().cpu().numpy()

    # Trägheitskomponente hinzufügen (wenn möglich)
    if len(ratings) > 0:
        best_idx = torch.argmax(torch.tensor(ratings)).item()
        best_vector = latent_vectors[best_idx].cpu().numpy()
        
        # Projiziere den besten Vektor in den PCA-Raum
        best_vector_pca = pca_model.transform(best_vector.reshape(1, -1))[0]
        
        # Mische neue Punkte mit dem besten bisherigen Punkt (25% Trägheit)
        inertia = 0.25
        for i in range(len(new_points_np)):
            new_points_np[i] = (1 - inertia) * new_points_np[i] + inertia * best_vector_pca
            
        print(f"[BO] Trägheitskomponente ({inertia:.0%}) angewendet")

    new_vectors_full = pca_model.inverse_transform(new_points_np)

    print(f"[BO] Neue Vektoren generiert: {new_vectors_full.shape}")
    return [vec[np.newaxis, :] for vec in new_vectors_full]

 
