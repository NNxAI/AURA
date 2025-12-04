"""
Script utilitaire pour gérer le modèle RNN
"""

import os
import sys
import django

# Setup Django
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'backend_maintenance'))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from core.utils.rnn_predictor import get_rnn_predictor
import argparse

def check_model_status():
    """Vérifie le statut du modèle RNN."""
    print("=" * 60)
    print("STATUT DU MODÈLE RNN")
    print("=" * 60)
    
    predictor = get_rnn_predictor()
    
    if predictor.is_loaded:
        print("✅ Modèle RNN chargé avec succès!\n")
        print(f"📊 Informations du modèle:")
        print(f"   - Séquence length: {predictor.metadata['sequence_length']}")
        print(f"   - Nombre de features: {predictor.metadata['n_features']}")
        print(f"   - Classes: {predictor.metadata['classes']}")
        print(f"   - Taille du train: {predictor.metadata['train_size']:,}")
        print(f"   - Taille du test: {predictor.metadata['test_size']:,}")
        print(f"   - Date de cutoff: {predictor.metadata['cutoff_date']}")
        print(f"   - Buffer actuel: {len(predictor.sequence_buffer)} éléments")
        
        print(f"\n📁 Fichiers du modèle:")
        from django.conf import settings
        models_dir = os.path.join(settings.BASE_DIR, 'core/ml_models')
        files = [
            'rnn_model.keras',
            'rnn_scaler.pkl',
            'rnn_label_encoder.pkl',
            'rnn_features_list.pkl',
            'rnn_metadata.json'
        ]
        for f in files:
            path = os.path.join(models_dir, f)
            if os.path.exists(path):
                size = os.path.getsize(path) / (1024 * 1024)  # MB
                print(f"   ✅ {f} ({size:.2f} MB)")
            else:
                print(f"   ❌ {f} (manquant)")
        
        return True
    else:
        print("❌ Modèle RNN non chargé\n")
        print("Actions recommandées:")
        print("   1. Vérifier que TensorFlow est installé:")
        print("      pip install tensorflow")
        print("   2. Entraîner le modèle:")
        print("      python manage.py train_rnn")
        return False

def reset_buffer():
    """Réinitialise le buffer de séquences."""
    print("=" * 60)
    print("RÉINITIALISATION DU BUFFER")
    print("=" * 60)
    
    predictor = get_rnn_predictor()
    
    if not predictor.is_loaded:
        print("❌ Modèle non chargé")
        return False
    
    before = len(predictor.sequence_buffer)
    predictor.reset_buffer()
    after = len(predictor.sequence_buffer)
    
    print(f"✅ Buffer réinitialisé")
    print(f"   Avant: {before} éléments")
    print(f"   Après: {after} éléments")
    return True

def show_features():
    """Affiche la liste des features utilisées."""
    print("=" * 60)
    print("FEATURES DU MODÈLE RNN")
    print("=" * 60)
    
    predictor = get_rnn_predictor()
    
    if not predictor.is_loaded:
        print("❌ Modèle non chargé")
        return False
    
    features = predictor.features_list
    print(f"\nNombre total de features: {len(features)}\n")
    
    # Grouper par type
    base_features = [f for f in features if '_' not in f]
    drift_features = [f for f in features if '_drift' in f]
    short_features = [f for f in features if '_short' in f and '_drift' not in f]
    
    print("📊 Features de base:")
    for f in base_features:
        print(f"   • {f}")
    
    print("\n📈 Features de drift:")
    for f in drift_features:
        print(f"   • {f}")
    
    print("\n⏱️  Features short (moyennes courtes):")
    for f in short_features:
        print(f"   • {f}")
    
    return True

def compare_models():
    """Compare les modèles RNN et Random Forest."""
    print("=" * 60)
    print("COMPARAISON RNN vs RANDOM FOREST")
    print("=" * 60)
    
    from django.conf import settings
    import os
    
    models_dir = os.path.join(settings.BASE_DIR, 'core/ml_models')
    
    # Vérifier RNN
    rnn_files = [
        'rnn_model.keras',
        'rnn_scaler.pkl',
        'rnn_label_encoder.pkl',
        'rnn_features_list.pkl',
        'rnn_metadata.json'
    ]
    
    # Vérifier RF
    rf_files = [
        'model.pkl',
        'aura_scaler.pkl',
        'aura_label_encoder.pkl',
        'aura_features_list.pkl'
    ]
    
    print("\n🧠 Modèle RNN/LSTM:")
    rnn_ok = True
    for f in rnn_files:
        path = os.path.join(models_dir, f)
        if os.path.exists(path):
            print(f"   ✅ {f}")
        else:
            print(f"   ❌ {f} (manquant)")
            rnn_ok = False
    
    print("\n🌲 Modèle Random Forest:")
    rf_ok = True
    for f in rf_files:
        path = os.path.join(models_dir, f)
        if os.path.exists(path):
            print(f"   ✅ {f}")
        else:
            print(f"   ❌ {f} (manquant)")
            rf_ok = False
    
    print("\n📊 Résumé:")
    if rnn_ok:
        print("   ✅ RNN/LSTM prêt")
        print("      Endpoint: POST /api/predict-rnn/")
    else:
        print("   ❌ RNN/LSTM non disponible")
        print("      Exécuter: python manage.py train_rnn")
    
    if rf_ok:
        print("   ✅ Random Forest prêt")
        print("      Endpoint: POST /api/predict/")
    else:
        print("   ❌ Random Forest non disponible")
        print("      Exécuter: python manage.py train_model")
    
    return rnn_ok or rf_ok

def main():
    parser = argparse.ArgumentParser(description='Utilitaire de gestion du modèle RNN')
    parser.add_argument('command', choices=['status', 'reset', 'features', 'compare'],
                       help='Commande à exécuter')
    
    args = parser.parse_args()
    
    if args.command == 'status':
        check_model_status()
    elif args.command == 'reset':
        reset_buffer()
    elif args.command == 'features':
        show_features()
    elif args.command == 'compare':
        compare_models()

if __name__ == '__main__':
    if len(sys.argv) == 1:
        # Pas d'arguments, afficher l'aide et le status
        print("\n🔧 UTILITAIRE DE GESTION DU MODÈLE RNN\n")
        print("Commandes disponibles:")
        print("   python rnn_utils.py status    - Vérifier le statut du modèle")
        print("   python rnn_utils.py reset     - Réinitialiser le buffer")
        print("   python rnn_utils.py features  - Afficher les features")
        print("   python rnn_utils.py compare   - Comparer RNN et RF")
        print("\nStatut actuel:\n")
        check_model_status()
    else:
        main()
