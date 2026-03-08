import json
import sys
from typing import List, Dict
from camion import Camion
from zone import Zone
from affectateur_biparti import AffectateurBiparti
from graphe_routier import GrapheRoutier

def charger_donnees_niveau2(fichier_input: str) -> Dict:
    """
    Charge les données du niveau 2 depuis un fichier JSON.
    
    Args:
        fichier_input: Chemin vers le fichier JSON d'entrée
        
    Returns:
        Dict: Données chargées (camions, zones, contraintes)
    """
    with open(fichier_input, 'r', encoding='utf-8') as f:
        return json.load(f)

def sauvegarder_resultats_niveau2(fichier_output: str, resultats: Dict) -> None:
    """
    Sauvegarde les résultats du niveau 2 dans un fichier JSON.
    
    Args:
        fichier_output: Chemin vers le fichier JSON de sortie
        resultats: Résultats à sauvegarder
    """
    with open(fichier_output, 'w', encoding='utf-8') as f:
        json.dump(resultats, f, indent=2, ensure_ascii=False)

def construire_camions_zones(donnees: Dict) -> tuple:
    """
    Construit les objets Camion et Zone à partir des données JSON.
    
    Args:
        donnees: Données JSON chargées
        
    Returns:
        tuple: (liste_camions, liste_zones)
    """
    # Construire les camions
    camions = []
    for camion_data in donnees.get("camions", []):
        camion = Camion.from_dict(camion_data)
        camions.append(camion)
    
    # Construire les zones
    zones = []
    for zone_data in donnees.get("zones", []):
        zone = Zone.from_dict(zone_data)
        zones.append(zone)
    
    return camions, zones

def executer_niveau2(fichier_input: str, fichier_output: str) -> Dict:
    """
    Exécute le niveau 2 complet: charge, affecte et sauvegarde.
    
    Args:
        fichier_input: Chemin vers le fichier JSON d'entrée
        fichier_output: Chemin vers le fichier JSON de sortie
        
    Returns:
        Dict: Résultats complets
    """
    print(f"Chargement des données depuis {fichier_input}...")
    donnees = charger_donnees_niveau2(fichier_input)
    
    print("Construction des camions et zones...")
    camions, zones = construire_camions_zones(donnees)
    print(f"  - {len(camions)} camions créés")
    print(f"  - {len(zones)} zones créées")
    
    # Extraire les contraintes
    contraintes = donnees.get("contraintes", {})
    
    print("Initialisation de l'affectateur biparti...")
    # Le graphe routier est optionnel pour le niveau 2
    graphe = None
    affectateur = AffectateurBiparti(camions, zones, graphe, contraintes)
    
    print("Exécution de l'affectation gloutonne...")
    affectation = affectateur.affectation_gloutonne()
    print(f"  - {len(affectation)} camions impliqués")
    print(f"  - {len(affectateur.zones_non_affectees)} zones non affectées")
    
    print("Vérification des contraintes...")
    contraintes_respectees = affectateur.verifier_contraintes(affectation)
    if contraintes_respectees:
        print("  ✓ Toutes les contraintes sont respectées")
    else:
        print("  ✗ Certaines contraintes ne sont pas respectées")
    
    print("Équilibrage des charges...")
    affectation_equilibree = affectateur.equilibrage_charges(affectation)
    
    # Recalculer les statistiques après équilibrage
    statistiques = affectateur.get_statistiques()
    print(f"  - Charge moyenne: {statistiques['charge_moyenne']:.2f}")
    print(f"  - Écart-type: {statistiques['ecart_type_charge']:.2f}")
    
    print("Génération des résultats...")
    resultats = affectateur.generer_resultats()
    
    print(f"Sauvegarde des résultats dans {fichier_output}...")
    sauvegarder_resultats_niveau2(fichier_output, resultats)
    
    print("Terminé!")
    return resultats

def creer_exemple_input_niveau2(fichier: str):
    """Crée un fichier d'entrée d'exemple pour le niveau 2."""
    exemple = {
        "camions": [
            {
                "id": 1,
                "capacite": 5000,
                "cout_fixe": 200,
                "zones_accessibles": [1, 2, 3],
                "position_initiale": {"x": 0, "y": 0}
            },
            {
                "id": 2,
                "capacite": 6000,
                "cout_fixe": 250,
                "zones_accessibles": [2, 3, 4],
                "position_initiale": {"x": 10, "y": 0}
            },
            {
                "id": 3,
                "capacite": 4000,
                "cout_fixe": 180,
                "zones_accessibles": [1, 4, 5],
                "position_initiale": {"x": 5, "y": 10}
            }
        ],
        "zones": [
            {
                "id": 1,
                "points": [1, 2, 3],
                "volume_moyen": 1200,
                "centre": {"x": 3.5, "y": 4.2},
                "frequence_collecte": "quotidien"
            },
            {
                "id": 2,
                "points": [4, 5],
                "volume_moyen": 1500,
                "centre": {"x": 8.0, "y": 3.0},
                "frequence_collecte": "quotidien"
            },
            {
                "id": 3,
                "points": [6, 7, 8],
                "volume_moyen": 2000,
                "centre": {"x": 12.0, "y": 6.0},
                "frequence_collecte": "hebdomadaire"
            },
            {
                "id": 4,
                "points": [9, 10],
                "volume_moyen": 1800,
                "centre": {"x": 15.0, "y": 2.0},
                "frequence_collecte": "quotidien"
            },
            {
                "id": 5,
                "points": [11],
                "volume_moyen": 800,
                "centre": {"x": 2.0, "y": 8.0},
                "frequence_collecte": "quotidien"
            }
        ],
        "contraintes": {
            "capacite_max_par_camion": 6000,
            "zones_incompatibles": [[1, 2]],
            "priorites": [{"zone_id": 1, "priorite": "haute"}]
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
        fichier_input = "input_niveau2.json"
        fichier_output = "output_niveau2.json"
    
    try:
        resultats = executer_niveau2(fichier_input, fichier_output)
        
        # Afficher un résumé
        print("\n--- Résumé ---")
        print(f"Camions utilisés: {resultats['statistiques']['nombre_camions_utilises']}")
        print(f"Charge moyenne: {resultats['statistiques']['charge_moyenne']:.2f} kg")
        print(f"Écart-type: {resultats['statistiques']['ecart_type_charge']:.2f} kg")
        print(f"Coût total: {resultats['statistiques']['cout_total']:.2f}")
        
        if resultats['statistiques']['zones_non_affectees']:
            print(f"Zones non affectées: {resultats['statistiques']['zones_non_affectees']}")
        else:
            print("Toutes les zones ont été affectées ✓")
        
        print("\nDétails par camion:")
        for aff in resultats['affectation']:
            print(f"  Camion {aff['camion_id']}: "
                  f"{len(aff['zones_affectees'])} zones, "
                  f"charge={aff['charge_totale']:.1f}kg, "
                  f"utilisation={aff['pourcentage_utilisation']:.1f}%, "
                  f"coût={aff['cout_estime']:.2f}")
        
    except FileNotFoundError:
        print(f"Erreur: Le fichier {fichier_input} n'existe pas.")
        print("Création d'un fichier d'exemple...")
        creer_exemple_input_niveau2(fichier_input)
        print(f"Veuillez relancer le programme: python main_niveau2.py {fichier_input} {fichier_output}")
    except Exception as e:
        print(f"Erreur: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
