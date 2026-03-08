import math
import statistics
from typing import List, Dict, Tuple, Optional
from camion import Camion
from zone import Zone
from graphe_routier import GrapheRoutier

class AffectateurBiparti:
    """
    Gère l'affectation des zones aux camions en utilisant un graphe biparti.
    """
    
    def __init__(self, camions: List[Camion], zones: List[Zone], 
                 graphe: GrapheRoutier = None, contraintes: Dict = None):
        """
        Initialise l'affectateur biparti.
        
        Args:
            camions: Liste des camions disponibles
            zones: Liste des zones à affecter
            graphe: Graphe routier (optionnel, pour calculs de distance avancés)
            contraintes: Contraintes d'affectation
        """
        self.camions = {c.id: c for c in camions}
        self.zones = {z.id: z for z in zones}
        self.graphe = graphe
        self.contraintes = contraintes or {}
        self.affectation = {}  # {camion_id: [zone_ids]}
        
        # Statistiques
        self.zones_non_affectees = []
        self.cout_total = 0.0
    
    def calculer_cout_affectation(self, camion_id: int, zone_id: int) -> float:
        """
        Calcule le coût d'affectation d'un camion à une zone.
        
        Le coût est basé sur:
        - La distance entre la position du camion et le centre de la zone
        - Le volume de la zone (zones plus lourdes = coût plus élevé)
        - Le coût fixe du camion (amorti sur les zones)
        
        Args:
            camion_id: ID du camion
            zone_id: ID de la zone
            
        Returns:
            float: Coût estimé de l'affectation
        """
        camion = self.camions.get(camion_id)
        zone = self.zones.get(zone_id)
        
        if not camion or not zone:
            return float('inf')
        
        # Vérifier l'accessibilité
        if camion.zones_accessibles and zone_id not in camion.zones_accessibles:
            return float('inf')
        
        # Distance de base
        distance = zone.distance_vers_camion(camion)
        
        # Coût basé sur la distance (coût au km)
        cout_distance = distance * 2.0
        
        # Coût basé sur le volume (zones lourdes coûtent plus cher à transporter)
        cout_volume = zone.volume_estime * 0.01
        
        # Coût fixe amorti
        cout_fixe_amorti = camion.cout_fixe / max(len(camion.zones_assignees) + 1, 1)
        
        # Pénalité pour zones incompatibles
        penalite_incompatibilite = 0.0
        zones_incompatibles = self.contraintes.get("zones_incompatibles", [])
        for zone_incompatible_pair in zones_incompatibles:
            if zone_id in zone_incompatible_pair:
                autre_zone = zone_incompatible_pair[0] if zone_incompatible_pair[1] == zone_id else zone_incompatible_pair[1]
                if autre_zone in camion.zones_assignees:
                    penalite_incompatibilite = 1000.0  # Pénalité élevée
        
        # Bonus pour priorité haute
        bonus_priorite = 0.0
        priorites = self.contraintes.get("priorites", [])
        for prio in priorites:
            if prio.get("zone_id") == zone_id and prio.get("priorite") == "haute":
                bonus_priorite = -50.0  # Réduction de coût pour priorité haute
        
        cout_total = cout_distance + cout_volume + cout_fixe_amorti + penalite_incompatibilite + bonus_priorite
        
        return cout_total
    
    def affectation_gloutonne(self) -> Dict[int, List[int]]:
        """
        Algorithme d'affectation gloutonne basé sur le coût minimal.
        
        Pour chaque zone non assignée, trouve le camion avec le coût minimal
        qui respecte les contraintes.
        
        Returns:
            Dict[int, List[int]]: {camion_id: [zone_ids]}
        """
        # Réinitialiser les états
        for camion in self.camions.values():
            camion.reinitialiser()
        for zone in self.zones.values():
            zone.desassigner()
        
        self.affectation = {camion_id: [] for camion_id in self.camions.keys()}
        self.zones_non_affectees = []
        
        # Trier les zones par volume décroissant (heuristique: affecter les plus grosses d'abord)
        zones_triees = sorted(self.zones.values(), key=lambda z: z.volume_estime, reverse=True)
        
        for zone in zones_triees:
            meilleur_camion = None
            meilleur_cout = float('inf')
            
            # Trouver le camion avec le coût minimal qui respecte les contraintes
            for camion in self.camions.values():
                if camion.peut_accepter_zone(zone, self.contraintes):
                    cout = self.calculer_cout_affectation(camion.id, zone.id)
                    if cout < meilleur_cout:
                        meilleur_cout = cout
                        meilleur_camion = camion
            
            if meilleur_camion:
                # Affecter la zone au meilleur camion
                meilleur_camion.ajouter_zone(zone)
                zone.assigner(meilleur_camion.id)
                self.affectation[meilleur_camion.id].append(zone.id)
                self.cout_total += meilleur_cout
            else:
                # Aucun camion ne peut accepter cette zone
                self.zones_non_affectees.append(zone.id)
        
        return self.affectation
    
    def verifier_contraintes(self, affectation: Dict[int, List[int]]) -> bool:
        """
        Vérifie que l'affectation respecte toutes les contraintes.
        
        Args:
            affectation: Dictionnaire {camion_id: [zone_ids]}
            
        Returns:
            bool: True si toutes les contraintes sont respectées
        """
        # Réinitialiser les camions pour la vérification
        for camion in self.camions.values():
            camion.reinitialiser()
        
        for camion_id, zone_ids in affectation.items():
            camion = self.camions.get(camion_id)
            if not camion:
                return False
            
            for zone_id in zone_ids:
                zone = self.zones.get(zone_id)
                if not zone:
                    return False
                
                # Vérifier l'accessibilité
                if camion.zones_accessibles and zone_id not in camion.zones_accessibles:
                    print(f"Contrainte violée: Camion {camion_id} ne peut pas accéder à la zone {zone_id}")
                    return False
                
                # Vérifier la capacité
                if not camion.peut_accepter_zone(zone, self.contraintes):
                    print(f"Contrainte violée: Camion {camion_id} dépasse sa capacité avec la zone {zone_id}")
                    return False
                
                camion.ajouter_zone(zone)
        
        # Vérifier les incompatibilités de zones
        zones_incompatibles = self.contraintes.get("zones_incompatibles", [])
        for camion_id, zone_ids in affectation.items():
            for inc_pair in zones_incompatibles:
                if inc_pair[0] in zone_ids and inc_pair[1] in zone_ids:
                    print(f"Contrainte violée: Zones incompatibles {inc_pair} assignées au même camion {camion_id}")
                    return False
        
        return True
    
    def equilibrage_charges(self, affectation: Dict[int, List[int]]) -> Dict[int, List[int]]:
        """
        Rééquilibre les charges entre les camions pour minimiser l'écart-type.
        
        Algorithme: Échange de zones entre camions surchargés et sous-chargés.
        
        Args:
            affectation: Affectation actuelle {camion_id: [zone_ids]}
            
        Returns:
            Dict[int, List[int]]: Nouvelle affectation équilibrée
        """
        # Calculer les charges actuelles
        charges = {}
        for camion_id, zone_ids in affectation.items():
            charge = sum(self.zones[z_id].volume_estime for z_id in zone_ids if z_id in self.zones)
            charges[camion_id] = charge
        
        if not charges:
            return affectation
        
        charge_moyenne = statistics.mean(charges.values())
        ecart_type_initial = statistics.stdev(charges.values()) if len(charges) > 1 else 0
        
        # Tant que l'écart-type est supérieur à 20% de la moyenne, essayer d'améliorer
        max_iterations = 100
        iteration = 0
        
        nouvelle_affectation = {k: list(v) for k, v in affectation.items()}
        
        while ecart_type_initial > 0.2 * charge_moyenne and iteration < max_iterations:
            iteration += 1
            
            # Trouver le camion le plus chargé et le moins chargé
            camion_max = max(charges.items(), key=lambda x: x[1])
            camion_min = min(charges.items(), key=lambda x: x[1])
            
            if camion_max[0] == camion_min[0]:
                break
            
            # Essayer de transférer une zone du camion surchargé au camion sous-chargé
            zones_max = nouvelle_affectation[camion_max[0]]
            meilleur_transfert = None
            meilleure_reduction_ecart = 0
            
            for zone_id in zones_max:
                zone = self.zones.get(zone_id)
                if not zone:
                    continue
                
                # Vérifier si le camion sous-chargé peut accepter cette zone
                camion_sous_charge = self.camions[camion_min[0]]
                if not camion_sous_charge.peut_accepter_zone(zone, self.contraintes):
                    continue
                
                # Calculer le nouvel écart-type si on transfère cette zone
                nouvelle_charge_max = camion_max[1] - zone.volume_estime
                nouvelle_charge_min = camion_min[1] + zone.volume_estime
                
                nouvelles_charges = charges.copy()
                nouvelles_charges[camion_max[0]] = nouvelle_charge_max
                nouvelles_charges[camion_min[0]] = nouvelle_charge_min
                
                nouvel_ecart_type = statistics.stdev(nouvelles_charges.values()) if len(nouvelles_charges) > 1 else 0
                
                reduction = ecart_type_initial - nouvel_ecart_type
                if reduction > meilleure_reduction_ecart:
                    meilleure_reduction_ecart = reduction
                    meilleur_transfert = zone_id
            
            if meilleur_transfert is None or meilleure_reduction_ecart <= 0:
                break
            
            # Effectuer le transfert
            nouvelle_affectation[camion_max[0]].remove(meilleur_transfert)
            nouvelle_affectation[camion_min[0]].append(meilleur_transfert)
            
            # Mettre à jour les charges
            zone_transferee = self.zones[meilleur_transfert]
            charges[camion_max[0]] -= zone_transferee.volume_estime
            charges[camion_min[0]] += zone_transferee.volume_estime
            
            # Recalculer l'écart-type
            ecart_type_initial = statistics.stdev(charges.values()) if len(charges) > 1 else 0
        
        # Mettre à jour l'affectation interne
        self.affectation = nouvelle_affectation
        
        # Recalculer les charges des camions
        for camion in self.camions.values():
            camion.reinitialiser()
        
        for camion_id, zone_ids in nouvelle_affectation.items():
            camion = self.camions[camion_id]
            for zone_id in zone_ids:
                zone = self.zones[zone_id]
                camion.ajouter_zone(zone)
        
        return nouvelle_affectation
    
    def get_statistiques(self) -> Dict:
        """
        Calcule les statistiques de l'affectation.
        
        Returns:
            Dict: Statistiques détaillées
        """
        camions_utilises = [c_id for c_id, zones in self.affectation.items() if zones]
        nb_camions_utilises = len(camions_utilises)
        
        charges = [self.camions[c_id].charge_actuelle for c_id in camions_utilises]
        charge_moyenne = statistics.mean(charges) if charges else 0
        ecart_type_charge = statistics.stdev(charges) if len(charges) > 1 else 0
        
        return {
            "nombre_camions_utilises": nb_camions_utilises,
            "charge_moyenne": round(charge_moyenne, 2),
            "ecart_type_charge": round(ecart_type_charge, 2),
            "zones_non_affectees": self.zones_non_affectees,
            "cout_total": round(self.cout_total, 2)
        }
    
    def generer_resultats(self) -> Dict:
        """
        Génère les résultats complets de l'affectation.
        
        Returns:
            Dict: Résultats formatés pour la sortie JSON
        """
        affectation_list = []
        
        for camion_id, zone_ids in self.affectation.items():
            if not zone_ids:
                continue
            
            camion = self.camions[camion_id]
            
            # Calculer le coût estimé pour ce camion
            cout_estime = camion.cout_fixe
            for zone_id in zone_ids:
                cout_estime += self.calculer_cout_affectation(camion_id, zone_id) - camion.cout_fixe / max(len(zone_ids), 1)
            
            affectation_list.append({
                "camion_id": camion_id,
                "zones_affectees": zone_ids,
                "charge_totale": round(camion.charge_actuelle, 2),
                "cout_estime": round(cout_estime, 2),
                "pourcentage_utilisation": round(camion.taux_utilisation(self.contraintes), 2)
            })
        
        return {
            "affectation": affectation_list,
            "statistiques": self.get_statistiques()
        }
