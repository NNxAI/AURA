import os
import pandas as pd
import joblib
import numpy as np
from django.core.management.base import BaseCommand
from django.conf import settings
from core.models import SensorData, FailureEvent, NewFailureEvent
from core.utils.data_cleaning import SensorDataCleaner, StratifiedTemporalSplitter

from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.metrics import classification_report
from sklearn.utils import shuffle
from imblearn.over_sampling import SMOTE

class Command(BaseCommand):
    help = 'Entraînement OPTIMISÉ (Focus MM + Drift Detection + Split Hybride Temporal-Stratifié)'

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('>>> Démarrage du pipeline IA AURA (Split Hybride: Temporal + Stratifié)...'))

        # ✅ TOUS LES CAPTEURS DISPONIBLES (à partir d'avril 2019, ligne ~50k)
        base_cols = [
            'current_intensity',      # ✅ Disponible dès mars 2019
            'temperature_motor',      # ✅ Disponible dès mars 2019
            'temperature_opposite',   # ✅ Disponible à partir d'avril 2019
            'vibration_motor',        # ✅ Disponible à partir d'avril 2019
            'vibration_opposite',     # ✅ Disponible à partir d'avril 2019
            'opening_flaps',          # ✅ Disponible à partir d'avril 2019
        ]
        
        self.stdout.write(self.style.SUCCESS(f'✅ Mode données complètes : {len(base_cols)}/6 capteurs disponibles'))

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
        
        # 🔥 NOUVEAU: Nettoyage strict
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
        # ON NE PREND QUE LES PANNES MÉCANIQUES (MM)
        failures = FailureEvent.objects.filter(failure_type__in=['MM'])
        
        NewFailureEvents = NewFailureEvent.objects.filter(failure_type__in=['MM'])

        all_failures = list(failures) + list(NewFailureEvents)
        self.stdout.write(f"   → {len(failures)} pannes historiques (Excel)")
        self.stdout.write(f"   → {len(NewFailureEvents)} nouvelles pannes signalées (Retraining)")

        PREDICTION_WINDOW = pd.Timedelta(hours=24)

        count_mm = 0
        for failure in all_failures:
            start = failure.start_time
            end = failure.end_time if failure.end_time else pd.Timestamp.now(tz=start.tzinfo)
            # 24h avant -> Fin panne
            danger_start = start - PREDICTION_WINDOW
            danger_end = end
            mask_danger = (df['timestamp'] >= danger_start) & (df['timestamp'] <= danger_end)
            df.loc[mask_danger, 'status'] = 'MM'
            count_mm += 1

        self.stdout.write(f"   → {count_mm} pannes MM balisées")

        # Get sensor data time range for reference
        sensor_min_time = df['timestamp'].min()
        sensor_max_time = df['timestamp'].max()
        self.stdout.write(f"   → Données capteurs: {sensor_min_time} → {sensor_max_time}\n")
        
        # Liste des colonnes de base (avant feature engineering)
        base_cols_list = base_cols.copy()

        # ====================================================
        # 3. SPLIT HYBRIDE: TEMPORAL + STRATIFIED SHUFFLING
        # ====================================================
        self.stdout.write('✂️  3. Split Hybride (Temporal + Stratified Shuffling)...')
        
        splitter = StratifiedTemporalSplitter(
            train_ratio=0.75,
            n_temporal_blocks=4,     # Découper le train en 4 quartiles temporels
            sampling_rate=0.9,       # Garder 90% de chaque bloc (diversité)
            random_state=42,
            verbose=True
        )
        
        train_df, test_df = splitter.split(df)
        
        # Sauvegarde de la date de coupure (timestamp min du test set)
        cutoff_date = test_df['timestamp'].min()
        cutoff_path = os.path.join(settings.BASE_DIR, 'core/ml_models/cutoff_date.txt')
        if not os.path.exists(os.path.dirname(cutoff_path)):
            os.makedirs(os.path.dirname(cutoff_path))
        with open(cutoff_path, 'w') as f:
            f.write(str(cutoff_date))
        
        self.stdout.write(f"📅 Date de coupure: {cutoff_date}")
        
        # Statistiques sur les classes
        mm_train = len(train_df[train_df['status'] == 'MM'])
        mm_test = len(test_df[test_df['status'] == 'MM'])
        self.stdout.write(f"   → MM in train: {mm_train} | MM in test: {mm_test}\n")

        # ====================================================
        # 4. FEATURE ENGINEERING AVANCÉ (DRIFT) - APRÈS SPLIT!
        # ====================================================
        self.stdout.write('⚙️  4. Calcul du "Drift" (Dérive) - Sans Data Leakage...')
        
        # Court terme (ex: 1 heure si 1 point = 10min)
        SHORT_WINDOW = 6 
        # Long terme (ex: 24 heures si 1 point = 10min)
        LONG_WINDOW = 144
        
        def add_drift_features(df_input, base_columns):
            """Ajoute les features de drift à un DataFrame."""
            df_copy = df_input.copy()
            feature_list = [] + base_columns
            
            for col in base_columns:
                # Conversion en numérique
                series = pd.to_numeric(df_copy[col], errors='coerce')
                series = series.interpolate(method='linear').bfill()
                
                # Moyenne Court Terme
                df_copy[f'{col}_short'] = series.rolling(window=SHORT_WINDOW).mean()
                # Moyenne Long Terme
                df_copy[f'{col}_long'] = series.rolling(window=LONG_WINDOW).mean()
                
                # Le Drift
                df_copy[f'{col}_drift'] = df_copy[f'{col}_short'] - df_copy[f'{col}_long']
                
                feature_list.append(f'{col}_drift')
                feature_list.append(f'{col}_short')
            
            # Nettoyage des NaN
            df_copy = df_copy.dropna()
            return df_copy, feature_list
        
        # Appliquer le feature engineering séparément sur train et test
        self.stdout.write('   → Feature engineering sur TRAIN set...')
        train_df, final_features = add_drift_features(train_df, base_cols_list)
        
        self.stdout.write('   → Feature engineering sur TEST set...')
        test_df, _ = add_drift_features(test_df, base_cols_list)
        
        self.stdout.write(f'   ✓ Features: {len(final_features)} (base + drift + short)\n')

        # 🔀 SHUFFLING du Training Set (pour randomisation supplémentaire)
        self.stdout.write('🔀 Shuffling du training set...')
        train_df = shuffle(train_df, random_state=42)
        self.stdout.write(f"   → {len(train_df):,} lignes mélangées (random_state=42)\n")

        X_train = train_df[final_features]
        y_train = train_df['status']
        X_test = test_df[final_features]
        y_test = test_df['status']

        # ====================================================
        # 5. ENCODAGE ET SCALING
        # ====================================================
        self.stdout.write('🔧 5. Encodage et Normalisation...')
        
        le = LabelEncoder()
        # On fit sur tout le dataset pour connaitre toutes les classes possibles
        le.fit(df['status']) 
        y_train_enc = le.transform(y_train)
        y_test_enc = le.transform(y_test)

        scaler = StandardScaler()
        X_train_scaled = scaler.fit_transform(X_train)
        # Si le test set n'est pas vide, on le scale aussi
        if not X_test.empty:
            X_test_scaled = scaler.transform(X_test)
        else:
            X_test_scaled = []

        # ====================================================
        # 5.5. SMOTE: ÉQUILIBRAGE SYNTHÉTIQUE
        # ====================================================
        self.stdout.write('⚖️  5.5 Application SMOTE (équilibrage synthétique)...')
        
        from imblearn.over_sampling import SMOTE
        
        mm_count_before = np.sum(y_train_enc == le.transform(['MM'])[0])
        normal_count_before = np.sum(y_train_enc == le.transform(['NORMAL'])[0])
        self.stdout.write(f'   Avant SMOTE: MM={mm_count_before:,}, NORMAL={normal_count_before:,} (ratio 1:{normal_count_before//mm_count_before})')
        
        # SMOTE avec ratio 1.0 = 1 MM pour 1 NORMAL (équilibre parfait)
        smote = SMOTE(sampling_strategy=1.0, random_state=42, k_neighbors=5)
        X_train_scaled, y_train_enc = smote.fit_resample(X_train_scaled, y_train_enc)
        
        mm_count_after = np.sum(y_train_enc == le.transform(['MM'])[0])
        normal_count_after = np.sum(y_train_enc == le.transform(['NORMAL'])[0])
        self.stdout.write(f'   Après SMOTE: MM={mm_count_after:,}, NORMAL={normal_count_after:,} (ratio 1:{normal_count_after//mm_count_after})')
        self.stdout.write(f'   ✅ {mm_count_after - mm_count_before:,} exemples MM synthétiques créés')

        # ====================================================
        # 6. ENTRAINEMENT
        # ====================================================
        self.stdout.write('🤖 6. Entraînement du modèle Random Forest...')
        
        # Calcul du class_weight (léger car SMOTE a déjà équilibré)
        from sklearn.utils.class_weight import compute_class_weight
        classes = np.unique(y_train_enc)
        class_weights = compute_class_weight('balanced', classes=classes, y=y_train_enc)
        class_weight_dict = dict(zip(classes, class_weights))
        
        # Identifier quelle classe est MM et quelle est NORMAL
        mm_class_idx = le.transform(['MM'])[0]
        normal_class_idx = le.transform(['NORMAL'])[0]
        
        self.stdout.write(f'   ⚖️  Class weights après SMOTE (équilibrés):')
        self.stdout.write(f'      MM (class {mm_class_idx}): {class_weights[mm_class_idx]:.2f}')
        self.stdout.write(f'      NORMAL (class {normal_class_idx}): {class_weights[normal_class_idx]:.2f}')
        
        # Afficher la distribution des classes
        mm_count = (y_train_enc == mm_class_idx).sum()
        normal_count = (y_train_enc == normal_class_idx).sum()
        self.stdout.write(f'   📊 Distribution train: MM={mm_count:,} ({mm_count/len(y_train_enc)*100:.1f}%), NORMAL={normal_count:,} ({normal_count/len(y_train_enc)*100:.1f}%)')
        
        model = RandomForestClassifier(
            n_estimators=200,        # Plus d'arbres pour mieux apprendre
            random_state=42,
            class_weight=class_weight_dict,  # Poids calculés
            max_samples=0.8,         # Bootstrap: 80% des données par arbre (shuffling)
            bootstrap=True,          # Active le rééchantillonnage avec remise
            max_depth=15,            # Limiter la profondeur (régularisation)
            min_samples_split=10,    # Minimum pour split
            min_samples_leaf=5,      # Minimum par feuille
            n_jobs=-1
        )
        self.stdout.write('   🔀 Shuffling activé: bootstrap=True, max_samples=80%')
        self.stdout.write('   🎯 Focus MM: SMOTE (ratio 1:1 équilibre parfait) + class_weight')
        model.fit(X_train_scaled, y_train_enc)

        # Rapport
        if len(X_test_scaled) > 0:
            try:
                predictions = model.predict(X_test_scaled)
                self.stdout.write('\n📊 Classification Report:')
                report = classification_report(
                    y_test_enc, 
                    predictions, 
                    target_names=le.classes_, 
                    labels=range(len(le.classes_)),
                    zero_division=0
                )
                print(report)
                
                # Vérification de la détection de MM
                mm_predictions = (predictions == le.transform(['MM'])[0]).sum()
                mm_actual = (y_test_enc == le.transform(['MM'])[0]).sum()
                
                self.stdout.write(f'\n🔍 Analyse de détection MM:')
                self.stdout.write(f'   Pannes MM réelles: {mm_actual}')
                self.stdout.write(f'   Pannes MM prédites: {mm_predictions}')
                
                if mm_predictions == 0:
                    self.stdout.write(self.style.WARNING('   ⚠️  ATTENTION: Modèle ne prédit AUCUNE panne MM!'))
                    self.stdout.write(self.style.WARNING('   → Considérer: augmenter class_weight, SMOTE, ou ajuster seuil'))
                
                # Feature importances
                importances = model.feature_importances_
                top_features_idx = np.argsort(importances)[-5:][::-1]
                self.stdout.write(f'\n🎯 Top 5 features importantes:')
                for idx in top_features_idx:
                    self.stdout.write(f'   {final_features[idx]}: {importances[idx]:.4f}')
                
            except Exception as e:
                self.stdout.write(f"Info: Pas de rapport détaillé ({e})")

        # Sauvegarde
        self.stdout.write(self.style.SUCCESS('\n💾 Sauvegarde des modèles...'))
        models_dir = os.path.join(settings.BASE_DIR, 'core/ml_models')
        joblib.dump(model, os.path.join(models_dir, 'model.pkl'))
        joblib.dump(scaler, os.path.join(models_dir, 'aura_scaler.pkl'))
        joblib.dump(le, os.path.join(models_dir, 'aura_label_encoder.pkl'))
        # IMPORTANT: On sauvegarde la nouvelle liste de features
        joblib.dump(final_features, os.path.join(models_dir, 'aura_features_list.pkl'))
        
        self.stdout.write(self.style.SUCCESS('\n✅ TERMINÉ - Pipeline avec Split Hybride (Temporal + Stratified)'))
        self.stdout.write(f'   📁 Modèles sauvegardés dans: {models_dir}')
        self.stdout.write(f'   📈 Features: {len(final_features)} (avec drift)')
        self.stdout.write(f'   🎯 Méthode: Hybride (Temporal Split + Time-Stratified Shuffling)')
        self.stdout.write(f'   🔀 Shuffling: Par blocs temporels (4 quartiles, 90% par bloc) + Bootstrap (80%)')
        self.stdout.write(f'   🔢 Train: {len(train_df):,} | Test: {len(test_df):,}\n')