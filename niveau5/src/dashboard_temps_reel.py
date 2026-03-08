import json
from datetime import datetime, timedelta
from typing import Dict, List, Optional
from simulateur_temps_reel import SimulateurTempsReel

class DashboardTempsReel:
    """
    Dashboard temps réel pour la surveillance et le contrôle du système de collecte.
    """
    
    def __init__(self, simulateur: SimulateurTempsReel):
        """
        Initialise le dashboard.
        
        Args:
            simulateur: Instance du simulateur temps réel
        """
        self.simulateur = simulateur
        self.metrics = {
            "co2_total": 0.0,
            "cout_total": 0.0,
            "satisfaction": 100.0,
            "points_urgents": [],
            "taux_remplissage_moyen": 0.0,
            "nb_tournees": 0,
            "distance_totale": 0.0,
            "evenements_actifs": 0
        }
        self.historique_metrics = []
        self.alertes: List[Dict] = []
        self.recommandations: List[Dict] = []
    
    def mettre_a_jour(self) -> None:
        """Met à jour tous les indicateurs du dashboard."""
        # Mettre à jour les métriques de base
        self.metrics["co2_total"] = self.simulateur.calculer_emissions_co2(
            self.simulateur.tournees_en_cours
        )
        
        self.metrics["cout_total"] = sum(
            t.couts["total"] for t in self.simulateur.tournees_en_cours
        )
        
        self.metrics["points_urgents"] = self.simulateur.detecter_points_urgents()
        self.metrics["taux_remplissage_moyen"] = self.simulateur.calculer_taux_remplissage_moyen()
        self.metrics["nb_tournees"] = len(self.simulateur.tournees_en_cours)
        self.metrics["distance_totale"] = sum(
            t.distance_totale for t in self.simulateur.tournees_en_cours
        )
        self.metrics["evenements_actifs"] = len([
            e for e in self.simulateur.evenements 
            if not e.get("traite", False)
        ])
        
        # Calculer la satisfaction (simplifié)
        self.metrics["satisfaction"] = self._calculer_satisfaction()
        
        # Enregistrer dans l'historique
        self.historique_metrics.append({
            "timestamp": self.simulateur.heure_actuelle.strftime("%Y-%m-%d %H:%M:%S"),
            **self.metrics
        })
        
        # Limiter l'historique
        if len(self.historique_metrics) > 1000:
            self.historique_metrics = self.historique_metrics[-1000:]
        
        # Mettre à jour les alertes
        self._mettre_a_jour_alertes()
        
        # Générer des recommandations
        self._generer_recommandations()
    
    def _calculer_satisfaction(self) -> float:
        """
        Calcule le score de satisfaction citoyenne.
        
        Returns:
            float: Score de satisfaction (0-100)
        """
        # Basé sur le taux de remplissage (moins de débordement = plus de satisfaction)
        taux = self.metrics["taux_remplissage_moyen"]
        
        # Score de base
        score = 100.0 - (taux * 0.5)
        
        # Bonus pour réactivité (points urgents traités rapidement)
        if self.metrics["points_urgents"]:
            score -= len(self.metrics["points_urgents"]) * 5.0
        
        # Malus pour événements non traités
        score -= self.metrics["evenements_actifs"] * 2.0
        
        return max(0.0, min(100.0, score))
    
    def _mettre_a_jour_alertes(self) -> None:
        """Met à jour la liste des alertes actives."""
        nouvelles_alertes = []
        
        # Alertes pour points urgents
        for point_id in self.metrics["points_urgents"]:
            capteur = self.simulateur.capteurs.get(point_id)
            if capteur:
                # Chercher si une alerte existe déjà
                existe = False
                for alerte in self.alertes:
                    if alerte.get("point") == point_id and alerte.get("type") == "urgence":
                        existe = True
                        break
                
                if not existe:
                    nouvelles_alertes.append({
                        "type": "urgence",
                        "point": point_id,
                        "niveau": round(capteur.taux_remplissage, 1),
                        "depuis": self.simulateur.heure_actuelle.strftime("%H:%M"),
                        "severite": 3,
                        "message": f"Point {point_id} nécessite une collecte urgente"
                    })
        
        # Alertes pour événements critiques
        for evenement in self.simulateur.evenements:
            if evenement.get("type") == "panne_camion" and not evenement.get("traite", False):
                details = evenement.get("details", {})
                if details.get("gravite") == "majeure":
                    nouvelles_alertes.append({
                        "type": "panne",
                        "camion": details.get("camion_id"),
                        "severite": 3,
                        "message": f"Panne majeure du camion {details.get('camion_id')}"
                    })
        
        # Garder les alertes récentes et ajouter les nouvelles
        self.alertes = [a for a in self.alertes if self._alerte_recente(a)] + nouvelles_alertes
        
        # Limiter le nombre d'alertes
        if len(self.alertes) > 20:
            self.alertes = sorted(self.alertes, key=lambda x: x.get("severite", 0), reverse=True)[:20]
    
    def _alerte_recente(self, alerte: Dict) -> bool:
        """
        Vérifie si une alerte est récente (moins de 2 heures).
        
        Args:
            alerte: Alerte à vérifier
            
        Returns:
            bool: True si l'alerte est récente
        """
        depuis = alerte.get("depuis", "00:00")
        try:
            heure_alerte = datetime.strptime(depuis, "%H:%M")
            heure_actuelle = self.simulateur.heure_actuelle
            # Simplification: considérer toujours récent pour l'exemple
            return True
        except:
            return False
    
    def _generer_recommandations(self) -> None:
        """Génère des recommandations basées sur l'état actuel."""
        self.recommandations = []
        
        # Recommandation 1: Replanification si points urgents
        if len(self.metrics["points_urgents"]) >= 3:
            self.recommandations.append({
                "type": "replanification",
                "justification": f"{len(self.metrics['points_urgents'])} points urgents détectés",
                "actions": ["redistribuer_points", "ajuster_horaires"],
                "gain_estime": round(len(self.metrics["points_urgents"]) * 5.0, 1),
                "priorite": "haute"
            })
        
        # Recommandation 2: Maintenance préventive
        for evenement in self.simulateur.evenements:
            if evenement.get("type") == "panne_camion":
                details = evenement.get("details", {})
                camion_id = details.get("camion_id")
                
                # Vérifier si ce camion a déjà eu des pannes
                nb_pannes = sum(1 for e in self.simulateur.evenements 
                              if e.get("type") == "panne_camion" 
                              and e.get("details", {}).get("camion_id") == camion_id)
                
                if nb_pannes >= 2:
                    self.recommandations.append({
                        "type": "maintenance_preventive",
                        "camion": camion_id,
                        "raison": f"{nb_pannes} pannes détectées",
                        "urgence": "moyenne",
                        "priorite": "moyenne"
                    })
        
        # Recommandation 3: Optimisation si coût élevé
        if self.metrics["cout_total"] > 1000:
            self.recommandations.append({
                "type": "optimisation_couts",
                "justification": f"Coûts élevés: {self.metrics['cout_total']:.2f}",
                "actions": ["fusionner_tournees", "optimiser_routes"],
                "gain_estime": round(self.metrics["cout_total"] * 0.1, 1),
                "priorite": "moyenne"
            })
        
        # Recommandation 4: Réduction CO2
        if self.metrics["co2_total"] > 50:
            self.recommandations.append({
                "type": "reduction_co2",
                "justification": f"Emissions élevées: {self.metrics['co2_total']:.1f} kg",
                "actions": ["optimiser_routes", "utiliser_camions_electriques"],
                "gain_estime": round(self.metrics["co2_total"] * 0.15, 1),
                "priorite": "basse"
            })
    
    def generer_rapport(self, periode: str = "journalier") -> Dict:
        """
        Génère un rapport détaillé.
        
        Args:
            periode: Période du rapport ("journalier", "hebdomadaire", "mensuel")
            
        Returns:
            Dict: Rapport détaillé
        """
        rapport = {
            "periode": periode,
            "date_generation": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "heure_simulation": self.simulateur.heure_actuelle.strftime("%H:%M"),
            "indicateurs": {
                "co2_total": round(self.metrics["co2_total"], 2),
                "cout_total": round(self.metrics["cout_total"], 2),
                "satisfaction": round(self.metrics["satisfaction"], 1),
                "taux_remplissage_moyen": round(self.metrics["taux_remplissage_moyen"], 1),
                "distance_totale": round(self.metrics["distance_totale"], 2),
                "nb_tournees": self.metrics["nb_tournees"],
                "nb_points_urgents": len(self.metrics["points_urgents"])
            },
            "evenements": {
                "total": self.simulateur.statistiques["evenements_total"],
                "pannes": self.simulateur.statistiques["pannes"],
                "trafic_intense": self.simulateur.statistiques["trafic_intense"],
                "demandes_speciales": self.simulateur.statistiques["demandes_speciales"],
                "replannifications": self.simulateur.statistiques["replannifications"]
            },
            "alertes_actives": len(self.alertes),
            "recommandations": len(self.recommandations),
            "details_recommandations": self.recommandations[:5]  # Top 5
        }
        
        return rapport
    
    def alerter_operateur(self, type_alerte: str, severite: int) -> None:
        """
        Génère une alerte pour l'opérateur.
        
        Args:
            type_alerte: Type d'alerte
            severite: Niveau de sévérité (1-3)
        """
        alerte = {
            "timestamp": self.simulateur.heure_actuelle.strftime("%Y-%m-%d %H:%M:%S"),
            "type": type_alerte,
            "severite": severite,
            "message": f"ALERTE {type_alerte.upper()} - Sévérité {severite}",
            "lu": False
        }
        
        self.alertes.append(alerte)
        
        # Afficher immédiatement si sévérité élevée
        if severite >= 3:
            print(f"\n🔴 {alerte['message']}")
    
    def get_indicateurs_temps_reel(self) -> Dict:
        """
        Retourne les indicateurs temps réel pour affichage.
        
        Returns:
            Dict: Indicateurs actuels
        """
        return {
            "co2_instantane": round(self.metrics["co2_total"], 1),
            "couts_cumules": round(self.metrics["cout_total"], 2),
            "taux_remplissage_moyen": round(self.metrics["taux_remplissage_moyen"], 1),
            "points_urgents_actuels": self.metrics["points_urgents"],
            "camions_en_operation": len(self.simulateur.tournees_en_cours),
            "satisfaction": round(self.metrics["satisfaction"], 1),
            "heure_actuelle": self.simulateur.heure_actuelle.strftime("%H:%M")
        }
    
    def to_dict(self) -> Dict:
        """Convertit le dashboard en dictionnaire."""
        return {
            "metrics": self.metrics,
            "nb_alertes": len(self.alertes),
            "nb_recommandations": len(self.recommandations),
            "indicateurs_temps_reel": self.get_indicateurs_temps_reel()
        }
