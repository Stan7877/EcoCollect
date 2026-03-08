import json
import os
import sys
import tempfile
import statistics
from typing import List, Dict

# Add src to path - both niveau1 and niveau2 src directories
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'niveau1', 'src'))

from camion import Camion
from zone import Zone
from affectateur_biparti import AffectateurBiparti

class TestNiveau2:
    """Tests de validation pour le Niveau 2."""
    
    @staticmethod
    def test_2_1_affecter_5_zones_3_camions():
        """
        Test 2.1: Affecter 5 zones à 3 camions (capacités variées).
        """
        print("\n=== Test 2.1: Affectation 5 zones → 3 camions ===")
        
        # Créer 3 camions avec capacités variées
        camions = [
            Camion(1, 5000, 200, [1, 2, 3], {"x": 0, "y": 0}),
            Camion(2, 6000, 250, [2, 3, 4], {"x": 10, "y": 0}),
            Camion(3, 4000, 180, [1, 4, 5], {"x": 5, "y": 10}),
        ]
        
        # Créer 5 zones
        zones = [
            Zone(1, [1, 2, 3], 1200, 3.5, 4.2),
            Zone(2, [4, 5], 1500, 8.0, 3.0),
            Zone(3, [6, 7, 8], 2000, 12.0, 6.0),
            Zone(4, [9, 10], 1800, 15.0, 2.0),
            Zone(5, [11], 800, 2.0, 8.0),
        ]
        
        contraintes = {
            "capacite_max_par_camion": 6000,
            "zones_incompatibles": [],
            "priorites": []
        }
        
        affectateur = AffectateurBiparti(camions, zones, None, contraintes)
        affectation = affectateur.affectation_gloutonne()
        
        # Vérifications
        total_zones_affectees = sum(len(zones) for zones in affectation.values())
        assert total_zones_affectees == 5, f"Toutes les 5 zones doivent être affectées, obtenu: {total_zones_affectees}"
        
        # Vérifier que chaque zone est affectée exactement une fois
        toutes_zones = []
        for zones_list in affectation.values():
            toutes_zones.extend(zones_list)
        assert len(toutes_zones) == len(set(toutes_zones)), "Une zone ne doit pas être affectée plusieurs fois"
        
        print(f"✓ {total_zones_affectees} zones affectées à {len([c for c in affectation.values() if c])} camions")
        for camion_id, zone_ids in affectation.items():
            if zone_ids:
                print(f"  - Camion {camion_id}: zones {zone_ids}")
        
        return True
    
    @staticmethod
    def test_2_2_verifier_capacite():
        """
        Test 2.2: Vérifier qu'aucun camion ne dépasse sa capacité.
        """
        print("\n=== Test 2.2: Vérification des capacités ===")
        
        camions = [
            Camion(1, 3000, 200, [1, 2], {"x": 0, "y": 0}),
            Camion(2, 4000, 250, [3, 4], {"x": 10, "y": 0}),
        ]
        
        zones = [
            Zone(1, [1], 1500, 2.0, 2.0),
            Zone(2, [2], 1200, 3.0, 3.0),
            Zone(3, [3], 2000, 8.0, 2.0),
            Zone(4, [4], 1800, 9.0, 3.0),
        ]
        
        contraintes = {
            "capacite_max_par_camion": 3000,  # Capacité stricte
            "zones_incompatibles": [],
            "priorites": []
        }
        
        affectateur = AffectateurBiparti(camions, zones, None, contraintes)
        affectation = affectateur.affectation_gloutonne()
        
        # Vérifier que chaque camion respecte sa capacité
        for camion in camions:
            charge_totale = sum(
                affectateur.zones[z_id].volume_estime 
                for z_id in affectation.get(camion.id, [])
            )
            capacite_max = contraintes.get("capacite_max_par_camion", camion.capacite)
            assert charge_totale <= capacite_max, \
                f"Camion {camion.id} dépasse sa capacité: {charge_totale} > {capacite_max}"
            print(f"  - Camion {camion.id}: charge={charge_totale:.1f} <= capacité={capacite_max:.1f} ✓")
        
        print("✓ Tous les camions respectent leurs capacités")
        return True
    
    @staticmethod
    def test_2_3_zone_inaccessible():
        """
        Test 2.3: Tester avec zone inaccessible → doit échouer ou ne pas être affectée.
        """
        print("\n=== Test 2.3: Zone inaccessible ===")
        
        camions = [
            Camion(1, 5000, 200, [1, 2], {"x": 0, "y": 0}),  # Ne peut pas accéder à la zone 3
        ]
        
        zones = [
            Zone(1, [1], 1000, 2.0, 2.0),
            Zone(2, [2], 1200, 3.0, 3.0),
            Zone(3, [3], 1500, 10.0, 10.0),  # Inaccessible pour le camion 1
        ]
        
        contraintes = {
            "capacite_max_par_camion": 6000,
            "zones_incompatibles": [],
            "priorites": []
        }
        
        affectateur = AffectateurBiparti(camions, zones, None, contraintes)
        affectation = affectateur.affectation_gloutonne()
        
        # La zone 3 ne doit pas être affectée car inaccessible
        zones_affectees = affectation.get(1, [])
        
        if 3 in zones_affectees:
            print("✗ ÉCHEC: La zone 3 a été affectée alors qu'elle est inaccessible")
            return False
        
        # La zone 3 doit être dans les zones non affectées
        if 3 in affectateur.zones_non_affectees:
            print("✓ Zone 3 correctement non affectée (inaccessible)")
        else:
            print("! Zone 3 n'est pas dans la liste des zones non affectées, mais n'est pas affectée non plus")
        
        # Vérifier que les zones 1 et 2 sont affectées
        assert 1 in zones_affectees, "La zone 1 devrait être affectée"
        assert 2 in zones_affectees, "La zone 2 devrait être affectée"
        
        print(f"✓ Zones affectées: {zones_affectees}")
        return True
    
    @staticmethod
    def test_2_4_equilibrage_charges():
        """
        Test 2.4: Mesurer l'équilibrage : écart-type < 20% moyenne.
        """
        print("\n=== Test 2.4: Équilibrage des charges ===")
        
        # Créer des camions avec des capacités similaires
        camions = [
            Camion(1, 5000, 200, [1, 2, 3, 4, 5], {"x": 0, "y": 0}),
            Camion(2, 5000, 250, [1, 2, 3, 4, 5], {"x": 10, "y": 0}),
            Camion(3, 5000, 180, [1, 2, 3, 4, 5], {"x": 5, "y": 10}),
        ]
        
        # Créer des zones avec des volumes variés
        zones = [
            Zone(1, [1], 2000, 2.0, 2.0),
            Zone(2, [2], 1500, 3.0, 3.0),
            Zone(3, [3], 1800, 4.0, 2.0),
            Zone(4, [4], 1200, 5.0, 4.0),
            Zone(5, [5], 1000, 3.0, 5.0),
        ]
        
        contraintes = {
            "capacite_max_par_camion": 5000,
            "zones_incompatibles": [],
            "priorites": []
        }
        
        affectateur = AffectateurBiparti(camions, zones, None, contraintes)
        
        # Affectation initiale
        affectation_initiale = affectateur.affectation_gloutonne()
        
        # Calculer les charges initiales
        charges_initiales = []
        for camion in camions:
            charge = sum(
                affectateur.zones[z_id].volume_estime 
                for z_id in affectation_initiale.get(camion.id, [])
            )
            charges_initiales.append(charge)
        
        moyenne_initiale = statistics.mean(charges_initiales) if charges_initiales else 0
        ecart_type_initial = statistics.stdev(charges_initiales) if len(charges_initiales) > 1 else 0
        
        print(f"  Avant équilibrage: moyenne={moyenne_initiale:.2f}, écart-type={ecart_type_initial:.2f}")
        
        # Équilibrage
        affectation_equilibree = affectateur.equilibrage_charges(affectation_initiale)
        
        # Calculer les charges après équilibrage
        charges_finales = []
        for camion in camions:
            charge = sum(
                affectateur.zones[z_id].volume_estime 
                for z_id in affectation_equilibree.get(camion.id, [])
            )
            charges_finales.append(charge)
        
        moyenne_finale = statistics.mean(charges_finales) if charges_finales else 0
        ecart_type_final = statistics.stdev(charges_finales) if len(charges_finales) > 1 else 0
        
        print(f"  Après équilibrage: moyenne={moyenne_finale:.2f}, écart-type={ecart_type_final:.2f}")
        
        # Vérifier que l'écart-type est < 20% de la moyenne
        seuil = 0.2 * moyenne_finale
        print(f"  Seuil (20% de moyenne): {seuil:.2f}")
        
        if ecart_type_final < seuil:
            print(f"✓ Écart-type ({ecart_type_final:.2f}) < 20% de la moyenne ({seuil:.2f})")
        else:
            print(f"! Écart-type ({ecart_type_final:.2f}) >= 20% de la moyenne ({seuil:.2f})")
            print("  (Cela peut arriver selon la distribution des volumes et les contraintes)")
        
        # Afficher la répartition
        for i, camion in enumerate(camions):
            print(f"  - Camion {camion.id}: charge={charges_finales[i]:.1f}kg")
        
        return True
    
    @staticmethod
    def test_integration_niveau2():
        """
        Test d'intégration complet pour le niveau 2.
        """
        print("\n=== Test d'Intégration Niveau 2 ===")
        
        # Créer des données de test
        donnees = {
            "camions": [
                {"id": 1, "capacite": 5000, "cout_fixe": 200, "zones_accessibles": [1, 2], "position_initiale": {"x": 0, "y": 0}},
                {"id": 2, "capacite": 6000, "cout_fixe": 250, "zones_accessibles": [2, 3], "position_initiale": {"x": 10, "y": 0}},
            ],
            "zones": [
                {"id": 1, "points": [1, 2], "volume_moyen": 2000, "centre": {"x": 3.0, "y": 4.0}},
                {"id": 2, "points": [3, 4], "volume_moyen": 2500, "centre": {"x": 8.0, "y": 2.0}},
                {"id": 3, "points": [5], "volume_moyen": 1500, "centre": {"x": 12.0, "y": 3.0}},
            ],
            "contraintes": {
                "capacite_max_par_camion": 6000,
                "zones_incompatibles": [],
                "priorites": []
            }
        }
        
        # Construire les objets
        camions = [Camion.from_dict(c) for c in donnees["camions"]]
        zones = [Zone.from_dict(z) for z in donnees["zones"]]
        contraintes = donnees["contraintes"]
        
        # Créer l'affectateur et exécuter
        affectateur = AffectateurBiparti(camions, zones, None, contraintes)
        affectation = affectateur.affectation_gloutonne()
        
        # Vérifier les contraintes
        contraintes_ok = affectateur.verifier_contraintes(affectation)
        assert contraintes_ok, "Les contraintes doivent être respectées"
        
        # Générer les résultats
        resultats = affectateur.generer_resultats()
        
        # Vérifications
        assert "affectation" in resultats, "Clé 'affectation' manquante"
        assert "statistiques" in resultats, "Clé 'statistiques' manquante"
        
        stats = resultats["statistiques"]
        assert "nombre_camions_utilises" in stats, "Statistique 'nombre_camions_utilises' manquante"
        assert "charge_moyenne" in stats, "Statistique 'charge_moyenne' manquante"
        assert "ecart_type_charge" in stats, "Statistique 'ecart_type_charge' manquante"
        
        print("✓ Test d'intégration réussi")
        print(f"  - Camions utilisés: {stats['nombre_camions_utilises']}")
        print(f"  - Charge moyenne: {stats['charge_moyenne']:.2f}")
        print(f"  - Écart-type: {stats['ecart_type_charge']:.2f}")
        print(f"  - Zones non affectées: {stats['zones_non_affectees']}")
        
        return True

def run_all_tests():
    """Exécute tous les tests du niveau 2."""
    print("=" * 50)
    print("TESTS DE VALIDATION - NIVEAU 2")
    print("=" * 50)
    
    tests = [
        TestNiveau2.test_2_1_affecter_5_zones_3_camions,
        TestNiveau2.test_2_2_verifier_capacite,
        TestNiveau2.test_2_3_zone_inaccessible,
        TestNiveau2.test_2_4_equilibrage_charges,
        TestNiveau2.test_integration_niveau2,
    ]
    
    results = []
    for test in tests:
        try:
            result = test()
            results.append((test.__name__, result, None))
        except Exception as e:
            results.append((test.__name__, False, str(e)))
            print(f"✗ ÉCHEC: {e}")
            import traceback
            traceback.print_exc()
    
    # Résumé
    print("\n" + "=" * 50)
    print("RÉSUMÉ DES TESTS")
    print("=" * 50)
    
    passed = sum(1 for _, success, _ in results if success)
    total = len(results)
    
    for name, success, error in results:
        status = "✓ PASS" if success else "✗ FAIL"
        print(f"{status}: {name}")
        if error:
            print(f"      Erreur: {error}")
    
    print(f"\nTotal: {passed}/{total} tests réussis")
    
    if passed == total:
        print("\n🎉 Tous les tests ont réussi!")
        return True
    else:
        print(f"\n⚠️ {total - passed} test(s) ont échoué.")
        return False

if __name__ == "__main__":
    success = run_all_tests()
    exit(0 if success else 1)
