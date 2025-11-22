import os
import pandas as pd
import joblib
from django.core.management.base import BaseCommand
from django.conf import settings
from core.models import SensorData, FailureEvent 

from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.metrics import classification_report, accuracy_score

class Command(BaseCommand):
    help = 'Extrait les données, croise avec les pannes et entraîne le modèle IA'

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('>>> Démarrage du pipeline IA AURA...'))

        # --- 1. EXTRACTION DES DONNÉES CAPTEURS ---
        self.stdout.write('1. Chargement des données capteurs (SensorData)...')
        
        # On récupère les champs utiles uniquement
        features_cols = [
            'timestamp', 
            'current_intensity', 
            'temperature_motor', 
            'vibration_motor',
            'temperature_opposite', 
            'vibration_opposite', 
            'opening_flaps'
        ]
        
        # Récupération optimisée
        qs = SensorData.objects.all().values(*features_cols)
        df = pd.DataFrame(list(qs))

        if df.empty:
            self.stdout.write(self.style.ERROR('Erreur : Aucune donnée capteur trouvée.'))
            return

        # Gestion basique des dates et tri
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        df = df.sort_values('timestamp')
        self.stdout.write(f'   -> {len(df)} lignes de capteurs chargées.')

        # --- 2. EXTRACTION DES PANNES ET ÉTIQUETAGE (Labeling) ---
        self.stdout.write('2. Croisement avec les événements de panne (FailureEvent)...')
        
        failures = FailureEvent.objects.all()
        
        # Par défaut, tout est "NORMAL" (0)
        df['status'] = 'NORMAL' 

        count_failures = 0
        for failure in failures:
            start = failure.start_time
            # Si la panne n'est pas finie, on prend jusqu'à maintenant, sinon date fin
            end = failure.end_time if failure.end_time else pd.Timestamp.now(tz=start.tzinfo)
            
            # On cherche les lignes capteurs qui sont DANS l'intervalle de la panne
            mask = (df['timestamp'] >= start) & (df['timestamp'] <= end)
            
            if mask.any():
                # On attribue le type de panne (ex: MECANIQUE, ELECTRIQUE)
                df.loc[mask, 'status'] = failure.failure_type
                count_failures += 1

        self.stdout.write(f'   -> {count_failures} pannes ont été mappées sur les données capteurs.')
        self.stdout.write(f'   -> Distribution :\n{df["status"].value_counts()}')

        # --- 3. PRÉPARATION FINALE ---
        self.stdout.write('3. Nettoyage et Feature Engineering...')

        # features (X) : On retire le timestamp et le status
        X = df.drop(columns=['timestamp', 'status'])
        
        # Remplacer les NaN (valeurs vides) par 0 ou la moyenne (important car tu as null=True)
        X = X.fillna(0) 

        # target (y) : La colonne status qu'on vient de créer
        y = df['status']

        # Encodage de la cible (ex: NORMAL=0, MECANIQUE=1, etc.)
        le = LabelEncoder()
        y_encoded = le.fit_transform(y)

        # Normalisation des capteurs
        scaler = StandardScaler()
        X_scaled = scaler.fit_transform(X)

        # --- 4. SÉPARATION TRAIN/TEST ---
        X_train, X_test, y_train, y_test = train_test_split(
            X_scaled, y_encoded, test_size=0.2, random_state=42
        )

        # --- 5. ENTRAÎNEMENT ---
        self.stdout.write('4. Entraînement du modèle (Random Forest)...')
        
        model = RandomForestClassifier(n_estimators=100, random_state=42)
        model.fit(X_train, y_train)

        # --- 6. ÉVALUATION ---
        predictions = model.predict(X_test)
        score = accuracy_score(y_test, predictions)
        
        self.stdout.write(self.style.SUCCESS(f'   >>> Précision globale : {score:.2f}'))
        
        # Afficher les correspondances de classes
        class_mapping = dict(zip(le.classes_, le.transform(le.classes_)))
        self.stdout.write(f'   Classes apprises : {class_mapping}')

        # --- 7. SAUVEGARDE ---
        self.stdout.write('5. Sauvegarde des fichiers (Modèle, Scaler, Encoder)...')
        
        models_dir = os.path.join(settings.BASE_DIR, 'ml_models')
        if not os.path.exists(models_dir):
            os.makedirs(models_dir)

        joblib.dump(model, os.path.join(models_dir, 'aura_model.pkl'))
        joblib.dump(scaler, os.path.join(models_dir, 'aura_scaler.pkl'))
        joblib.dump(le, os.path.join(models_dir, 'aura_label_encoder.pkl')) # Important pour décoder la prédiction plus tard

        self.stdout.write(self.style.SUCCESS(f'>>> Terminé ! Modèles sauvegardés dans {models_dir}'))