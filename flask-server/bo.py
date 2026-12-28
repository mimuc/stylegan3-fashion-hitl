import random
import torch
import numpy as np
from botorch.models import SingleTaskGP
from botorch.fit import fit_gpytorch_mll
from gpytorch.mlls import ExactMarginalLogLikelihood
from botorch.optim import optimize_acqf
from botorch.acquisition.logei import qLogNoisyExpectedImprovement
from botorch.sampling import SobolQMCNormalSampler
from botorch.models.transforms import Normalize, Standardize
from utils import get_vectors_and_ratings
from config import IMAGES_PER_ITERATION, Z_DIM
from UserScaler import UserScaler

import logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Globaler Dictionary um Scaler pro User zu speichern
_user_scalers = {}

def get_user_scaler(uuid):
    """Holt oder erstellt UserScaler für einen User"""
    if uuid not in _user_scalers:
        _user_scalers[uuid] = UserScaler(window=40, p_low=10, p_high=90, min_span=10)
    return _user_scalers[uuid]

def optimize(uuid, taskId, latent_dim=None, num_return: int = IMAGES_PER_ITERATION, decay_rate=None, w_range=None):
    """
    Optimize the latent space for a given task.
    Ratings werden automatisch auf [0,1] normalisiert.
    
    Args:
        uuid: User identifier
        taskId: Task identifier
        latent_dim: Latent dimension (W_DIM for w-space, Z_DIM for z-space)
        num_return: Number of latent vectors to return
        decay_rate: Decay rate for temporal weighting
        w_range: Lowest and highest valid value of each dimension, only for w-space
    """
    
 
    if latent_dim is None:
        latent_dim = Z_DIM
    

    task_data = get_vectors_and_ratings(uuid, taskId)
    if task_data is None:
        logger.error(f"Task data is None for uuid {uuid}, taskId {taskId}")
        return []
    
    lstVectors = task_data.get("vectors")
    task_ratings = task_data.get("rating")

    if lstVectors is None or task_ratings is None:
        logger.error("Task ratings or vectors are None")
        return []

    if len(lstVectors) != len(task_ratings):
        logger.error(f"Length mismatch: {len(lstVectors)} vectors vs {len(task_ratings)} ratings")
        return []

    # --- Clean vectors and normalize ratings with UserScaler ---
    vectors_clean = []
    ratings_clean = []
    scaler = get_user_scaler(uuid)
    
    for vec, rating in zip(lstVectors, task_ratings):
        try:
            # Normalize raw slider value [0,100] to [0,1] using UserScaler
            raw_rating = float(rating)
            normalized_rating, (a, b) = scaler.normalize(raw_rating)
            
            vec_np = np.array(vec).flatten()
            if vec_np.shape[-1] != latent_dim:
                logger.error(f"Vector shape mismatch: {vec_np.shape[-1]} vs {latent_dim}")
                continue
                
            vectors_clean.append(torch.tensor(vec_np, dtype=torch.double))
            ratings_clean.append(normalized_rating)  # Use normalized rating
            
            logger.debug(f"Raw rating: {raw_rating} → Normalized: {normalized_rating:.3f} (range: [{a:.1f}, {b:.1f}])")
        except Exception as e:
            logger.warning(f"Error processing rating/vector: {e}")
            continue

    if len(vectors_clean) < IMAGES_PER_ITERATION:
        logger.warning(f"Not enough valid samples for optimization: {len(vectors_clean)}")
        return []

    train_x = torch.stack(vectors_clean)
    
    # --- Ratings sind bereits normalisiert auf [0,1] durch UserScaler ---
    train_y = torch.tensor(ratings_clean, dtype=torch.double).unsqueeze(-1)

    logger.info(f"Starting optimization with {len(train_x)} samples, ratings normalized by UserScaler")

    # --- Dynamic bounds basierend auf UserScaler-normalisierten Ratings ---
    best_rating = max(ratings_clean)  # Bereits [0,1] durch UserScaler

    if best_rating >= 0.9:
        std_factor = 1.0     
    elif best_rating >= 0.75:
        std_factor = 4.0     
    elif best_rating >= 0.5:
        std_factor = 18.0     
    elif best_rating >= 0.25:
        std_factor = 35.0    
    else:
        std_factor = 40.0   # max

    # # (5%-95%) -> ignore outliers
    # q_low, q_high = 5, 95
    # x_min = torch.quantile(train_x, q_low/100, dim=0)
    # x_max = torch.quantile(train_x, q_high/100, dim=0)

    # # Use std_factor * std for exploration
    # x_std = train_x.std(dim=0, unbiased=False)
    # x_min = x_min - std_factor * x_std
    # x_max = x_max + std_factor * x_std

    # # Clipping auf good dim space
    # latent_clip = 3.0
    # x_min = torch.clamp(x_min, -latent_clip, latent_clip)
    # x_max = torch.clamp(x_max, -latent_clip, latent_clip)

    # # Stack für optimize_acqf
    # bounds = torch.stack([x_min, x_max])

    # logger.info(f"Bounds set: min {x_min[:5]}..., max {x_max[:5]}..., std_factor={std_factor}")
    
    x_std = train_x.std(dim=0, unbiased=False)
    adaptive_fallback = std_factor * 0.8  # increased to 0.8 for more exploration
    x_std[x_std == 0] = adaptive_fallback
    x_min = train_x.min(dim=0)[0] - std_factor * x_std
    x_max = train_x.max(dim=0)[0] + std_factor * x_std
    if w_range is not None:
        # Outside the range of valid w vectors, the images are distorted
        w_min, w_max = torch.tensor(w_range, dtype=train_x.dtype)
        x_min = torch.maximum(x_min, w_min)
        x_max = torch.minimum(x_max, w_max)
    bounds = torch.stack([x_min, x_max])

    logger.info(f"train_x: {train_x.shape}, train_y: {train_y.shape}")
    

    # GP model
    if decay_rate is None:
        model = SingleTaskGP(train_x, train_y,
                             input_transform=Normalize(d=train_x.shape[1]),
                             outcome_transform=Standardize(m=1))
    else:
        # decay weighting older samples
        max_iter = train_x.shape[0] // IMAGES_PER_ITERATION
        iters = np.repeat(np.arange(max_iter), IMAGES_PER_ITERATION)
        ages = max_iter - torch.tensor(iters, dtype=torch.double)
        weights = torch.exp(-decay_rate * ages)
        min_var, max_var = 1e-6, 1e-1
        train_Yvar = (min_var + (1 - weights) * (max_var - min_var)).unsqueeze(-1).double()
        model = SingleTaskGP(train_x, train_y, train_Yvar=train_Yvar,
                             input_transform=Normalize(d=train_x.shape[1]),
                             outcome_transform=Standardize(m=1))

    # Fit GP 
    mll = ExactMarginalLogLikelihood(model.likelihood, model)
    try:
        fit_gpytorch_mll(mll)
    except Exception as e:
        logger.error(f"GP fitting failed: {e}")
        return []

    # Acquisition function
    sampler = SobolQMCNormalSampler(torch.Size([128]))
    acq_function = qLogNoisyExpectedImprovement(model=model, X_baseline=train_x, sampler=sampler)

    # Optimize acquisition
    candidates, _ = optimize_acqf(acq_function=acq_function,
                                  bounds=bounds,
                                  q=num_return,
                                  num_restarts=10,
                                  raw_samples=96,
                                  options={"maxiter": 300},
                                  sequential=True)

    # Random injection for exploration
    best_rating = max(ratings_clean)  # Verwende ratings_clean statt normalized_y
    injection_prob = 0.5 if best_rating < 0.3 else 0.3
    if random.random() < injection_prob:
        rnd = (torch.rand(latent_dim) * (x_max - x_min) + x_min).to(train_x.dtype)
        random_idx = random.randint(0, len(candidates) - 1)
        candidates[random_idx] = rnd    # Return as numpy 
        
    result = [c.detach().numpy()[np.newaxis, :] for c in candidates]
    return result
