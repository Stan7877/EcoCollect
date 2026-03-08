import random
import copy
from typing import List, Dict, Tuple, Optional
from datetime import datetime
from tournee import Tournee
from point_collecte import PointCollecte
from graphe_routier import GrapheRoutier
from camion import Camion


class OptimiseurVRP:
    """
    Optimiseur pour le problème de tournées de véhicules (VRP).
    """
    
    def __init__(self, graphe: GrapheRoutier, camiones: List[Camion],
                 points_data: Dict[int, PointCollecte] = None):
        """
        Initialise l'optimiseur VRP.
        
        Args:
            graphe: Graphe routier avec les distances
            camiones: Liste des camions disponibles
            points_data: Dictionnaire des points de collecte
        """
        self.graphe = graphe
        self.camions = {c.id: c for c in camiones}
        self.points_data = points_data or {}
        self.tournees = []
        self.meilleure_solution = None
        self.meilleure_valeur = float('inf')
        self.historique_valeurs = []
    
    def construire_solution_initiale(self, points_a_visiter: List[int] = None,
                                     strategie: str = "plus_proche_voisin") -> List[Tournee]:
        """
        Construit une solution initiale avec une stratégie gloutonne.
        
        Args:
            points_a_visiter: Liste des points à visiter (si None, utilise tous les points)
            strategie: Stratégie de construction ("plus_proche_voisin" ou "aleatoire")
            
        Returns:
            List[Tournee]: Liste des tournées construites
        """
        if points_a_visiter is None:
            points_a_visiter = [p for p in self.points_data.keys() if p != 0]
        
        points_non_visites = set(points_a_visiter)
        tournees = []
        
        for camion_id, camion in self.camions.items():
            if not points_non_visites:
                break
            
            tournee = Tournee(camion_id, [], "08:00", camion)
            capacite_restante = camion.capacite
            point_actuel = 0
            
            while points_non_visites and capacite_restante > 0:
                meilleur_point = None
                meilleure_distance = float('inf')
                
                if strategie == "plus_proche_voisin":
                    for point_id in points_non_visites:
                        if point_id in self.graphe.sommets and point_actuel in self.graphe.sommets:
                            dist, _ = self.graphe.plus_court_chemin(point_actuel, point_id)
                            if dist < meilleure_distance:
                                volume = getattr(self.points_data.get(point_id), 'volume', 100)
                                if volume <= capacite_restante:
                                    meilleure_distance = dist
                                    meilleur_point = point_id
                
                elif strategie == "aleatoire":
                    points_possibles = [
                        p for p in points_non_visites 
                        if getattr(self.points_data.get(p), 'volume', 100) <= capacite_restante
                    ]
                    if points_possibles:
                        meilleur_point = random.choice(list(points_possibles))
                
                if meilleur_point is None:
                    break
                
                volume_point = getattr(self.points_data.get(meilleur_point), 'volume', 100)
                tournee.points.append(meilleur_point)
                capacite_restante -= volume_point
                points_non_visites.remove(meilleur_point)
                point_actuel = meilleur_point
            
            if tournee.points:
                tournee.calculer_distance(self.graphe)
                tournee.calculer_duree()
                tournee.charge_finale = tournee._calculer_charge(self.points_data)
                tournee.calculer_couts()
                tournees.append(tournee)
        
        if points_non_visites:
            print(f"Attention: {len(points_non_visites)} points non visités (capacité insuffisante)")
        
        self.tournees = tournees
        return tournees
    
    def algorithme_2opt(self, tournee: Tournee, max_iterations: int = 100,
                       strategy: str = "best") -> Tournee:
        """
        Améliore une tournée par échanges 2-opt.
        
        Args:
            tournee: Tournée à améliorer
            max_iterations: Nombre maximum d'itérations
            strategy: "first" pour first-improvement, "best" pour best-improvement
            
        Returns:
            Tournee: Tournée améliorée
        """
        if len(tournee.points) < 3:
            return tournee
        
        meilleure_tournee = tournee.copier()
        meilleure_distance = tournee.calculer_distance(self.graphe)
        
        amelioration = True
        iteration = 0
        
        while amelioration and iteration < max_iterations:
            amelioration = False
            iteration += 1
            
            if strategy == "best":
                # Best-Improvement: évaluer TOUS les échanges et prendre le meilleur
                best_swap = None
                best_swap_distance = meilleure_distance
                
                for i in range(len(tournee.points) - 1):
                    for j in range(i + 2, len(tournee.points)):
                        nouvelle_tournee = tournee.copier()
                        nouvelle_tournee.points = (
                            tournee.points[:i+1] + 
                            tournee.points[i+1:j+1][::-1] + 
                            tournee.points[j+1:]
                        )
                        nouvelle_distance = nouvelle_tournee.calculer_distance(self.graphe)
                        
                        if nouvelle_distance < best_swap_distance - 0.001:
                            best_swap = (i, j)
                            best_swap_distance = nouvelle_distance
                
                if best_swap is not None:
                    i, j = best_swap
                    nouvelle_tournee = tournee.copier()
                    nouvelle_tournee.points = (
                        tournee.points[:i+1] + 
                        tournee.points[i+1:j+1][::-1] + 
                        tournee.points[j+1:]
                    )
                    meilleure_tournee = nouvelle_tournee
                    meilleure_distance = best_swap_distance
                    amelioration = True
            else:
                # First-Improvement: s'arrêter au premier improvement trouvé
                for i in range(len(tournee.points) - 1):
                    for j in range(i + 2, len(tournee.points)):
                        nouvelle_tournee = tournee.copier()
                        nouvelle_tournee.points = (
                            tournee.points[:i+1] + 
                            tournee.points[i+1:j+1][::-1] + 
                            tournee.points[j+1:]
                        )
                        nouvelle_distance = nouvelle_tournee.calculer_distance(self.graphe)
                        
                        if nouvelle_distance < meilleure_distance - 0.01:
                            meilleure_tournee = nouvelle_tournee
                            meilleure_distance = nouvelle_distance
                            amelioration = True
                            break
                    
                    if amelioration:
                        break
        
        meilleure_tournee.calculer_distance(self.graphe)
        meilleure_tournee.calculer_duree()
        meilleure_tournee.calculer_couts()
        
        return meilleure_tournee
    
    def recherche_tabou(self, iterations: int = 100, 
                        taille_tabou: int = 10,
                        stagnation_max: int = 20) -> List[Tournee]:
        """
        Recherche Tabou pour optimisation globale.
        """
        if not self.tournees:
            return []
        
        solution_courante = [t.copier() for t in self.tournees]
        meilleure_solution = [t.copier() for t in self.tournees]
        meilleure_valeur = self._evaluer_solution(solution_courante)
        
        liste_tabou = []
        stagnation = 0
        
        for iteration in range(iterations):
            voisins = self._generer_voisins(solution_courante)
            
            meilleur_voisin = None
            meilleure_valeur_voisin = float('inf')
            
            for voisin in voisins:
                valeur = self._evaluer_solution(voisin)
                mouvement = self._identifier_mouvement(solution_courante, voisin)
                
                if mouvement not in liste_tabou or valeur < meilleure_valeur:
                    if valeur < meilleure_valeur_voisin:
                        meilleure_valeur_voisin = valeur
                        meilleur_voisin = voisin
                        meilleur_mouvement = mouvement
            
            if meilleur_voisin is None:
                break
            
            solution_courante = meilleur_voisin
            
            liste_tabou.append(meilleur_mouvement)
            if len(liste_tabou) > taille_tabou:
                liste_tabou.pop(0)
            
            if meilleure_valeur_voisin < meilleure_valeur:
                meilleure_solution = [t.copier() for t in meilleur_voisin]
                meilleure_valeur = meilleure_valeur_voisin
                stagnation = 0
            else:
                stagnation += 1
            
            if stagnation >= stagnation_max:
                print(f"Arrêt par stagnation après {iteration} itérations")
                break
            
            self.historique_valeurs.append(meilleure_valeur_voisin)
        
        self.meilleure_solution = meilleure_solution
        self.meilleure_valeur = meilleure_valeur
        self.tournees = meilleure_solution
        
        return meilleure_solution
    
    def _generer_voisins(self, solution: List[Tournee]) -> List[List[Tournee]]:
        """Génère des solutions voisines par échanges de points."""
        voisins = []
        
        for i, tournee in enumerate(solution):
            if len(tournee.points) >= 4:
                for j in range(len(tournee.points) - 1):
                    for k in range(j + 2, len(tournee.points)):
                        nouvelle_solution = [t.copier() for t in solution]
                        points = nouvelle_solution[i].points
                        
                        nouvelle_solution[i].points = (
                            points[:j+1] + points[j+1:k+1][::-1] + points[k+1:]
                        )
                        
                        nouvelle_solution[i].calculer_distance(self.graphe)
                        nouvelle_solution[i].calculer_duree()
                        
                        voisins.append(nouvelle_solution)
        
        for i, tournee1 in enumerate(solution):
            for j, tournee2 in enumerate(solution):
                if i != j and tournee1.points:
                    for k, point in enumerate(tournee1.points):
                        volume = getattr(self.points_data.get(point), 'volume', 100)
                        charge2 = tournee2._calculer_charge(self.points_data)
                        
                        if charge2 + volume <= self.camions[tournee2.camion_id].capacite:
                            nouvelle_solution = [t.copier() for t in solution]
                            
                            point_deplace = nouvelle_solution[i].points.pop(k)
                            nouvelle_solution[j].points.append(point_deplace)
                            
                            for t in [nouvelle_solution[i], nouvelle_solution[j]]:
                                t.calculer_distance(self.graphe)
                                t.calculer_duree()
                            
                            voisins.append(nouvelle_solution)
                            break
        
        if len(voisins) > 50:
            voisins = random.sample(voisins, 50)
        
        return voisins if voisins else [solution]
    
    def _identifier_mouvement(self, solution1: List[Tournee], 
                            solution2: List[Tournee]) -> Tuple:
        """Identifie le mouvement entre deux solutions."""
        for i, (t1, t2) in enumerate(zip(solution1, solution2)):
            if t1.points != t2.points:
                return (i, tuple(t1.points), tuple(t2.points))
        return (0, (), ())
    
    def _evaluer_solution(self, tournees: List[Tournee]) -> float:
        """Évalue une solution complète."""
        valeur = 0.0
        
        for tournee in tournees:
            valeur += tournee.distance_totale
            
            if tournee.duree_totale > 480:
                valeur += (tournee.duree_totale - 480) * 10
            
            capacite = self.camions[tournee.camion_id].capacite
            if tournee.charge_finale > capacite * 0.9:
                valeur += (tournee.charge_finale - capacite * 0.9) * 5
        
        if len(tournees) > 1:
            charges = [t.charge_finale for t in tournees]
            moyenne = sum(charges) / len(charges)
            variance = sum((c - moyenne) ** 2 for c in charges) / len(charges)
            ecart_type = variance ** 0.5
            valeur += ecart_type * 0.5
        
        return valeur
    
    def evaluer_solution(self, tournees: List[Tournee] = None) -> Dict:
        """Évalue une solution complète avec métriques détaillées."""
        if tournees is None:
            tournees = self.tournees
        
        if not tournees:
            return {
                "distance_totale": 0.0,
                "duree_moyenne_tournee": 0.0,
                "ecart_type_charge": 0.0,
                "taux_utilisation_camions": 0.0,
                "nombre_tournees": 0,
                "nombre_points_visites": 0,
                "cout_total": 0.0
            }
        
        distances = [t.distance_totale for t in tournees]
        durees = [t.duree_totale for t in tournees]
        charges = [t.charge_finale for t in tournees]
        couts = [t.couts.get("total", 0) for t in tournees]
        
        distance_totale = sum(distances)
        duree_moyenne = sum(durees) / len(durees)
        
        if len(charges) > 1:
            moyenne_charge = sum(charges) / len(charges)
            variance = sum((c - moyenne_charge) ** 2 for c in charges) / len(charges)
            ecart_type_charge = variance ** 0.5
        else:
            ecart_type_charge = 0.0
        
        capacites = [self.camions[t.camion_id].capacite for t in tournees]
        taux_utilisation = sum(charges) / sum(capacites) * 100 if sum(capacites) > 0 else 0
        
        points_visites = sum(len(t.points) for t in tournees)
        
        return {
            "distance_totale": round(distance_totale, 2),
            "duree_moyenne_tournee": round(duree_moyenne, 1),
            "ecart_type_charge": round(ecart_type_charge, 2),
            "taux_utilisation_camions": round(taux_utilisation, 1),
            "nombre_tournees": len(tournees),
            "nombre_points_visites": points_visites,
            "cout_total": round(sum(couts), 2)
        }
    
    def optimiser(self, points_a_visiter: List[int] = None,
                  strategie: str = "plus_proche_voisin",
                  utiliser_2opt: bool = True,
                  utiliser_tabou: bool = True,
                  strategie_2opt: str = "best") -> List[Tournee]:
        """
        Pipeline complet d'optimisation.
        
        Args:
            points_a_visiter: Points à visiter
            strategie: Stratégie de construction initiale
            utiliser_2opt: Activer l'amélioration 2-opt
            utiliser_tabou: Activer la recherche tabou
            strategie_2opt: "first" ou "best" pour 2-opt
            
        Returns:
            List[Tournee]: Solution optimisée
        """
        print("Construction de la solution initiale...")
        self.construire_solution_initiale(points_a_visiter, strategie)
        
        if utiliser_2opt:
            print(f"Amélioration par 2-opt ({strategie_2opt}-improvement)...")
            for i, tournee in enumerate(self.tournees):
                self.tournees[i] = self.algorithme_2opt(tournee, strategy=strategie_2opt)
        
        if utiliser_tabou:
            print("Recherche Tabou...")
            self.recherche_tabou(iterations=100, stagnation_max=20)
        
        print("Optimisation terminée!")
        return self.tournees
    
    def benchmark_strategies(self, points_a_visiter: List[int] = None,
                           iterations: int = 3) -> Dict:
        """
        Compare les différentes stratégies d'optimisation.
        
        Args:
            points_a_visiter: Points à visiter
            iterations: Nombre d'itérations par stratégie
            
        Returns:
            Dict: Résultats du benchmark
        """
        print("\n" + "="*60)
        print("BENCHMARK DES STRATÉGIES D'OPTIMISATION VRP")
        print("="*60)
        
        strategies = [
            ("Gloutonne (Greedy)", {"greedy": True}),
            ("2-opt First-Improvement", {"2opt_first": True}),
            ("2-opt Best-Improvement", {"2opt_best": True}),
            ("Tabou", {"tabou": True}),
            ("2-opt + Tabou (Best)", {"2opt_best": True, "tabou": True}),
        ]
        
        results = {}
        
        for strategy_name, config in strategies:
            print(f"\n--- Test: {strategy_name} ---")
            
            distances = []
            temps_execution = []
            
            for i in range(iterations):
                import time
                debut = time.time()
                
                # Reset
                self.tournees = []
                
                # Construction initiale
                self.construire_solution_initiale(points_a_visiter, "plus_proche_voisin")
                
                if config.get("greedy"):
                    pass  # Juste greedy
                elif config.get("2opt_first"):
                    for j, tournee in enumerate(self.tournees):
                        self.tournees[j] = self.algorithme_2opt(tournee, strategy="first")
                elif config.get("2opt_best"):
                    for j, tournee in enumerate(self.tournees):
                        self.tournees[j] = self.algorithme_2opt(tournee, strategy="best")
                elif config.get("tabou"):
                    self.recherche_tabou(iterations=50, stagnation_max=10)
                
                if config.get("2opt_best") and config.get("tabou"):
                    for j, tournee in enumerate(self.tournees):
                        self.tournees[j] = self.algorithme_2opt(tournee, strategy="best")
                    self.recherche_tabou(iterations=50, stagnation_max=10)
                
                fin = time.time()
                
                metrics = self.evaluer_solution()
                distances.append(metrics["distance_totale"])
                temps_execution.append(fin - debut)
            
            avg_distance = sum(distances) / len(distances)
            avg_time = sum(temps_execution) / len(temps_execution)
            
            results[strategy_name] = {
                "distance_moyenne": round(avg_distance, 2),
                "temps_moyen": round(avg_time, 3),
                "distances": distances
            }
            
            print(f"  Distance moyenne: {avg_distance:.2f} km")
            print(f"  Temps moyen: {avg_time:.3f}s")
        
        # Tableau comparatif
        print("\n" + "="*60)
        print("TABLEAU COMPARATIF")
        print("="*60)
        print(f"{'Stratégie':<30} {'Distance (km)':<15} {'Temps (s)':<12} {'Amélioration':<12}")
        print("-"*60)
        
        baseline = results["Gloutonne (Greedy)"]["distance_moyenne"]
        
        for name, data in results.items():
            improvement = ((baseline - data["distance_moyenne"]) / baseline) * 100
            print(f"{name:<30} {data['distance_moyenne']:<15.2f} {data['temps_moyen']:<12.3f} {improvement:>+.1f}%")
        
        print("="*60)
        
        return results
