from datetime import datetime, timedelta
from typing import Dict, Optional

class CreneauHoraire:
    """
    Représente un créneau horaire pour la planification.
    """
    
    def __init__(self, id_creneau: int, debut: str, fin: str, 
                 jour: str, cout_congestion: float = 1.0, zones_exclusives: list = None):
        """
        Initialise un créneau horaire.
        
        Args:
            id_creneau: Identifiant unique du créneau
            debut: Heure de début au format "HH:MM"
            fin: Heure de fin au format "HH:MM"
            jour: Jour de la semaine (lundi, mardi, etc.)
            cout_congestion: Coût de congestion (1.0 - 2.0)
            zones_exclusives: Liste des zones exclusives pour ce créneau
        """
        self.id = id_creneau
        self.debut_str = debut
        self.fin_str = fin
        self.debut = datetime.strptime(debut, "%H:%M")
        self.fin = datetime.strptime(fin, "%H:%M")
        self.jour = jour.lower()
        self.cout_congestion = cout_congestion
        self.zones_exclusives = zones_exclusives or []
    
    def duree(self) -> float:
        """
        Retourne la durée du créneau en heures.
        
        Returns:
            float: Durée en heures
        """
        delta = self.fin - self.debut
        return delta.total_seconds() / 3600
    
    def duree_minutes(self) -> int:
        """
        Retourne la durée du créneau en minutes.
        
        Returns:
            int: Durée en minutes
        """
        delta = self.fin - self.debut
        return int(delta.total_seconds() / 60)
    
    def chevauche(self, autre_creneau) -> bool:
        """
        Vérifie si ce créneau chevauche un autre créneau.
        
        Args:
            autre_creneau: Un autre objet CreneauHoraire
            
        Returns:
            bool: True si les créneaux se chevauchent
        """
        # Vérifier que c'est le même jour
        if self.jour != autre_creneau.jour:
            return False
        
        # Chevauchement si:
        # - self.debut < autre.fin ET self.fin > autre.debut
        return (self.debut < autre_creneau.fin and self.fin > autre_creneau.debut)
    
    def contient_heure(self, heure: str) -> bool:
        """
        Vérifie si une heure donnée est dans le créneau.
        
        Args:
            heure: Heure au format "HH:MM"
            
        Returns:
            bool: True si l'heure est dans le créneau
        """
        heure_dt = datetime.strptime(heure, "%H:%M")
        return self.debut <= heure_dt < self.fin
    
    def est_zone_exclue(self, zone_id: int) -> bool:
        """
        Vérifie si une zone est exclue de ce créneau.
        
        Args:
            zone_id: ID de la zone
            
        Returns:
            bool: True si la zone est exclue
        """
        return zone_id in self.zones_exclusives
    
    def heure_est_dans_creneau(self, heure_str: str) -> bool:
        """
        Vérifie si une heure est dans le créneau.
        
        Args:
            heure_str: Heure au format "HH:MM"
            
        Returns:
            bool: True si l'heure est dans le créneau
        """
        heure = datetime.strptime(heure_str, "%H:%M")
        return self.debut <= heure < self.fin
    
    def __repr__(self):
        return (f"CreneauHoraire(id={self.id}, {self.jour} {self.debut_str}-{self.fin_str}, "
                f"congestion={self.cout_congestion})")
    
    def to_dict(self) -> Dict:
        """Convertit le créneau en dictionnaire."""
        return {
            "id": self.id,
            "debut": self.debut_str,
            "fin": self.fin_str,
            "jour": self.jour,
            "cout_congestion": self.cout_congestion,
            "zones_exclusives": self.zones_exclusives
        }
    
    @classmethod
    def from_dict(cls, data: Dict):
        """Crée un CreneauHoraire à partir d'un dictionnaire."""
        return cls(
            id_creneau=data["id"],
            debut=data["debut"],
            fin=data["fin"],
            jour=data.get("jour", "lundi"),
            cout_congestion=data.get("niveau_congestion", 1.0),
            zones_exclusives=data.get("zones_exclusives", [])
        )
