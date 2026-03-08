import json
import sys
from point_collecte import PointCollecte
from graphe_routier import GrapheRoutier

def charger_donnees(fichier_input: str) -> dict:
    """
    Charge les données depuis un fichier JSON.
    
    Args:
        fichier_input: Chemin vers le fichier JSON d'entrée
        
    Returns:
        dict: Données chargées
    """
    with open(fichier_input, 'r', encoding='utf-8') as f:
        return json.load(f)

def sauvegarder_resultats(fichier_output: str, resultats: dict) -> None:
    """
    Sauvegarde les résultats dans un fichier JSON.
    
    Args:
        fichier_output: Chemin vers le fichier JSON de sortie
        resultats: Dictionnaire des résultats à sauvegarder
    """
    with open(fichier_output, 'w', encoding='utf-8') as f:
        json.dump(resultats, f, indent=2, ensure_ascii=False)

def construire_graphe(donnees: dict) -> GrapheRoutier:
    """
    Construit le graphe routier à partir des données JSON.
    
    Args:
        donnees: Données JSON chargées
        
    Returns:
        GrapheRoutier: Le graphe construit
    """
    graphe = GrapheRoutier()
    
    # Ajouter le dépôt
    depot_data = donnees["depot"]
    depot = PointCollecte.from_dict(depot_data)
    graphe.ajouter_sommet(depot)
    
    # Ajouter les points de collecte
    for point_data in donnees.get("points_collecte", []):
        point = PointCollecte.from_dict(point_data)
        graphe.ajouter_sommet(point)
    
    # Ajouter les connexions (arêtes)
    for connexion in donnees.get("connexions", []):
        id_depart = connexion["depart"]
        id_arrivee = connexion["arrivee"]
        distance = connexion.get("distance")  # Peut être None
        
        graphe.ajouter_arete(id_depart, id_arrivee, distance)
    
    return graphe

def calculer_chemins_specifiques(graphe: GrapheRoutier, chemins_a_calculer: list = None) -> list:
    """
    Calcule des chemins spécifiques entre points.
    
    Args:
        graphe: Le graphe routier
        chemins_a_calculer: Liste de tuples (depart, arrivee) à calculer
        
    Returns:
        list: Liste des chemins calculés avec leurs détails
    """
    if chemins_a_calculer is None:
        # Par défaut, calculer quelques chemins représentatifs
        ids = sorted(graphe.sommets.keys())
        if len(ids) >= 4:
            # Éviter les doublons si ids[-1] == 3
            chemins_a_calculer = [(0, 3)]
            if ids[-1] != 3:
                chemins_a_calculer.append((0, ids[-1]))
        else:
            chemins_a_calculer = [(ids[0], ids[-1])] if len(ids) > 1 else []

    
    resultats = []
    for depart, arrivee in chemins_a_calculer:
        distance, chemin = graphe.plus_court_chemin(depart, arrivee)
        if chemin:  # Si un chemin existe
            resultats.append({
                "depart": depart,
                "arrivee": arrivee,
                "distance": round(distance, 2),
                "chemin": chemin
            })
    
    return resultats

def executer_niveau1(fichier_input: str, fichier_output: str) -> dict:
    """
    Exécute le niveau 1 complet: charge, calcule et sauvegarde.
    
    Args:
        fichier_input: Chemin vers le fichier JSON d'entrée
        fichier_output: Chemin vers le fichier JSON de sortie
        
    Returns:
        dict: Résultats complets
    """
    print(f"Chargement des données depuis {fichier_input}...")
    donnees = charger_donnees(fichier_input)
    
    print("Construction du graphe routier...")
    graphe = construire_graphe(donnees)
    print(f"  - {len(graphe.sommets)} sommets ajoutés")
    print(f"  - {len(graphe.aretes)//2} arêtes ajoutées")
    
    print("Calcul de la matrice des distances...")
    matrice = graphe.matrice_distances()
    
    # Arrondir les valeurs pour la sortie
    matrice_arrondie = [[round(val, 2) for val in ligne] for ligne in matrice]
    
    print("Calcul des chemins spécifiques...")
    chemins = calculer_chemins_specifiques(graphe)
    
    resultats = {
        "matrice_distances": matrice_arrondie,
        "chemins_calcules": chemins
    }
    
    print(f"Sauvegarde des résultats dans {fichier_output}...")
    sauvegarder_resultats(fichier_output, resultats)
    
    print("Terminé!")
    return resultats

def main():
    """Point d'entrée principal."""
    if len(sys.argv) >= 3:
        fichier_input = sys.argv[1]
        fichier_output = sys.argv[2]
    else:
        fichier_input = "input_niveau1.json"
        fichier_output = "output_niveau1.json"
    
    try:
        resultats = executer_niveau1(fichier_input, fichier_output)
        
        # Afficher un résumé
        print("\n--- Résumé ---")
        print(f"Matrice des distances: {len(resultats['matrice_distances'])}x{len(resultats['matrice_distances'])}")
        print(f"Chemins calculés: {len(resultats['chemins_calcules'])}")
        for chemin in resultats['chemins_calcules']:
            print(f"  - {chemin['depart']} → {chemin['arrivee']}: "
                  f"distance={chemin['distance']}, chemin={chemin['chemin']}")
        
    except FileNotFoundError:
        print(f"Erreur: Le fichier {fichier_input} n'existe pas.")
        print("Création d'un fichier d'exemple...")
        creer_exemple_input(fichier_input)
        print(f"Veuillez relancer le programme: python main.py {fichier_input} {fichier_output}")
    except Exception as e:
        print(f"Erreur: {e}")
        raise

def creer_exemple_input(fichier: str):
    """Crée un fichier d'entrée d'exemple."""
    exemple = {
        "depot": {
            "id": 0,
            "x": 0.0,
            "y": 0.0,
            "nom": "Centre de traitement"
        },
        "points_collecte": [
            {"id": 1, "x": 2.5, "y": 3.1, "nom": "Quartier Nord"},
            {"id": 2, "x": 5.2, "y": 4.8, "nom": "Centre Ville"},
            {"id": 3, "x": 7.8, "y": 1.2, "nom": "Zone Industrielle"}
        ],
        "connexions": [
            {"depart": 0, "arrivee": 1, "distance": None},
            {"depart": 1, "arrivee": 2, "distance": 4.2}
        ]
    }
    
    with open(fichier, 'w', encoding='utf-8') as f:
        json.dump(exemple, f, indent=2, ensure_ascii=False)
    
    print(f"Fichier d'exemple créé: {fichier}")

if __name__ == "__main__":
    main()
