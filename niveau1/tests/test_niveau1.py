import json
import math
import os
import sys
import tempfile

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from point_collecte import PointCollecte
from graphe_routier import GrapheRoutier
from main_niveau1 import construire_graphe, charger_donnees, sauvegarder_resultats

class TestNiveau1:
    """Tests de validation pour le Niveau 1."""
    
    @staticmethod
    def test_1_1_charger_10_points():
        """
        Test 1.1: Charger 10 points et vérifier que la matrice 10×10 est correcte.
        """
        print("\n=== Test 1.1: Matrice 10×10 ===")
        
        # Créer un graphe avec 10 points (dépôt + 9 points de collecte)
        graphe = GrapheRoutier()
        
        # Ajouter le dépôt
        graphe.ajouter_sommet(PointCollecte(0, 0.0, 0.0, "Dépôt"))
        
        # Ajouter 9 points de collecte
        for i in range(1, 10):
            graphe.ajouter_sommet(PointCollecte(
                i, 
                float(i * 2), 
                float(i * 1.5), 
                f"Point {i}"
            ))
        
        # Créer des connexions (graphe complet pour simplifier)
        for i in range(10):
            for j in range(i + 1, 10):
                graphe.ajouter_arete(i, j)
        
        # Calculer la matrice
        matrice = graphe.matrice_distances()
        
        # Vérifications
        assert len(matrice) == 10, f"La matrice doit avoir 10 lignes, pas {len(matrice)}"
        assert all(len(ligne) == 10 for ligne in matrice), "La matrice doit avoir 10 colonnes"
        
        # Vérifier que la diagonale est à 0
        for i in range(10):
            assert matrice[i][i] == 0.0, f"La diagonale [{i}][{i}] doit être 0.0"
        
        # Vérifier que toutes les distances sont positives ou nulles
        for i in range(10):
            for j in range(10):
                assert matrice[i][j] >= 0, f"Distance [{i}][{j}] doit être >= 0"
        
        print("✓ Matrice 10×10 correctement générée")
        print(f"  - Dimensions: {len(matrice)}x{len(matrice[0])}")
        print(f"  - Diagonale: {[matrice[i][i] for i in range(10)]}")
        return True
    
    @staticmethod
    def test_1_2_chemin_0_5():
        """
        Test 1.2: Calculer le chemin 0→5 et vérifier distance > 0.
        """
        print("\n=== Test 1.2: Chemin 0→5 ===")
        
        graphe = GrapheRoutier()
        
        # Créer 6 points
        points = [
            (0, 0.0, 0.0),
            (1, 1.0, 0.0),
            (2, 2.0, 0.0),
            (3, 3.0, 0.0),
            (4, 4.0, 0.0),
            (5, 5.0, 0.0),
        ]
        
        for id_p, x, y in points:
            graphe.ajouter_sommet(PointCollecte(id_p, x, y, f"P{id_p}"))
        
        # Créer des arêtes en ligne (0-1-2-3-4-5)
        for i in range(5):
            graphe.ajouter_arete(i, i + 1)
        
        # Calculer le chemin
        distance, chemin = graphe.plus_court_chemin(0, 5)
        
        # Vérifications
        assert distance > 0, f"La distance doit être > 0, obtenu: {distance}"
        assert chemin[0] == 0, f"Le chemin doit commencer par 0, obtenu: {chemin[0]}"
        assert chemin[-1] == 5, f"Le chemin doit finir par 5, obtenu: {chemin[-1]}"
        assert len(chemin) == 6, f"Le chemin doit avoir 6 sommets, obtenu: {len(chemin)}"
        
        print(f"✓ Chemin 0→5 calculé: distance={distance:.2f}, chemin={chemin}")
        return True
    
    @staticmethod
    def test_1_3_symetrie():
        """
        Test 1.3: Vérifier symétrie: distance(i,j) = distance(j,i).
        """
        print("\n=== Test 1.3: Symétrie de la matrice ===")
        
        graphe = GrapheRoutier()
        
        # Créer quelques points
        for i in range(5):
            graphe.ajouter_sommet(PointCollecte(
                i, 
                float(i * 3), 
                float(i * 2), 
                f"Point {i}"
            ))
        
        # Créer des arêtes
        graphe.ajouter_arete(0, 1)
        graphe.ajouter_arete(1, 2)
        graphe.ajouter_arete(2, 3)
        graphe.ajouter_arete(3, 4)
        graphe.ajouter_arete(0, 4)  # Diagonale
        
        # Calculer la matrice
        matrice = graphe.matrice_distances()
        
        # Vérifier la symétrie
        n = len(matrice)
        for i in range(n):
            for j in range(n):
                assert abs(matrice[i][j] - matrice[j][i]) < 1e-9, \
                    f"Non symétrique: matrice[{i}][{j}]={matrice[i][j]} != matrice[{j}][{i}]={matrice[j][i]}"
        
        print("✓ Matrice symétrique vérifiée")
        print(f"  - matrice[0][4] = {matrice[0][4]:.2f}")
        print(f"  - matrice[4][0] = {matrice[4][0]:.2f}")
        return True
    
    @staticmethod
    def test_1_4_inegalite_triangulaire():
        """
        Test 1.4: Vérifier inégalité triangulaire: d(i,k) <= d(i,j) + d(j,k).
        """
        print("\n=== Test 1.4: Inégalité triangulaire ===")
        
        graphe = GrapheRoutier()
        
        # Créer un triangle de points
        graphe.ajouter_sommet(PointCollecte(0, 0.0, 0.0, "A"))
        graphe.ajouter_sommet(PointCollecte(1, 3.0, 0.0, "B"))
        graphe.ajouter_sommet(PointCollecte(2, 0.0, 4.0, "C"))
        
        # Créer les arêtes du triangle
        graphe.ajouter_arete(0, 1)  # AB = 3
        graphe.ajouter_arete(1, 2)  # BC = 5
        graphe.ajouter_arete(0, 2)  # AC = 4
        
        # Calculer la matrice
        matrice = graphe.matrice_distances()
        
        # Vérifier l'inégalité triangulaire pour tous les triplets
        n = len(matrice)
        violations = []
        
        for i in range(n):
            for j in range(n):
                for k in range(n):
                    if i != j and j != k and i != k:
                        d_ik = matrice[i][k]
                        d_ij = matrice[i][j]
                        d_jk = matrice[j][k]
                        
                        if d_ik > d_ij + d_jk + 1e-9:  # Tolérance pour les flottants
                            violations.append((i, j, k, d_ik, d_ij, d_jk))
        
        assert len(violations) == 0, f"Inégalité triangulaire violée pour: {violations}"
        
        print("✓ Inégalité triangulaire vérifiée pour tous les triplets")
        print(f"  - d(0,2) = {matrice[0][2]:.2f}")
        print(f"  - d(0,1) + d(1,2) = {matrice[0][1]:.2f} + {matrice[1][2]:.2f} = {matrice[0][1] + matrice[1][2]:.2f}")
        return True
    
    @staticmethod
    def test_integration_io():
        """
        Test d'intégration: Charger depuis JSON, calculer, sauvegarder.
        """
        print("\n=== Test d'Intégration I/O ===")
        
        # Créer un fichier temporaire
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False, encoding='utf-8') as f:
            fichier_input = f.name
            donnees = {
                "depot": {"id": 0, "x": 0.0, "y": 0.0, "nom": "Dépôt"},
                "points_collecte": [
                    {"id": 1, "x": 3.0, "y": 4.0, "nom": "Point A"},
                    {"id": 2, "x": 6.0, "y": 0.0, "nom": "Point B"},
                ],
                "connexions": [
                    {"depart": 0, "arrivee": 1, "distance": None},  # Sera calculé: 5.0
                    {"depart": 1, "arrivee": 2, "distance": None},  # Sera calculé: 5.0
                ]
            }
            json.dump(donnees, f)
        
        try:
            # Charger et construire le graphe
            donnees_chargees = charger_donnees(fichier_input)
            graphe = construire_graphe(donnees_chargees)
            
            # Calculer la matrice
            matrice = graphe.matrice_distances()
            
            # Vérifier les distances
            # d(0,1) = sqrt(3² + 4²) = 5
            # d(1,2) = sqrt(3² + 4²) = 5
            # d(0,2) = d(0,1) + d(1,2) = 10 (via le chemin 0-1-2)
            
            assert abs(matrice[0][1] - 5.0) < 0.01, f"d(0,1) devrait être ~5.0, obtenu: {matrice[0][1]}"
            assert abs(matrice[1][2] - 5.0) < 0.01, f"d(1,2) devrait être ~5.0, obtenu: {matrice[1][2]}"
            assert abs(matrice[0][2] - 10.0) < 0.01, f"d(0,2) devrait être ~10.0, obtenu: {matrice[0][2]}"
            
            # Sauvegarder les résultats
            with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False, encoding='utf-8') as f:
                fichier_output = f.name
            
            resultats = {
                "matrice_distances": matrice,
                "chemins_calcules": []
            }
            sauvegarder_resultats(fichier_output, resultats)
            
            # Vérifier que le fichier a été créé et peut être rechargé
            assert os.path.exists(fichier_output), "Le fichier de sortie n'a pas été créé"
            
            with open(fichier_output, 'r', encoding='utf-8') as f:
                resultats_recharges = json.load(f)
            
            assert "matrice_distances" in resultats_recharges, "Clé 'matrice_distances' manquante"
            
            print("✓ Test d'intégration I/O réussi")
            print(f"  - Matrice 3×3 calculée et sauvegardée")
            print(f"  - d(0,1) = {matrice[0][1]:.2f} (attendu: 5.0)")
            print(f"  - d(0,2) = {matrice[0][2]:.2f} (attendu: 10.0)")
            
            # Nettoyage
            os.unlink(fichier_output)
            
        finally:
            os.unlink(fichier_input)
        
        return True

def run_all_tests():
    """Exécute tous les tests."""
    print("=" * 50)
    print("TESTS DE VALIDATION - NIVEAU 1")
    print("=" * 50)
    
    tests = [
        TestNiveau1.test_1_1_charger_10_points,
        TestNiveau1.test_1_2_chemin_0_5,
        TestNiveau1.test_1_3_symetrie,
        TestNiveau1.test_1_4_inegalite_triangulaire,
        TestNiveau1.test_integration_io,
    ]
    
    results = []
    for test in tests:
        try:
            result = test()
            results.append((test.__name__, True, None))
        except Exception as e:
            results.append((test.__name__, False, str(e)))
            print(f"✗ ÉCHEC: {e}")
    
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
