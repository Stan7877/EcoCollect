from typing import List, Dict, Optional

class Camion:
    """
    Représente un camion de collecte.
    """
    
    def __init__(self, id_camion: int, capacite: float, cout_fixe: float, 
                 zones_accessibles: List[int] = None, position_initiale: Dict = None):
        """
        Initialise un camion.
        
        Args:
            id_camion: Identifiant unique du camion
            capacite: Capacité en kg
            cout_fixe: Coût journalier fixe
            zones_accessibles: Liste des IDs de zones accessibles
            position_initiale: Position initiale {"x": float, "y": float}
        """
        self.id = id_camion
        self.capacite = capacite
        self.cout_fixe = cout_fixe
        self.zones_accessibles = zones_accessibles or []
        self.position_initiale = position_initiale or {"x": 0.0, "y": 0.0}
        self.charge_actuelle = 0.0
        self.zones_assignees = []
    
    def peut_accepter_zone(self, zone, contraintes: Dict = None) -> bool:
        """
        Vérifie si le camion peut accepter une zone.
        
        Args:
            zone: Objet Zone à vérifier
            contraintes: Contraintes additionnelles
            
        Returns:
            bool: True si le camion peut accepter la zone
        """
        # Vérifier l'accessibilité
        if self.zones_accessibles and zone.id not in self.zones_accessibles:
            return False
        
        # Vérifier la capacité
        capacite_max = contraintes.get("capacite_max_par_camion", self.capacite) if contraintes else self.capacite
        if self.charge_actuelle + zone.volume_estime > capacite_max:
            return False
        
        return True
    
    def ajouter_zone(self, zone):
        """
        Ajoute une zone au camion.
        
        Args:
            zone: Objet Zone à ajouter
        """
        self.zones_assignees.append(zone.id)
        self.charge_actuelle += zone.volume_estime
    
    def retirer_zone(self, zone):
        """
        Retire une zone du camion.
        
        Args:
            zone: Objet Zone à retirer
        """
        if zone.id in self.zones_assignees:
            self.zones_assignees.remove(zone.id)
            self.charge_actuelle -= zone.volume_estime
    
    def taux_utilisation(self, contraintes: Dict = None) -> float:
        """
        Calcule le taux d'utilisation du camion.
        
        Returns:
            float: Pourcentage d'utilisation (0-100)
        """
        capacite_max = contraintes.get("capacite_max_par_camion", self.capacite) if contraintes else self.capacite
        if capacite_max == 0:
            return 0.0
        return (self.charge_actuelle / capacite_max) * 100
    
    def cout_estime(self, cout_km: float = 1.0) -> float:
        """
        Estime le coût total du camion.
        
        Args:
            cout_km: Coût par kilomètre
            
        Returns:
            float: Coût estimé
        """
        return self.cout_fixe
    
    def reinitialiser(self):
        """Réinitialise l'état du camion."""
        self.charge_actuelle = 0.0
        self.zones_assignees = []
    
    def __repr__(self):
        return (f"Camion(id={self.id}, capacite={self.capacite}, "
                f"charge={self.charge_actuelle:.1f}, zones={self.zones_assignees})")
    
    def to_dict(self) -> Dict:
        """Convertit le camion en dictionnaire."""
        return {
            "id": self.id,
            "capacite": self.capacite,
            "cout_fixe": self.cout_fixe,
            "zones_accessibles": self.zones_accessibles,
            "position_initiale": self.position_initiale
        }
    
    @classmethod
    def from_dict(cls, data: Dict):
        """Crée un Camion à partir d'un dictionnaire."""
        return cls(
            id_camion=data["id"],
            capacite=data["capacite"],
            cout_fixe=data["cout_fixe"],
            zones_accessibles=data.get("zones_accessibles", []),
            position_initiale=data.get("position_initiale", {"x": 0.0, "y": 0.0})
        )
