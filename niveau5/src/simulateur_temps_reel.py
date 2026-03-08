import random
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional
from capteur_iot import CapteurIoT
from optimiseur_vrp import OptimiseurVRP
from tournee import Tournee

class SimulateurTempsReel:
    """
    Simulateur temps réel pour la gestion dynamique de la collecte.
    """
    
    def __init__(self, optimiseur: OptimiseurVRP, capteurs: Dict[int, CapteurIoT], 
                 heure_debut: str = "08:00"):
        """
        Initialise le simulateur temps réel.
        
        Args:
            optimiseur: Instance de l'optimiseur VRP
            capteurs: Dictionnaire {point_id: CapteurIoT}
            heure_debut: Heure de début de la simulation (format "HH:MM")
        """
        self.optimiseur = optimiseur
        self.capteurs = capteurs
        self.heure_actuelle = datetime.strptime(heure_debut, "%H:%M")
        self.heure_debut = self.heure_actuelle
        self.evenements: List[Dict] = []
        self.tournees_en_cours: List[Tournee] = []
        self.historique_etats: List[Dict] = []
        self.statistiques = {
            "evenements_total": 0,
            "pannes": 0,
            "trafic_intense": 0,
            "demandes_speciales": 0,
            "replannifications": 0,
            "points_urgents_traites": 0
        }
    
    def ajouter_evenement(self, type_event: str, details: Dict) -> None:
        """
        Ajoute un événement (panne, trafic, demande spéciale).
        
        Args:
            type_event: Type d'événement ("panne", "trafic", "demande_speciale", etc.)
            details: Dictionnaire avec les détails de l'événement
        """
        evenement = {
            "timestamp": self.heure_actuelle.strftime("%Y-%m-%d %H:%M:%S"),
            "type": type_event,
            "details": details,
            "traite": False
        }
        self.evenements.append(evenement)
        self.statistiques["evenements_total"] += 1
        
        # Mettre à jour les compteurs
        if type_event == "panne_camion":
            self.statistiques["pannes"] += 1
        elif type_event == "trafic_intense":
            self.statistiques["trafic_intense"] += 1
        elif type_event == "demande_speciale":
            self.statistiques["demandes_speciales"] += 1
    
    def generer_evenement_aleatoire(self, probabilite: float = 0.1) -> Optional[Dict]:
        """
        Génère un événement aléatoire selon les probabilités définies.
        
        Args:
            probabilite: Probabilité de générer un événement
            
        Returns:
            Dict ou None: L'événement généré ou None
        """
        if random.random() > probabilite:
            return None
        
        types_evenements = [
            ("panne_camion", 0.05),
            ("trafic_intense", 0.15),
            ("demande_speciale", 0.10)
        ]
        
        # Sélectionner un type d'événement
        total_prob = sum(p for _, p in types_evenements)
        r = random.uniform(0, total_prob)
        cumul = 0
        
        for type_event, prob in types_evenements:
            cumul += prob
            if r <= cumul:
                # Générer les détails selon le type
                if type_event == "panne_camion":
                    details = {
                        "camion_id": random.randint(1, len(self.optimiseur.camions)),
                        "duree_minutes": random.randint(30, 180),
                        "gravite": random.choice(["mineure", "majeure"]),
                        "impact": "redistribution_points"
                    }
                elif type_event == "trafic_intense":
                    details = {
                        "zones_affectees": random.sample([1, 2, 3, 4, 5], random.randint(1, 3)),
                        "vitesse_reduite": random.uniform(0.3, 0.7),
                        "duree_minutes": random.randint(15, 60)
                    }
                else:  # demande_speciale
                    details = {
                        "type_dechet": random.choice(["dechets_verre", "encombrants", "dechets_verts"]),
                        "point_id": random.choice(list(self.capteurs.keys())),
                        "volume_estime": random.randint(50, 200),
                        "urgence": random.choice(["normale", "haute"])
                    }
                
                self.ajouter_evenement(type_event, details)
                return {"type": type_event, "details": details}
        
        return None
    
    def executer_pas_temps(self, duree_minutes: int = 15) -> Dict:
        """
        Exécute un pas de simulation.
        
        Args:
            duree_minutes: Durée du pas de temps en minutes
            
        Returns:
            Dict: État actuel de la simulation
        """
        # Avancer l'heure
        self.heure_actuelle += timedelta(minutes=duree_minutes)
        
        # Mettre à jour les capteurs (simuler de nouvelles lectures)
        for capteur in self.capteurs.values():
            # Simuler une lecture toutes les 4 itérations (toutes les heures si pas=15min)
            if random.random() < 0.25:
                capteur.lire_niveau()
        
        # Générer des événements aléatoires
        evenement = self.generer_evenement_aleatoire(probabilite=0.1)
        
        # Détecter les points urgents
        points_urgents = self.detecter_points_urgents()
        
        # Traiter les événements en attente
        evenements_actifs = [e for e in self.evenements if not e["traite"]]
        
        # Construire l'état actuel
        etat = {
            "heure_actuelle": self.heure_actuelle.strftime("%H:%M"),
            "timestamp": self.heure_actuelle.strftime("%Y-%m-%d %H:%M:%S"),
            "points_urgents": points_urgents,
            "nb_points_urgents": len(points_urgents),
            "nb_alertes": len(self.detecter_alertes()),
            "evenements_actifs": len(evenements_actifs),
            "evenement_genere": evenement,
            "taux_remplissage_moyen": self.calculer_taux_remplissage_moyen(),
            "emissions_co2": self.calculer_emissions_co2(self.tournees_en_cours),
            "tournees_en_cours": len(self.tournees_en_cours)
        }
        
        # Enregistrer l'état
        self.historique_etats.append(etat)
        
        return etat
    
    def detecter_points_urgents(self) -> List[int]:
        """
        Détecte les points nécessitant une collecte urgente.
        
        Returns:
            List[int]: Liste des IDs des points urgents
        """
        points_urgents = []
        for point_id, capteur in self.capteurs.items():
            if capteur.detecter_urgence():
                points_urgents.append(point_id)
        return points_urgents
    
    def detecter_alertes(self) -> List[int]:
        """
        Détecte les points en alerte (seuil dépassé mais pas encore urgent).
        
        Returns:
            List[int]: Liste des IDs des points en alerte
        """
        points_alerte = []
        for point_id, capteur in self.capteurs.items():
            if capteur.detecter_alerte() and not capteur.detecter_urgence():
                points_alerte.append(point_id)
        return points_alerte
    
    def calculer_taux_remplissage_moyen(self) -> float:
        """
        Calcule le taux de remplissage moyen de tous les capteurs.
        
        Returns:
            float: Taux moyen de remplissage
        """
        if not self.capteurs:
            return 0.0
        
        total = sum(c.taux_remplissage for c in self.capteurs.values())
        return total / len(self.capteurs)
    
    def replanifier_urgence(self, points_urgents: List[int]) -> List[Tournee]:
        """
        Replanifie les tournées pour traiter les points urgents.
        
        Args:
            points_urgents: Liste des IDs des points urgents
            
        Returns:
            List[Tournee]: Nouvelles tournées planifiées
        """
        if not points_urgents:
            return []
        
        start_time = time.time()
        
        # Créer une solution rapide pour les points urgents
        # Utiliser l'optimiseur avec une stratégie rapide
        tournees_urgentes = self.optimiseur.optimiser(
            points_a_visiter=points_urgents,
            strategie="plus_proche_voisin",  # Rapide
            utiliser_2opt=False,  # Pas d'optimisation poussée pour la rapidité
            utiliser_tabou=False
        )
        
        # Marquer les points comme traités (simuler la vidange)
        for tournee in tournees_urgentes:
            for point_id in tournee.points:
                if point_id in self.capteurs and point_id != 0:  # Ne pas vider le dépôt
                    self.capteurs[point_id].simuler_vidange()
        
        # Mettre à jour les statistiques
        self.statistiques["replannifications"] += 1
        self.statistiques["points_urgents_traites"] += len(points_urgents)
        
        # Ajouter aux tournées en cours
        self.tournees_en_cours.extend(tournees_urgentes)
        
        # Mesurer le temps de replanification
        temps_replanification = time.time() - start_time
        
        return tournees_urgentes
    
    def calculer_emissions_co2(self, tournees: List[Tournee]) -> float:
        """
        Estime les émissions CO2 des tournées (en kg).
        
        Args:
            tournees: Liste des tournées
            
        Returns:
            float: Émissions CO2 estimées en kg
        """
        # Facteur d'émission moyen: 0.12 kg CO2/km pour un camion poubelle
        facteur_emission = 0.12  # kg CO2 par km
        
        distance_totale = sum(t.distance_totale for t in tournees)
        emissions = distance_totale * facteur_emission
        
        return round(emissions, 2)
    
    def simuler_journee(self, heure_fin: str = "20:00", pas_minutes: int = 30) -> Dict:
        """
        Simule une journée complète de collecte.
        
        Args:
            heure_fin: Heure de fin de la simulation
            pas_minutes: Pas de temps en minutes
            
        Returns:
            Dict: Résultats de la simulation
        """
        heure_fin_dt = datetime.strptime(heure_fin, "%H:%M")
        
        print(f"Démarrage de la simulation: {self.heure_actuelle.strftime('%H:%M')} -> {heure_fin}")
        
        while self.heure_actuelle < heure_fin_dt:
            # Exécuter un pas de temps
            etat = self.executer_pas_temps(pas_minutes)
            
            # Vérifier s'il y a des points urgents
            if etat["points_urgents"]:
                print(f"[{etat['heure_actuelle']}] {len(etat['points_urgents'])} points urgents détectés: {etat['points_urgents']}")
                
                # Replanifier pour les points urgents
                tournees_urgentes = self.replanifier_urgence(etat["points_urgents"])
                print(f"  -> {len(tournees_urgentes)} tournées d'urgence créées")
            
            # Afficher les événements
            if etat["evenement_genere"]:
                ev = etat["evenement_genere"]
                print(f"[{etat['heure_actuelle']}] Événement: {ev['type']} - {ev['details']}")
        
        # Calculer les statistiques finales
        distance_totale = sum(t.distance_totale for t in self.tournees_en_cours)
        resultats = {
            "heure_debut": self.heure_debut.strftime("%H:%M"),
            "heure_fin": heure_fin,
            "pas_temps_minutes": pas_minutes,
            "nb_pas_temps": len(self.historique_etats),
            "evenements_total": self.statistiques["evenements_total"],
            "pannes": self.statistiques["pannes"],
            "trafic_intense": self.statistiques["trafic_intense"],
            "demandes_speciales": self.statistiques["demandes_speciales"],
            "replannifications": self.statistiques["replannifications"],
            "points_urgents_traites": self.statistiques["points_urgents_traites"],
            "taux_remplissage_final": self.calculer_taux_remplissage_moyen(),
            "emissions_co2_total": self.calculer_emissions_co2(self.tournees_en_cours),
            "tournees_total": len(self.tournees_en_cours),
            "distance_totale": distance_totale
        }

        
        print(f"\nSimulation terminée!")
        print(f"  - {resultats['evenements_total']} événements traités")
        print(f"  - {resultats['replannifications']} replanifications")
        print(f"  - {resultats['emissions_co2_total']:.1f} kg CO2 émis")
        
        return resultats
    
    def to_dict(self) -> dict:
        """Convertit l'état du simulateur en dictionnaire."""
        return {
            "heure_actuelle": self.heure_actuelle.strftime("%H:%M"),
            "nb_capteurs": len(self.capteurs),
            "nb_evenements": len(self.evenements),
            "nb_tournees_en_cours": len(self.tournees_en_cours),
            "statistiques": self.statistiques,
            "taux_remplissage_moyen": self.calculer_taux_remplissage_moyen()
        }
