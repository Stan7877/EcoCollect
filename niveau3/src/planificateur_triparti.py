import random
from datetime import datetime, timedelta
from typing import Dict, List, Tuple, Optional
from creneau_horaire import CreneauHoraire
from contrainte_temporelle import ContrainteTemporelle
from affectateur_biparti import AffectateurBiparti
from camion import Camion
from zone import Zone

class PlanificateurTriparti:
    """
    Planificateur pour le graphe triparti (Camions ↔ Zones ↔ Créneaux).
    """
    
    def __init__(self, affectateur: AffectateurBiparti, 
                 contraintes: ContrainteTemporelle,
                 creneaux: List[CreneauHoraire] = None):
        """
        Initialise le planificateur triparti.
        
        Args:
            affectateur: Affectateur biparti avec camions et zones
            contraintes: Contraintes temporelles
            creneaux: Liste des créneaux horaires disponibles
        """
        self.affectateur = affectateur
        self.contraintes = contraintes
        self.creneaux = creneaux or []
        self.plan = {}  # {jour: [affectations]}
        self.assignations = []  # [(camion_id, zone_id, creneau_id)]
    
    def ajouter_creneau(self, creneau: CreneauHoraire):
        """
        Ajoute un créneau horaire.
        
        Args:
            creneau: Objet CreneauHoraire
        """
        self.creneaux.append(creneau)
    
    def generer_plan_optimal(self, horizon_jours: int = 7) -> Dict:
        """
        Génère un plan hebdomadaire optimal.
        
        Args:
            horizon_jours: Nombre de jours à planifier
            
        Returns:
            Dict: Planification par jour
        """
        jours = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]
        jours_planifies = jours[:horizon_jours]
        
        self.plan = {jour: [] for jour in jours_planifies}
        self.assignations = []
        
        # Récupérer les zones à planifier
        zones_a_planifier = list(self.affectateur.zones.values())
        
        # Trier les zones par priorité (volume décroissant)
        zones_a_planifier.sort(key=lambda z: z.volume_estime, reverse=True)
        
        # Pour chaque jour
        for jour in jours_planifies:
            # Filtrer les créneaux de ce jour
            creneaux_jour = [c for c in self.creneaux if c.jour == jour]
            
            if not creneaux_jour:
                continue
            
            # Trier les créneaux par heure de début
            creneaux_jour.sort(key=lambda c: c.debut)
            
            # Planifier les zones pour ce jour
            zones_planifiees_jour = []
            
            for zone in zones_a_planifier:
                if zone.id in zones_planifiees_jour:
                    continue
                
                # Essayer d'assigner la zone à un créneau
                for creneau in creneaux_jour:
                    # Trouver le meilleur camion pour ce créneau et cette zone
                    meilleur_camion = None
                    meilleur_score = float('inf')
                    
                    for camion in self.affectateur.camions.values():
                        # Vérifier si le camion peut faire cette zone
                        if not camion.peut_accepter_zone(zone, self.affectateur.contraintes):
                            continue
                        
                        # Vérifier les contraintes temporelles
                        if not self.contraintes.est_realisable(camion.id, zone.id, creneau):
                            continue
                        
                        # Vérifier que le camion n'est pas déjà assigné à un créneau qui chevauche
                        if self._est_camion_occupe(camion.id, creneau):
                            continue
                        
                        # Calculer le score (coût + pénalité)
                        cout = self.affectateur.calculer_cout_affectation(camion.id, zone.id)
                        penalite = self.contraintes.calculer_penalite(camion.id, zone.id, creneau)
                        score = cout + penalite
                        
                        if score < meilleur_score:
                            meilleur_score = score
                            meilleur_camion = camion
                    
                    if meilleur_camion:
                        # Assigner la zone au créneau et au camion
                        affectation = self._creer_affectation(meilleur_camion, zone, creneau)
                        self.plan[jour].append(affectation)
                        self.assignations.append((meilleur_camion.id, zone.id, creneau.id))
                        zones_planifiees_jour.append(zone.id)
                        break  # Zone planifiée, passer à la suivante
            
            # Mettre à jour les zones restantes à planifier
            zones_a_planifier = [z for z in zones_a_planifier if z.id not in zones_planifiees_jour]
        
        return self.plan
    
    def _est_camion_occupe(self, camion_id: int, creneau: CreneauHoraire) -> bool:
        """
        Vérifie si un camion est déjà occupé pendant un créneau.
        
        Args:
            camion_id: ID du camion
            creneau: Créneau à vérifier
            
        Returns:
            bool: True si le camion est occupé
        """
        for cid, zid, crid in self.assignations:
            if cid == camion_id:
                creneau_assigne = next((c for c in self.creneaux if c.id == crid), None)
                if creneau_assigne and creneau_assigne.chevauche(creneau):
                    return True
        return False
    
    def _creer_affectation(self, camion: Camion, zone: Zone, creneau: CreneauHoraire) -> Dict:
        """
        Crée une affectation complète avec tâches détaillées.
        
        Args:
            camion: Camion assigné
            zone: Zone à collecter
            creneau: Créneau horaire
            
        Returns:
            Dict: Affectation détaillée
        """
        # Générer les tâches (points de collecte dans la zone)
        taches = []
        heure_actuelle = creneau.debut
        
        for i, point_id in enumerate(zone.points):
            # Estimer l'heure de passage à ce point
            heure_estimee = (heure_actuelle + timedelta(minutes=i * 15)).strftime("%H:%M")
            taches.append({
                "point_id": point_id,
                "ordre": i + 1,
                "heure_estimee": heure_estimee
            })
        
        # Calculer la durée totale
        duree_totale = len(zone.points) * 15  # 15 minutes par point
        
        # Calculer le retard estimé
        heure_fin_estimee = heure_actuelle + timedelta(minutes=duree_totale)
        retard_estime = 0
        if heure_fin_estimee > creneau.fin:
            retard_estime = (heure_fin_estimee - creneau.fin).total_seconds() / 60
        
        return {
            "camion_id": camion.id,
            "zone_id": zone.id,
            "creneau": {
                "debut": creneau.debut_str,
                "fin": creneau.fin_str
            },
            "taches": taches,
            "duree_totale": duree_totale,
            "retard_estime": round(retard_estime, 1)
        }
    
    def resoudre_avec_contraintes(self) -> List[Tuple[int, int, int]]:
        """
        Résout le problème avec un algorithme de satisfaction de contraintes.
        
        Returns:
            List[Tuple[int, int, int]]: Liste des assignations (camion_id, zone_id, creneau_id)
        """
        # Algorithme de backtracking simple
        assignations = []
        zones_non_assignees = list(self.affectateur.zones.keys())
        
        def backtrack(index: int) -> bool:
            if index >= len(zones_non_assignees):
                return True
            
            zone_id = zones_non_assignees[index]
            zone = self.affectateur.zones[zone_id]
            
            # Essayer chaque créneau
            for creneau in self.creneaux:
                # Essayer chaque camion
                for camion in self.affectateur.camions.values():
                    # Vérifier toutes les contraintes
                    if not camion.peut_accepter_zone(zone, self.affectateur.contraintes):
                        continue
                    
                    if not self.contraintes.est_realisable(camion.id, zone.id, creneau):
                        continue
                    
                    # Vérifier les conflits avec les assignations existantes
                    conflit = False
                    for cid, zid, crid in assignations:
                        if cid == camion.id:
                            cr = next((c for c in self.creneaux if c.id == crid), None)
                            if cr and cr.chevauche(creneau):
                                conflit = True
                                break
                    
                    if conflit:
                        continue
                    
                    # Assigner
                    assignations.append((camion.id, zone_id, creneau.id))
                    
                    if backtrack(index + 1):
                        return True
                    
                    # Backtrack
                    assignations.pop()
            
            return False
        
        if backtrack(0):
            self.assignations = assignations
            return assignations
        
        return []
    
    def evaluer_plan(self, plan: Dict = None) -> Dict:
        """
        Évalue la qualité du plan.
        
        Args:
            plan: Plan à évaluer (utilise self.plan si None)
            
        Returns:
            Dict: Indicateurs de qualité
        """
        if plan is None:
            plan = self.plan
        
        total_affectations = 0
        total_duree = 0
        total_retard = 0
        total_congestion = 0
        camions_utilises = set()
        
        for jour, affectations in plan.items():
            for aff in affectations:
                total_affectations += 1
                total_duree += aff.get("duree_totale", 0)
                total_retard += aff.get("retard_estime", 0)
                camions_utilises.add(aff["camion_id"])
                
                # Récupérer le niveau de congestion
                creneau = next((c for c in self.creneaux 
                              if c.debut_str == aff["creneau"]["debut"] 
                              and c.fin_str == aff["creneau"]["fin"]), None)
                if creneau:
                    total_congestion += creneau.cout_congestion
        
        # Calculer les indicateurs
        if total_affectations > 0:
            taux_occupation = (total_duree / (total_affectations * 120)) * 100  # 2h = 120min par créneau
            respect_horaires = max(0, 100 - (total_retard / total_affectations) * 5)
            congestion_moyenne = total_congestion / total_affectations
            retard_moyen = total_retard / total_affectations
        else:
            taux_occupation = 0
            respect_horaires = 0
            congestion_moyenne = 0
            retard_moyen = 0
        
        return {
            "taux_occupation": round(taux_occupation, 1),
            "respect_horaires": round(respect_horaires, 1),
            "congestion_moyenne": round(congestion_moyenne, 2),
            "retard_moyen": round(retard_moyen, 1),
            "nombre_camions_utilises": len(camions_utilises),
            "nombre_affectations": total_affectations
        }
    
    def generer_resultats(self) -> Dict:
        """
        Génère les résultats complets de la planification.
        
        Returns:
            Dict: Résultats formatés pour la sortie JSON
        """
        indicateurs = self.evaluer_plan()
        
        return {
            "planification_hebdomadaire": self.plan,
            "indicateurs": indicateurs,
            "assignations": [
                {
                    "camion_id": cid,
                    "zone_id": zid,
                    "creneau_id": crid
                }
                for cid, zid, crid in self.assignations
            ]
        }
