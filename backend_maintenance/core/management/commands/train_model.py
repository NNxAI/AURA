import os
import pandas as pd
import joblib
from django.core.management.base import BaseCommand
from django.conf import settings
# IMPORTS : On ajoute TrainingFeedback
from core.models import SensorData, FailureEvent, TrainingFeedback 

from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.metrics import classification_report, accuracy_score

class Command(BaseCommand):
    help = 'Extrait les données historiques ET les corrections utilisateurs pour ré-entraîner le modèle IA'

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('>>> Démarrage du pipeline IA AURA (Hybride)...'))

        # Liste des colonnes utilisées par le modèle
        features_cols = [
            'current_intensity', 
            'temperature_motor', 
            'vibration_motor',
            'temperature_opposite', 
            'vibration_opposite', 
            'opening_flaps'
        ]

        # ====================================================
        # 1. RECUPERATION DONNÉES HISTORIQUES (SensorData)
        # ====================================================
        self.stdout.write('1. Chargement des données historiques (SensorData)...')
        
        # On inclut 'timestamp' pour pouvoir croiser avec les pannes
        qs = SensorData.objects.all().values('timestamp', *features_cols)
        df = pd.DataFrame(list(qs))

        if not df.empty:
            df['timestamp'] = pd.to_datetime(df['timestamp'])
            df = df.sort_values('timestamp')
            
            # Labeling par défaut
            df['status'] = 'NORMAL' 

            # Croisement avec les pannes (FailureEvent)
            failures = FailureEvent.objects.all()
            count_failures = 0
            for failure in failures:
                start = failure.start_time
                end = failure.end_time if failure.end_time else pd.Timestamp.now(tz=start.tzinfo)
                
                mask = (df['timestamp'] >= start) & (df['timestamp'] <= end)
                if mask.any():
                    df.loc[mask, 'status'] = failure.failure_type
                    count_failures += 1
            
            self.stdout.write(f'   -> Historique : {len(df)} lignes ({count_failures} pannes trouvées).')
            
            # On retire le timestamp car le modèle ne l'utilise pas pour la prédiction pure
            df_history = df.drop(columns=['timestamp'])
        else:
            self.stdout.write(self.style.WARNING('   -> Attention : Aucune donnée capteur historique.'))
            df_history = pd.DataFrame(columns=features_cols + ['status'])


        # ====================================================
        # 2. RECUPERATION DU FEEDBACK UTILISATEUR (TrainingFeedback)
        # ====================================================
        self.stdout.write('2. Chargement des corrections humaines (TrainingFeedback)...')

        # On récupère les features + le label corrigé
        qs_feedback = TrainingFeedback.objects.all().values('corrected_label', *features_cols)
        df_feedback = pd.DataFrame(list(qs_feedback))

        if not df_feedback.empty:
            # On renomme 'corrected_label' en 'status' pour que ça matche avec df_history
            df_feedback.rename(columns={'corrected_label': 'status'}, inplace=True)
            self.stdout.write(f'   -> Corrections humaines trouvées : {len(df_feedback)} nouvelles données !')
        else:
            self.stdout.write('   -> Pas de corrections humaines récentes.')


        # ====================================================
        # 3. FUSION DES DEUX DATASETS
        # ====================================================
        self.stdout.write('3. Fusion des données (Big Data + Smart Data)...')
        
        # On concatène l'historique et les feedbacks
        df_final = pd.concat([df_history, df_feedback], ignore_index=True)

        if df_final.empty:
            self.stdout.write(self.style.ERROR('Erreur : Aucun dataset pour entraîner le modèle.'))
            return

        # ====================================================
        # 4. PREPARATION ET ENTRAINEMENT
        # ====================================================
        self.stdout.write(f'4. Entraînement sur {len(df_final)} échantillons...')

        # X = Features, y = Target
        X = df_final[features_cols]
        X = X.fillna(0) # Sécurité pour les valeurs nulles
        y = df_final['status']

        # Encodage (Text -> Chiffre)
        le = LabelEncoder()
        y_encoded = le.fit_transform(y)

        # Scaling (Mise à l'échelle)
        scaler = StandardScaler()
        X_scaled = scaler.fit_transform(X)

        # Split
        X_train, X_test, y_train, y_test = train_test_split(
            X_scaled, y_encoded, test_size=0.2, random_state=42
        )

        # Random Forest
        model = RandomForestClassifier(n_estimators=100, random_state=42)
        model.fit(X_train, y_train)

        # ====================================================
        # 5. EVALUATION ET SAUVEGARDE
        # ====================================================
        predictions = model.predict(X_test)
        score = accuracy_score(y_test, predictions)
        
        self.stdout.write(self.style.SUCCESS(f'   >>> Précision du nouveau modèle : {score:.2f}'))
        
        # Affichage des classes connues
        class_mapping = dict(zip(le.classes_, le.transform(le.classes_)))
        self.stdout.write(f'   Classes apprises : {class_mapping}')

        # Sauvegarde
        models_dir = os.path.join(settings.BASE_DIR, 'core/ml_models')
        if not os.path.exists(models_dir):
            os.makedirs(models_dir)

        # On utilise 'model.pkl' (le nom standard utilisé dans ta view)
        joblib.dump(model, os.path.join(models_dir, 'model.pkl'))
        joblib.dump(scaler, os.path.join(models_dir, 'aura_scaler.pkl'))
        joblib.dump(le, os.path.join(models_dir, 'aura_label_encoder.pkl'))

        self.stdout.write(self.style.SUCCESS(f'>>> Terminé ! Le modèle a appris de ses erreurs et a été sauvegardé.'))