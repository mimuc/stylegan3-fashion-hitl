def save_eeg_rating(user_id, iteration, image_index, rating):
    """
    Speichert eine EEG-Bewertung für ein bestimmtes Bild eines Benutzers.
    Die EEG-Bewertung wird direkt im "rating" Array gespeichert.
    
    Args:
        user_id: ID des Benutzers
        iteration: Aktuelle Iteration 
        image_index: Index des Bildes
        rating: Numerische Bewertung (EEG-Score)
        
    Returns:
        Ein Dictionary mit Informationen über die gespeicherte Bewertung
    """
    import json
    import os
    
    # Dateipfad für die Benutzerbewertungen
    user_file = os.path.join(os.path.dirname(os.path.abspath(__file__)), f"user{user_id}.json")
    
    # Laden der bestehenden Bewertungen oder Erstellen einer neuen Struktur
    user_data = {}
    if os.path.exists(user_file):
        with open(user_file, "r") as f:
            try:
                user_data = json.load(f)
            except json.JSONDecodeError:
                pass
    
    # Iteration-Key erstellen (z.B., "it0", "it1", ...)
    iter_key = f"it{iteration}"
    
    # Iteration in den Benutzerdaten initialisieren, falls sie noch nicht existiert
    if iter_key not in user_data:
        user_data[iter_key] = {"rating": [], "images": [], "index": []}
    
    # Stellen Sie sicher, dass index und rating Arrays existieren
    if "index" not in user_data[iter_key]:
        user_data[iter_key]["index"] = []
    if "rating" not in user_data[iter_key]:
        user_data[iter_key]["rating"] = []
    
    # Falls dieser Bildindex noch nicht existiert, füge ihn hinzu und speichere die Bewertung
    if image_index not in user_data[iter_key]["index"]:
        user_data[iter_key]["index"].append(image_index)
        # Wir multiplizieren mit 10, um Werte ähnlich zu den existierenden Bewertungen zu haben (10-100)
        # Füge _eeg am Ende hinzu, um es als EEG-Rating zu kennzeichnen
        user_data[iter_key]["rating"].append(f"{rating * 10}_eeg")
        
    # Bewertungsdaten speichern
    with open(user_file, "w") as f:
        json.dump(user_data, f, indent=2)
        
    return {
        "status": "success",
        "message": f"EEG-Rating {rating*10} für User {user_id}, Iteration {iteration}, Bild {image_index} gespeichert"
    }
