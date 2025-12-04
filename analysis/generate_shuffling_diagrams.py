"""
Visualisation du Pipeline de Shuffling AURA
Génère un diagramme explicatif du processus de shuffling multi-niveaux
"""

import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
import numpy as np

def create_shuffling_pipeline_diagram():
    """
    Crée un diagramme visuel du pipeline de shuffling à 3 niveaux.
    """
    fig, ax = plt.subplots(figsize=(14, 10))
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 12)
    ax.axis('off')
    
    # Titre principal
    ax.text(5, 11.5, 'Pipeline de Shuffling AURA - 3 Niveaux', 
            ha='center', va='top', fontsize=18, fontweight='bold')
    
    # ========== NIVEAU 0: Données Brutes ==========
    ax.text(5, 10.8, 'Données Brutes (Chronologiques)', 
            ha='center', va='top', fontsize=12, style='italic')
    
    # Représentation visuelle: ligne chronologique
    timeline_y = 10.3
    colors_original = ['#e3f2fd'] * 100  # Bleu clair
    for i, color in enumerate(colors_original):
        ax.add_patch(plt.Rectangle((0.5 + i*0.09, timeline_y), 0.09, 0.3, 
                                   color=color, edgecolor='black', linewidth=0.5))
    
    ax.text(0.2, timeline_y + 0.15, '2019-01-01', fontsize=8, va='center')
    ax.text(9.5, timeline_y + 0.15, '2019-12-31', fontsize=8, va='center', ha='right')
    
    # Flèche vers Niveau 1
    ax.annotate('', xy=(5, 9.8), xytext=(5, 10.2),
                arrowprops=dict(arrowstyle='->', lw=2, color='black'))
    
    # ========== NIVEAU 1: Stratified Temporal Split ==========
    box1_y = 8.5
    box1 = FancyBboxPatch((0.5, box1_y), 9, 1.2, 
                          boxstyle="round,pad=0.1", 
                          edgecolor='#1976d2', facecolor='#bbdefb', linewidth=2)
    ax.add_patch(box1)
    
    ax.text(5, box1_y + 1, '🔵 NIVEAU 1: Stratified Temporal Split', 
            ha='center', va='top', fontsize=13, fontweight='bold', color='#0d47a1')
    
    # Détails
    ax.text(5, box1_y + 0.6, '5% Début + 10% Milieu + 60% Aléatoire → 75% Train', 
            ha='center', va='center', fontsize=10)
    ax.text(5, box1_y + 0.3, 'Fichier: core/utils/data_cleaning.py', 
            ha='center', va='center', fontsize=9, style='italic', color='#555')
    
    # Visualisation: Split
    split_y = box1_y - 0.3
    # Début (5%) - vert
    for i in range(5):
        ax.add_patch(plt.Rectangle((0.5 + i*0.18, split_y), 0.18, 0.25, 
                                   color='#c8e6c9', edgecolor='#388e3c', linewidth=1))
    # Milieu (10%) - jaune
    for i in range(10):
        ax.add_patch(plt.Rectangle((1.5 + i*0.18, split_y), 0.18, 0.25, 
                                   color='#fff9c4', edgecolor='#f57f17', linewidth=1))
    # Aléatoire (60%) - bleu mélangé
    random_positions = np.random.choice(60, 30, replace=False)
    for i in random_positions:
        ax.add_patch(plt.Rectangle((3.5 + (i/60)*5, split_y), 0.15, 0.25, 
                                   color='#b3e5fc', edgecolor='#0277bd', linewidth=1))
    
    ax.text(0.8, split_y - 0.15, '5%', fontsize=8, ha='center', color='#388e3c', fontweight='bold')
    ax.text(2.5, split_y - 0.15, '10%', fontsize=8, ha='center', color='#f57f17', fontweight='bold')
    ax.text(6, split_y - 0.15, '60% mélangé', fontsize=8, ha='center', color='#0277bd', fontweight='bold')
    
    # Flèche vers Niveau 2
    ax.annotate('', xy=(5, 7.3), xytext=(5, 8.0),
                arrowprops=dict(arrowstyle='->', lw=2, color='black'))
    
    # ========== NIVEAU 2: Shuffling Explicite ==========
    box2_y = 6
    box2 = FancyBboxPatch((0.5, box2_y), 9, 1.2, 
                          boxstyle="round,pad=0.1", 
                          edgecolor='#f57c00', facecolor='#ffe0b2', linewidth=2)
    ax.add_patch(box2)
    
    ax.text(5, box2_y + 1, '🟡 NIVEAU 2: Shuffling Explicite du Training Set', 
            ha='center', va='top', fontsize=13, fontweight='bold', color='#e65100')
    
    # Détails
    ax.text(5, box2_y + 0.6, 'shuffle(train_df, random_state=42) → Mélange COMPLET', 
            ha='center', va='center', fontsize=10)
    ax.text(5, box2_y + 0.3, 'Fichier: train_model.py (ligne ~153)', 
            ha='center', va='center', fontsize=9, style='italic', color='#555')
    
    # Visualisation: Shuffling complet
    shuffle_y = box2_y - 0.3
    np.random.seed(42)
    colors_shuffled = ['#c8e6c9', '#fff9c4', '#b3e5fc'] * 20
    np.random.shuffle(colors_shuffled)
    for i, color in enumerate(colors_shuffled[:60]):
        ax.add_patch(plt.Rectangle((0.5 + (i/60)*9, shuffle_y), 0.14, 0.25, 
                                   color=color, edgecolor='black', linewidth=0.8))
    
    ax.text(5, shuffle_y - 0.15, '100% mélangé aléatoirement', 
            fontsize=8, ha='center', color='#e65100', fontweight='bold')
    
    # Flèche vers Niveau 3
    ax.annotate('', xy=(5, 4.8), xytext=(5, 5.5),
                arrowprops=dict(arrowstyle='->', lw=2, color='black'))
    
    # ========== NIVEAU 3: Bootstrap Random Forest ==========
    box3_y = 3.5
    box3 = FancyBboxPatch((0.5, box3_y), 9, 1.2, 
                          boxstyle="round,pad=0.1", 
                          edgecolor='#388e3c', facecolor='#c8e6c9', linewidth=2)
    ax.add_patch(box3)
    
    ax.text(5, box3_y + 1, '🟢 NIVEAU 3: Bootstrap Sampling (Random Forest)', 
            ha='center', va='top', fontsize=13, fontweight='bold', color='#1b5e20')
    
    # Détails
    ax.text(5, box3_y + 0.6, 'Chaque arbre: 80% des données (avec remise)', 
            ha='center', va='center', fontsize=10)
    ax.text(5, box3_y + 0.3, 'max_samples=0.8, bootstrap=True (ligne ~190)', 
            ha='center', va='center', fontsize=9, style='italic', color='#555')
    
    # Visualisation: Arbres avec sous-échantillons
    tree_y = box3_y - 0.4
    tree_positions = [1.5, 3.5, 5.5, 7.5]
    tree_labels = ['Arbre 1', 'Arbre 2', 'Arbre 3', '... 100']
    
    for pos, label in zip(tree_positions, tree_labels):
        # Boîte arbre
        ax.add_patch(plt.Rectangle((pos - 0.4, tree_y), 0.8, 0.5, 
                                   color='#a5d6a7', edgecolor='#2e7d32', linewidth=1.5))
        ax.text(pos, tree_y + 0.25, label, fontsize=8, ha='center', 
                va='center', fontweight='bold')
        
        # Sous-échantillon (80%)
        num_samples = int(20 * 0.8)
        sample_indices = np.random.choice(20, num_samples, replace=True)
        for i, idx in enumerate(sample_indices[:10]):  # Afficher 10
            color = ['#c8e6c9', '#fff9c4', '#b3e5fc'][idx % 3]
            ax.add_patch(plt.Rectangle((pos - 0.35 + i*0.07, tree_y - 0.15), 
                                       0.06, 0.1, color=color, edgecolor='black', linewidth=0.5))
    
    # Flèche vers résultat
    ax.annotate('', xy=(5, 2.5), xytext=(5, 3.0),
                arrowprops=dict(arrowstyle='->', lw=2, color='black'))
    
    # ========== RÉSULTAT FINAL ==========
    result_y = 1.5
    result_box = FancyBboxPatch((1, result_y), 8, 0.9, 
                                boxstyle="round,pad=0.1", 
                                edgecolor='#6a1b9a', facecolor='#e1bee7', linewidth=2.5)
    ax.add_patch(result_box)
    
    ax.text(5, result_y + 0.65, '✨ RÉSULTAT: Modèle Robuste et Généralisable', 
            ha='center', va='top', fontsize=14, fontweight='bold', color='#4a148c')
    ax.text(5, result_y + 0.35, '✅ Overfitting réduit | ✅ Variance minimisée | ✅ Reproductibilité garantie', 
            ha='center', va='center', fontsize=9)
    
    # Légende
    legend_y = 0.5
    ax.text(0.5, legend_y, 'Légende:', fontsize=10, fontweight='bold')
    
    # Couleurs
    ax.add_patch(plt.Rectangle((1, legend_y - 0.08), 0.3, 0.15, 
                               color='#c8e6c9', edgecolor='black'))
    ax.text(1.4, legend_y, 'Début (5%)', fontsize=8, va='center')
    
    ax.add_patch(plt.Rectangle((3, legend_y - 0.08), 0.3, 0.15, 
                               color='#fff9c4', edgecolor='black'))
    ax.text(3.4, legend_y, 'Milieu (10%)', fontsize=8, va='center')
    
    ax.add_patch(plt.Rectangle((5, legend_y - 0.08), 0.3, 0.15, 
                               color='#b3e5fc', edgecolor='black'))
    ax.text(5.4, legend_y, 'Aléatoire (60%)', fontsize=8, va='center')
    
    ax.add_patch(plt.Rectangle((7.5, legend_y - 0.08), 0.3, 0.15, 
                               color='#a5d6a7', edgecolor='black'))
    ax.text(7.9, legend_y, 'Arbre RF', fontsize=8, va='center')
    
    plt.tight_layout()
    
    # Sauvegarder
    plt.savefig('shuffling_pipeline_diagram.png', dpi=300, bbox_inches='tight')
    print("✅ Diagramme sauvegardé: shuffling_pipeline_diagram.png")
    
    plt.show()


def create_before_after_comparison():
    """
    Crée une comparaison visuelle avant/après shuffling.
    """
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5))
    
    # === AVANT SHUFFLING ===
    ax1.set_title('Avant Shuffling\n(Ordre Chronologique)', 
                  fontsize=14, fontweight='bold', pad=20)
    ax1.set_xlim(0, 10)
    ax1.set_ylim(0, 5)
    ax1.axis('off')
    
    # Timeline ordonnée
    y_pos = 2.5
    dates = ['Jan', 'Fév', 'Mar', 'Avr', 'Mai', 'Juin', 
             'Juil', 'Août', 'Sep', 'Oct', 'Nov', 'Déc']
    colors_gradient = plt.cm.Blues(np.linspace(0.3, 0.9, len(dates)))
    
    for i, (date, color) in enumerate(zip(dates, colors_gradient)):
        x = 0.5 + i * 0.75
        ax1.add_patch(plt.Rectangle((x, y_pos), 0.7, 0.8, 
                                    color=color, edgecolor='black', linewidth=1))
        ax1.text(x + 0.35, y_pos + 0.4, date, 
                ha='center', va='center', fontsize=9, fontweight='bold')
    
    # Annotations
    ax1.text(5, 4, '📅 Données ordonnées par date', 
            ha='center', fontsize=11, style='italic')
    ax1.text(5, 1.5, '⚠️ Risque: Patterns temporels appris', 
            ha='center', fontsize=10, color='red')
    ax1.text(5, 1, '⚠️ Autocorrélation entre observations', 
            ha='center', fontsize=10, color='red')
    
    # === APRÈS SHUFFLING ===
    ax2.set_title('Après Shuffling\n(Ordre Aléatoire)', 
                  fontsize=14, fontweight='bold', pad=20)
    ax2.set_xlim(0, 10)
    ax2.set_ylim(0, 5)
    ax2.axis('off')
    
    # Timeline mélangée
    np.random.seed(42)
    shuffled_indices = np.random.permutation(len(dates))
    shuffled_dates = [dates[i] for i in shuffled_indices]
    shuffled_colors = [colors_gradient[i] for i in shuffled_indices]
    
    for i, (date, color) in enumerate(zip(shuffled_dates, shuffled_colors)):
        x = 0.5 + i * 0.75
        ax2.add_patch(plt.Rectangle((x, y_pos), 0.7, 0.8, 
                                    color=color, edgecolor='black', linewidth=1))
        ax2.text(x + 0.35, y_pos + 0.4, date, 
                ha='center', va='center', fontsize=9, fontweight='bold')
    
    # Annotations
    ax2.text(5, 4, '🔀 Données mélangées aléatoirement', 
            ha='center', fontsize=11, style='italic')
    ax2.text(5, 1.5, '✅ Avantage: Indépendance statistique', 
            ha='center', fontsize=10, color='green')
    ax2.text(5, 1, '✅ Généralisation améliorée', 
            ha='center', fontsize=10, color='green')
    
    plt.tight_layout()
    plt.savefig('before_after_shuffling.png', dpi=300, bbox_inches='tight')
    print("✅ Comparaison sauvegardée: before_after_shuffling.png")
    
    plt.show()


if __name__ == "__main__":
    print("=" * 60)
    print("GÉNÉRATION DES DIAGRAMMES DE SHUFFLING")
    print("=" * 60)
    print()
    
    print("1. Création du diagramme du pipeline complet...")
    create_shuffling_pipeline_diagram()
    
    print("\n2. Création de la comparaison avant/après...")
    create_before_after_comparison()
    
    print("\n" + "=" * 60)
    print("✅ TERMINÉ - Diagrammes générés avec succès!")
    print("=" * 60)
    print("\nFichiers créés:")
    print("  - shuffling_pipeline_diagram.png")
    print("  - before_after_shuffling.png")
    print()
