import random
import time
from datetime import datetime
from typing import List, Tuple

class CapteurIoT:
    """
    Capteur IoT pour surveiller le niveau de remplissage des conteneurs.
    """
    
    def __init__(self, point_id: int, taux_remplissage: float = 0.0):
        """
        Initialise un capteur IoT.
        
        Args:
            point_id: Identifiant du point de collecte
            taux_remplissage: Taux de remplissage initial (0-100)
        """
        self.point_id = point_id
        self.taux_remplissage = max(0.0, min(100.0, taux_remplissage))
        self.historique: List[Tuple[str, float]] = []  # [(timestamp, niveau)]
        self.seuil_alerte = 80.0
        self.seuil_urgence = 90.0
        self.precision = 95.0  # Précision du capteur en %
        self.derniere_mise_a_jour = datetime.now()
        
        # Enregistrer la valeur initiale
        self._enregistrer_historique()
    
    def _enregistrer_historique(self):
        """Enregistre la valeur actuelle dans l'historique."""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.historique.append((timestamp, self.taux_remplissage))
        
        # Limiter l'historique aux 100 dernières valeurs
        if len(self.historique) > 100:
            self.historique = self.historique[-100:]
    
    def lire_niveau(self) -> float:
        """
        Simule la lecture du capteur (aléatoire + tendance).
        
        Returns:
            float: Niveau de remplissage entre 0 et 100
        """
        # Simuler une augmentation progressive avec variation aléatoire
        # Tendance: augmentation de 2-8% par lecture
        augmentation_base = random.uniform(2.0, 8.0)
        
        # Ajouter du bruit aléatoire (précision du capteur)
        bruit = random.uniform(-(100 - self.precision) / 2, (100 - self.precision) / 2)
        
        # Calculer le nouveau niveau
        nouveau_niveau = self.taux_remplissage + augmentation_base + bruit
        
        # Limiter entre 0 et 100
        self.taux_remplissage = max(0.0, min(100.0, nouveau_niveau))
        self.derniere_mise_a_jour = datetime.now()
        
        # Enregistrer dans l'historique
        self._enregistrer_historique()
        
        return self.taux_remplissage
    
    def detecter_urgence(self) -> bool:
        """
        Détecte si une collecte urgente est nécessaire.
        
        Returns:
            bool: True si le niveau dépasse le seuil d'urgence
        """
        return self.taux_remplissage >= self.seuil_urgence
    
    def detecter_alerte(self) -> bool:
        """
        Détecte si une alerte est nécessaire (seuil d'alerte).
        
        Returns:
            bool: True si le niveau dépasse le seuil d'alerte
        """
        return self.taux_remplissage >= self.seuil_alerte
    
    def estimer_taux_remplissage(self, heures: int) -> float:
        """
        Prédit le niveau futur par régression linéaire simple.
        
        Args:
            heures: Nombre d'heures dans le futur
            
        Returns:
            float: Niveau estimé après 'heures' heures
        """
        if len(self.historique) < 2:
            # Pas assez d'historique, supposer une augmentation linéaire
            taux_augmentation = 5.0  # 5% par heure par défaut
        else:
            # Calculer le taux d'augmentation moyen
            valeurs_recentes = self.historique[-10:] if len(self.historique) >= 10 else self.historique
            if len(valeurs_recentes) >= 2:
                premier_niveau = valeurs_recentes[0][1]
                dernier_niveau = valeurs_recentes[-1][1]
                nb_points = len(valeurs_recentes)
                
                # Estimer le taux par heure (supposons 4 lectures par heure)
                taux_augmentation = (dernier_niveau - premier_niveau) / (nb_points / 4)
                if taux_augmentation <= 0:
                    taux_augmentation = 2.0  # Minimum 2% par heure
            else:
                taux_augmentation = 5.0
        
        # Estimer le niveau futur
        niveau_estime = self.taux_remplissage + (taux_augmentation * heures)
        
        return max(0.0, min(100.0, niveau_estime))
    
    def simuler_vidange(self):
        """Simule la vidange du conteneur (remise à 0)."""
        self.taux_remplissage = 0.0
        self._enregistrer_historique()
    
    def get_temps_plein_estime(self) -> float:
        """
        Estime le temps (en heures) avant que le conteneur soit plein.
        
        Returns:
            float: Heures estimées avant 100%, -1 si déjà plein
        """
        if self.taux_remplissage >= 100.0:
            return 0.0
        
        if len(self.historique) < 2:
            taux_augmentation = 5.0  # 5% par heure par défaut
        else:
            valeurs_recentes = self.historique[-10:] if len(self.historique) >= 10 else self.historique
            if len(valeurs_recentes) >= 2:
                premier_niveau = valeurs_recentes[0][1]
                dernier_niveau = valeurs_recentes[-1][1]
                nb_points = len(valeurs_recentes)
                taux_augmentation = (dernier_niveau - premier_niveau) / (nb_points / 4)
                if taux_augmentation <= 0:
                    return -1  # Pas d'augmentation détectée
            else:
                taux_augmentation = 5.0
        
        espace_restant = 100.0 - self.taux_remplissage
        heures_restantes = espace_restant / taux_augmentation
        
        return max(0.0, heures_restantes)
    
    def to_dict(self) -> dict:
        """Convertit le capteur en dictionnaire."""
        return {
            "point_id": self.point_id,
            "taux_remplissage": round(self.taux_remplissage, 2),
            "seuil_alerte": self.seuil_alerte,
            "seuil_urgence": self.seuil_urgence,
            "precision": self.precision,
            "derniere_mise_a_jour": self.derniere_mise_a_jour.strftime("%Y-%m-%d %H:%M:%S"),
            "est_urgence": self.detecter_urgence(),
            "est_alerte": self.detecter_alerte(),
            "historique_taille": len(self.historique)
        }
    
    def __repr__(self):
        return f"CapteurIoT(point_id={self.point_id}, niveau={self.taux_remplissage:.1f}%)"
