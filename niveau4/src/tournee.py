from typing import List, Dict, Optional
from datetime import datetime, timedelta
from point_collecte import PointCollecte
from graphe_routier import GrapheRoutier
from camion import Camion

class Tournee:
    """
    Représente une tournée de collecte pour un camion.
    """
    
    def __init__(self, camion_id: int, points: List[int] = None, 
                 heure_depart: str = "08:00", camion: Camion = None):
        """
        Initialise une tournée.
        
        Args:
            camion_id: ID du camion assigné
            points: Liste ordonnée des IDs de points à visiter
            heure_depart: Heure de départ au format "HH:MM"
            camion: Objet Camion (optionnel)
        """
        self.camion_id = camion_id
        self.points = points or []  # Liste ordonnée d'IDs
        self.heure_depart = heure_depart
        self.heure_retour = None
        self.camion = camion
        self.distance_totale = 0.0
        self.duree_totale = 0.0
        self.charge_finale = 0
        self.couts = {"carburant": 0.0, "maintenance": 0.0, "total": 0.0}
        self.faisable = True
        self.raison_infaisabilite = ""
    
    def ajouter_point(self, point_id: int, position: int = -1, 
                      points_data: Dict[int, PointCollecte] = None,
                      capacite_max: int = None) -> bool:
        """
        Ajoute un point à la tournée avec vérification de capacité.
        
        Args:
            point_id: ID du point à ajouter
            position: Position d'insertion (-1 pour ajouter à la fin)
            points_data: Dictionnaire des points de collecte
            capacite_max: Capacité maximale du camion
            
        Returns:
            bool: True si l'ajout a réussi, False sinon
        """
        # Vérifier si le point existe
        if points_data and point_id not in points_data:
            self.faisable = False
            self.raison_infaisabilite = f"Point {point_id} inexistant"
            return False
        
        # Vérifier la capacité si les données sont disponibles
        if points_data and capacite_max:
            point = points_data[point_id]
            volume_point = getattr(point, 'volume', 100)  # Volume par défaut: 100L
            
            # Calculer la charge actuelle
            charge_actuelle = self._calculer_charge(points_data)
            
            if charge_actuelle + volume_point > capacite_max:
                self.faisable = False
                self.raison_infaisabilite = f"Capacité dépassée: {charge_actuelle + volume_point} > {capacite_max}"
                return False
        
        # Ajouter le point
        if position == -1 or position >= len(self.points):
            self.points.append(point_id)
        else:
            self.points.insert(position, point_id)
        
        return True
    
    def _calculer_charge(self, points_data: Dict[int, PointCollecte]) -> int:
        """
        Calcule la charge totale de la tournée.
        
        Args:
            points_data: Dictionnaire des points de collecte
            
        Returns:
            int: Charge totale
        """
        charge = 0
        for point_id in self.points:
            if point_id in points_data:
                point = points_data[point_id]
                charge += getattr(point, 'volume', 100)
        return charge
    
    def calculer_distance(self, graphe: GrapheRoutier) -> float:
        """
        Calcule la distance totale de la tournée.
        
        Args:
            graphe: Graphe routier avec les distances
            
        Returns:
            float: Distance totale
        """
        if not self.points:
            return 0.0
        
        distance = 0.0
        
        # Distance dépôt -> premier point
        if 0 in graphe.sommets and self.points[0] in graphe.sommets:
            dist, _ = graphe.plus_court_chemin(0, self.points[0])
            if dist != float('inf'):
                distance += dist
        
        # Distances entre points consécutifs
        for i in range(len(self.points) - 1):
            if self.points[i] in graphe.sommets and self.points[i+1] in graphe.sommets:
                dist, _ = graphe.plus_court_chemin(self.points[i], self.points[i+1])
                if dist != float('inf'):
                    distance += dist
        
        # Distance dernier point -> dépôt
        if self.points[-1] in graphe.sommets and 0 in graphe.sommets:
            dist, _ = graphe.plus_court_chemin(self.points[-1], 0)
            if dist != float('inf'):
                distance += dist
        
        self.distance_totale = distance
        return distance
    
    def calculer_duree(self, temps_service: Dict[int, float] = None,
                       vitesse_moyenne: float = 30.0) -> float:
        """
        Calcule la durée estimée avec temps de service.
        
        Args:
            temps_service: Dictionnaire {point_id: temps_service_minutes}
            vitesse_moyenne: Vitesse moyenne en km/h
            
        Returns:
            float: Durée totale en minutes
        """
        if not self.points:
            return 0.0
        
        # Temps de conduite (distance / vitesse * 60 pour avoir des minutes)
        temps_conduite = (self.distance_totale / vitesse_moyenne) * 60
        
        # Temps de service aux points
        temps_service_total = 0.0
        if temps_service:
            for point_id in self.points:
                temps_service_total += temps_service.get(point_id, 5)  # 5 min par défaut
        else:
            temps_service_total = len(self.points) * 5  # 5 min par point par défaut
        
        self.duree_totale = temps_conduite + temps_service_total
        
        # Calculer l'heure de retour
        if self.heure_depart:
            depart_dt = datetime.strptime(self.heure_depart, "%H:%M")
            retour_dt = depart_dt + timedelta(minutes=self.duree_totale)
            self.heure_retour = retour_dt.strftime("%H:%M")
        
        return self.duree_totale
    
    def verifier_faisabilite(self, contraintes: Dict) -> bool:
        """
        Vérifie toutes les contraintes opérationnelles.
        
        Args:
            contraintes: Dictionnaire des contraintes
                - capacite_max: Capacité maximale du camion
                - duree_max: Durée maximale de la tournée (minutes)
                - fenetres_temporelles: {point_id: (debut, fin)}
                - points_data: {point_id: PointCollecte}
                
        Returns:
            bool: True si la tournée est faisable
        """
        self.faisable = True
        self.raison_infaisabilite = ""
        
        # Vérifier la capacité
        if "capacite_max" in contraintes and "points_data" in contraintes:
            charge = self._calculer_charge(contraintes["points_data"])
            if charge > contraintes["capacite_max"]:
                self.faisable = False
                self.raison_infaisabilite = f"Capacité dépassée: {charge} > {contraintes['capacite_max']}"
                return False
        
        # Vérifier la durée maximale
        if "duree_max" in contraintes:
            if self.duree_totale > contraintes["duree_max"]:
                self.faisable = False
                self.raison_infaisabilite = f"Durée dépassée: {self.duree_totale} > {contraintes['duree_max']}"
                return False
        
        # Vérifier les fenêtres temporelles
        if "fenetres_temporelles" in contraintes and self.heure_depart:
            heure_actuelle = datetime.strptime(self.heure_depart, "%H:%M")
            
            for point_id in self.points:
                if point_id in contraintes["fenetres_temporelles"]:
                    fenetre = contraintes["fenetres_temporelles"][point_id]
                    debut_fenetre = datetime.strptime(fenetre["debut"], "%H:%M")
                    fin_fenetre = datetime.strptime(fenetre["fin"], "%H:%M")
                    
                    # Estimer l'heure d'arrivée au point
                    # (simplification: on suppose 15 min par point précédent)
                    heure_arrivee = heure_actuelle + timedelta(minutes=15 * self.points.index(point_id))
                    
                    if heure_arrivee < debut_fenetre or heure_arrivee > fin_fenetre:
                        self.faisable = False
                        self.raison_infaisabilite = f"Fenêtre temporelle non respectée pour point {point_id}"
                        return False
        
        return True
    
    def calculer_couts(self, cout_km: float = 0.75, 
                       cout_heure: float = 25.0,
                       cout_fixe: float = 50.0) -> Dict[str, float]:
        """
        Calcule les coûts de la tournée.
        
        Args:
            cout_km: Coût au kilomètre (carburant + maintenance)
            cout_heure: Coût horaire (conducteur)
            cout_fixe: Coût fixe par tournée
            
        Returns:
            Dict[str, float]: Coûts détaillés
        """
        cout_carburant = self.distance_totale * cout_km * 0.6  # 60% pour carburant
        cout_maintenance = self.distance_totale * cout_km * 0.4  # 40% pour maintenance
        cout_conducteur = (self.duree_totale / 60) * cout_heure
        
        self.couts = {
            "carburant": round(cout_carburant, 2),
            "maintenance": round(cout_maintenance, 2),
            "conducteur": round(cout_conducteur, 2),
            "fixe": cout_fixe,
            "total": round(cout_carburant + cout_maintenance + cout_conducteur + cout_fixe, 2)
        }
        
        return self.couts
    
    def copier(self) -> 'Tournee':
        """
        Crée une copie de la tournée.
        
        Returns:
            Tournee: Copie de la tournée
        """
        nouvelle = Tournee(
            self.camion_id,
            self.points.copy(),
            self.heure_depart,
            self.camion
        )
        nouvelle.distance_totale = self.distance_totale
        nouvelle.duree_totale = self.duree_totale
        nouvelle.charge_finale = self.charge_finale
        nouvelle.couts = self.couts.copy()
        nouvelle.heure_retour = self.heure_retour
        return nouvelle
    
    def __repr__(self):
        return (f"Tournee(camion={self.camion_id}, points={self.points}, "
                f"distance={self.distance_totale:.2f}km, duree={self.duree_totale:.0f}min)")
    
    def to_dict(self) -> Dict:
        """
        Convertit la tournée en dictionnaire pour la sérialisation JSON.
        
        Returns:
            Dict: Représentation de la tournée
        """
        return {
            "camion_id": self.camion_id,
            "points_ordre": [0] + self.points + [0],  # Ajouter dépôt au début et à la fin
            "distance_totale": round(self.distance_totale, 2),
            "duree_estimee": round(self.duree_totale, 0),
            "charge_finale": self.charge_finale,
            "heure_depart": self.heure_depart,
            "heure_retour_estimee": self.heure_retour,
            "couts": self.couts,
            "faisable": self.faisable,
            "raison_infaisabilite": self.raison_infaisabilite if not self.faisable else ""
        }
