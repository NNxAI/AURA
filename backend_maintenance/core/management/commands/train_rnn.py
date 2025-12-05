"""
MODÈLE RNN (LSTM) POUR LA PRÉDICTION DE PANNES
===============================================
Ce script utilise un réseau de neurones récurrent (LSTM) au lieu de l'ensemble learning,
tout en conservant les mêmes pratiques de traitement des données.
"""

import os
import pandas as pd
import joblib
import numpy as np
import json
from django.core.management.base import BaseCommand
from django.conf import settings
from core.models import SensorData, FailureEvent, NewFailureEvent
from core.utils.data_cleaning import SensorDataCleaner, StratifiedTemporalSplitter

from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.metrics import classification_report, confusion_matrix
from sklearn.utils import shuffle
from imblearn.over_sampling import SMOTE

import tensorflow as tf
from tensorflow import keras
from tensorflow.keras import layers, models, callbacks
from tensorflow.keras.utils import to_categorical

class Command(BaseCommand):
    help = 'Entraînement LSTM (RNN) pour la prédiction de pannes MM'

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('>>> Démarrage du pipeline RNN/LSTM...'))

        # ✅ TOUS LES CAPTEURS DISPONIBLES
        base_cols = [
            'current_intensity',
            'temperature_motor',
            'temperature_opposite',
            'vibration_motor',
            'vibration_opposite',
            'opening_flaps',
        ]
        
        self.stdout.write(self.style.SUCCESS(f'✅ Utilisation de {len(base_cols)}/6 capteurs'))

        # ====================================================
        # 1. CHARGEMENT & NETTOYAGE
        # ====================================================
        self.stdout.write('\n📦 1. Chargement et nettoyage des données...')
        qs = SensorData.objects.all().values('timestamp', *base_cols)
        df = pd.DataFrame(list(qs))

        if df.empty:
            self.stdout.write(self.style.ERROR('Aucune donnée. Lancez ingest_full_data d\'abord.'))
            return

        df['timestamp'] = pd.to_datetime(df['timestamp'])
        df = df.sort_values('timestamp')
        
        # Nettoyage strict
        cleaner = SensorDataCleaner(verbose=True)
        df = cleaner.clean_sensor_data(df)
        
        if df.empty:
            self.stdout.write(self.style.ERROR('Aucune donnée après nettoyage.'))
            return
        
        # ====================================================
        # 2. ÉTIQUETAGE (FOCUS SUR MM UNIQUEMENT)
        # ====================================================
        self.stdout.write('🏷️  2. Étiquetage des pannes...')
        df['status'] = 'NORMAL' 
        failures = FailureEvent.objects.filter(failure_type__in=['MM'])
        NewFailureEvents = NewFailureEvent.objects.filter(failure_type__in=['MM'])

        all_failures = list(failures) + list(NewFailureEvents)
        self.stdout.write(f"   → {len(failures)} pannes historiques (Excel)")
        self.stdout.write(f"   → {len(NewFailureEvents)} nouvelles pannes signalées (Retraining)")

        # Fenêtre de prédiction: 24h avant panne (pas plus)
        PREDICTION_WINDOW = pd.Timedelta(hours=24)

        count_mm = 0
        for failure in all_failures:
            start = failure.start_time
            end = failure.end_time if failure.end_time else pd.Timestamp.now(tz=start.tzinfo)
            danger_start = start - PREDICTION_WINDOW
            danger_end = end
            mask_danger = (df['timestamp'] >= danger_start) & (df['timestamp'] <= danger_end)
            df.loc[mask_danger, 'status'] = 'MM'
            count_mm += 1

        self.stdout.write(f"   → {count_mm} pannes MM balisées")

        sensor_min_time = df['timestamp'].min()
        sensor_max_time = df['timestamp'].max()
        self.stdout.write(f"   → Données capteurs: {sensor_min_time} → {sensor_max_time}\n")
        
        base_cols_list = base_cols.copy()

        # ====================================================
        # 3. SPLIT HYBRIDE: TEMPORAL + STRATIFIED SHUFFLING
        # ====================================================
        self.stdout.write('✂️  3. Split Hybride (Temporal + Stratified Shuffling)...')
        
        splitter = StratifiedTemporalSplitter(
            train_ratio=0.75,
            n_temporal_blocks=4,
            sampling_rate=0.9,
            random_state=42,
            verbose=True
        )
        
        train_df, test_df = splitter.split(df)
        
        # Sauvegarde de la date de coupure
        cutoff_date = test_df['timestamp'].min()
        cutoff_path = os.path.join(settings.BASE_DIR, 'core/ml_models/rnn_cutoff_date.txt')
        if not os.path.exists(os.path.dirname(cutoff_path)):
            os.makedirs(os.path.dirname(cutoff_path))
        with open(cutoff_path, 'w') as f:
            f.write(str(cutoff_date))
        
        self.stdout.write(f"📅 Date de coupure: {cutoff_date}")
        
        mm_train = len(train_df[train_df['status'] == 'MM'])
        mm_test = len(test_df[test_df['status'] == 'MM'])
        self.stdout.write(f"   → MM in train: {mm_train} | MM in test: {mm_test}\n")

        # ====================================================
        # 4. FEATURE ENGINEERING AVANCÉ (DRIFT)
        # ====================================================
        self.stdout.write('⚙️  4. Calcul du "Drift" (Dérive) - Sans Data Leakage...')
        
        SHORT_WINDOW = 6
        LONG_WINDOW = 144
        
        def add_drift_features(df_input, base_columns):
            """Ajoute les features de drift à un DataFrame."""
            df_copy = df_input.copy()
            feature_list = [] + base_columns
            
            for col in base_columns:
                series = pd.to_numeric(df_copy[col], errors='coerce')
                series = series.interpolate(method='linear').bfill()
                
                df_copy[f'{col}_short'] = series.rolling(window=SHORT_WINDOW).mean()
                df_copy[f'{col}_long'] = series.rolling(window=LONG_WINDOW).mean()
                df_copy[f'{col}_drift'] = df_copy[f'{col}_short'] - df_copy[f'{col}_long']
                
                feature_list.append(f'{col}_drift')
                feature_list.append(f'{col}_short')
            
            df_copy = df_copy.dropna()
            return df_copy, feature_list
        
        self.stdout.write('   → Feature engineering sur TRAIN set...')
        train_df, final_features = add_drift_features(train_df, base_cols_list)
        
        self.stdout.write('   → Feature engineering sur TEST set...')
        test_df, _ = add_drift_features(test_df, base_cols_list)
        
        self.stdout.write(f'   ✓ Features: {len(final_features)} (base + drift + short)\n')

        # 🔀 SHUFFLING du Training Set
        self.stdout.write('🔀 Shuffling du training set...')
        train_df = shuffle(train_df, random_state=42)
        self.stdout.write(f"   → {len(train_df):,} lignes mélangées\n")

        X_train = train_df[final_features]
        y_train = train_df['status']
        X_test = test_df[final_features]
        y_test = test_df['status']

        # ====================================================
        # 5. ENCODAGE ET SCALING
        # ====================================================
        self.stdout.write('🔧 5. Encodage et Normalisation...')
        
        le = LabelEncoder()
        le.fit(df['status'])
        y_train_enc = le.transform(y_train)
        y_test_enc = le.transform(y_test)

        scaler = StandardScaler()
        X_train_scaled = scaler.fit_transform(X_train)
        if not X_test.empty:
            X_test_scaled = scaler.transform(X_test)
        else:
            X_test_scaled = []

        # ====================================================
        # 5.5. SMOTE: ÉQUILIBRAGE SYNTHÉTIQUE
        # ====================================================
        self.stdout.write('⚖️  5.5 Application SMOTE (équilibrage synthétique)...')
        
        mm_count_before = np.sum(y_train_enc == le.transform(['MM'])[0])
        normal_count_before = np.sum(y_train_enc == le.transform(['NORMAL'])[0])
        self.stdout.write(f'   Avant SMOTE: MM={mm_count_before:,}, NORMAL={normal_count_before:,}')
        
        smote = SMOTE(sampling_strategy=1.0, random_state=42, k_neighbors=5)
        X_train_scaled, y_train_enc = smote.fit_resample(X_train_scaled, y_train_enc)
        
        mm_count_after = np.sum(y_train_enc == le.transform(['MM'])[0])
        normal_count_after = np.sum(y_train_enc == le.transform(['NORMAL'])[0])
        self.stdout.write(f'   Après SMOTE: MM={mm_count_after:,}, NORMAL={normal_count_after:,}')
        self.stdout.write(f'   ✅ {mm_count_after - mm_count_before:,} exemples MM synthétiques créés\n')

        # ====================================================
        # 6. PRÉPARATION DES SÉQUENCES POUR LSTM
        # ====================================================
        self.stdout.write('🔄 6. Création des séquences temporelles pour LSTM...')
        
        # Paramètres du LSTM
        SEQUENCE_LENGTH = 10  # Nombre de pas de temps à regarder en arrière
        
        def create_sequences(X, y, seq_length):
            """Crée des séquences temporelles pour LSTM."""
            Xs, ys = [], []
            for i in range(len(X) - seq_length):
                Xs.append(X[i:i+seq_length])
                ys.append(y[i+seq_length])
            return np.array(Xs), np.array(ys)
        
        # Créer les séquences
        X_train_seq, y_train_seq = create_sequences(X_train_scaled, y_train_enc, SEQUENCE_LENGTH)
        X_test_seq, y_test_seq = create_sequences(X_test_scaled, y_test_enc, SEQUENCE_LENGTH)
        
        self.stdout.write(f'   ✓ Train sequences: {X_train_seq.shape}')
        self.stdout.write(f'   ✓ Test sequences: {X_test_seq.shape}')
        
        # Convertir les labels en catégories one-hot
        n_classes = len(le.classes_)
        y_train_cat = to_categorical(y_train_seq, num_classes=n_classes)
        y_test_cat = to_categorical(y_test_seq, num_classes=n_classes)
        
        self.stdout.write(f'   ✓ Nombre de classes: {n_classes}\n')

        # ====================================================
        # 7. CONSTRUCTION DU MODÈLE LSTM
        # ====================================================
        self.stdout.write('🧠 7. Construction du modèle LSTM...')
        
        # Calcul du class weight AUGMENTÉ pour favoriser la détection MM
        from sklearn.utils.class_weight import compute_class_weight
        classes = np.unique(y_train_seq)
        class_weights = compute_class_weight('balanced', classes=classes, y=y_train_seq)
        
        # IMPORTANT: Multiplier le poids de MM par 3 pour améliorer le recall
        mm_class_idx = le.transform(['MM'])[0]
        class_weights[mm_class_idx] *= 3.0  # Forcer le modèle à détecter MM
        
        class_weight_dict = {i: class_weights[i] for i in range(len(class_weights))}
        
        mm_class_idx = le.transform(['MM'])[0]
        normal_class_idx = le.transform(['NORMAL'])[0]
        
        self.stdout.write(f'   ⚖️  Class weights:')
        self.stdout.write(f'      MM (class {mm_class_idx}): {class_weight_dict[mm_class_idx]:.2f}')
        self.stdout.write(f'      NORMAL (class {normal_class_idx}): {class_weight_dict[normal_class_idx]:.2f}')
        
        # Architecture LSTM avec dropout RÉDUIT pour améliorer le recall
        model = models.Sequential([
            # Première couche LSTM avec dropout
            layers.LSTM(128, return_sequences=True, input_shape=(SEQUENCE_LENGTH, len(final_features))),
            layers.Dropout(0.2),  # Réduit de 0.3 à 0.2
            layers.BatchNormalization(),
            
            # Deuxième couche LSTM
            layers.LSTM(64, return_sequences=True),
            layers.Dropout(0.2),  # Réduit de 0.3 à 0.2
            layers.BatchNormalization(),
            
            # Troisième couche LSTM (dernière)
            layers.LSTM(32, return_sequences=False),
            layers.Dropout(0.2),  # Réduit de 0.3 à 0.2
            layers.BatchNormalization(),
            
            # Couches denses
            layers.Dense(64, activation='relu'),
            layers.Dropout(0.2),  # Réduit de 0.3 à 0.2
            
            layers.Dense(32, activation='relu'),
            layers.Dropout(0.1),  # Réduit de 0.2 à 0.1
            
            # Couche de sortie
            layers.Dense(n_classes, activation='softmax')
        ])
        
        # Compilation avec learning rate plus élevé pour convergence plus rapide
        model.compile(
            optimizer=keras.optimizers.Adam(learning_rate=0.002),  # Augmenté de 0.001 à 0.002
            loss='categorical_crossentropy',
            metrics=[
                'accuracy', 
                keras.metrics.Precision(name='precision'),
                keras.metrics.Recall(name='recall')
            ]
        )
        
        self.stdout.write('   ✓ Architecture LSTM créée:')
        model.summary(print_fn=lambda x: self.stdout.write(f'      {x}'))

        # ====================================================
        # 8. ENTRAÎNEMENT
        # ====================================================
        self.stdout.write('\n🚀 8. Entraînement du modèle LSTM...')
        
        # Callbacks
        early_stop = callbacks.EarlyStopping(
            monitor='val_loss',
            patience=15,
            restore_best_weights=True,
            verbose=1
        )
        
        reduce_lr = callbacks.ReduceLROnPlateau(
            monitor='val_loss',
            factor=0.5,
            patience=5,
            min_lr=1e-7,
            verbose=1
        )
        
        # Entraînement avec batch_size plus petit pour meilleure convergence
        history = model.fit(
            X_train_seq, y_train_cat,
            validation_data=(X_test_seq, y_test_cat),
            epochs=100,
            batch_size=32,  # Réduit de 64 à 32 pour meilleure précision
            class_weight=class_weight_dict,
            callbacks=[early_stop, reduce_lr],
            verbose=1
        )
        
        self.stdout.write(self.style.SUCCESS('\n✅ Entraînement terminé!'))

        # ====================================================
        # 9. ÉVALUATION
        # ====================================================
        self.stdout.write('\n📊 9. Évaluation du modèle...')
        
        # Prédictions
        y_pred_proba = model.predict(X_test_seq, verbose=0)
        y_pred = np.argmax(y_pred_proba, axis=1)
        y_test_decoded = np.argmax(y_test_cat, axis=1)
        
        # Rapport de classification
        self.stdout.write('\n📈 Classification Report:')
        report = classification_report(
            y_test_decoded,
            y_pred,
            target_names=le.classes_,
            labels=range(len(le.classes_)),
            zero_division=0
        )
        print(report)
        
        # Matrice de confusion
        cm = confusion_matrix(y_test_decoded, y_pred)
        self.stdout.write('\n📊 Matrice de Confusion:')
        self.stdout.write(f'   {le.classes_}')
        for i, row in enumerate(cm):
            self.stdout.write(f'   {le.classes_[i]}: {row}')
        
        # Analyse détaillée MM
        mm_predictions = (y_pred == le.transform(['MM'])[0]).sum()
        mm_actual = (y_test_decoded == le.transform(['MM'])[0]).sum()
        
        self.stdout.write(f'\n🔍 Analyse de détection MM:')
        self.stdout.write(f'   Pannes MM réelles: {mm_actual}')
        self.stdout.write(f'   Pannes MM prédites: {mm_predictions}')
        
        if mm_predictions == 0:
            self.stdout.write(self.style.WARNING('   ⚠️  ATTENTION: Modèle ne prédit AUCUNE panne MM!'))
        else:
            # Calculer les vrais positifs
            mm_class = le.transform(['MM'])[0]
            true_positives = np.sum((y_test_decoded == mm_class) & (y_pred == mm_class))
            self.stdout.write(f'   Vrais positifs MM: {true_positives}')
            if mm_actual > 0:
                recall_mm = true_positives / mm_actual
                self.stdout.write(f'   Recall MM: {recall_mm*100:.2f}%')

        # ====================================================
        # 10. SAUVEGARDE
        # ====================================================
        self.stdout.write('\n💾 10. Sauvegarde des modèles...')
        
        models_dir = os.path.join(settings.BASE_DIR, 'core/ml_models')
        if not os.path.exists(models_dir):
            os.makedirs(models_dir)
        
        # Sauvegarder le modèle LSTM
        model_path = os.path.join(models_dir, 'rnn_model.keras')
        model.save(model_path)
        self.stdout.write(f'   ✓ Modèle LSTM: {model_path}')
        
        # Sauvegarder le scaler
        scaler_path = os.path.join(models_dir, 'rnn_scaler.pkl')
        joblib.dump(scaler, scaler_path)
        self.stdout.write(f'   ✓ Scaler: {scaler_path}')
        
        # Sauvegarder le label encoder
        le_path = os.path.join(models_dir, 'rnn_label_encoder.pkl')
        joblib.dump(le, le_path)
        self.stdout.write(f'   ✓ Label Encoder: {le_path}')
        
        # Sauvegarder la liste des features
        features_path = os.path.join(models_dir, 'rnn_features_list.pkl')
        joblib.dump(final_features, features_path)
        self.stdout.write(f'   ✓ Features list: {features_path}')
        
        # Sauvegarder les métadonnées
        metadata = {
            'sequence_length': SEQUENCE_LENGTH,
            'n_features': len(final_features),
            'n_classes': n_classes,
            'classes': le.classes_.tolist(),
            'feature_cols': final_features,
            'short_window': SHORT_WINDOW,
            'long_window': LONG_WINDOW,
            'train_size': len(X_train_seq),
            'test_size': len(X_test_seq),
            'cutoff_date': str(cutoff_date)
        }
        
        metadata_path = os.path.join(models_dir, 'rnn_metadata.json')
        with open(metadata_path, 'w') as f:
            json.dump(metadata, f, indent=2)
        self.stdout.write(f'   ✓ Metadata: {metadata_path}')
        
        self.stdout.write(self.style.SUCCESS('\n✅ TERMINÉ - Pipeline RNN/LSTM'))
        self.stdout.write(f'   📁 Modèles sauvegardés dans: {models_dir}')
        self.stdout.write(f'   📈 Features: {len(final_features)} (avec drift)')
        self.stdout.write(f'   🔢 Sequence length: {SEQUENCE_LENGTH}')
        self.stdout.write(f'   🎯 Architecture: LSTM 3 couches (128→64→32)')
        self.stdout.write(f'   🔀 Shuffling: Par blocs temporels + SMOTE')
        self.stdout.write(f'   📊 Train: {len(X_train_seq):,} séquences | Test: {len(X_test_seq):,} séquences\n')
