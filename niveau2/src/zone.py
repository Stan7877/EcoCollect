import math
from typing import List, Dict

class Zone:
    """
    Représente une zone de collecte.
    """
    
    def __init__(self, id_zone: int, points: List[int], volume_estime: float,
                 centre_x: float, centre_y: float, frequence_collecte: str = "quotidien"):
        """
        Initialise une zone.
        
        Args:
            id_zone: Identifiant unique de la zone
            points: Liste des IDs des points de collecte dans la zone
            volume_estime: Volume estimé de déchets (en kg)
            centre_x: Coordonnée X du centre de la zone
            centre_y: Coordonnée Y du centre de la zone
            frequence_collecte: Fréquence de collecte (quotidien, hebdomadaire, etc.)
        """
        self.id = id_zone
        self.points = points
        self.volume_estime = volume_estime
        self.centre = (centre_x, centre_y)
        self.frequence_collecte = frequence_collecte
        self.camion_assigne = None
    
    def distance_vers_point(self, x: float, y: float) -> float:
        """
        Calcule la distance euclidienne vers un point.
        
        Args:
            x: Coordonnée X
            y: Coordonnée Y
            
        Returns:
            float: Distance euclidienne
        """
        return math.sqrt((self.centre[0] - x) ** 2 + (self.centre[1] - y) ** 2)
    
    def distance_vers_camion(self, camion) -> float:
        """
        Calcule la distance entre le centre de la zone et la position du camion.
        
        Args:
            camion: Objet Camion
            
        Returns:
            float: Distance euclidienne
        """
        return self.distance_vers_point(
            camion.position_initiale["x"],
            camion.position_initiale["y"]
        )
    
    def est_assignee(self) -> bool:
        """
        Vérifie si la zone est déjà assignée à un camion.
        
        Returns:
            bool: True si assignée
        """
        return self.camion_assigne is not None
    
    def assigner(self, camion_id: int):
        """
        Assigne la zone à un camion.
        
        Args:
            camion_id: ID du camion
        """
        self.camion_assigne = camion_id
    
    def desassigner(self):
        """Désassigne la zone."""
        self.camion_assigne = None
    
    def __repr__(self):
        return (f"Zone(id={self.id}, points={self.points}, "
                f"volume={self.volume_estime}, centre={self.centre})")
    
    def to_dict(self) -> Dict:
        """Convertit la zone en dictionnaire."""
        return {
            "id": self.id,
            "points": self.points,
            "volume_estime": self.volume_estime,
            "centre": {"x": self.centre[0], "y": self.centre[1]},
            "frequence_collecte": self.frequence_collecte
        }
    
    @classmethod
    def from_dict(cls, data: Dict):
        """Crée une Zone à partir d'un dictionnaire."""
        centre = data.get("centre", {})
        return cls(
            id_zone=data["id"],
            points=data.get("points", []),
            volume_estime=data.get("volume_moyen", 0.0),
            centre_x=centre.get("x", 0.0),
            centre_y=centre.get("y", 0.0),
            frequence_collecte=data.get("frequence_collecte", "quotidien")
        )
