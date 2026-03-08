import json
import sys
import os
import random
from datetime import datetime, timedelta
from typing import Dict, List
from capteur_iot import CapteurIoT
from simulateur_temps_reel import SimulateurTempsReel
from optimiseur_multi_objectif import OptimiseurMultiObjectif
from dashboard_temps_reel import DashboardTempsReel
from point_collecte import PointCollecte
from graphe_routier import GrapheRoutier
from camion import Camion
from tournee import Tournee
from optimiseur_vrp import OptimiseurVRP

def charger_donnees_niveau5(fichier_input: str) -> Dict:
    """
    Charge les données du niveau 5 depuis un fichier JSON.
    
    Args:
        fichier_input: Chemin vers le fichier JSON d'entrée
        
    Returns:
        Dict: Données chargées
    """
    with open(fichier_input, 'r', encoding='utf-8') as f:
        return json.load(f)

def sauvegarder_resultats_niveau5(fichier_output: str, resultats: Dict) -> None:
    """
    Sauvegarde les résultats du niveau 5 dans un fichier JSON.
    
    Args:
        fichier_output: Chemin vers le fichier JSON de sortie
        resultats: Résultats à sauvegarder
    """
    with open(fichier_output, 'w', encoding='utf-8') as f:
        json.dump(resultats, f, indent=2, ensure_ascii=False)

def initialiser_capteurs(donnees: Dict, points_data: Dict[int, PointCollecte]) -> Dict[int, CapteurIoT]:
    """
    Initialise les capteurs IoT pour les points de collecte.
    
    Args:
        donnees: Données JSON
        points_data: Dictionnaire des points de collecte
        
    Returns:
        Dict[int, CapteurIoT]: Capteurs initialisés
    """
    capteurs = {}
    
    # Récupérer la configuration des capteurs
    config_capteurs = donnees.get("capteurs_iot", [])
    
    for point_id in points_data.keys():
        if point_id == 0:  # Ignorer le dépôt
            continue
            
        # Chercher la configuration spécifique
        config = next((c for c in config_capteurs if c.get("point_id") == point_id), None)
        
        if config:
            capteur = CapteurIoT(
                point_id=point_id,
                taux_remplissage=random.uniform(10.0, 40.0)  # Niveau initial aléatoire
            )
            capteur.precision = config.get("precision", 95.0)
            capteur.seuil_alerte = config.get("seuils", {}).get("avertissement", 70.0)
            capteur.seuil_urgence = config.get("seuils", {}).get("urgence", 90.0)
        else:
            # Configuration par défaut
            capteur = CapteurIoT(
                point_id=point_id,
                taux_remplissage=random.uniform(10.0, 40.0)
            )
        
        capteurs[point_id] = capteur
    
    return capteurs

def construire_graphe_et_points(donnees: Dict) -> tuple:
    """
    Construit le graphe routier et les points de collecte.
    
    Args:
        donnees: Données JSON
        
    Returns:
        tuple: (graphe, points_data)
    """
    graphe = GrapheRoutier()
    points_data = {}
    
    # Ajouter le dépôt
    depot_data = donnees.get("depot", {"id": 0, "x": 0.0, "y": 0.0, "nom": "Dépôt"})
    depot = PointCollecte(depot_data["id"], depot_data["x"], depot_data["y"], depot_data.get("nom", "Dépôt"))
    points_data[0] = depot
    graphe.ajouter_sommet(depot)
    
    # Ajouter les points de collecte
    for point_data in donnees.get("points_collecte", []):
        point = PointCollecte(
            point_data["id"],
            point_data["x"],
            point_data["y"],
            point_data.get("nom", f"Point {point_data['id']}")
        )
        points_data[point.id] = point
        graphe.ajouter_sommet(point)
    
    # Créer les arêtes (graphe complet)
    point_ids = list(points_data.keys())
    for i in range(len(point_ids)):
        for j in range(i + 1, len(point_ids)):
            graphe.ajouter_arete(point_ids[i], point_ids[j])
    
    return graphe, points_data

def construire_camions(nombre_camions: int = 3) -> List[Camion]:
    """
    Construit la flotte de camions.
    
    Args:
        nombre_camions: Nombre de camions à créer
        
    Returns:
        List[Camion]: Liste des camions
    """
    camions = []
    for i in range(1, nombre_camions + 1):
        camion = Camion(
            id_camion=i,
            capacite=5000 + i * 500,
            cout_fixe=200 + i * 50,
            zones_accessibles=[1, 2, 3, 4, 5],
            position_initiale={"x": 0, "y": 0}
        )
        camions.append(camion)
    return camions

def executer_niveau5(fichier_input: str, fichier_output: str) -> Dict:
    """
    Exécute le niveau 5 complet: simulation dynamique multi-critères.
    
    Args:
        fichier_input: Chemin vers le fichier JSON d'entrée
        fichier_output: Chemin vers le fichier JSON de sortie
        
    Returns:
        Dict: Résultats complets
    """
    print(f"Chargement des données depuis {fichier_input}...")
    donnees = charger_donnees_niveau5(fichier_input)
    
    # Configuration de la simulation
    config_sim = donnees.get("simulation", {})
    duree_jours = config_sim.get("duree_jours", 1)
    pas_temps = config_sim.get("pas_temps_minutes", 30)
    heure_debut = config_sim.get("heure_debut", "06:00")
    heure_fin = config_sim.get("heure_fin", "20:00")
    generer_evenements = config_sim.get("generer_evenements", True)
    
    print(f"Configuration: {duree_jours} jour(s), pas de {pas_temps} min")
    
    # Construire le graphe et les points
    print("Construction du graphe routier...")
    graphe, points_data = construire_graphe_et_points(donnees)
    print(f"  - {len(points_data)} points créés")
    
    # Initialiser les capteurs IoT
    print("Initialisation des capteurs IoT...")
    capteurs = initialiser_capteurs(donnees, points_data)
    print(f"  - {len(capteurs)} capteurs initialisés")
    
    # Construire les camions
    nombre_camions = donnees.get("configuration_vrp", {}).get("nombre_camions", 3)
    camions = construire_camions(nombre_camions)
    print(f"  - {len(camions)} camions créés")
    
    # Créer l'optimiseur VRP
    optimiseur_vrp = OptimiseurVRP(graphe, camions, points_data)
    
    # Créer le simulateur temps réel
    simulateur = SimulateurTempsReel(optimiseur_vrp, capteurs, heure_debut)
    
    # Créer le dashboard
    dashboard = DashboardTempsReel(simulateur)
    
    # Exécuter la simulation pour chaque jour
    resultats_simulation = {}
    
    for jour in range(1, duree_jours + 1):
        print(f"\n--- Jour {jour}/{duree_jours} ---")
        
        # Simuler la journée
        resultats_jour = simulateur.simuler_journee(heure_fin, pas_temps)
        resultats_simulation[f"jour_{jour}"] = {
            "tournees_executees": resultats_jour["tournees_total"],
            "distance_totale": round(resultats_jour["distance_totale"], 2),
            "emissions_co2": resultats_jour["emissions_co2_total"],
            "couts_totaux": round(resultats_jour["cout_total"], 2) if "cout_total" in resultats_jour else 0.0,
            "evenements": [
                {
                    "type": e["type"],
                    "details": e["details"]
                }
                for e in simulateur.evenements[-10:]  # 10 derniers événements
            ],
            "satisfaction_moyenne": round(dashboard.metrics["satisfaction"], 1)
        }
        
        # Réinitialiser pour le jour suivant
        if jour < duree_jours:
            simulateur.heure_actuelle = datetime.strptime(heure_debut, "%H:%M") + timedelta(days=jour)
    
    # Optimisation multi-objectif
    print("\nOptimisation multi-objectif...")
    
    # Définir les fonctions objectif
    def objectif_cout(tournees):
        return sum(t.couts["total"] for t in tournees) if tournees else 0.0
    
    def objectif_co2(tournees):
        return simulateur.calculer_emissions_co2(tournees)
    
    def objectif_satisfaction(tournees):
        return dashboard._calculer_satisfaction()
    
    def objectif_equite(tournees):
        if not tournees:
            return 0.0
        charges = [t.charge_finale for t in tournees]
        if not charges or sum(charges) == 0:
            return 100.0
        moyenne = sum(charges) / len(charges)
        variance = sum((c - moyenne) ** 2 for c in charges) / len(charges)
        return 100.0 - (variance ** 0.5 / moyenne * 100 if moyenne > 0 else 0.0)
    
    objectifs = [objectif_cout, objectif_co2, objectif_satisfaction, objectif_equite]
    poids = [0.3, 0.3, 0.2, 0.2]  # Coefficients pour chaque objectif
    
    optimiseur_mo = OptimiseurMultiObjectif(objectifs, poids)
    
    # Générer une population initiale de solutions
    population = []
    points_a_visiter = [p for p in points_data.keys() if p != 0]
    
    for _ in range(20):  # 20 solutions initiales
        tournees = optimiseur_vrp.construire_solution_initiale(
            points_a_visiter, 
            strategie=random.choice(["plus_proche_voisin", "aleatoire"])
        )
        population.append(tournees)
    
    # Trouver le front de Pareto
    front_pareto = optimiseur_mo.trouver_front_pareto(population, generations=30)
    
    # Sélectionner la meilleure solution selon différentes stratégies
    solutions_selectionnees = {}
    for strategie in ["equilibre", "eco", "rapide", "equitable"]:
        solutions_selectionnees[strategie] = optimiseur_mo.selectionner_solution(strategie)
    
    # Générer les recommandations finales
    dashboard.mettre_a_jour()
    recommandations = dashboard.recommandations
    
    # Préparer les résultats
    resultats = {
        "simulation_resultats": resultats_simulation,
        "front_pareto": [
            {
                "solution_id": i + 1,
                "scores": {
                    "cout": round(scores[0], 2),
                    "co2": round(scores[1], 2),
                    "satisfaction": round(scores[2], 2),
                    "equite": round(scores[3], 2)
                },
                "dominance": "non_dominee"
            }
            for i, (_, scores) in enumerate(front_pareto[:5])  # Top 5 solutions
        ],
        "solutions_strategies": {
            strategie: {
                "scores": sol["scores"],
                "nb_tournees": len(sol["tournees"]) if sol else 0
            }
            for strategie, sol in solutions_selectionnees.items() if sol
        },
        "recommandations": recommandations[:5],  # Top 5 recommandations
        "dashboard": {
            "indicateurs_temps_reel": dashboard.get_indicateurs_temps_reel(),
            "alertes_actives": [
                {
                    "type": a.get("type"),
                    "message": a.get("message"),
                    "severite": a.get("severite")
                }
                for a in dashboard.alertes[:5]
            ]
        },
        "statistiques_globales": {
            "total_evenements": simulateur.statistiques["evenements_total"],
            "total_pannes": simulateur.statistiques["pannes"],
            "total_replannifications": simulateur.statistiques["replannifications"],
            "points_urgents_traites": simulateur.statistiques["points_urgents_traites"]
        }
    }
    
    print(f"\nSauvegarde des résultats dans {fichier_output}...")
    sauvegarder_resultats_niveau5(fichier_output, resultats)
    
    print("Terminé!")
    return resultats

def creer_exemple_input_niveau5(fichier: str):
    """Crée un fichier d'entrée d'exemple pour le niveau 5."""
    exemple = {
        "depot": {
            "id": 0,
            "x": 0.0,
            "y": 0.0,
            "nom": "Centre de traitement"
        },
        "points_collecte": [
            {"id": 1, "x": 2.0, "y": 3.0, "nom": "Conteneur A"},
            {"id": 2, "x": 5.0, "y": 4.0, "nom": "Conteneur B"},
            {"id": 3, "x": 7.0, "y": 1.0, "nom": "Conteneur C"},
            {"id": 4, "x": 3.0, "y": 6.0, "nom": "Conteneur D"},
            {"id": 5, "x": 8.0, "y": 5.0, "nom": "Conteneur E"},
            {"id": 6, "x": 1.0, "y": 7.0, "nom": "Conteneur F"},
            {"id": 7, "x": 6.0, "y": 2.0, "nom": "Conteneur G"},
            {"id": 8, "x": 4.0, "y": 8.0, "nom": "Conteneur H"},
            {"id": 9, "x": 9.0, "y": 3.0, "nom": "Conteneur I"},
            {"id": 10, "x": 2.0, "y": 1.0, "nom": "Conteneur J"}
        ],
        "simulation": {
            "duree_jours": 1,
            "pas_temps_minutes": 30,
            "heure_debut": "06:00",
            "heure_fin": "20:00",
            "generer_evenements": True
        },
        "capteurs_iot": [
            {
                "point_id": 1,
                "type": "ultrason",
                "precision": 95,
                "frequence_mise_a_jour": 5,
                "seuils": {"avertissement": 70, "urgence": 90}
            },
            {
                "point_id": 5,
                "type": "ultrason",
                "precision": 92,
                "frequence_mise_a_jour": 5,
                "seuils": {"avertissement": 75, "urgence": 95}
            }
        ],
        "configuration_vrp": {
            "nombre_camions": 3,
            "strategie_construction": "plus_proche_voisin"
        },
        "objectifs": [
            {"nom": "cout", "type": "minimiser", "poids": 0.3},
            {"nom": "co2", "type": "minimiser", "poids": 0.3},
            {"nom": "satisfaction", "type": "maximiser", "poids": 0.2},
            {"nom": "equite", "type": "maximiser", "poids": 0.2}
        ],
        "evenements_aleatoires": [
            {
                "type": "panne_camion",
                "probabilite": 0.05,
                "duree_moyenne": 120,
                "impact": "redistribution_points"
            },
            {
                "type": "trafic_intense",
                "probabilite": 0.15,
                "zone": [1, 3, 5],
                "impact": {"vitesse_reduite": 0.5}
            },
            {
                "type": "demande_speciale",
                "probabilite": 0.1,
                "exemples": ["dechets_verre", "encombrants"]
            }
        ]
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
        fichier_input = "input_niveau5.json"
        fichier_output = "output_niveau5.json"
    
    try:
        resultats = executer_niveau5(fichier_input, fichier_output)
        
        # Afficher un résumé
        print("\n" + "="*50)
        print("RÉSUMÉ - NIVEAU 5")
        print("="*50)
        
        for jour, data in resultats["simulation_resultats"].items():
            print(f"\n{jour.upper()}:")
            print(f"  - Tournées: {data['tournees_executees']}")
            print(f"  - Distance: {data['distance_totale']:.1f} km")
            print(f"  - CO2: {data['emissions_co2']:.1f} kg")
            print(f"  - Coûts: {data['couts_totaux']:.2f}")
            print(f"  - Satisfaction: {data['satisfaction_moyenne']:.1f}%")
            print(f"  - Événements: {len(data['evenements'])}")
        
        print(f"\nFront de Pareto: {len(resultats['front_pareto'])} solutions")
        
        print("\nStratégies d'optimisation:")
        for strategie, data in resultats["solutions_strategies"].items():
            if data:
                scores = data["scores"]
                print(f"  {strategie}: coût={scores['cout']:.0f}, "
                      f"CO2={scores['co2']:.1f}, "
                      f"satisfaction={scores['satisfaction']:.1f}%, "
                      f"équité={scores['equite']:.1f}%")
        
        print(f"\nRecommandations: {len(resultats['recommandations'])}")
        for i, rec in enumerate(resultats["recommandations"][:3], 1):
            print(f"  {i}. {rec['type']}: {rec.get('justification', '')}")
        
        print(f"\nAlertes actives: {len(resultats['dashboard']['alertes_actives'])}")
        
        print(f"\nStatistiques globales:")
        stats = resultats["statistiques_globales"]
        print(f"  - Événements totaux: {stats['total_evenements']}")
        print(f"  - Pannes: {stats['total_pannes']}")
        print(f"  - Replannifications: {stats['total_replannifications']}")
        print(f"  - Points urgents traités: {stats['points_urgents_traites']}")
        
    except FileNotFoundError:
        print(f"Erreur: Le fichier {fichier_input} n'existe pas.")
        print("Création d'un fichier d'exemple...")
        creer_exemple_input_niveau5(fichier_input)
        print(f"Veuillez relancer le programme: python main_niveau5.py {fichier_input} {fichier_output}")
    except Exception as e:
        print(f"Erreur: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
