import time
import requests
import datetime
import os
import pandas as pd
import numpy as np
from django.conf import settings
from django.core.management.base import BaseCommand
from core.models import SensorData

class Command(BaseCommand):
    help = 'Simulation Liée : Rejoue le Test Set (Basé sur la date de coupure de l\'entraînement)'

    def add_arguments(self, parser):
        parser.add_argument('--speed', type=float, default=0.2, help='Vitesse (sec)')

    def handle(self, *args, **options):
        # URL interne Docker (ou localhost si hors docker)
        API_URL = "http://web:8000/api/predict/" 
        speed = options['speed']

        self.stdout.write(self.style.SUCCESS(f"📡 Initialisation de la simulation synchronisée..."))

        # --- 1. RÉCUPÉRATION DE LA DATE DE COUPURE (LIEN AVEC TRAINING) ---
        cutoff_path = os.path.join(settings.BASE_DIR, 'core/ml_models/cutoff_date.txt')
        
        if not os.path.exists(cutoff_path):
            self.stdout.write(self.style.ERROR("❌ Fichier 'cutoff_date.txt' introuvable."))
            self.stdout.write("👉 Veuillez lancer 'python manage.py train_model' d'abord pour définir la coupure.")
            return
            
        with open(cutoff_path, 'r') as f:
            date_str = f.read().strip()
            
        # Conversion en datetime compatible Django (Timezone aware)
        start_date = pd.to_datetime(date_str)
        if start_date.tzinfo is None:
            start_date = start_date.tz_localize('UTC')

        self.stdout.write(f"🔗 Date de coupure (Training) : {start_date}")

        # --- 2. DÉFINITION DE LA FIN (Fin des données) ---
        last_data = SensorData.objects.all().order_by('timestamp').last()
        if not last_data:
            self.stdout.write(self.style.ERROR("❌ Base de données vide."))
            return
        
        end_date = last_data.timestamp
        self.stdout.write(f"🏁 Fin des données disponibles : {end_date}")

        if start_date >= end_date:
            self.stdout.write(self.style.WARNING("⚠️ Attention : La date de coupure est après la fin des données."))
            self.stdout.write("   -> Cela arrive si vous avez réingéré des données sans réentraîner.")
            return

        # --- 3. CHARGEMENT PANDAS ---
        cols = [
            'timestamp', 
            'current_intensity', 'temperature_motor', 'vibration_motor',
            'temperature_opposite', 'vibration_opposite', 'opening_flaps'
        ]
        
        qs = SensorData.objects.filter(
            timestamp__gte=start_date, 
            timestamp__lte=end_date
        ).values(*cols).order_by('timestamp')

        df = pd.DataFrame(list(qs))

        if df.empty:
            self.stdout.write(self.style.ERROR("❌ Aucune donnée trouvée dans l'intervalle Test."))
            return

        # --- 4. NETTOYAGE (Ta logique d'interpolation) ---
        self.stdout.write("🧹 Nettoyage des données (Interpolation linéaire)...")
        
        numeric_cols = [
            'current_intensity', 'temperature_motor', 'vibration_motor',
            'temperature_opposite', 'vibration_opposite', 'opening_flaps'
        ]

        for col in numeric_cols:
            df[col] = pd.to_numeric(df[col], errors='coerce')
            df[col] = df[col].interpolate(method='linear').bfill().ffill()

        count = len(df)
        self.stdout.write(self.style.SUCCESS(f"✅ {count} points (Jeu de Test) prêts à être simulés."))

        # --- 5. FONCTION DE SÉCURITÉ (Anti-Crash) ---
        def safe_float(val):
            try:
                if pd.isna(val) or val is None: return 0.0
                f = float(val)
                if np.isinf(f) or np.isnan(f): return 0.0
                return f
            except:
                return 0.0

        # --- 6. ENVOI DU FLUX ---
        records = df.to_dict('records')

        for i, point in enumerate(records):
            # Payload nettoyé
            payload = {
                "current_intensity": safe_float(point['current_intensity']),
                "temperature_motor": safe_float(point['temperature_motor']),
                "vibration_motor": safe_float(point['vibration_motor']),
                "temperature_opposite": safe_float(point['temperature_opposite']),
                "vibration_opposite": safe_float(point['vibration_opposite']),
                "opening_flaps": safe_float(point['opening_flaps'])
            }

            try:
                start_req = time.time()
                response = requests.post(API_URL, json=payload, timeout=5)
                duration = round(time.time() - start_req, 2)
                
                time_str = point['timestamp'].strftime('%d/%m %H:%M')

                if response.status_code == 200:
                    res = response.json()
                    status = res.get('status')
                    if 'confidence' in res:
                        conf = f"({res['confidence']}%)"
                    else:
                        conf = ""

                    if status == 'ANOMALY':
                        msg = self.style.ERROR(f"🚨 ANOMALIE {conf}")
                    else:
                        msg = self.style.SUCCESS(f"✅ NORMAL {conf}")
                    
                    print(f"[{i+1}/{count}] {time_str} | {msg} | Vib: {payload['vibration_motor']:.2f}")
                else:
                    self.stdout.write(self.style.WARNING(f"⚠️ Erreur API {response.status_code}: {response.text}"))

            except Exception as e:
                pass # On continue même si une requête échoue

            time.sleep(speed)
        
        self.stdout.write(self.style.SUCCESS("\n🏁 Simulation du Test Set terminée."))