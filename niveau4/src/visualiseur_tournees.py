import os
import csv
from typing import List, Dict
from datetime import datetime, timedelta
from tournee import Tournee
from graphe_routier import GrapheRoutier
from point_collecte import PointCollecte

class VisualiseurTournees:
    """
    Visualiseur pour les tournées de collecte.
    """
    
    def __init__(self, tournees: List[Tournee], graphe: GrapheRoutier,
                 points_data: Dict[int, PointCollecte] = None):
        """
        Initialise le visualiseur.
        
        Args:
            tournees: Liste des tournées à visualiser
            graphe: Graphe routier
            points_data: Dictionnaire des points de collecte
        """
        self.tournees = tournees
        self.graphe = graphe
        self.points_data = points_data or {}
    
    def generer_carte(self, fichier_sortie: str = "output/tournees_carte.png") -> None:
        """
        Génère une visualisation cartographique des tournées.
        
        Args:
            fichier_sortie: Chemin du fichier de sortie
        """
        try:
            import matplotlib.pyplot as plt
            import matplotlib.patches as mpatches
            
            # Créer le répertoire de sortie si nécessaire
            os.makedirs(os.path.dirname(fichier_sortie) if os.path.dirname(fichier_sortie) else ".", exist_ok=True)
            
            fig, ax = plt.subplots(figsize=(12, 10))
            
            # Couleurs pour les différentes tournées
            couleurs = ['red', 'blue', 'green', 'orange', 'purple', 'brown', 'pink', 'gray']
            
            # Dessiner les points
            for point_id, point in self.points_data.items():
                if point_id == 0:
                    # Dépôt en noir et plus gros
                    ax.plot(point.x, point.y, 'ko', markersize=15, label='Dépôt')
                    ax.annotate('DÉPÔT', (point.x, point.y), 
                               xytext=(5, 5), textcoords='offset points',
                               fontsize=10, fontweight='bold')
                else:
                    ax.plot(point.x, point.y, 'go', markersize=8, alpha=0.6)
                    ax.annotate(str(point_id), (point.x, point.y),
                               xytext=(3, 3), textcoords='offset points',
                               fontsize=8)
            
            # Dessiner les routes
            for i, tournee in enumerate(self.tournees):
                couleur = couleurs[i % len(couleurs)]
                
                # Tracer la route
                points_route = [0] + tournee.points + [0]
                
                for j in range(len(points_route) - 1):
                    p1_id = points_route[j]
                    p2_id = points_route[j + 1]
                    
                    if p1_id in self.points_data and p2_id in self.points_data:
                        p1 = self.points_data[p1_id]
                        p2 = self.points_data[p2_id]
                        
                        # Tracer la ligne
                        ax.plot([p1.x, p2.x], [p1.y, p2.y], 
                               color=couleur, linewidth=2, alpha=0.7)
                        
                        # Flèche de direction
                        if j < len(points_route) - 2:
                            ax.annotate('', xy=(p2.x, p2.y), xytext=(p1.x, p1.y),
                                       arrowprops=dict(arrowstyle='->', color=couleur, alpha=0.5))
                
                # Légende (on utilise plot invisible pour la légende)
                ax.plot([], [], color=couleur, linewidth=2, label=f'Camion {tournee.camion_id}')
            
            ax.set_xlabel('X (km)')
            ax.set_ylabel('Y (km)')
            ax.set_title('Visualisation des Tournées de Collecte')
            ax.legend(loc='upper right')
            ax.grid(True, alpha=0.3)
            
            plt.tight_layout()
            plt.savefig(fichier_sortie, dpi=150, bbox_inches='tight')
            plt.close()
            
            print(f"Carte sauvegardée: {fichier_sortie}")
            
        except ImportError:
            print("Matplotlib non disponible. Création d'un fichier texte alternatif.")
            self._generer_carte_texte(fichier_sortie.replace('.png', '.txt'))
    
    def _generer_carte_texte(self, fichier_sortie: str) -> None:
        """
        Génère une description texte des tournées.
        
        Args:
            fichier_sortie: Chemin du fichier de sortie
        """
        with open(fichier_sortie, 'w', encoding='utf-8') as f:
            f.write("VISUALISATION DES TOURNÉES (Format Texte)\n")
            f.write("=" * 50 + "\n\n")
            
            for tournee in self.tournees:
                f.write(f"Camion {tournee.camion_id}:\n")
                f.write(f"  Points: {' → '.join(map(str, [0] + tournee.points + [0]))}\n")
                f.write(f"  Distance: {tournee.distance_totale:.2f} km\n")
                f.write(f"  Durée: {tournee.duree_totale:.0f} min\n\n")
        
        print(f"Carte texte sauvegardée: {fichier_sortie}")
    
    def generer_gantt(self, fichier_sortie: str = "output/gantt_tournees.png") -> None:
        """
        Génère un diagramme de Gantt des tournées.
        
        Args:
            fichier_sortie: Chemin du fichier de sortie
        """
        try:
            import matplotlib.pyplot as plt
            import matplotlib.patches as mpatches
            
            # Créer le répertoire de sortie si nécessaire
            os.makedirs(os.path.dirname(fichier_sortie) if os.path.dirname(fichier_sortie) else ".", exist_ok=True)
            
            fig, ax = plt.subplots(figsize=(12, 8))
            
            # Couleurs
            couleurs = ['red', 'blue', 'green', 'orange', 'purple', 'brown', 'pink', 'gray']
            
            # Convertir les heures en datetime pour le Gantt
            for i, tournee in enumerate(self.tournees):
                couleur = couleurs[i % len(couleurs)]
                
                # Heure de départ et retour
                debut = datetime.strptime(tournee.heure_depart, "%H:%M")
                duree = timedelta(minutes=tournee.duree_totale)
                fin = debut + duree
                
                # Convertir en heures décimales pour l'affichage
                debut_heure = debut.hour + debut.minute / 60
                fin_heure = fin.hour + fin.minute / 60
                
                # Barre de la tournée
                ax.barh(i, fin_heure - debut_heure, left=debut_heure, 
                       height=0.6, color=couleur, alpha=0.7,
                       label=f'Camion {tournee.camion_id}')
                
                # Texte avec les détails
                ax.text(debut_heure + (fin_heure - debut_heure) / 2, i,
                       f'{tournee.heure_depart}-{tournee.heure_retour}\n'
                       f'{tournee.distance_totale:.1f}km',
                       ha='center', va='center', fontsize=8)
            
            ax.set_yticks(range(len(self.tournees)))
            ax.set_yticklabels([f'Camion {t.camion_id}' for t in self.tournees])
            ax.set_xlabel('Heure')
            ax.set_title('Diagramme de Gantt des Tournées')
            ax.set_xlim(6, 20)  # De 6h à 20h
            
            # Grille
            ax.grid(True, axis='x', alpha=0.3)
            ax.set_xticks(range(6, 21))
            
            plt.tight_layout()
            plt.savefig(fichier_sortie, dpi=150, bbox_inches='tight')
            plt.close()
            
            print(f"Gantt sauvegardé: {fichier_sortie}")
            
        except ImportError:
            print("Matplotlib non disponible. Création d'un fichier texte alternatif.")
            self._generer_gantt_texte(fichier_sortie.replace('.png', '.txt'))
    
    def _generer_gantt_texte(self, fichier_sortie: str) -> None:
        """
        Génère une description texte du Gantt.
        
        Args:
            fichier_sortie: Chemin du fichier de sortie
        """
        with open(fichier_sortie, 'w', encoding='utf-8') as f:
            f.write("DIAGRAMME DE GANTT (Format Texte)\n")
            f.write("=" * 50 + "\n\n")
            
            for tournee in self.tournees:
                f.write(f"Camion {tournee.camion_id}:\n")
                f.write(f"  Début: {tournee.heure_depart}\n")
                f.write(f"  Fin: {tournee.heure_retour}\n")
                f.write(f"  Durée: {tournee.duree_totale:.0f} min\n\n")
        
        print(f"Gantt texte sauvegardé: {fichier_sortie}")
    
    def calculer_statistiques(self) -> Dict:
        """
        Calcule des statistiques détaillées sur les tournées.
        
        Returns:
            Dict: Statistiques complètes
        """
        if not self.tournees:
            return {
                "general": {},
                "par_camion": [],
                "par_point": []
            }
        
        # Statistiques générales
        distances = [t.distance_totale for t in self.tournees]
        durees = [t.duree_totale for t in self.tournees]
        charges = [t.charge_finale for t in self.tournees]
        couts = [t.couts.get("total", 0) for t in self.tournees]
        
        stats_generales = {
            "nombre_tournees": len(self.tournees),
            "distance_totale": round(sum(distances), 2),
            "distance_moyenne": round(sum(distances) / len(distances), 2),
            "distance_min": round(min(distances), 2),
            "distance_max": round(max(distances), 2),
            "duree_moyenne": round(sum(durees) / len(durees), 1),
            "duree_totale": round(sum(durees), 1),
            "charge_totale": sum(charges),
            "charge_moyenne": round(sum(charges) / len(charges), 1),
            "cout_total": round(sum(couts), 2),
            "cout_moyen": round(sum(couts) / len(couts), 2)
        }
        
        # Statistiques par camion
        stats_par_camion = []
        for tournee in self.tournees:
            stats_par_camion.append({
                "camion_id": tournee.camion_id,
                "nombre_points": len(tournee.points),
                "distance": round(tournee.distance_totale, 2),
                "duree": round(tournee.duree_totale, 1),
                "charge": tournee.charge_finale,
                "taux_utilisation": round(tournee.charge_finale / 5000 * 100, 1),
                "cout": tournee.couts.get("total", 0),
                "heure_depart": tournee.heure_depart,
                "heure_retour": tournee.heure_retour
            })
        
        # Statistiques par point
        stats_par_point = []
        for point_id, point in self.points_data.items():
            if point_id == 0:
                continue
            
            # Compter dans combien de tournées ce point apparaît
            nb_visites = sum(1 for t in self.tournees if point_id in t.points)
            
            stats_par_point.append({
                "point_id": point_id,
                "coordonnees": {"x": point.x, "y": point.y},
                "nombre_visites": nb_visites,
                "volume": getattr(point, 'volume', 100)
            })
        
        return {
            "general": stats_generales,
            "par_camion": stats_par_camion,
            "par_point": stats_par_point
        }
    
    def sauvegarder_statistiques_csv(self, fichier_sortie: str = "output/stats_detaillees.csv") -> None:
        """
        Sauvegarde les statistiques au format CSV.
        
        Args:
            fichier_sortie: Chemin du fichier de sortie
        """
        # Créer le répertoire de sortie si nécessaire
        os.makedirs(os.path.dirname(fichier_sortie) if os.path.dirname(fichier_sortie) else ".", exist_ok=True)
        
        stats = self.calculer_statistiques()
        
        with open(fichier_sortie, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            
            # Section générale
            writer.writerow(["STATISTIQUES GÉNÉRALES"])
            writer.writerow(["Métrique", "Valeur"])
            for key, value in stats["general"].items():
                writer.writerow([key, value])
            
            writer.writerow([])
            
            # Section par camion
            writer.writerow(["STATISTIQUES PAR CAMION"])
            if stats["par_camion"]:
                headers = list(stats["par_camion"][0].keys())
                writer.writerow(headers)
                for camion_stats in stats["par_camion"]:
                    writer.writerow([camion_stats.get(h, "") for h in headers])
            
            writer.writerow([])
            
            # Section par point
            writer.writerow(["STATISTIQUES PAR POINT"])
            if stats["par_point"]:
                headers = list(stats["par_point"][0].keys())
                writer.writerow(headers)
                for point_stats in stats["par_point"]:
                    writer.writerow([point_stats.get(h, "") for h in headers])
        
        print(f"Statistiques CSV sauvegardées: {fichier_sortie}")
    
    def generer_rapport_complet(self, dossier_sortie: str = "output") -> Dict:
        """
        Génère un rapport complet avec toutes les visualisations.
        
        Args:
            dossier_sortie: Dossier de sortie
            
        Returns:
            Dict: Chemins des fichiers générés
        """
        os.makedirs(dossier_sortie, exist_ok=True)
        
        fichiers = {}
        
        # Carte
        carte_path = os.path.join(dossier_sortie, "tournees_carte.png")
        self.generer_carte(carte_path)
        fichiers["carte"] = carte_path
        
        # Gantt
        gantt_path = os.path.join(dossier_sortie, "gantt_tournees.png")
        self.generer_gantt(gantt_path)
        fichiers["gantt"] = gantt_path
        
        # Statistiques CSV
        csv_path = os.path.join(dossier_sortie, "stats_detaillees.csv")
        self.sauvegarder_statistiques_csv(csv_path)
        fichiers["statistiques"] = csv_path
        
        return fichiers
