import math

class PointCollecte:
    """
    Représente un point de collecte dans le réseau routier.
    """
    
    def __init__(self, id_point: int, x: float, y: float, nom: str = ""):
        """
        Initialise un point de collecte.
        
        Args:
            id_point: Identifiant unique du point
            x: Coordonnée X
            y: Coordonnée Y
            nom: Nom du point (optionnel)
        """
        self.id = id_point
        self.x = x
        self.y = y
        self.nom = nom
    
    def distance_vers(self, autre_point) -> float:
        """
        Calcule la distance euclidienne vers un autre point.
        
        Args:
            autre_point: Un autre objet PointCollecte
            
        Returns:
            float: Distance euclidienne entre les deux points
        """
        return math.sqrt((self.x - autre_point.x) ** 2 + (self.y - autre_point.y) ** 2)
    
    def __repr__(self):
        return f"PointCollecte(id={self.id}, x={self.x}, y={self.y}, nom='{self.nom}')"
    
    def to_dict(self):
        """Convertit le point en dictionnaire pour la sérialisation JSON."""
        return {
            "id": self.id,
            "x": self.x,
            "y": self.y,
            "nom": self.nom
        }
    
    @classmethod
    def from_dict(cls, data: dict):
        """Crée un PointCollecte à partir d'un dictionnaire."""
        return cls(
            id_point=data["id"],
            x=data["x"],
            y=data["y"],
            nom=data.get("nom", "")
        )
