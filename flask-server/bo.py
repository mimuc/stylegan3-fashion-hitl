import random
import torch
import numpy as np
from botorch.models import SingleTaskGP
from botorch.fit import fit_gpytorch_mll
from gpytorch.mlls import ExactMarginalLogLikelihood
from botorch.optim import optimize_acqf

#from botorch.acquisition.monte_carlo import qNoisyExpectedImprovement
# qNoisyExpectedImprovement has known numerical issues that lead to suboptimal optimization performance. It is strongly recommended to simply replace qNoisyExpectedImprovement --> qLogNoisyExpectedImprovement instead, which fixes the issues and has the same API. See https://arxiv.org/abs/2310.20708 for details.
from botorch.acquisition.logei import qLogNoisyExpectedImprovement

from botorch.sampling import SobolQMCNormalSampler
from botorch.models.transforms import Normalize, Standardize
from utils import get_vectors_and_ratings

import logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def optimize(uuid, taskId, z_dim, num_return: int = 4, decay_rate=None):
    """
    Optimize the latent space for a given task.

    Parameters
    ----------
    uuid: str
        The UUID of the user.
    taskId: int
        The ID of the task to optimize.
    z_dim: int
        The dimensionality of the latent space.
    num_return: int
        The number of optimized latent vectors to return.

    Returns:
    -------
        A list of optimized latent vectors.
    """

    # load data 
    task_data = get_vectors_and_ratings(uuid, taskId)
    lstVectors = task_data.get("vectors")
    task_ratings = task_data.get("rating")

    logger.info(f"Len Vectors: {len(lstVectors) if lstVectors is not None else 0}, Len Ratings: {len(task_ratings) if task_ratings is not None else 0}")

    if task_ratings is None or lstVectors is None:
        logger.error(f"Task ratings or lstVectors are None")
        return []

    if len(lstVectors) != len(task_ratings):
        logger.error(f"lstVectors and ratings length mismatch: {len(lstVectors)} vs {len(task_ratings)}")
        return []

    # fit form (N,1,D)->(N,D), code is expecting it to not have one dummy dimension
    if hasattr(lstVectors, 'shape') and len(lstVectors.shape) == 3 and lstVectors.shape[1] == 1:
        lstVectors = lstVectors.reshape(lstVectors.shape[0], lstVectors.shape[2])

    # new pairs to avoid duplicates and errors
    lstVectorsTensor = []
    for idx, rating_value in enumerate(task_ratings):
        if rating_value is not None and rating_value != "NaN":
            vec = np.array(lstVectors[idx]).flatten()
            if vec.shape[-1] != z_dim:
                logger.error(f"Vector shape mismatch: {vec.shape[-1]} vs {z_dim}")
                return []
            
            tvec = torch.tensor(vec, dtype=torch.double)
            lstVectorsTensor.append(tvec)

    #Check for the amount of existing vectors - ensure all 4 ratings are present for robust optimization
    if len(lstVectorsTensor) < 4:
        logger.warning(f"Not enough samples for optimization: {len(lstVectorsTensor)} (need 4 for complete iteration)")
        return []

  
    logger.info(f"Starting optimization with {len(lstVectorsTensor)} rated samples")

    train_x = torch.stack(lstVectorsTensor)
    train_y = torch.tensor(task_ratings, dtype=torch.double).unsqueeze(-1)

    #### Dynamic bounds - with good ratings search controlled/conservative, with bad ratings very explorative ####
    best_rating = float(torch.max(train_y)) # Find highest rating 
    if best_rating >= 9.0:
        std_factor = 1.0     
    elif best_rating >= 7.5:
        std_factor = 4.0     
    elif best_rating >= 5.0:
        std_factor = 18.0     
    # elif best_rating >= 2.5:
    #     std_factor = 35.0    
    else:
        std_factor = 40.0    

    x_std = train_x.std(dim=0, unbiased=False)
    adaptive_fallback = std_factor * 0.8  # increased to 0.8 for more exploration
    x_std[x_std == 0] = adaptive_fallback
    x_min = train_x.min(dim=0)[0] - std_factor * x_std
    x_max = train_x.max(dim=0)[0] + std_factor * x_std
    bounds = torch.stack([x_min, x_max])

    logger.info(f"train_x: {train_x.shape}, train_y: {train_y.shape}")


    #### Decay - for weighting newer samples higher, to adapt to changing user preferences ####
    if (decay_rate == None):
        model = SingleTaskGP(train_x, train_y, input_transform=Normalize(d=train_x.shape[1]), outcome_transform=Standardize(m=1))
    else:
        max_iterration = train_x.shape[0] // 4
        iterrations = []
        for i in range(max_iterration):
            for j in range(4):
                iterrations.append(i)

        iterrations = np.array(iterrations)

        ages = max_iterration - iterrations
        ages = torch.Tensor(ages)

    
        decay_rate = np.clip(decay_rate, min=0)
        decay_rate

        weights = torch.exp(-decay_rate * ages)      # newer ~ 1.0, older ~ 0
        min_var, max_var = 1e-6, 1e-1         # tune to your y-scale
        train_Yvar = (min_var + (1 - weights) * (max_var - min_var)).unsqueeze(-1)
        # Normalize for: 1e-6  (effectively noiseless)   … up to maybe 0.1–0.5 for very noisy/old points
        train_Yvar = train_Yvar - train_Yvar.min()
        train_Yvar = train_Yvar + 1e-6 
        # Fix dtype mismatch - ensure all tensors are float64
        train_Yvar = train_Yvar.double()

        model = SingleTaskGP(train_x,
                             train_y,
                             train_Yvar=train_Yvar, 
                             input_transform=Normalize(d=train_x.shape[1]),
                             outcome_transform=Standardize(m=1))
       

    # fit
    mll = ExactMarginalLogLikelihood(model.likelihood, model)
    fit_gpytorch_mll(mll)

    # Acquisition Function
    sampler = SobolQMCNormalSampler(torch.Size([128]))
    acq_function = qLogNoisyExpectedImprovement(model=model, X_baseline=train_x, sampler=sampler)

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
    
    # ca every 3rd iteration insert a random vector, for controlled increase ef exploration 
    injection_prob = 0.50 if best_rating < 3.0 else 0.30
    if random.random() < injection_prob:
        rnd = (torch.rand(z_dim) * (x_max - x_min) + x_min).to(train_x.dtype)
        # Replace random candidate instead of the potentially best one
        random_idx = random.randint(0, len(candidates)-2)  
        candidates[random_idx] = rnd

    # return best candidates for next iteration
    result = [c.detach().numpy()[np.newaxis, :] for c in candidates]
    return result