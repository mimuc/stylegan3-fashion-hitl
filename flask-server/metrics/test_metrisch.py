def optimize_metric(taskID, num_new_vectors=4, noise_std=0.03):
    task_data = get_vectors_and_ratings(uuid, taskID)
    vectors = task_data.get("vectors")
    ratings = task_data.get("rating")

    if vectors is None or not ratings:
        raise ValueError("Fehlende Daten")

    if hasattr(vectors, 'shape') and len(vectors.shape) == 3 and vectors.shape[1] == 1:
        vectors = vectors.reshape(vectors.shape[0], vectors.shape[2])

    best_vector = None
    best_score = -float("inf")
    for i, r in enumerate(ratings):
        if r is not None and r != "NaN":
            score = float(r)
            if score > best_score:
                best_score = score
                best_vector = torch.tensor(vectors[i], dtype=torch.float)

    if best_vector is None:
        raise ValueError("Kein gültiger Vektor gefunden")

    # Samplen um besten Vektor
    new_vectors = best_vector + torch.randn((num_new_vectors, best_vector.shape[0])) * noise_std
    vektoren_liste_numpy = [v.numpy()[np.newaxis, :] for v in new_vectors]

    return vektoren_liste_numpy
