from datetime import datetime, timedelta
from typing import Dict, List, Tuple, Optional

class ContrainteTemporelle:
    """
    Gère les contraintes temporelles pour la planification.
    """
    
    def __init__(self):
        """
        Initialise les contraintes temporelles.
        """
        self.fenetres_zone: Dict[int, Tuple[str, str]] = {}  # {zone_id: (debut, fin)}
        self.pauses_camion: Dict[int, List[Tuple[str, str]]] = {}  # {camion_id: [(debut, fin)]}
        self.congestion: Dict[Tuple[int, int], float] = {}  # {(zone_id, creneau_id): niveau}
        self.zones_interdites_nuit: List[int] = []  # Zones interdites la nuit
        self.heure_nuit_debut = "22:00"
        self.heure_nuit_fin = "06:00"
    
    def ajouter_fenetre_zone(self, zone_id: int, debut: str, fin: str):
        """
        Ajoute une fenêtre horaire pour une zone.
        
        Args:
            zone_id: ID de la zone
            debut: Heure de début au format "HH:MM"
            fin: Heure de fin au format "HH:MM"
        """
        self.fenetres_zone[zone_id] = (debut, fin)
    
    def ajouter_pause_camion(self, camion_id: int, debut: str, duree_heures: float):
        """
        Ajoute une pause obligatoire pour un camion.
        
        Args:
            camion_id: ID du camion
            debut: Heure de début au format "HH:MM"
            duree_heures: Durée de la pause en heures
        """
        debut_dt = datetime.strptime(debut, "%H:%M")
        fin_dt = debut_dt + timedelta(hours=duree_heures)
        fin = fin_dt.strftime("%H:%M")
        
        if camion_id not in self.pauses_camion:
            self.pauses_camion[camion_id] = []
        self.pauses_camion[camion_id].append((debut, fin))
    
    def ajouter_congestion(self, zone_id: int, creneau_id: int, niveau: float):
        """
        Ajoute un niveau de congestion pour une zone et un créneau.
        
        Args:
            zone_id: ID de la zone
            creneau_id: ID du créneau
            niveau: Niveau de congestion (1.0 - 2.0)
        """
        self.congestion[(zone_id, creneau_id)] = niveau
    
    def est_realisable(self, camion_id: int, zone_id: int, creneau, duree_collecte: float = 2.0) -> bool:
        """
        Vérifie si une affectation (camion, zone, créneau) est faisable temporellement.
        
        Args:
            camion_id: ID du camion
            zone_id: ID de la zone
            creneau: Objet CreneauHoraire
            duree_collecte: Durée estimée de la collecte en heures
            
        Returns:
            bool: True si l'affectation est faisable
        """
        # Vérifier la fenêtre horaire de la zone
        if zone_id in self.fenetres_zone:
            debut_fenetre, fin_fenetre = self.fenetres_zone[zone_id]
            debut_fenetre_dt = datetime.strptime(debut_fenetre, "%H:%M")
            fin_fenetre_dt = datetime.strptime(fin_fenetre, "%H:%M")
            
            # Le créneau doit être dans la fenêtre de la zone
            if creneau.debut < debut_fenetre_dt or creneau.fin > fin_fenetre_dt:
                return False
        
        # Vérifier les pauses du camion
        if camion_id in self.pauses_camion:
            for pause_debut, pause_fin in self.pauses_camion[camion_id]:
                pause_debut_dt = datetime.strptime(pause_debut, "%H:%M")
                pause_fin_dt = datetime.strptime(pause_fin, "%H:%M")
                
                # Vérifier chevauchement avec la pause
                if (creneau.debut < pause_fin_dt and creneau.fin > pause_debut_dt):
                    return False
        
        # Vérifier si la zone est interdite la nuit et que le créneau est de nuit
        if zone_id in self.zones_interdites_nuit:
            heure_nuit_debut_dt = datetime.strptime(self.heure_nuit_debut, "%H:%M")
            heure_nuit_fin_dt = datetime.strptime(self.heure_nuit_fin, "%H:%M")
            
            # Créneau de nuit si chevauchement avec la période de nuit
            if creneau.debut < heure_nuit_fin_dt or creneau.fin > heure_nuit_debut_dt:
                return False
        
        # Vérifier si la durée de collecte rentre dans le créneau
        if duree_collecte > creneau.duree():
            return False
        
        # Vérifier si la zone est exclue de ce créneau
        if creneau.est_zone_exclue(zone_id):
            return False
        
        return True
    
    def calculer_penalite(self, camion_id: int, zone_id: int, creneau, 
                        duree_collecte: float = 2.0, heure_arrivee: str = None) -> float:
        """
        Calcule la pénalité temporelle (retard, congestion).
        
        Args:
            camion_id: ID du camion
            zone_id: ID de la zone
            creneau: Objet CreneauHoraire
            duree_collecte: Durée de collecte en heures
            heure_arrivee: Heure d'arrivée réelle au format "HH:MM"
            
        Returns:
            float: Pénalité calculée
        """
        penalite = 0.0
        
        # Pénalité de congestion
        congestion_key = (zone_id, creneau.id)
        if congestion_key in self.congestion:
            penalite += self.congestion[congestion_key] * 10
        else:
            penalite += creneau.cout_congestion * 10
        
        # Pénalité de retard
        if heure_arrivee:
            heure_arrivee_dt = datetime.strptime(heure_arrivee, "%H:%M")
            if heure_arrivee_dt > creneau.debut:
                retard_minutes = (heure_arrivee_dt - creneau.debut).total_seconds() / 60
                penalite += retard_minutes * 0.5  # 0.5 par minute de retard
        
        # Pénalité si la durée est trop juste
        marge = creneau.duree() - duree_collecte
        if marge < 0.5:  # Moins de 30 minutes de marge
            penalite += (0.5 - marge) * 20
        
        return penalite
    
    def get_fenetre_zone(self, zone_id: int) -> Optional[Tuple[str, str]]:
        """
        Retourne la fenêtre horaire d'une zone.
        
        Args:
            zone_id: ID de la zone
            
        Returns:
            Tuple[str, str] ou None: (debut, fin) de la fenêtre
        """
        return self.fenetres_zone.get(zone_id)
    
    def est_pause_dans_creneau(self, camion_id: int, creneau) -> bool:
        """
        Vérifie si une pause du camion tombe dans le créneau.
        
        Args:
            camion_id: ID du camion
            creneau: Objet CreneauHoraire
            
        Returns:
            bool: True si une pause chevauche le créneau
        """
        if camion_id not in self.pauses_camion:
            return False
        
        for pause_debut, pause_fin in self.pauses_camion[camion_id]:
            pause_debut_dt = datetime.strptime(pause_debut, "%H:%M")
            pause_fin_dt = datetime.strptime(pause_fin, "%H:%M")
            
            if (creneau.debut < pause_fin_dt and creneau.fin > pause_debut_dt):
                return True
        
        return False
    
    def __repr__(self):
        return (f"ContrainteTemporelle(fenetres={len(self.fenetres_zone)}, "
                f"pauses={len(self.pauses_camion)}, congestion={len(self.congestion)})")
    
    def to_dict(self) -> Dict:
        """Convertit les contraintes en dictionnaire."""
        return {
            "fenetres_zone": {str(k): v for k, v in self.fenetres_zone.items()},
            "pauses_camion": {str(k): v for k, v in self.pauses_camion.items()},
            "congestion": {f"{k[0]},{k[1]}": v for k, v in self.congestion.items()},
            "zones_interdites_nuit": self.zones_interdites_nuit
        }
    
    @classmethod
    def from_dict(cls, data: Dict):
        """Crée des ContrainteTemporelle à partir d'un dictionnaire."""
        contraintes = cls()
        
        # Charger les fenêtres de zone
        for fenetre in data.get("fenetres_zone", []):
            contraintes.ajouter_fenetre_zone(
                fenetre["zone_id"],
                fenetre["debut"],
                fenetre["fin"]
            )
        
        # Charger les pauses obligatoires
        for pause in data.get("pauses_obligatoires", []):
            contraintes.ajouter_pause_camion(
                pause["camion_id"],
                pause["debut"],
                pause.get("duree", 1.0)
            )
        
        # Charger les zones interdites la nuit
        contraintes.zones_interdites_nuit = data.get("zones_interdites_nuit", [])
        
        return contraintes
