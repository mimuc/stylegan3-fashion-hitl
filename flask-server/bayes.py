import torch
import numpy as np
from botorch.models import SingleTaskGP
from botorch.fit import fit_gpytorch_mll
from gpytorch.mlls import ExactMarginalLogLikelihood
from botorch.optim import optimize_acqf
from botorch.acquisition.monte_carlo import qExpectedImprovement
from botorch.sampling import SobolQMCNormalSampler
from utils import get_vectors_and_ratings, get_current_user_id

userID = get_current_user_id()
user_data = get_vectors_and_ratings(userID)

latent_vectors = []
ratings = []

# vetors = user_data["vectors"]
# if vetors is None:
#     raise ValueError("No vectors found for the user. Please ensure that the user has generated vectors.")

# ratings = user_data["ratings"]
# if ratings is None:
#     raise ValueError("No ratings found for the user. Please ensure that the user has rated vectors.")

print(user_data)


latent_dim = 512

# bounds for latent space, ensure no extrem values
bounds = torch.tensor([[-3.0] * latent_dim, [3.0] * latent_dim])

vectors = user_data.get("vectors")
if vectors is None:
    raise ValueError("Keine Vektoren für den Benutzer gefunden. Bitte stellen Sie sicher, dass der Benutzer Vektoren generiert hat.")

user_ratings = user_data.get("rating")
if not user_ratings:
    raise ValueError("Keine Bewertungen für den Benutzer gefunden. Bitte stellen Sie sicher, dass der Benutzer Vektoren bewertet hat.")

latent_vectors = []
ratings = []

for idx, rating_value in enumerate(user_ratings):
    if rating_value is not None and rating_value != "NaN":  
        try:
           
            latent_vectors.append(torch.tensor(vectors[idx], dtype=torch.float))
            ratings.append(float(rating_value))
        except (ValueError, IndexError) as e:
            print(f"Fehler beim Verarbeiten von Bewertung {idx}: {e}")
            continue

if not latent_vectors:
    raise ValueError("Keine gültigen Vektor-Bewertungs-Paare gefunden.")

# data
num_initial_points = 4
num_new_vectors_to_find = 4 # The 'k' - currently 4, because we need 4 next images

#stack vectors from list
train_x = torch.stack(latent_vectors)
#make a tensor from rating list and add 1 empty dim to match x_train
train_y = torch.tensor(ratings, dtype=torch.float).unsqueeze(-1)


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
sampler = SobolQMCNormalSampler(torch.Size([128])) 

# find best
current_best_rating = train_y.max().item() # item() -> in python zahl

# Aquisition function - how promising is the new point? Rating of new point by exploitation and exploration 
# either probaliy better points will be choosen or uncertain ones which could be therefore surprisingly good
acq_function = qExpectedImprovement(
    model=model, 
    best_f=current_best_rating,
    sampler=sampler 
)

# Optimize Acquisition Function to find the next batch
#heart of code
# acq_value-> expected improvement of vectors 
new_latent_vectors, acq_value = optimize_acqf(
    acq_function=acq_function, # how promising nw value
    bounds=bounds, # make sure values stay in sense making part of the room
    q=num_new_vectors_to_find, #4
    num_restarts=20,# how often we restart, more might be more likely to find best
    raw_samples=512, # samples on initialisation 
    options={"batch_limit": 5, "maxiter": 200, "trace_samples": 128}, 
    return_best_only=True # We want the single best batch of 4
)

print(f"\n We have now {new_latent_vectors.shape[0]} that we can generate new images from:")
print(new_latent_vectors)
print(f"Shape vec: {new_latent_vectors.shape}")
print(ratings)

