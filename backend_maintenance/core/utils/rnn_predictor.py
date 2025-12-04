"""
RNN PREDICTOR UTILITY
=====================
Utilitaire pour charger et utiliser le modèle RNN/LSTM pour les prédictions.
"""

import os
import json
import joblib
import numpy as np
import pandas as pd
from django.conf import settings

try:
    from tensorflow import keras
    KERAS_AVAILABLE = True
except ImportError:
    KERAS_AVAILABLE = False
    print("⚠️ TensorFlow non disponible. Installez-le avec: pip install tensorflow")


class RNNPredictor:
    """Gestionnaire de prédiction RNN/LSTM."""
    
    def __init__(self):
        self.model = None
        self.scaler = None
        self.label_encoder = None
        self.metadata = None
        self.features_list = None
        self.sequence_buffer = []  # Buffer pour stocker les séquences
        self.is_loaded = False
        
    def load_models(self, models_dir=None):
        """Charge le modèle RNN et ses dépendances."""
        if not KERAS_AVAILABLE:
            print("⚠️ TensorFlow non disponible, impossible de charger le modèle RNN")
            return False
            
        if models_dir is None:
            models_dir = os.path.join(settings.BASE_DIR, 'core/ml_models')
        
        try:
            # Chemins des fichiers
            model_path = os.path.join(models_dir, 'rnn_model.keras')
            scaler_path = os.path.join(models_dir, 'rnn_scaler.pkl')
            le_path = os.path.join(models_dir, 'rnn_label_encoder.pkl')
            features_path = os.path.join(models_dir, 'rnn_features_list.pkl')
            metadata_path = os.path.join(models_dir, 'rnn_metadata.json')
            
            # Vérifier l'existence des fichiers
            required_files = [model_path, scaler_path, le_path, features_path, metadata_path]
            if not all(os.path.exists(f) for f in required_files):
                print("⚠️ Certains fichiers du modèle RNN sont manquants")
                return False
            
            # Charger les modèles
            self.model = keras.models.load_model(model_path)
            self.scaler = joblib.load(scaler_path)
            self.label_encoder = joblib.load(le_path)
            self.features_list = joblib.load(features_path)
            
            with open(metadata_path, 'r') as f:
                self.metadata = json.load(f)
            
            self.is_loaded = True
            print(f"✅ Modèle RNN chargé avec succès")
            print(f"   - Séquence length: {self.metadata['sequence_length']}")
            print(f"   - Features: {self.metadata['n_features']}")
            print(f"   - Classes: {self.metadata['classes']}")
            
            return True
            
        except Exception as e:
            print(f"❌ Erreur lors du chargement du modèle RNN: {e}")
            return False
    
    def prepare_features(self, sensor_data, historical_data=None):
        """
        Prépare les features à partir des données capteurs.
        
        Args:
            sensor_data: dict avec les valeurs des capteurs
            historical_data: DataFrame optionnel avec l'historique récent
            
        Returns:
            numpy array avec les features préparées
        """
        if not self.is_loaded:
            raise ValueError("Le modèle RNN n'est pas chargé")
        
        # Colonnes de base
        base_cols = [
            'current_intensity',
            'temperature_motor',
            'temperature_opposite',
            'vibration_motor',
            'vibration_opposite',
            'opening_flaps',
        ]
        
        # Si pas d'historique, on ne peut pas calculer les features
        if historical_data is None or historical_data.empty:
            return None, ["Pas assez d'historique pour calculer les features"]
        
        # Ajouter la donnée courante à l'historique
        current_row = pd.DataFrame([sensor_data])
        df = pd.concat([historical_data, current_row], ignore_index=True)
        
        # Paramètres de fenêtrage (doivent correspondre à l'entraînement)
        SHORT_WINDOW = 6
        LONG_WINDOW = 144
        
        # Calcul des features de drift
        feature_vector = {}
        warnings = []
        
        for col in base_cols:
            if col not in df.columns:
                warnings.append(f"Colonne {col} manquante")
                continue
                
            series = pd.to_numeric(df[col], errors='coerce')
            series = series.interpolate(method='linear').bfill()
            
            # Moyennes glissantes
            short = series.rolling(window=SHORT_WINDOW, min_periods=1).mean()
            long = series.rolling(window=LONG_WINDOW, min_periods=1).mean()
            drift = short - long
            
            # Valeurs de la dernière ligne
            feature_vector[col] = series.iloc[-1]
            feature_vector[f'{col}_short'] = short.iloc[-1]
            feature_vector[f'{col}_drift'] = drift.iloc[-1]
        
        # Construire le vecteur ordonné selon features_list
        ordered_values = []
        for feature_name in self.features_list:
            val = feature_vector.get(feature_name, 0.0)
            if pd.isna(val) or np.isinf(val):
                val = 0.0
                warnings.append(f"Valeur invalide pour {feature_name}, utilisation de 0")
            ordered_values.append(float(val))
        
        return np.array(ordered_values), warnings
    
    def predict(self, sensor_data, historical_data=None):
        """
        Fait une prédiction avec le modèle RNN.
        
        Args:
            sensor_data: dict avec les valeurs des capteurs actuelles
            historical_data: DataFrame avec l'historique récent
            
        Returns:
            dict avec la prédiction et les informations associées
        """
        if not self.is_loaded:
            return {
                'error': 'Modèle RNN non chargé',
                'status': 'ERROR'
            }
        
        # Préparer les features
        features, warnings = self.prepare_features(sensor_data, historical_data)
        
        if features is None:
            return {
                'error': 'Impossible de préparer les features',
                'warnings': warnings,
                'status': 'ERROR'
            }
        
        # Normaliser les features
        features_scaled = self.scaler.transform([features])
        
        # Ajouter au buffer de séquences
        self.sequence_buffer.append(features_scaled[0])
        
        # Maintenir la taille du buffer
        sequence_length = self.metadata['sequence_length']
        if len(self.sequence_buffer) > sequence_length:
            self.sequence_buffer.pop(0)
        
        # Si pas assez de données pour une séquence complète
        if len(self.sequence_buffer) < sequence_length:
            return {
                'status': 'WAITING',
                'message': f'Collecte de données en cours ({len(self.sequence_buffer)}/{sequence_length})',
                'warnings': warnings
            }
        
        # Créer la séquence
        sequence = np.array([self.sequence_buffer])
        
        # Faire la prédiction
        predictions = self.model.predict(sequence, verbose=0)
        predicted_class_idx = np.argmax(predictions[0])
        confidence = float(predictions[0][predicted_class_idx] * 100)
        
        # Décoder la classe
        predicted_label = self.label_encoder.classes_[predicted_class_idx]
        
        # Préparer le résultat
        result = {
            'status': predicted_label,
            'confidence': confidence,
            'probabilities': {
                self.label_encoder.classes_[i]: float(predictions[0][i] * 100)
                for i in range(len(self.label_encoder.classes_))
            },
            'warnings': warnings
        }
        
        return result
    
    def reset_buffer(self):
        """Réinitialise le buffer de séquences."""
        self.sequence_buffer = []


# Instance globale
_rnn_predictor = None


def get_rnn_predictor():
    """Retourne l'instance singleton du RNN predictor."""
    global _rnn_predictor
    if _rnn_predictor is None:
        _rnn_predictor = RNNPredictor()
        _rnn_predictor.load_models()
    return _rnn_predictor
