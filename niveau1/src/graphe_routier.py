import heapq
import math
from typing import Dict, List, Tuple, Optional
from point_collecte import PointCollecte

class GrapheRoutier:
    """
    Représente le graphe du réseau routier.
    """
    
    def __init__(self):
        """
        Initialise un graphe routier vide.
        """
        self.sommets: Dict[int, PointCollecte] = {}  # {id: PointCollecte}
        self.aretes: Dict[Tuple[int, int], float] = {}  # {(id1, id2): distance}
        self.adjacence: Dict[int, List[int]] = {}  # {id: [ids voisins]}
    
    def ajouter_sommet(self, point: PointCollecte) -> None:
        """
        Ajoute un sommet au graphe.
        
        Args:
            point: Un objet PointCollecte à ajouter
        """
        self.sommets[point.id] = point
        if point.id not in self.adjacence:
            self.adjacence[point.id] = []
    
    def ajouter_arete(self, id1: int, id2: int, distance: float = None) -> None:
        """
        Ajoute une arête entre deux sommets.
        
        Args:
            id1: Identifiant du premier sommet
            id2: Identifiant du deuxième sommet
            distance: Distance de l'arête (si None, calculée avec la distance euclidienne)
        """
        # Vérifier que les sommets existent
        if id1 not in self.sommets or id2 not in self.sommets:
            raise ValueError(f"Les sommets {id1} et/ou {id2} n'existent pas dans le graphe")
        
        # Calculer la distance si non fournie
        if distance is None:
            distance = self.sommets[id1].distance_vers(self.sommets[id2])
        
        # Ajouter l'arête (graphe non orienté, donc symétrique)
        self.aretes[(id1, id2)] = distance
        self.aretes[(id2, id1)] = distance
        
        # Mettre à jour la liste d'adjacence
        if id2 not in self.adjacence[id1]:
            self.adjacence[id1].append(id2)
        if id1 not in self.adjacence[id2]:
            self.adjacence[id2].append(id1)
    
    def plus_court_chemin(self, depart: int, arrivee: int) -> Tuple[float, List[int]]:
        """
        Calcule le plus court chemin entre deux sommets en utilisant l'algorithme de Dijkstra.
        
        Args:
            depart: Identifiant du sommet de départ
            arrivee: Identifiant du sommet d'arrivée
            
        Returns:
            Tuple[float, List[int]]: (distance, chemin) où chemin est la liste des IDs des sommets
        """
        if depart not in self.sommets or arrivee not in self.sommets:
            raise ValueError(f"Les sommets {depart} et/ou {arrivee} n'existent pas")
        
        # Initialisation
        distances = {sommet: float('inf') for sommet in self.sommets}
        distances[depart] = 0
        predecesseurs = {sommet: None for sommet in self.sommets}
        
        # File de priorité (heap)
        heap = [(0, depart)]
        
        while heap:
            dist_actuelle, sommet_actuel = heapq.heappop(heap)
            
            # Si on a atteint la destination
            if sommet_actuel == arrivee:
                break
            
            # Si on a déjà trouvé un meilleur chemin
            if dist_actuelle > distances[sommet_actuel]:
                continue
            
            # Explorer les voisins
            for voisin in self.adjacence.get(sommet_actuel, []):
                poids = self.aretes.get((sommet_actuel, voisin), float('inf'))
                nouvelle_distance = dist_actuelle + poids
                
                if nouvelle_distance < distances[voisin]:
                    distances[voisin] = nouvelle_distance
                    predecesseurs[voisin] = sommet_actuel
                    heapq.heappush(heap, (nouvelle_distance, voisin))
        
        # Reconstruire le chemin
        chemin = []
        sommet = arrivee
        while sommet is not None:
            chemin.append(sommet)
            sommet = predecesseurs[sommet]
        chemin.reverse()
        
        # Si aucun chemin n'existe
        if distances[arrivee] == float('inf'):
            return float('inf'), []
        
        return distances[arrivee], chemin
    
    def matrice_distances(self) -> List[List[float]]:
        """
        Calcule la matrice des distances entre tous les sommets.
        
        Returns:
            List[List[float]]: Matrice de distances où l'élément [i][j] 
                              représente la distance du sommet i au sommet j
        """
        ids = sorted(self.sommets.keys())
        n = len(ids)
        matrice = [[float('inf')] * n for _ in range(n)]
        
        # Initialiser la diagonale à 0
        for i in range(n):
            matrice[i][i] = 0.0
        
        # Remplir avec les arêtes directes
        id_to_index = {id_: i for i, id_ in enumerate(ids)}
        
        for (id1, id2), distance in self.aretes.items():
            i, j = id_to_index[id1], id_to_index[id2]
            matrice[i][j] = distance
        
        # Algorithme de Floyd-Warshall pour les plus courts chemins entre tous les couples
        for k in range(n):
            for i in range(n):
                for j in range(n):
                    if matrice[i][k] + matrice[k][j] < matrice[i][j]:
                        matrice[i][j] = matrice[i][k] + matrice[k][j]
        
        return matrice
    
    def __repr__(self):
        return f"GrapheRoutier(sommets={list(self.sommets.keys())}, aretes={len(self.aretes)//2})"
