# 🌐 EcoCollect Web Interface

Interface web interactive pour le système d'optimisation des tournées de collecte des déchets.

## 🚀 Démarrage Rapide

### 1. Installation des dépendances
```bash
pip install -r requirements.txt
```

### 2. Lancement du serveur
```bash
python app.py
```

### 3. Accès à l'interface
Ouvrez votre navigateur et accédez à :
```
http://127.0.0.1:5000
```

## 📊 Fonctionnalités des 5 Niveaux

### Niveau 1: Réseau Routier
- Visualisation interactive du graphe (dépôt + points de collecte)
- Matrice des distances calculée avec Dijkstra
- Plus courts chemins affichés

### Niveau 2: Affectation Camion↔Zone
- Visualisation de l'affectation bipartite
- Statistiques de charge par camion
- Indicateurs d'utilisation

### Niveau 3: Planification Temporelle
- Diagramme de Gantt hebdomadaire
- Créneaux horaires optimisés
- Indicateurs de performance (occupation, respect horaires, congestion)

### Niveau 4: VRP Enrichi
- Tournées optimisées avec 2-Opt
- Visualisation des routes
- Métriques de performance (distance, utilisation, amélioration)

### Niveau 5: Simulation Temps Réel ⭐
- **Capteurs IoT** en temps réel avec niveaux de remplissage
- **Simulation dynamique** avec événements aléatoires
- **Métriques multi-objectifs**: CO₂, coût, satisfaction
- **Points urgents** détectés automatiquement
- Boutons Démarrer/Arrêter pour contrôler la simulation

## 🎨 Design
- Interface moderne avec Tailwind CSS
- Animations fluides et transitions
- Responsive design
- Code couleur intuitif:
  - 🟢 Normal
  - 🟡 Alerte
  - 🔴 Critique

## 📁 Structure
```
web_interface/
├── app.py                 # Serveur Flask
├── requirements.txt       # Dépendances
├── templates/
│   └── index.html        # Interface complète
└── README.md             # Ce fichier
```

## 🏆 Points Forts pour la Compétition
1. **5 niveaux entièrement fonctionnels** avec visualisations interactives
2. **Simulation temps réel** avec capteurs IoT dynamiques
3. **Design professionnel** avec gradients et animations
4. **Interface intuitive** - un clic par niveau
5. **Métriques en temps réel** pour le niveau 5
6. **Responsive** - fonctionne sur tous les écrans

## 📝 Notes
- Le serveur Flask tourne en mode debug pour le développement
- Les données sont simulées pour la démonstration
- L'interface est prête à être connectée aux API backend réelles
