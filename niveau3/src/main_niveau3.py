import json
import sys
from typing import List, Dict
from datetime import datetime, timedelta
from creneau_horaire import CreneauHoraire
from contrainte_temporelle import ContrainteTemporelle
from planificateur_triparti import PlanificateurTriparti
from affectateur_biparti import AffectateurBiparti
from camion import Camion
from zone import Zone

def charger_donnees_niveau3(fichier_input: str) -> Dict:
    """
    Charge les données du niveau 3 depuis un fichier JSON.
    
    Args:
        fichier_input: Chemin vers le fichier JSON d'entrée
        
    Returns:
        Dict: Données chargées (créneaux, contraintes temporelles, horizon)
    """
    with open(fichier_input, 'r', encoding='utf-8') as f:
        return json.load(f)

def sauvegarder_resultats_niveau3(fichier_output: str, resultats: Dict) -> None:
    """
    Sauvegarde les résultats du niveau 3 dans un fichier JSON.
    
    Args:
        fichier_output: Chemin vers le fichier JSON de sortie
        resultats: Résultats à sauvegarder
    """
    with open(fichier_output, 'w', encoding='utf-8') as f:
        json.dump(resultats, f, indent=2, ensure_ascii=False)

def construire_creneaux(donnees: Dict) -> List[CreneauHoraire]:
    """
    Construit les objets CreneauHoraire à partir des données JSON.
    
    Args:
        donnees: Données JSON chargées
        
    Returns:
        List[CreneauHoraire]: Liste des créneaux horaires
    """
    creneaux = []
    for creneau_data in donnees.get("creneaux", []):
        creneau = CreneauHoraire.from_dict(creneau_data)
        creneaux.append(creneau)
    return creneaux

def construire_contraintes(donnees: Dict) -> ContrainteTemporelle:
    """
    Construit les contraintes temporelles à partir des données JSON.
    
    Args:
        donnees: Données JSON chargées
        
    Returns:
        ContrainteTemporelle: Contraintes temporelles
    """
    contraintes_data = donnees.get("contraintes_temporelles", {})
    return ContrainteTemporelle.from_dict(contraintes_data)

def executer_niveau3(fichier_input: str, fichier_output: str, 
                     camions: List[Camion] = None, zones: List[Zone] = None) -> Dict:
    """
    Exécute le niveau 3 complet: charge, planifie et sauvegarde.
    
    Args:
        fichier_input: Chemin vers le fichier JSON d'entrée
        fichier_output: Chemin vers le fichier JSON de sortie
        camions: Liste des camions (si None, utilise des camions par défaut)
        zones: Liste des zones (si None, utilise des zones par défaut)
        
    Returns:
        Dict: Résultats complets
    """
    print(f"Chargement des données depuis {fichier_input}...")
    donnees = charger_donnees_niveau3(fichier_input)
    
    print("Construction des créneaux horaires...")
    creneaux = construire_creneaux(donnees)
    print(f"  - {len(creneaux)} créneaux créés")
    
    print("Construction des contraintes temporelles...")
    contraintes = construire_contraintes(donnees)
    print(f"  - {len(contraintes.fenetres_zone)} fenêtres de zone")
    print(f"  - {len(contraintes.pauses_camion)} pauses de camion")
    print(f"  - {len(contraintes.zones_interdites_nuit)} zones interdites la nuit")
    
    # Utiliser des camions et zones par défaut si non fournis
    if camions is None:
        camions = [
            Camion(1, 5000, 200, [1, 2, 3], {"x": 0, "y": 0}),
            Camion(2, 6000, 250, [2, 3, 4], {"x": 10, "y": 0}),
            Camion(3, 4000, 180, [1, 4, 5], {"x": 5, "y": 10}),
        ]
    
    if zones is None:
        zones = [
            Zone(1, [1, 2, 3], 1200, 3.5, 4.2),
            Zone(2, [4, 5], 1500, 8.0, 3.0),
            Zone(3, [6, 7, 8], 2000, 12.0, 6.0),
            Zone(4, [9, 10], 1800, 15.0, 2.0),
            Zone(5, [11], 800, 2.0, 8.0),
        ]
    
    print(f"Utilisation de {len(camions)} camions et {len(zones)} zones")
    
    # Créer l'affectateur biparti
    contraintes_niveau2 = {
        "capacite_max_par_camion": 6000,
        "zones_incompatibles": [],
        "priorites": []
    }
    affectateur = AffectateurBiparti(camions, zones, None, contraintes_niveau2)
    
    # Créer le planificateur triparti
    planificateur = PlanificateurTriparti(affectateur, contraintes, creneaux)
    
    # Récupérer l'horizon de planification
    horizon = donnees.get("horizon_planification", {})
    date_debut = horizon.get("date_debut", "2024-01-15")
    date_fin = horizon.get("date_fin", "2024-01-21")
    
    # Calculer le nombre de jours
    debut_dt = datetime.strptime(date_debut, "%Y-%m-%d")
    fin_dt = datetime.strptime(date_fin, "%Y-%m-%d")
    nb_jours = (fin_dt - debut_dt).days + 1
    
    print(f"Génération du plan optimal sur {nb_jours} jours...")
    plan = planificateur.generer_plan_optimal(horizon_jours=nb_jours)
    
    # Compter les affectations
    total_affectations = sum(len(affectations) for affectations in plan.values())
    print(f"  - {total_affectations} affectations générées")
    
    print("Évaluation du plan...")
    indicateurs = planificateur.evaluer_plan(plan)
    
    print("Génération des résultats...")
    resultats = planificateur.generer_resultats()
    
    print(f"Sauvegarde des résultats dans {fichier_output}...")
    sauvegarder_resultats_niveau3(fichier_output, resultats)
    
    print("Terminé!")
    return resultats

def creer_exemple_input_niveau3(fichier: str):
    """Crée un fichier d'entrée d'exemple pour le niveau 3."""
    exemple = {
        "creneaux": [
            {
                "id": 1,
                "debut": "08:00",
                "fin": "10:00",
                "jour": "lundi",
                "niveau_congestion": 1.2,
                "zones_exclusives": []
            },
            {
                "id": 2,
                "debut": "10:00",
                "fin": "12:00",
                "jour": "lundi",
                "niveau_congestion": 1.0,
                "zones_exclusives": []
            },
            {
                "id": 3,
                "debut": "14:00",
                "fin": "16:00",
                "jour": "lundi",
                "niveau_congestion": 1.3,
                "zones_exclusives": []
            },
            {
                "id": 4,
                "debut": "08:00",
                "fin": "10:00",
                "jour": "mardi",
                "niveau_congestion": 1.1,
                "zones_exclusives": []
            },
            {
                "id": 5,
                "debut": "10:00",
                "fin": "12:00",
                "jour": "mardi",
                "niveau_congestion": 1.0,
                "zones_exclusives": []
            }
        ],
        "contraintes_temporelles": {
            "fenetres_zone": [
                {"zone_id": 1, "debut": "06:00", "fin": "18:00"},
                {"zone_id": 2, "debut": "08:00", "fin": "20:00"},
                {"zone_id": 3, "debut": "06:00", "fin": "22:00"},
                {"zone_id": 4, "debut": "08:00", "fin": "18:00"},
                {"zone_id": 5, "debut": "10:00", "fin": "16:00"}
            ],
            "pauses_obligatoires": [
                {"camion_id": 1, "debut": "12:00", "duree": 1},
                {"camion_id": 2, "debut": "12:30", "duree": 0.5}
            ],
            "zones_interdites_nuit": [1, 2]
        },
        "horizon_planification": {
            "date_debut": "2024-01-15",
            "date_fin": "2024-01-16",
            "pas_temps": 30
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
        fichier_input = "input_niveau3.json"
        fichier_output = "output_niveau3.json"
    
    try:
        resultats = executer_niveau3(fichier_input, fichier_output)
        
        # Afficher un résumé
        print("\n--- Résumé ---")
        indicateurs = resultats["indicateurs"]
        print(f"Taux d'occupation: {indicateurs['taux_occupation']}%")
        print(f"Respect des horaires: {indicateurs['respect_horaires']}%")
        print(f"Congestion moyenne: {indicateurs['congestion_moyenne']}")
        print(f"Retard moyen: {indicateurs['retard_moyen']} minutes")
        print(f"Camions utilisés: {indicateurs['nombre_camions_utilises']}")
        print(f"Affectations totales: {indicateurs['nombre_affectations']}")
        
        print("\nPlanification par jour:")
        for jour, affectations in resultats["planification_hebdomadaire"].items():
            if affectations:
                print(f"  {jour}: {len(affectations)} affectations")
                for aff in affectations:
                    print(f"    - Camion {aff['camion_id']} → Zone {aff['zone_id']} "
                          f"({aff['creneau']['debut']}-{aff['creneau']['fin']})")
        
    except FileNotFoundError:
        print(f"Erreur: Le fichier {fichier_input} n'existe pas.")
        print("Création d'un fichier d'exemple...")
        creer_exemple_input_niveau3(fichier_input)
        print(f"Veuillez relancer le programme: python main_niveau3.py {fichier_input} {fichier_output}")
    except Exception as e:
        print(f"Erreur: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
