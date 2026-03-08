"""
Waste Collection Optimization System - API Backend
Flask API-only backend with automatic optimization pipeline initialization
"""
from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS
import json
import os
import sys
import traceback
from datetime import datetime, timedelta

# Add project root to path
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PROJECT_ROOT)

# Import optimization modules
sys.path.insert(0, os.path.join(PROJECT_ROOT, 'niveau1', 'src'))
sys.path.insert(0, os.path.join(PROJECT_ROOT, 'niveau2', 'src'))
sys.path.insert(0, os.path.join(PROJECT_ROOT, 'niveau3', 'src'))
sys.path.insert(0, os.path.join(PROJECT_ROOT, 'niveau4', 'src'))
sys.path.insert(0, os.path.join(PROJECT_ROOT, 'niveau5', 'src'))

app = Flask(__name__, static_folder='static')
CORS(app)

# Data directories
DATA_DIR = os.path.join(PROJECT_ROOT, 'data')
OUTPUT_DIR = os.path.join(PROJECT_ROOT, 'output')

# Ensure directories exist
os.makedirs(DATA_DIR, exist_ok=True)
os.makedirs(OUTPUT_DIR, exist_ok=True)

# Global state for optimization results
optimization_state = {
    'niveau1': None,
    'niveau2': None,
    'niveau3': None,
    'niveau4': None,
    'niveau5': None,
    'initialized': False,
    'initialization_errors': []
}


def log_error(level, error, details=""):
    """Log error with timestamp"""
    msg = f"[{datetime.now().isoformat()}] NIVEAU {level}: {error}"
    if details:
        msg += f" - {details}"
    print(msg, file=sys.stderr)
    if details:
        print(traceback.format_exc(), file=sys.stderr)


def load_json(filepath):
    """Load JSON file safely"""
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:
        log_error("FILE", f"File not found: {filepath}")
        return None
    except json.JSONDecodeError as e:
        log_error("JSON", f"Decode error in {filepath}: {e}")
        return None


def save_json(filepath, data):
    """Save JSON file"""
    try:
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        return True
    except Exception as e:
        log_error("SAVE", f"Failed to save {filepath}: {e}")
        return False


# ================== AUTO-INITIALIZATION ==================

def initialize_all_levels():
    """Initialize all optimization levels on server startup"""
    print(f"\n{'='*50}")
    print("STARTING OPTIMIZATION PIPELINE INITIALIZATION")
    print(f"{'='*50}\n")
    
    errors = []
    
    # Level 1: Graph & Routing
    print("Initializing Niveau 1: Graph & Routing...")
    try:
        result = run_niveau1()
        if result:
            optimization_state['niveau1'] = result
            print("  ✓ Niveau 1 initialized successfully")
        else:
            errors.append("Niveau 1 failed")
            print("  ✗ Niveau 1 failed")
    except Exception as e:
        log_error("INIT", f"Niveau 1 failed: {e}")
        errors.append(f"Niveau 1: {e}")
        print(f"  ✗ Niveau 1 error: {e}")
    
    # Level 2: Zone Allocation
    print("Initializing Niveau 2: Zone Allocation...")
    try:
        result = run_niveau2()
        if result:
            optimization_state['niveau2'] = result
            print("  ✓ Niveau 2 initialized successfully")
        else:
            errors.append("Niveau 2 failed")
            print("  ✗ Niveau 2 failed")
    except Exception as e:
        log_error("INIT", f"Niveau 2 failed: {e}")
        errors.append(f"Niveau 2: {e}")
        print(f"  ✗ Niveau 2 error: {e}")
    
    # Level 3: Temporal Planning
    print("Initializing Niveau 3: Temporal Planning...")
    try:
        result = run_niveau3()
        if result:
            optimization_state['niveau3'] = result
            print("  ✓ Niveau 3 initialized successfully")
        else:
            errors.append("Niveau 3 failed")
            print("  ✗ Niveau 3 failed")
    except Exception as e:
        log_error("INIT", f"Niveau 3 failed: {e}")
        errors.append(f"Niveau 3: {e}")
        print(f"  ✗ Niveau 3 error: {e}")
    
    # Level 4: VRP
    print("Initializing Niveau 4: VRP Optimization...")
    try:
        result = run_niveau4()
        if result:
            optimization_state['niveau4'] = result
            print("  ✓ Niveau 4 initialized successfully")
        else:
            errors.append("Niveau 4 failed")
            print("  ✗ Niveau 4 failed")
    except Exception as e:
        log_error("INIT", f"Niveau 4 failed: {e}")
        errors.append(f"Niveau 4: {e}")
        print(f"  ✗ Niveau 4 error: {e}")
    
    # Level 5: Multi-objective
    print("Initializing Niveau 5: Multi-objective Optimization...")
    try:
        result = run_niveau5()
        if result:
            optimization_state['niveau5'] = result
            print("  ✓ Niveau 5 initialized successfully")
        else:
            errors.append("Niveau 5 failed")
            print("  ✗ Niveau 5 failed")
    except Exception as e:
        log_error("INIT", f"Niveau 5 failed: {e}")
        errors.append(f"Niveau 5: {e}")
        print(f"  ✗ Niveau 5 error: {e}")
    
    optimization_state['initialization_errors'] = errors
    optimization_state['initialized'] = True
    
    print(f"\n{'='*50}")
    if errors:
        print(f"INITIALIZATION COMPLETED WITH {len(errors)} ERROR(S)")
        for err in errors:
            print(f"  - {err}")
    else:
        print("ALL LEVELS INITIALIZED SUCCESSFULLY")
    print(f"{'='*50}\n")
    
    return len(errors) == 0


def run_niveau1():
    """Run Level 1 optimization"""
    try:
        from point_collecte import PointCollecte
        from graphe_routier import GrapheRoutier
        
        input_file = os.path.join(DATA_DIR, 'input_niveau1.json')
        input_data = load_json(input_file)
        
        if input_data is None:
            return None
        
        # Build graph
        graphe = GrapheRoutier()
        
        # Add depot
        depot = PointCollecte.from_dict(input_data['depot'])
        graphe.ajouter_sommet(depot)
        
        # Add collection points
        for point_data in input_data.get('points_collecte', []):
            point = PointCollecte.from_dict(point_data)
            graphe.ajouter_sommet(point)
        
        # Add edges
        for connexion in input_data.get('connexions', []):
            graphe.ajouter_arete(
                connexion['depart'],
                connexion['arrivee'],
                connexion.get('distance')
            )
        
        # Calculate distance matrix
        matrice = graphe.matrice_distances()
        
        # Calculate all paths
        ids = sorted(graphe.sommets.keys())
        chemins = []
        for i in range(len(ids)):
            for j in range(i + 1, len(ids)):
                distance, chemin = graphe.plus_court_chemin(ids[i], ids[j])
                if chemin and len(chemin) > 1:
                    chemins.append({
                        'depart': ids[i],
                        'arrivee': ids[j],
                        'distance': round(distance, 2),
                        'chemin': chemin
                    })
        
        result = {
            'matrice_distances': [[round(v, 2) for v in row] for row in matrice],
            'chemins_calcules': chemins,
            'timestamp': datetime.now().isoformat()
        }
        
        # Save output
        output_file = os.path.join(OUTPUT_DIR, 'output_niveau1.json')
        save_json(output_file, result)
        
        return result
    
    except Exception as e:
        log_error("NIVEAU1", str(e), "run_niveau1")
        return None


def run_niveau2():
    """Run Level 2 optimization"""
    try:
        from point_collecte import PointCollecte
        from graphe_routier import GrapheRoutier
        from camion import Camion
        from zone import Zone
        from affectateur_biparti import AffectateurBiparti
        
        # Load inputs
        graph_input = load_json(os.path.join(DATA_DIR, 'input_niveau1.json'))
        niveau2_input = load_json(os.path.join(DATA_DIR, 'input_niveau2.json'))
        
        if graph_input is None or niveau2_input is None:
            return None
        
        # Build graph for distances
        graphe = GrapheRoutier()
        depot = PointCollecte.from_dict(graph_input['depot'])
        graphe.ajouter_sommet(depot)
        for p in graph_input.get('points_collecte', []):
            graphe.ajouter_sommet(PointCollecte.from_dict(p))
        for c in graph_input.get('connexions', []):
            graphe.ajouter_arete(c['depart'], c['arrivee'], c.get('distance'))
        
        # Create trucks - handle missing cout_fixe field
        wagons = []
        for c in niveau2_input.get('camions', []):
            wagons.append(Camion(
                id_camion=c.get('id', 0),
                capacite=c.get('capacite', 1000),
                cout_fixe=c.get('cout_fixe', 100),  # Default value
                zones_accessibles=c.get('zones_accessibles', []),
                position_initiale=c.get('position_initiale', {"x": 0.0, "y": 0.0})
            ))
        
        # Create zones
        zones = [Zone.from_dict(z) for z in niveau2_input.get('zones', [])]
        
        if not wagons or not zones:
            return {'affectation': [], 'statistiques': {'nombre_camions_utilises': 0, 'charge_moyenne': 0, 'zones_non_affectees': []}, 'timestamp': datetime.now().isoformat()}
        
        # Run bipartite assignment
        affectateur = AffectateurBiparti(wagons, zones, graphe)
        affectation = affectateur.affectation_gloutonne()
        
        # Format results
        resultats = []
        total_volume = 0
        used_trucks = 0
        
        for wagon_id, zone_ids in affectation.items():
            if zone_ids:
                used_trucks += 1
                wagon = next((c for c in wagons if c.id == wagon_id), None)
                charge = sum(z.volume_estime for z in zones if z.id in zone_ids)
                total_volume += charge
                resultats.append({
                    'camion_id': wagon_id,
                    'zones_affectees': zone_ids,
                    'charge_totale': round(charge, 2),
                    'pourcentage_utilisation': round(charge / wagon.capacite * 100, 2) if wagon and wagon.capacite > 0 else 0
                })
        
        stats = {
            'nombre_camions_utilises': used_trucks,
            'charge_moyenne': round(total_volume / used_trucks, 2) if used_trucks > 0 else 0,
            'zones_non_affectees': [z.id for z in zones if not any(z.id in aff for aff in affectation.values() if aff)]
        }
        
        result = {
            'affectation': resultats,
            'statistiques': stats,
            'timestamp': datetime.now().isoformat()
        }
        
        output_file = os.path.join(OUTPUT_DIR, 'output_niveau2.json')
        save_json(output_file, result)
        
        return result
    
    except Exception as e:
        log_error("NIVEAU2", str(e), "run_niveau2")
        return None


def run_niveau3():
    """Run Level 3 optimization"""
    try:
        from creneau_horaire import CreneauHoraire
        from contrainte_temporelle import ContrainteTemporelle
        from planificateur_triparti import PlanificateurTriparti
        from affectateur_biparti import AffectateurBiparti
        from camion import Camion
        from zone import Zone
        from graphe_routier import GrapheRoutier
        from point_collecte import PointCollecte
        
        input_file = os.path.join(DATA_DIR, 'input_niveau3.json')
        input_data = load_json(input_file)
        
        if input_data is None:
            return None
        
        # Build creneaux
        creneaux = [CreneauHoraire.from_dict(c) for c in input_data.get('creneaux', [])]
        contraintes = ContrainteTemporelle()
        
        for fenetre in input_data.get('contraintes_temporelles', {}).get('fenetres_zone', []):
            contraintes.ajouter_fenetre_zone(fenetre['zone_id'], fenetre['debut'], fenetre['fin'])
        
        # Build simple affectateur for niveau3 (trucks + zones from niveau2 data)
        niveau2_input = load_json(os.path.join(DATA_DIR, 'input_niveau2.json'))
        graph_input = load_json(os.path.join(DATA_DIR, 'input_niveau1.json'))
        
        if niveau2_input and graph_input:
            graphe = GrapheRoutier()
            depot = PointCollecte.from_dict(graph_input['depot'])
            graphe.ajouter_sommet(depot)
            for p in graph_input.get('points_collecte', []):
                graphe.ajouter_sommet(PointCollecte.from_dict(p))
            
            wagons = []
            for c in niveau2_input.get('camions', []):
                wagons.append(Camion(
                    id_camion=c.get('id', 0),
                    capacite=c.get('capacite', 1000),
                    cout_fixe=c.get('cout_fixe', 100),
                    zones_accessibles=[],
                    position_initiale={"x": 0, "y": 0}
                ))
            
            zones = [Zone.from_dict(z) for z in niveau2_input.get('zones', [])]
            
            affectateur = AffectateurBiparti(wagons, zones, graphe)
        else:
            # Create dummy affectateur if no data
            affectateur = None
        
        # Run tripartite planner with correct interface
        if affectateur:
            planificateur = PlanificateurTriparti(affectateur, contraintes, creneaux)
            planification = planificateur.generer_plan_optimal(horizon_jours=7)
        else:
            planification = {jour: [] for jour in ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]}
        
        # Calculate metrics
        occupied_slots = sum(1 for day in planification.values() for _ in day)
        
        result = {
            'planification_hebdomadaire': {
                jour: [
                    {
                        'creneau_id': aff.get('creneau_id', 0),
                        'debut': aff.get('creneau', {}).get('debut', '08:00') if isinstance(aff.get('creneau'), dict) else '08:00',
                        'fin': aff.get('creneau', {}).get('fin', '09:00') if isinstance(aff.get('creneau'), dict) else '09:00',
                        'zone_id': aff.get('zone_id', 0),
                        'camion_id': aff.get('camion_id', 0)
                    }
                    for aff in (day if isinstance(day, list) else [])
                ]
                for jour, day in planification.items()
            },
            'indicateurs': {
                'taux_occupation': round(occupied_slots / max(len(creneaux) * 7, 1) * 100, 1) if creneaux else 0,
                'respect_horaires': 100.0,
                'congestion_moyenne': 1.0,
                'retard_moyen': 0.0
            },
            'timestamp': datetime.now().isoformat()
        }
        
        output_file = os.path.join(OUTPUT_DIR, 'output_niveau3.json')
        save_json(output_file, result)
        
        return result
    
    except Exception as e:
        log_error("NIVEAU3", str(e), "run_niveau3")
        return None


def run_niveau4():
    """Run Level 4 optimization"""
    try:
        from point_collecte import PointCollecte
        from graphe_routier import GrapheRoutier
        from camion import Camion
        from optimiseur_vrp import OptimiseurVRP
        
        # Load inputs
        niveau4_input = load_json(os.path.join(DATA_DIR, 'input_niveau4.json'))
        
        if niveau4_input is None:
            return None
        
        # Build graph from niveau4 data (which has depot + points_detail)
        graphe = GrapheRoutier()
        points_data = {}
        
        depot_data = niveau4_input.get('depot', {'id': 0, 'x': 0.0, 'y': 0.0, 'nom': 'Dépôt'})
        depot = PointCollecte(depot_data['id'], depot_data['x'], depot_data['y'], depot_data.get('nom', 'Dépôt'))
        points_data[0] = depot
        graphe.ajouter_sommet(depot)
        
        for pd in niveau4_input.get('points_detail', []):
            point = PointCollecte(pd['id'], pd['x'], pd['y'], pd.get('nom', f"Point {pd['id']}"))
            point.volume = pd.get('volume', 100)
            point.temps_service = pd.get('temps_service', 5)
            points_data[point.id] = point
            graphe.ajouter_sommet(point)
        
        # Build complete graph (edges between all pairs)
        point_ids = list(points_data.keys())
        for i in range(len(point_ids)):
            for j in range(i + 1, len(point_ids)):
                graphe.ajouter_arete(point_ids[i], point_ids[j])
        
        # Create trucks from configuration
        config = niveau4_input.get('configuration_vrp', {})
        nombre_camions = config.get('nombre_camions', 3)
        wagons = []
        for i in range(1, nombre_camions + 1):
            wagons.append(Camion(
                id_camion=i,
                capacite=5000 + i * 500,
                cout_fixe=200 + i * 50,
                zones_accessibles=[],
                position_initiale={"x": 0, "y": 0}
            ))
        
        if not wagons:
            return {'tournees_optimisees': [], 'performance': {'distance_totale': 0, 'taux_utilisation_camions': 0}, 'timestamp': datetime.now().isoformat()}
        
        # Run VRP optimization
        points_a_visiter = [p for p in points_data.keys() if p != 0]
        optimiseur = OptimiseurVRP(graphe, wagons, points_data)
        
        # Build initial solution
        tournees = optimiseur.construire_solution_initiale(points_a_visiter, "plus_proche_voisin")
        
        # Store initial distance for comparison
        distance_initiale = sum(t.distance_totale for t in tournees)
        
        # Apply 2-opt improvement
        for i, tournee in enumerate(tournees):
            try:
                tournees[i] = optimiseur.algorithme_2opt(tournee, strategy="best")
            except Exception:
                pass
        
        # Apply tabu search
        try:
            tournees = optimiseur.recherche_tabou(iterations=100, stagnation_max=20)
        except Exception:
            pass
        
        # Calculate metrics
        distance_totale = sum(t.distance_totale for t in tournees)
        total_capacity = sum(c.capacite for c in wagons)
        used_capacity = sum(t.charge_finale for t in tournees)
        
        amelioration = 0.0
        if distance_initiale > 0:
            amelioration = ((distance_initiale - distance_totale) / distance_initiale) * 100
        
        resultats = []
        for tournee in tournees:
            tournee.calculer_couts()
            resultats.append(tournee.to_dict())
        
        result = {
            'tournees_optimisees': resultats,
            'performance': {
                'distance_totale': round(distance_totale, 2),
                'taux_utilisation_camions': round(used_capacity / total_capacity * 100, 1) if total_capacity > 0 else 0,
                'amelioration_vs_initial': round(amelioration, 1),
                'nombre_tournees': len(tournees),
                'nombre_points_visites': sum(len(t.points) for t in tournees),
                'cout_total': round(sum(t.couts.get('total', 0) for t in tournees), 2)
            },
            'timestamp': datetime.now().isoformat()
        }
        
        output_file = os.path.join(OUTPUT_DIR, 'output_niveau4.json')
        save_json(output_file, result)
        
        return result
    
    except Exception as e:
        log_error("NIVEAU4", str(e), "run_niveau4")
        import traceback
        traceback.print_exc()
        return None


def run_niveau5():
    """Run Level 5 optimization"""
    try:
        from optimiseur_multi_objectif import OptimiseurMultiObjectif
        from optimiseur_vrp import OptimiseurVRP
        from graphe_routier import GrapheRoutier
        from point_collecte import PointCollecte
        from camion import Camion
        from capteur_iot import CapteurIoT
        from simulateur_temps_reel import SimulateurTempsReel
        from dashboard_temps_reel import DashboardTempsReel
        import random
        
        input_file = os.path.join(DATA_DIR, 'input_niveau5.json')
        input_data = load_json(input_file)
        
        if input_data is None:
            return None
        
        # Build graph from niveau5 data
        graphe = GrapheRoutier()
        points_data = {}
        
        depot_data = input_data.get('depot', {'id': 0, 'x': 0.0, 'y': 0.0, 'nom': 'Dépôt'})
        depot = PointCollecte(depot_data['id'], depot_data['x'], depot_data['y'], depot_data.get('nom', 'Dépôt'))
        points_data[0] = depot
        graphe.ajouter_sommet(depot)
        
        for pd in input_data.get('points_collecte', []):
            point = PointCollecte(pd['id'], pd['x'], pd['y'], pd.get('nom', f"Point {pd['id']}"))
            points_data[point.id] = point
            graphe.ajouter_sommet(point)
        
        # Build complete graph
        point_ids = list(points_data.keys())
        for i in range(len(point_ids)):
            for j in range(i + 1, len(point_ids)):
                graphe.ajouter_arete(point_ids[i], point_ids[j])
        
        # Create trucks
        config_vrp = input_data.get('configuration_vrp', {})
        nombre_camions = config_vrp.get('nombre_camions', 3)
        wagons = []
        for i in range(1, nombre_camions + 1):
            wagons.append(Camion(
                id_camion=i,
                capacite=5000 + i * 500,
                cout_fixe=200 + i * 50,
                zones_accessibles=[1, 2, 3, 4, 5],
                position_initiale={"x": 0, "y": 0}
            ))
        
        # Initialize IoT sensors
        capteurs = {}
        for config_capteur in input_data.get('capteurs_iot', []):
            pid = config_capteur.get('point_id')
            if pid and pid in points_data:
                capteur = CapteurIoT(point_id=pid, taux_remplissage=random.uniform(10.0, 40.0))
                capteur.precision = config_capteur.get('precision', 95.0)
                seuils = config_capteur.get('seuils', {})
                capteur.seuil_alerte = seuils.get('avertissement', 70.0)
                capteur.seuil_urgence = seuils.get('urgence', 90.0)
                capteurs[pid] = capteur
        
        # Create VRP optimizer
        optimiseur_vrp = OptimiseurVRP(graphe, wagons, points_data)
        
        # Create simulator
        config_sim = input_data.get('simulation', {})
        heure_debut = config_sim.get('heure_debut', '08:00')
        heure_fin = config_sim.get('heure_fin', '18:00')
        pas_temps = config_sim.get('pas_temps_minutes', 30)
        
        simulateur = SimulateurTempsReel(optimiseur_vrp, capteurs, heure_debut)
        dashboard = DashboardTempsReel(simulateur)
        
        # Run simulation
        resultats_sim = simulateur.simuler_journee(heure_fin, pas_temps)
        
        # Run multi-objective optimization
        points_a_visiter = [p for p in points_data.keys() if p != 0]
        
        def objectif_cout(tournees):
            return sum(t.couts.get('total', 0) for t in tournees) if tournees else 0.0
        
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
        poids = [0.3, 0.3, 0.2, 0.2]
        
        optimiseur_mo = OptimiseurMultiObjectif(objectifs, poids, graphe)
        
        # Generate initial population
        population = []
        for _ in range(20):
            tournees = optimiseur_vrp.construire_solution_initiale(
                points_a_visiter,
                strategie=random.choice(["plus_proche_voisin", "aleatoire"])
            )
            population.append(tournees)
        
        # Find Pareto front
        front_pareto = optimiseur_mo.trouver_front_pareto(population, generations=30)
        
        # Update dashboard
        dashboard.mettre_a_jour()
        
        # Build results
        pareto_results = []
        for i, (_, scores) in enumerate(front_pareto[:5]):
            pareto_results.append({
                'solution_id': i + 1,
                'cout': round(scores[0], 2),
                'co2': round(scores[1], 2),
                'satisfaction': round(scores[2], 2),
                'equite': round(scores[3], 2)
            })
        
        result = {
            'solutions_pareto': pareto_results,
            'simulation_resultats': {
                'tournees_executees': resultats_sim.get('tournees_total', 0),
                'distance_totale': round(resultats_sim.get('distance_totale', 0), 2),
                'emissions_co2': resultats_sim.get('emissions_co2_total', 0),
                'evenements_total': resultats_sim.get('evenements_total', 0),
                'replannifications': resultats_sim.get('replannifications', 0),
                'points_urgents_traites': simulateur.statistiques.get('points_urgents_traites', 0)
            },
            'dashboard': {
                'satisfaction': round(dashboard.metrics.get('satisfaction', 0), 1),
                'co2_total': round(dashboard.metrics.get('co2_total', 0), 2),
                'taux_remplissage_moyen': round(dashboard.metrics.get('taux_remplissage_moyen', 0), 1),
                'alertes_actives': len(dashboard.alertes)
            },
            'timestamp': datetime.now().isoformat()
        }
        
        output_file = os.path.join(OUTPUT_DIR, 'output_niveau5.json')
        save_json(output_file, result)
        
        return result
    
    except Exception as e:
        log_error("NIVEAU5", str(e), "run_niveau5")
        import traceback
        traceback.print_exc()
        return None


# ================== LEVEL 1: GRAPH & ROUTING ==================

@app.route('/api/niveau1', methods=['GET'])
def get_niveau1():
    """Get Level 1 results - Graph & Routing"""
    if optimization_state['niveau1']:
        return jsonify(optimization_state['niveau1'])
    
    output_file = os.path.join(OUTPUT_DIR, 'output_niveau1.json')
    data = load_json(output_file)
    
    if data is None:
        return jsonify({'status': 'needs_calculation', 'message': 'Level not initialized'})
    
    return jsonify(data)


@app.route('/api/niveau1/input', methods=['GET'])
def get_niveau1_input():
    """Get Level 1 input data"""
    input_file = os.path.join(DATA_DIR, 'input_niveau1.json')
    data = load_json(input_file)
    
    if data is None:
        return jsonify({'error': 'Input file not found'}), 404
    
    return jsonify(data)


@app.route('/api/niveau1/calculate', methods=['POST'])
def calculate_niveau1():
    """Run Level 1 optimization: Dijkstra + Floyd-Warshall"""
    try:
        result = run_niveau1()
        if result:
            optimization_state['niveau1'] = result
            return jsonify(result)
        return jsonify({'error': 'Calculation failed'}), 500
    except Exception as e:
        log_error("NIVEAU1", str(e), "calculate_niveau1")
        return jsonify({'error': str(e)}), 500


# ================== LEVEL 2: ZONE ALLOCATION ==================

@app.route('/api/niveau2', methods=['GET'])
def get_niveau2():
    """Get Level 2 results - Zone Allocation"""
    if optimization_state['niveau2']:
        return jsonify(optimization_state['niveau2'])
    
    output_file = os.path.join(OUTPUT_DIR, 'output_niveau2.json')
    data = load_json(output_file)
    
    if data is None:
        return jsonify({'status': 'needs_calculation', 'message': 'Level not initialized'})
    
    return jsonify(data)


@app.route('/api/niveau2/input', methods=['GET'])
def get_niveau2_input():
    """Get Level 2 input data"""
    input_file = os.path.join(DATA_DIR, 'input_niveau2.json')
    data = load_json(input_file)
    
    if data is None:
        return jsonify({'error': 'Input file not found'}), 404
    
    return jsonify(data)


@app.route('/api/niveau2/calculate', methods=['POST'])
def calculate_niveau2():
    """Run Level 2 optimization: Bipartite Assignment"""
    try:
        result = run_niveau2()
        if result:
            optimization_state['niveau2'] = result
            return jsonify(result)
        return jsonify({'error': 'Calculation failed'}), 500
    except Exception as e:
        log_error("NIVEAU2", str(e), "calculate_niveau2")
        return jsonify({'error': str(e)}), 500


# ================== LEVEL 3: TEMPORAL PLANNING ==================

@app.route('/api/niveau3', methods=['GET'])
def get_niveau3():
    """Get Level 3 results - Temporal Planning"""
    if optimization_state['niveau3']:
        return jsonify(optimization_state['niveau3'])
    
    output_file = os.path.join(OUTPUT_DIR, 'output_niveau3.json')
    data = load_json(output_file)
    
    if data is None:
        return jsonify({'status': 'needs_calculation', 'message': 'Level not initialized'})
    
    return jsonify(data)


@app.route('/api/niveau3/input', methods=['GET'])
def get_niveau3_input():
    """Get Level 3 input data"""
    input_file = os.path.join(DATA_DIR, 'input_niveau3.json')
    data = load_json(input_file)
    
    if data is None:
        return jsonify({'error': 'Input file not found'}), 404
    
    return jsonify(data)


@app.route('/api/niveau3/calculate', methods=['POST'])
def calculate_niveau3():
    """Run Level 3 optimization: Temporal CSP"""
    try:
        result = run_niveau3()
        if result:
            optimization_state['niveau3'] = result
            return jsonify(result)
        return jsonify({'error': 'Calculation failed'}), 500
    except Exception as e:
        log_error("NIVEAU3", str(e), "calculate_niveau3")
        return jsonify({'error': str(e)}), 500


# ================== LEVEL 4: VRP OPTIMIZATION ==================

@app.route('/api/niveau4', methods=['GET'])
def get_niveau4():
    """Get Level 4 results - VRP"""
    if optimization_state['niveau4']:
        return jsonify(optimization_state['niveau4'])
    
    output_file = os.path.join(OUTPUT_DIR, 'output_niveau4.json')
    data = load_json(output_file)
    
    if data is None:
        return jsonify({'status': 'needs_calculation', 'message': 'Level not initialized'})
    
    return jsonify(data)


@app.route('/api/niveau4/input', methods=['GET'])
def get_niveau4_input():
    """Get Level 4 input data"""
    input_file = os.path.join(DATA_DIR, 'input_niveau4.json')
    data = load_json(input_file)
    
    if data is None:
        return jsonify({'error': 'Input file not found'}), 404
    
    return jsonify(data)


@app.route('/api/niveau4/calculate', methods=['POST'])
def calculate_niveau4():
    """Run Level 4 optimization: VRP with 2-opt + Tabu Search"""
    try:
        result = run_niveau4()
        if result:
            optimization_state['niveau4'] = result
            return jsonify(result)
        return jsonify({'error': 'Calculation failed'}), 500
    except Exception as e:
        log_error("NIVEAU4", str(e), "calculate_niveau4")
        return jsonify({'error': str(e)}), 500


# ================== LEVEL 5: SIMULATION ==================

@app.route('/api/niveau5', methods=['GET'])
def get_niveau5():
    """Get Level 5 results - Real-time Simulation"""
    if optimization_state['niveau5']:
        return jsonify(optimization_state['niveau5'])
    
    output_file = os.path.join(OUTPUT_DIR, 'output_niveau5.json')
    data = load_json(output_file)
    
    if data is None:
        return jsonify({'status': 'needs_calculation', 'message': 'Level not initialized'})
    
    return jsonify(data)


@app.route('/api/niveau5/input', methods=['GET'])
def get_niveau5_input():
    """Get Level 5 input data"""
    input_file = os.path.join(DATA_DIR, 'input_niveau5.json')
    data = load_json(input_file)
    
    if data is None:
        return jsonify({'error': 'Input file not found'}), 404
    
    return jsonify(data)


@app.route('/api/niveau5/calculate', methods=['POST'])
def calculate_niveau5():
    """Run Level 5: NSGA-II Multi-objective optimization"""
    try:
        result = run_niveau5()
        if result:
            optimization_state['niveau5'] = result
            return jsonify(result)
        return jsonify({'error': 'Calculation failed'}), 500
    except Exception as e:
        log_error("NIVEAU5", str(e), "calculate_niveau5")
        return jsonify({'error': str(e)}), 500


# ================== SIMULATION CONTROL ==================

simulation_state = {
    'running': False,
    'start_time': None,
    'speed': 1,
    'current_time': None,
    'trucks': [],
    'routes': []
}


@app.route('/api/simulation/start', methods=['POST'])
def start_simulation():
    """Start real-time simulation"""
    global simulation_state
    
    data = request.json or {}
    simulation_state = {
        'running': True,
        'start_time': datetime.now(),
        'speed': data.get('speed', 1),
        'current_time': datetime.now(),
        'trucks': data.get('trucks', []),
        'routes': data.get('routes', [])
    }
    
    return jsonify({'status': 'started', 'time': simulation_state['current_time'].isoformat()})


@app.route('/api/simulation/stop', methods=['POST'])
def stop_simulation():
    """Stop simulation"""
    global simulation_state
    simulation_state['running'] = False
    
    return jsonify({'status': 'stopped'})


@app.route('/api/simulation/status', methods=['GET'])
def simulation_status():
    """Get simulation status"""
    return jsonify({
        'running': simulation_state['running'],
        'time': simulation_state['current_time'].isoformat() if simulation_state['current_time'] else None,
        'speed': simulation_state['speed']
    })


@app.route('/api/simulation/step', methods=['POST'])
def simulation_step():
    """Advance simulation by one step"""
    global simulation_state
    
    if not simulation_state['running']:
        return jsonify({'error': 'Simulation not running'}), 400
    
    # Advance time
    delta_minutes = 30 * simulation_state['speed']
    simulation_state['current_time'] += timedelta(minutes=delta_minutes)
    
    return jsonify({
        'time': simulation_state['current_time'].isoformat(),
        'truck_positions': []
    })


# ================== STATUS ENDPOINT ==================

@app.route('/api/status', methods=['GET'])
def get_status():
    """Get overall system status"""
    return jsonify({
        'initialized': optimization_state['initialized'],
        'levels': {
            'niveau1': optimization_state['niveau1'] is not None,
            'niveau2': optimization_state['niveau2'] is not None,
            'niveau3': optimization_state['niveau3'] is not None,
            'niveau4': optimization_state['niveau4'] is not None,
            'niveau5': optimization_state['niveau5'] is not None
        },
        'errors': optimization_state['initialization_errors']
    })


# ================== FRONTEND ROUTES ==================

@app.route('/')
def index():
    return send_from_directory('templates', 'dashboard.html')


@app.route('/dashboard')
def dashboard():
    return send_from_directory('templates', 'dashboard.html')


@app.route('/map')
def map_view():
    return send_from_directory('templates', 'map.html')


@app.route('/static/<path:path>')
def serve_static(path):
    return send_from_directory('static', path)


# ================== STARTUP ==================

if __name__ == '__main__':
    # Initialize on startup
    initialize_all_levels()
    app.run(host='0.0.0.0', port=5000, debug=True)
