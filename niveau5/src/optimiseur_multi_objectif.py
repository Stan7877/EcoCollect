import random
import copy
from typing import List, Dict, Callable, Tuple
from tournee import Tournee

class OptimiseurMultiObjectif:
    """
    Optimiseur multi-objectifs utilisant NSGA-II simplifié.
    """
    
    def __init__(self, objectifs: List[Callable], poids: List[float] = None, graphe=None):
        """
        Initialise l'optimiseur multi-objectifs.
        
        Args:
            objectifs: Liste de fonctions objectif (à minimiser ou maximiser)
            poids: Poids associés à chaque objectif (somme = 1.0)
            graphe: Graphe routier pour calculer les distances
        """
        self.objectifs = objectifs
        self.poids = poids or [1.0 / len(objectifs)] * len(objectifs)
        self.graphe = graphe
        
        # Normaliser les poids
        total_poids = sum(self.poids)
        self.poids = [p / total_poids for p in self.poids]
        
        self.solutions_pareto: List[Tuple[List[Tournee], List[float]]] = []
        self.historique_solutions = []

    
    def evaluer_solution(self, tournees: List[Tournee]) -> List[float]:
        """
        Évalue une solution sur tous les objectifs.
        
        Args:
            tournees: Liste des tournées à évaluer
            
        Returns:
            List[float]: Scores pour chaque objectif
        """
        scores = []
        for objectif in self.objectifs:
            score = objectif(tournees)
            scores.append(score)
        return scores
    
    def _domine(self, scores_a: List[float], scores_b: List[float], 
                a_minimiser: List[bool]) -> bool:
        """
        Vérifie si la solution A domine la solution B (Pareto).
        
        Args:
            scores_a: Scores de la solution A
            scores_b: Scores de la solution B
            a_minimiser: Liste indiquant si chaque objectif doit être minimisé
            
        Returns:
            bool: True si A domine B
        """
        au_moins_aussi_bon = True
        strictement_meilleur = False
        
        for i, (a, b, minimiser) in enumerate(zip(scores_a, scores_b, a_minimiser)):
            if minimiser:
                # Pour minimiser, plus petit = meilleur
                if a > b:
                    au_moins_aussi_bon = False
                    break
                elif a < b:
                    strictement_meilleur = True
            else:
                # Pour maximiser, plus grand = meilleur
                if a < b:
                    au_moins_aussi_bon = False
                    break
                elif a > b:
                    strictement_meilleur = True
        
        return au_moins_aussi_bon and strictement_meilleur
    
    def trouver_front_pareto(self, population: List[List[Tournee]], 
                             generations: int = 50,
                             a_minimiser: List[bool] = None) -> List[Tuple[List[Tournee], List[float]]]:
        """
        Trouve le front de Pareto par NSGA-II simplifié.
        
        Args:
            population: Population initiale de solutions (listes de tournées)
            generations: Nombre de générations
            a_minimiser: Liste indiquant si chaque objectif doit être minimisé
            
        Returns:
            List[Tuple[List[Tournee], List[float]]]: Solutions non dominées avec leurs scores
        """
        if a_minimiser is None:
            # Par défaut, tout minimiser sauf satisfaction (à maximiser)
            a_minimiser = [True, True, False, True]  # coût, CO2, satisfaction, équité
        
        # Évaluer la population initiale
        population_evaluee = []
        for solution in population:
            scores = self.evaluer_solution(solution)
            population_evaluee.append((solution, scores))
        
        # Algorithme évolutionnaire simplifié
        for generation in range(generations):
            # Sélection par tournoi
            parents = self._selection_tournoi(population_evaluee, a_minimiser)
            
            # Croisement et mutation
            enfants = self._croisement_mutation(parents)
            
            # Évaluer les enfants
            enfants_evalues = [(e, self.evaluer_solution(e)) for e in enfants]
            
            # Combiner parents et enfants
            combine = population_evaluee + enfants_evalues
            
            # Sélectionner les meilleurs (élitisme + non-dominance)
            population_evaluee = self._selection_elitiste(combine, len(population), a_minimiser)
        
        # Extraire le front de Pareto final
        front_pareto = []
        for solution, scores in population_evaluee:
            est_dominee = False
            for _, scores_autre in population_evaluee:
                if self._domine(scores_autre, scores, a_minimiser):
                    est_dominee = True
                    break
            
            if not est_dominee:
                front_pareto.append((solution, scores))
        
        self.solutions_pareto = front_pareto
        return front_pareto
    
    def _selection_tournoi(self, population: List[Tuple[List[Tournee], List[float]]], 
                           a_minimiser: List[bool], 
                           taille_tournoi: int = 3) -> List[List[Tournee]]:
        """
        Sélection par tournoi binaire.
        
        Args:
            population: Population évaluée
            a_minimiser: Directions d'optimisation
            taille_tournoi: Taille du tournoi
            
        Returns:
            List[List[Tournee]]: Parents sélectionnés
        """
        parents = []
        for _ in range(len(population)):
            # Sélectionner aléatoirement des candidats
            candidats = random.sample(population, min(taille_tournoi, len(population)))
            
            # Choisir le meilleur (non dominé)
            meilleur = candidats[0]
            for candidat in candidats[1:]:
                if self._domine(candidat[1], meilleur[1], a_minimiser):
                    meilleur = candidat
            
            parents.append(meilleur[0])
        
        return parents
    
    def _croisement_mutation(self, parents: List[List[Tournee]]) -> List[List[Tournee]]:
        """
        Croisement et mutation des solutions.
        
        Args:
            parents: Liste des parents
            
        Returns:
            List[List[Tournee]]: Enfants générés
        """
        enfants = []
        
        for i in range(0, len(parents) - 1, 2):
            parent1 = parents[i]
            parent2 = parents[i + 1] if i + 1 < len(parents) else parents[0]
            
            # Croisement simple: échanger des tournées entre parents
            enfant1, enfant2 = self._croiser(parent1, parent2)
            
            # Mutation: modifier légèrement une tournée
            enfant1 = self._muter(enfant1)
            enfant2 = self._muter(enfant2)
            
            enfants.extend([enfant1, enfant2])
        
        return enfants
    
    def _croiser(self, parent1: List[Tournee], parent2: List[Tournee]) -> Tuple[List[Tournee], List[Tournee]]:
        """
        Croisement entre deux parents.
        
        Args:
            parent1: Premier parent
            parent2: Deuxième parent
            
        Returns:
            Tuple[List[Tournee], List[Tournee]]: Deux enfants
        """
        # Copier les parents
        enfant1 = [t.copier() for t in parent1]
        enfant2 = [t.copier() for t in parent2]
        
        # Échanger quelques tournées
        if len(enfant1) > 1 and len(enfant2) > 1:
            idx = random.randint(0, min(len(enfant1), len(enfant2)) - 1)
            enfant1[idx], enfant2[idx] = enfant2[idx], enfant1[idx]
        
        return enfant1, enfant2
    
    def _muter(self, solution: List[Tournee]) -> List[Tournee]:
        """
        Mutation d'une solution.
        
        Args:
            solution: Solution à muter
            
        Returns:
            List[Tournee]: Solution mutée
        """
        if not solution or random.random() > 0.3:  # 30% de chance de mutation
            return solution
        
        solution_mutee = [t.copier() for t in solution]
        
        # Choisir une tournée aléatoire
        tournee = random.choice(solution_mutee)
        
        if len(tournee.points) > 3:  # Dépôt + au moins 2 points
            # Échanger deux points consécutifs (2-opt simple)
            idx = random.randint(1, len(tournee.points) - 3)
            tournee.points[idx], tournee.points[idx + 1] = tournee.points[idx + 1], tournee.points[idx]
            
            # Recalculer la distance si graphe disponible
            if self.graphe:
                tournee.calculer_distance(self.graphe)

        
        return solution_mutee
    
    def _selection_elitiste(self, population: List[Tuple[List[Tournee], List[float]]], 
                           taille: int,
                           a_minimiser: List[bool]) -> List[Tuple[List[Tournee], List[float]]]:
        """
        Sélection élitiste basée sur le rang et la distance de crowding.
        
        Args:
            population: Population combinée
            taille: Taille de la population à sélectionner
            a_minimiser: Directions d'optimisation
            
        Returns:
            List[Tuple[List[Tournee], List[float]]]: Population sélectionnée
        """
        # Trier par dominance (simplifié: utiliser la somme pondérée des scores normalisés)
        def score_agrege(item):
            scores = item[1]
            # Normaliser et combiner
            score_total = 0
            for s, p, minim in zip(scores, self.poids, a_minimiser):
                # Pour maximiser, inverser le score
                if not minim:
                    s = -s
                score_total += s * p
            return score_total
        
        # Trier et sélectionner les meilleurs
        population_triee = sorted(population, key=score_agrege)
        return population_triee[:taille]
    
    def selectionner_solution(self, strategie: str = "equilibre") -> Dict:
        """
        Sélectionne une solution selon la stratégie.
        
        Args:
            strategie: Stratégie de sélection ("equilibre", "eco", "rapide", "equitable")
            
        Returns:
            Dict: Solution sélectionnée avec métadonnées
        """
        if not self.solutions_pareto:
            return None
        
        if strategie == "equilibre":
            # Choisir la solution avec le meilleur score agrégé pondéré
            meilleure = None
            meilleur_score = float('inf')
            
            for solution, scores in self.solutions_pareto:
                # Normaliser les scores (pour satisfaction qui est à maximiser)
                scores_norm = list(scores)
                scores_norm[2] = -scores_norm[2]  # Inverser satisfaction (maximiser)
                
                score_agrege = sum(s * p for s, p in zip(scores_norm, self.poids))
                
                if score_agrege < meilleur_score:
                    meilleur_score = score_agrege
                    meilleure = (solution, scores)
        
        elif strategie == "eco":
            # Minimiser CO2 (objectif 1)
            meilleure = min(self.solutions_pareto, key=lambda x: x[1][1])
        
        elif strategie == "rapide":
            # Minimiser coût (objectif 0)
            meilleure = min(self.solutions_pareto, key=lambda x: x[1][0])
        
        elif strategie == "equitable":
            # Maximiser équité (objectif 3)
            meilleure = min(self.solutions_pareto, key=lambda x: x[1][3])
        
        else:
            # Par défaut: première solution
            meilleure = self.solutions_pareto[0]
        
        solution, scores = meilleure
        return {
            "tournees": solution,
            "scores": {
                "cout": scores[0],
                "co2": scores[1],
                "satisfaction": scores[2],
                "equite": scores[3]
            },
            "strategie": strategie,
            "dominance": "non_dominee"
        }
    
    def calculer_score_satisfaction(self, tournees: List[Tournee], 
                                    taux_remplissage_moyen: float) -> float:
        """
        Calcule un score de satisfaction citoyenne.
        
        Args:
            tournees: Liste des tournées
            taux_remplissage_moyen: Taux de remplissage moyen des conteneurs
            
        Returns:
            float: Score de satisfaction (0-100)
        """
        # Satisfaction basée sur:
        # - Fréquence de collecte (plus c'est fréquent, mieux c'est)
        # - Taux de remplissage (moins de débordement, mieux c'est)
        
        nb_points_collectes = sum(len(t.points) - 2 for t in tournees)  # -2 pour dépôt départ/arrivée
        
        # Score de base
        score_base = 70.0
        
        # Bonus pour collecte fréquente
        bonus_collecte = min(20.0, nb_points_collectes * 2.0)
        
        # Malus pour débordement
        malus_debordement = max(0.0, (taux_remplissage_moyen - 70.0) * 0.5)
        
        satisfaction = score_base + bonus_collecte - malus_debordement
        return max(0.0, min(100.0, satisfaction))
    
    def calculer_score_equite(self, tournees: List[Tournee]) -> float:
        """
        Calcule un score d'équité de charge entre les camions.
        
        Args:
            tournees: Liste des tournées
            
        Returns:
            float: Score d'équité (0-100, plus c'est faible, plus c'est équitable)
        """
        if not tournees:
            return 0.0
        
        # Calculer l'écart-type des charges
        charges = [t.charge_finale for t in tournees]
        moyenne = sum(charges) / len(charges)
        
        if moyenne == 0:
            return 100.0
        
        variance = sum((c - moyenne) ** 2 for c in charges) / len(charges)
        ecart_type = variance ** 0.5
        
        # Coefficient de variation (écart-type / moyenne)
        cv = (ecart_type / moyenne) * 100
        
        # Convertir en score (plus c'est faible, mieux c'est)
        score = max(0.0, 100.0 - cv)
        
        return score
