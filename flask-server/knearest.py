import torch
import numpy as np
from sklearn.neighbors import NearestNeighbors
from utils import get_vectors_and_ratings, get_current_user_id

def optimize():
    userID = get_current_user_id()
    print(f"Aktuelle Benutzer-ID: {userID}")

    user_data = get_vectors_and_ratings(userID)

    latent_vectors = []
    ratings = []

    latent_dim = 512

    vectors = user_data.get("vectors")
    if vectors is None:
        raise ValueError("Keine Vektoren für den Benutzer gefunden.")
    print(f"Typ der geladenen Vektoren: {type(vectors)}")
    print(f"Form der Vektoren: {np.array(vectors).shape if hasattr(vectors, 'shape') else 'keine Form bestimmbar'}")

    user_ratings = user_data.get("rating")
    if not user_ratings:
        raise ValueError("Keine Bewertungen für den Benutzer gefunden.")
    print(f"Geladene Bewertungen: {user_ratings}")

    print(f"Form der Vektoren vor der Verarbeitung: {np.array(vectors).shape}")

    # Dimension korrigieren falls nötig
    if hasattr(vectors, 'shape') and len(vectors.shape) == 3 and vectors.shape[1] == 1:
        vectors = vectors.reshape(vectors.shape[0], vectors.shape[2])
        print(f"Geänderte Form der Vektoren: {vectors.shape}")

    # Vektoren und Bewertungen in Tensoren konvertieren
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

    # Erstelle Paare von (rating, vector)
    pairs = list(zip(ratings, latent_vectors))

    # Sortiere die Paare basierend auf den Bewertungen (höchste zuerst)
    sorted_pairs = sorted(pairs, key=lambda x: x[0], reverse=True)

    # Entpacke die sortierten Paare zurück in separate Listen
    sorted_ratings, sorted_vectors = zip(*sorted_pairs)
    sorted_ratings = list(sorted_ratings)
    sorted_vectors = list(sorted_vectors)
    
    # Konvertiere zu numpy für sklearn
    vectors_np = torch.stack(sorted_vectors).numpy()
    
    # Die zwei besten Vektoren extrahieren
    top_2_vectors = vectors_np[:2]
    print(f"Die zwei besten Vektoren (Bewertungen: {sorted_ratings[:2]}):")
    print(top_2_vectors.shape)
    
    # Erstelle einen k-NN-Classifier mit k=3 (der Vektor selbst + 2 Nachbarn)
    # Wir verwenden den euklidischen Abstand (L2-Norm)
    nn_model = NearestNeighbors(n_neighbors=3, algorithm='auto', metric='euclidean')
    nn_model.fit(vectors_np)
    
    # Finde die 3 nächsten Nachbarn für jeden der Top-2-Vektoren
    # (der erste Nachbar ist der Vektor selbst)
    distances, indices = nn_model.kneighbors(top_2_vectors)
    
    # Entferne den ersten Nachbarn (ist der Vektor selbst)
    neighbor_indices = indices[:, 1:]
    neighbor_distances = distances[:, 1:]
    
    print("Nächste Nachbarn der Top-2-Vektoren:")
    for i in range(2):
        print(f"Vektor {i+1} (Bewertung: {sorted_ratings[i]}):")
        for j in range(2):
            neighbor_idx = neighbor_indices[i, j]
            original_idx = neighbor_idx
            if original_idx < len(sorted_ratings):
                print(f"  Nachbar {j+1}: Index {original_idx}, Bewertung: {sorted_ratings[original_idx]}, Distanz: {neighbor_distances[i, j]:.4f}")
            else:
                print(f"  Nachbar {j+1}: Index {original_idx}, Distanz: {neighbor_distances[i, j]:.4f}")
    
    # Erstelle die neuen Vektoren: zwei beste + je zwei Nachbarn = 4 Vektoren
    new_latent_vectors = []
    
    # Top-2 Vektoren und ihre Nachbarn hinzufügen
    for i in range(2):
        # Den besten Vektor hinzufügen
        best_vec = torch.tensor(top_2_vectors[i], dtype=torch.float)
        new_latent_vectors.append(best_vec)
        
        # Seine zwei nächsten Nachbarn hinzufügen
        for j in range(2):
            neighbor_idx = neighbor_indices[i, j]
            neighbor_vec = torch.tensor(vectors_np[neighbor_idx], dtype=torch.float)
            new_latent_vectors.append(neighbor_vec)
    
    # Wenn wir zu viele Vektoren haben, behalten wir nur die ersten 4
    new_latent_vectors = new_latent_vectors[:4]
    
    # Konvertiere in einen Tensor
    new_latent_vectors = torch.stack(new_latent_vectors)
    
    print(f"\nWir haben jetzt {new_latent_vectors.shape[0]} Vektoren für neue Bilder:")
    print(f"Form: {new_latent_vectors.shape}")
    
    return new_latent_vectors, sorted_ratings[:4]