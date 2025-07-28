import torch
import numpy as np
from botorch.models import SingleTaskGP
from botorch.fit import fit_gpytorch_mll
from botorch.acquisition import qExpectedImprovement
from botorch.optim import optimize_acqf
from gpytorch.mlls import ExactMarginalLogLikelihood
from gpytorch.kernels import MaternKernel
from sklearn.decomposition import PCA
from utils import get_current_task_id, get_all_vectors_and_ratings  

# Posterior-Transform for distance penalty
class PenalizedEITransform(torch.nn.Module):
    def __init__(self, ref_vector, lambda_penalty=2.0, best_rating=None):
        super().__init__()
        self.ref_vector = ref_vector.detach()
        
        # Change lambda_penalty  based on best_rating
        if best_rating is not None:
            # Stronger penalty for higher ratings
            if best_rating >= 8.0:
                lambda_penalty = 4.5  # Very strong penalty
            elif best_rating >= 7.0:
                lambda_penalty = 3.0  # Strong penalty
            elif best_rating >= 6.0:
                lambda_penalty = 2.5  # Moderate penalty

        self.lambda_penalty = lambda_penalty
        print(f"[BO2] Verwende lambda_penalty={lambda_penalty} für Distanz-Penalisierung")

    def forward(self, samples, X):
        
        dist = torch.norm(X - self.ref_vector, dim=-1, keepdim=True)
       
        penalty = self.lambda_penalty * (dist ** 1.5)
        
        return -penalty

latent_vectors = []
ratings = []

def optimize(taskID, latent_dim=512, num_new_vectors=4, pca_dim=10, iteration_hint=None):
    # Reduziere pca_dim auf 10 für stabilere Optimierung
    
     if last_task_id is None or last_task_id != taskID:
        latent_vectors.clear()
        ratings.clear()
    # Globale Variablen für Tracking über mehrere Aufrufe hinweg
    global previous_best_rating, previous_best_vector
   
    print(f"[BO2] Optimierung für task {taskID}, angeforderte Vektoren: {num_new_vectors}, Iteration-Hinweis: {iteration_hint}")
    task_data = get_all_vectors_and_ratings(taskID)
    print(f"[BO2] Gesammelte Daten: {task_data.keys()}")
    print(f"[BO2] Anzahl Ratings: {len(task_data.get('rating', []))}")
    print(f"[BO2] Ratings: {task_data.get('rating', [])}")
    print(f"[BO2] Anzahl Vektoren: {len(task_data.get('vectors', []))}")
    
    # Neue Debug-Ausgabe
    print(f"[BO2] Gesammelte Daten aus allen Iterationen: {len(task_data.get('rating', []))} Bewertungen")
    
    vectors = task_data.get("vectors")
    task_ratings = task_data.get("rating")
      
    if hasattr(vectors, 'shape') and len(vectors.shape) == 3 and vectors.shape[1] == 1:
        vectors = vectors.reshape(vectors.shape[0], vectors.shape[2])

    # Nur höchsten Bewertungen, wenn es genügend gibt
    combined_data = [(vectors[i], float(rating)) for i, rating in enumerate(task_ratings) 
                        if rating is not None and rating != "NaN"]
        
    # Sortiere nach Bewertung absteigend
    combined_data.sort(key=lambda x: x[1], reverse=True)
        
    # Nimm mindestens 4 oder alle
    min_required = min(len(combined_data), max(num_new_vectors, 4))
    
    # Füge die besten Bewertungen zuerst 
    for vec, rating in combined_data[:min_required]:
        latent_vectors.append(torch.tensor(vec, dtype=torch.float))
        ratings.append(rating)
        print(f"[BO2] Vektor mit Rating {rating} hinzugefügt")
    
    # Füge weitere Bewertungen hinzu, falls vorhanden
    remaining_data = combined_data[min_required:]
    if remaining_data:
        print(f"[BO2] Füge {len(remaining_data)} zusätzliche Vektoren hinzu")
        for vec, rating in remaining_data:
            latent_vectors.append(torch.tensor(vec, dtype=torch.float))
            ratings.append(rating)

    if len(latent_vectors) < num_new_vectors:
        raise ValueError(f"Zu wenige Datenpunkte ({len(latent_vectors)}).")

    X_train = torch.stack(latent_vectors)
    Y_train = torch.tensor(ratings, dtype=torch.float).unsqueeze(-1)

    # PCA auf train data
    pca = PCA(n_components=pca_dim)
    X_train_np = X_train.numpy()
    X_train_reduced_np = pca.fit_transform(X_train_np)
    X_train_reduced = torch.tensor(X_train_reduced_np, dtype=torch.float)

    # GP mit angepasstem Kernel 
    from gpytorch.kernels import RBFKernel, ScaleKernel
    
    # Längenskala (lengthscale) höher setzen für stabilere Extrapolation
    base_kernel = RBFKernel(ard_num_dims=pca_dim)
    base_kernel.lengthscale = torch.ones(pca_dim) * 0.5  # Moderate Längenskala
    
    # skalierten Kernel mit Prior
    covar_module = ScaleKernel(base_kernel)
    
    # GP + angepasstem Kernel
    model = SingleTaskGP(
        X_train_reduced, 
        Y_train, 
        covar_module=covar_module
    )
    
    # Optimiere Kernelparameter
    mll = ExactMarginalLogLikelihood(model.likelihood, model)
    
    # Mehrere Versuche, bessere Konvergenz
    best_loss = float('inf')
    best_state = None
    
    for i in range(3):  # Mehrere Optimierungsversuche
        try:
            # verschiedenen Startwerten
            if i > 0:
                base_kernel.lengthscale = torch.ones(pca_dim) * (0.3 + i*0.2)
                
            # Modell optimieren
            fit_gpytorch_mll(mll)
            
            # Modell bessere?
            loss = -mll(model(X_train_reduced), Y_train).item()
            if loss < best_loss:
                best_loss = loss
                best_state = model.state_dict().copy()
                
            print(f"[BO2] Optimierungsversuch {i+1}/3: Verlust = {loss:.4f}")
            
        except Exception as e:
            print(f"[BO2] Fehler bei Optimierungsversuch {i+1}: {str(e)}")
            continue
    
    # Verwende das beste Modell
    if best_state is not None:
        model.load_state_dict(best_state)
        print(f"[BO2] Bestes GP-Modell mit Verlust {best_loss:.4f} verwendet")

    # iteration hint nutzen
    if iteration_hint is not None:
        iteration = iteration_hint
    else:
        iteration = max(len(ratings) // 4 - 1, 0)
    
    print(f"[BO2] Verwende Iteration {iteration} für Optimierung")
    
    # besten vektor anhand von ratings
    best_vector_idx = torch.argmax(Y_train)
    best_vector_reduced = X_train_reduced[best_vector_idx]
    best_rating = Y_train[best_vector_idx].item()
    print(f"[BO2] Beste Bewertung: {best_rating}, Index: {best_vector_idx}")

    base_radius = 0.2
    
    # Speichern der vorherigen besten Bewertung für dynamische Anpassung
    # Verwende eine globale oder Klassenvariable für persistence zwischen Aufrufen
    global previous_best_rating
    previous_best_rating_exists = 'previous_best_rating' in globals() and previous_best_rating is not None
    
    # Adaptive Suchraum-Strategie
    if previous_best_rating_exists:
        improvement = best_rating - previous_best_rating
        print(f"[BO2] Verbesserung seit letztem Aufruf: {improvement:.2f}")
        
        if improvement > 0.5:  # Signifikante Verbesserung
            base_radius *= 0.9  # Engere Suche (Ausnutzung)
            print(f"[BO2] Signifikante Verbesserung erkannt, fokussiere Suche (Radius reduziert)")
        elif improvement < 0.1 and improvement >= 0:  # Geringe Verbesserung
            base_radius *= 1.1  # Breitere Suche (Exploration)
            print(f"[BO2] Geringe Verbesserung erkannt, erweitere Suche (Radius erhöht)")
        elif improvement < 0:  # Verschlechterung
            base_radius *= 1.2  # Deutlich breitere Suche
            print(f"[BO2] Verschlechterung erkannt, stark erweiterte Suche (Radius deutlich erhöht)")
    
    # Standard-Anpassung basierend auf Rating
    if best_rating >= 8.0:
        base_radius *= 0.8  
    elif best_rating >= 7.0:
        base_radius *= 0.9  
    
    # Iterationsabhängige Verkleinerung des Radius
    radius = base_radius * (0.95 ** iteration)
    print(f"[BO2] Suchradius: {radius} (Basis: {base_radius})")
    
    # Speichern der aktuellen besten Bewertung für den nächsten Durchlauf
    previous_best_rating = best_rating

    bounds = torch.stack([
        best_vector_reduced - radius,
        best_vector_reduced + radius
    ]).clamp(0, 1)

    # Ermittle beste Bewertung
    best_rating_value = Y_train.max().item()
    
    # Dynamisch angepasster Lambda-Penalty basierend auf Iteration und best_rating
    dynamic_lambda = 2.0
    
    # Je höher die Bewertung, desto mehr Fokus auf den besten Bereich
    if best_rating_value >= 8.0:
        dynamic_lambda = 3.5
    elif best_rating_value >= 7.0:
        dynamic_lambda = 3.0
    
    # Mit zunehmenden Iterationen: Stärkere Exploration am Anfang, mehr Fokus am Ende
    if iteration <= 2:
        dynamic_lambda *= 0.8  # Mehr Exploration in frühen Iterationen
    elif iteration >= 6:
        dynamic_lambda *= 1.2  # Mehr Fokus in späteren Iterationen
    
    print(f"[BO2] Verwende dynamischen Lambda-Penalty: {dynamic_lambda:.2f}")
    
    EI = qExpectedImprovement(
        model=model,
        best_f=best_rating_value,
        maximize=True,
        posterior_transform=PenalizedEITransform(
            best_vector_reduced, 
            lambda_penalty=dynamic_lambda,
            best_rating=best_rating_value
        )
    )

    # Opttimize acquisition function
    num_restarts = 5 
    raw_samples = 20 
    
    print(f"[BO2] Optimiere mit {num_restarts} Restarts und {raw_samples} Raw-Samples")
    
    # Gemischte Suchstrategie: 70% BO, 30% direkte Mutation der besten Vektoren
    use_mixture_strategy = True  # Setze auf False, um diese Funktion zu deaktivieren
    use_bo_strategy = np.random.random() < 0.7  # 70% Wahrscheinlichkeit für BO
    
    if use_mixture_strategy and not use_bo_strategy and len(ratings) > num_new_vectors:
        # Alternative Strategie: Direkte Mutation der besten Vektoren
        print(f"[BO2] Verwende direkte Mutations-Strategie (30% Wahrscheinlichkeit)")
        
        # Wähle die besten Indizes basierend auf Ratings
        Y_np = Y_train.detach().cpu().numpy().flatten()
        top_indices = np.argsort(Y_np)[-num_new_vectors:]
        
        # Speichere den besten Vektor als Referenz für zukünftige Optimierungen
        global previous_best_vector
        best_idx = top_indices[-1]  # Index des besten Vektors
        previous_best_vector = X_train[best_idx].clone()
        
        new_vectors = []
        for i in range(num_new_vectors):
            # Nehme entweder den besten oder einen der Top-N Vektoren als Basis
            if i == 0 or np.random.random() < 0.7:  # Für 70% der neuen Vektoren: beste Basis
                idx = best_idx
            else:  # Für 30% der neuen Vektoren: andere Top-N Basis
                idx = np.random.choice(top_indices)
                
            base_vector = X_train[idx].clone()
            
            # Zufällige Perturbation, die mit zunehmenden Iterationen abnimmt
            perturbation_scale = 0.05 * (0.85 ** iteration)
            
            # Gerichtete Mutation: Mische den aktuellen besten Vektor mit Zufallsrauschen
            if 'previous_best_vector' in globals() and previous_best_vector is not None and np.random.random() < 0.5:
                # Kombiniere mit dem vorherigen besten Vektor für Kontinuität
                direction = previous_best_vector - base_vector
                perturbation = direction * 0.3 + torch.randn_like(base_vector) * perturbation_scale
            else:
                perturbation = torch.randn_like(base_vector) * perturbation_scale
            
            new_vector = base_vector + perturbation
            new_vector = torch.clamp(new_vector, 0, 1)  # Begrenze auf [0,1]
            new_vectors.append(new_vector.unsqueeze(0))
        
        # Stapele die neuen Vektoren
        new_vectors_original = torch.cat(new_vectors, dim=0)
        new_vectors_original_np = new_vectors_original.detach().numpy()
        
        print(f"[BO2] {len(new_vectors)} Vektoren durch Mutation erzeugt")
    else:
        # Standard-BO-Strategie
        print(f"[BO2] Verwende standard BO-Strategie")
        new_vectors_reduced, acq_value = optimize_acqf(
            acq_function=EI,
            bounds=bounds,
            q=num_new_vectors,
            num_restarts=num_restarts,
            raw_samples=raw_samples,
        )
        
        print(f"[BO2] Optimierung abgeschlossen, Akquisitionswert: {acq_value.item():.4f}")
        
        # back to original space
        new_vectors_reduced_np = new_vectors_reduced.detach().numpy()
        new_vectors_original_np = pca.inverse_transform(new_vectors_reduced_np)
    
    # list of numpy arrays
    vektoren_liste_numpy = [vec[np.newaxis, :] for vec in new_vectors_original_np]
    
    # Debug
    print(f"[BO2] {len(vektoren_liste_numpy)} optimierte Vektoren erfolgreich generiert")
    print(f"[BO2] Task {taskID}, Iteration {iteration}, Beste Bewertung: {best_rating_value:.2f}")
    
    return vektoren_liste_numpy

