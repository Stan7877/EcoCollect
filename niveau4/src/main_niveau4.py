import json
import sys
import os
from typing import List, Dict
from datetime import datetime
from tournee import Tournee
from optimiseur_vrp import OptimiseurVRP
from visualiseur_tournees import VisualiseurTournees
from point_collecte import PointCollecte
from graphe_routier import GrapheRoutier
from camion import Camion

def charger_donnees_niveau4(fichier_input: str) -> Dict:
    """
    Charge les données du niveau 4 depuis un fichier JSON.
    
    Args:
        fichier_input: Chemin vers le fichier JSON d'entrée
        
    Returns:
        Dict: Données chargées
    """
    with open(fichier_input, 'r', encoding='utf-8') as f:
        return json.load(f)

def sauvegarder_resultats_niveau4(fichier_output: str, resultats: Dict) -> None:
    """
    Sauvegarde les résultats du niveau 4 dans un fichier JSON.
    
    Args:
        fichier_output: Chemin vers le fichier JSON de sortie
        resultats: Résultats à sauvegarder
    """
    with open(fichier_output, 'w', encoding='utf-8') as f:
        json.dump(resultats, f, indent=2, ensure_ascii=False)

def construire_graphe_et_points(donnees: Dict) -> tuple:
    """
    Construit le graphe routier et les points de collecte.
    
    Args:
        donnees: Données JSON chargées
        
    Returns:
        tuple: (graphe, points_data)
    """
    graphe = GrapheRoutier()
    points_data = {}
    
    # Ajouter le dépôt (point 0)
    depot_data = donnees.get("depot", {"id": 0, "x": 0.0, "y": 0.0})
    depot = PointCollecte(
        depot_data["id"],
        depot_data["x"],
        depot_data["y"],
        depot_data.get("nom", "Dépôt")
    )
    points_data[0] = depot
    graphe.ajouter_sommet(depot)
    
    # Ajouter les points détaillés
    for point_data in donnees.get("points_detail", []):
        point = PointCollecte(
            point_data["id"],
            point_data["x"],
            point_data["y"],
            point_data.get("nom", f"Point {point_data['id']}")
        )
        # Ajouter des attributs supplémentaires
        point.volume = point_data.get("volume", 100)
        point.temps_service = point_data.get("temps_service", 5)
        point.fenetre = point_data.get("fenetre", {"debut": "06:00", "fin": "20:00"})
        
        points_data[point.id] = point
        graphe.ajouter_sommet(point)
    
    # Créer les arêtes (graphe complet pour simplifier)
    point_ids = list(points_data.keys())
    for i in range(len(point_ids)):
        for j in range(i + 1, len(point_ids)):
            id1, id2 = point_ids[i], point_ids[j]
            graphe.ajouter_arete(id1, id2)
    
    return graphe, points_data

def construire_camions(donnees: Dict) -> List[Camion]:
    """
    Construit les camions à partir des données.
    
    Args:
        donnees: Données JSON chargées
        
    Returns:
        List[Camion]: Liste des camions
    """
    camions = []
    config = donnees.get("configuration_vrp", {})
    nombre_camions = config.get("nombre_camions", 3)
    
    for i in range(1, nombre_camions + 1):
        camion = Camion(
            id_camion=i,
            capacite=5000 + i * 500,  # Capacités variées
            cout_fixe=200 + i * 50,
            zones_accessibles=[1, 2, 3, 4, 5],  # Toutes les zones par défaut
            position_initiale={"x": 0, "y": 0}
        )
        camions.append(camion)
    
    return camions

def executer_niveau4(fichier_input: str, fichier_output: str) -> Dict:
    """
    Exécute le niveau 4 complet: charge, optimise et sauvegarde.
    
    Args:
        fichier_input: Chemin vers le fichier JSON d'entrée
        fichier_output: Chemin vers le fichier JSON de sortie
        
    Returns:
        Dict: Résultats complets
    """
    print(f"Chargement des données depuis {fichier_input}...")
    donnees = charger_donnees_niveau4(fichier_input)
    
    print("Construction du graphe et des points...")
    graphe, points_data = construire_graphe_et_points(donnees)
    print(f"  - {len(points_data)} points créés (dont dépôt)")
    
    print("Construction des camions...")
    camions = construire_camions(donnees)
    print(f"  - {len(camions)} camions créés")
    
    # Récupérer les points à visiter (tous sauf le dépôt)
    points_a_visiter = [p for p in points_data.keys() if p != 0]
    
    # Configuration VRP
    config = donnees.get("configuration_vrp", {})
    strategie = config.get("strategie_construction", "plus_proche_voisin")
    iterations = config.get("critere_arret", {}).get("iterations", 100)
    
    print(f"Configuration VRP: {strategie}, {iterations} itérations max")
    
    # Créer l'optimiseur
    optimiseur = OptimiseurVRP(graphe, camions, points_data)
    
    # Optimiser
    print("\nOptimisation des tournées...")
    tournees = optimiseur.optimiser(
        points_a_visiter=points_a_visiter,
        strategie=strategie,
        utiliser_2opt=True,
        utiliser_tabou=True
    )
    
    print(f"  - {len(tournees)} tournées générées")
    
    # Évaluer la solution
    print("Évaluation de la solution...")
    performance = optimiseur.evaluer_solution(tournees)
    
    # Calculer l'amélioration vs solution initiale
    # (on recalcule une solution naïve pour comparaison)
    optimiseur_naif = OptimiseurVRP(graphe, camions, points_data)
    tournees_naives = optimiseur_naif.construire_solution_initiale(
        points_a_visiter, strategie="aleatoire"
    )
    perf_naive = optimiseur_naif.evaluer_solution(tournees_naives)
    
    amelioration = 0
    if perf_naive["distance_totale"] > 0:
        amelioration = ((perf_naive["distance_totale"] - performance["distance_totale"]) 
                       / perf_naive["distance_totale"] * 100)
    
    performance["amelioration_vs_initial"] = round(amelioration, 1)
    
    # Générer les visualisations
    print("Génération des visualisations...")
    visualiseur = VisualiseurTournees(tournees, graphe, points_data)
    fichiers_viz = visualiseur.generer_rapport_complet("output")
    
    # Préparer les résultats
    tournees_dict = [t.to_dict() for t in tournees]
    
    resultats = {
        "tournees_optimisees": tournees_dict,
        "performance": performance,
        "visualisations": {
            "carte": fichiers_viz.get("carte", ""),
            "gantt": fichiers_viz.get("gantt", ""),
            "statistiques": fichiers_viz.get("statistiques", "")
        }
    }
    
    print(f"Sauvegarde des résultats dans {fichier_output}...")
    sauvegarder_resultats_niveau4(fichier_output, resultats)
    
    print("Terminé!")
    return resultats

def creer_exemple_input_niveau4(fichier: str):
    """Crée un fichier d'entrée d'exemple pour le niveau 4."""
    exemple = {
        "depot": {
            "id": 0,
            "x": 0.0,
            "y": 0.0,
            "nom": "Centre de traitement"
        },
        "points_detail": [
            {"id": 1, "x": 2.0, "y": 3.0, "nom": "Conteneur A", "volume": 120, "temps_service": 5},
            {"id": 2, "x": 5.0, "y": 4.0, "nom": "Conteneur B", "volume": 150, "temps_service": 7},
            {"id": 3, "x": 7.0, "y": 1.0, "nom": "Conteneur C", "volume": 100, "temps_service": 4},
            {"id": 4, "x": 3.0, "y": 6.0, "nom": "Conteneur D", "volume": 180, "temps_service": 8},
            {"id": 5, "x": 8.0, "y": 5.0, "nom": "Conteneur E", "volume": 130, "temps_service": 6},
            {"id": 6, "x": 1.0, "y": 7.0, "nom": "Conteneur F", "volume": 110, "temps_service": 5},
            {"id": 7, "x": 6.0, "y": 2.0, "nom": "Conteneur G", "volume": 140, "temps_service": 6},
            {"id": 8, "x": 4.0, "y": 8.0, "nom": "Conteneur H", "volume": 160, "temps_service": 7},
            {"id": 9, "x": 9.0, "y": 3.0, "nom": "Conteneur I", "volume": 90, "temps_service": 4},
            {"id": 10, "x": 2.0, "y": 1.0, "nom": "Conteneur J", "volume": 170, "temps_service": 8}
        ],
        "configuration_vrp": {
            "nombre_camions": 3,
            "strategie_construction": "plus_proche_voisin",
            "methode_amelioration": "2opt",
            "critere_arret": {
                "iterations": 100,
                "stagnation": 10
            }
        },
        "parametres_optimisation": {
            "poids_distance": 1.0,
            "poids_temps": 1.5,
            "poids_equilibre": 0.8,
            "penalite_retard": 10.0
        }
    }
    
    with open(fichier, 'w', encoding='utf-8') as f:
        json.dump(exemple, f, indent=2, ensure_ascii=False)
    
    print(f"Fichier d'exemple créé: {fichier}")

def main():
    """Point d'entrée principal."""
    if len(sys.argv) >= 3:
        fichier_input = sys.argv[1]
        fichier_output = sys.argv[2]
    else:
        fichier_input = "input_niveau4.json"
        fichier_output = "output_niveau4.json"
    
    try:
        resultats = executer_niveau4(fichier_input, fichier_output)
        
        # Afficher un résumé
        print("\n--- Résumé ---")
        perf = resultats["performance"]
        print(f"Distance totale: {perf['distance_totale']:.2f} km")
        print(f"Durée moyenne par tournée: {perf['duree_moyenne_tournee']:.1f} min")
        print(f"Écart-type des charges: {perf['ecart_type_charge']:.2f}")
        print(f"Taux d'utilisation des camions: {perf['taux_utilisation_camions']:.1f}%")
        print(f"Nombre de tournées: {perf['nombre_tournees']}")
        print(f"Points visités: {perf['nombre_points_visites']}")
        print(f"Coût total: {perf['cout_total']:.2f}")
        print(f"Amélioration vs initial: {perf['amelioration_vs_initial']:.1f}%")
        
        print("\nTournées optimisées:")
        for tournee in resultats["tournees_optimisees"]:
            print(f"  Camion {tournee['camion_id']}: "
                  f"{' → '.join(map(str, tournee['points_ordre']))} "
                  f"({tournee['distance_totale']:.1f} km, "
                  f"{tournee['duree_estimee']:.0f} min)")
        
        print(f"\nVisualisations générées:")
        for viz_type, path in resultats["visualisations"].items():
            print(f"  - {viz_type}: {path}")
        
    except FileNotFoundError:
        print(f"Erreur: Le fichier {fichier_input} n'existe pas.")
        print("Création d'un fichier d'exemple...")
        creer_exemple_input_niveau4(fichier_input)
        print(f"Veuillez relancer le programme: python main_niveau4.py {fichier_input} {fichier_output}")
    except Exception as e:
        print(f"Erreur: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
