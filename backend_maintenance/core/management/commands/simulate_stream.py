import time
import requests
import datetime
import pandas as pd
from django.core.management.base import BaseCommand
from core.models import SensorData, FailureEvent

class Command(BaseCommand):
    help = 'Simulation Pandas Intelligente (Trouve la bonne panne + Interpolation)'

    def add_arguments(self, parser):
        parser.add_argument('--speed', type=float, default=0.2, help='Vitesse')

    def handle(self, *args, **options):
        # Utilise 'web' si tu lances depuis un conteneur docker vers un autre, sinon '127.0.0.1'
        API_URL = "http://127.0.0.1:8000/api/predict/" 
        speed = options['speed']

        self.stdout.write(self.style.SUCCESS(f"📡 Initialisation..."))

        # 1. D'abord, trouver la fin des données capteurs
        last_data = SensorData.objects.all().order_by('timestamp').last()
        if not last_data:
            self.stdout.write(self.style.ERROR("❌ Aucune donnée capteur."))
            return
        data_end_date = last_data.timestamp
        
        self.stdout.write(f"ℹ️ Fin des données capteurs : {data_end_date.date()}")

        # 2. Chercher la dernière panne MM AVANT la fin des données
        last_failure = FailureEvent.objects.filter(
            failure_type__icontains='MM', 
            start_time__lte=data_end_date
        ).order_by('start_time').last()

        # Si pas de MM, on cherche n'importe quelle panne
        if not last_failure:
            last_failure = FailureEvent.objects.filter(
                start_time__lte=data_end_date
            ).order_by('start_time').last()

        # 3. Définir le début et la fin
        if last_failure:
            self.stdout.write(f"🎯 Panne cible trouvée le : {last_failure.start_time.date()}")
            start_date = last_failure.start_time - datetime.timedelta(days=7)
        else:
            self.stdout.write(self.style.WARNING("⚠️ Aucune panne dans cette période. Simulation des 7 derniers jours."))
            start_date = data_end_date - datetime.timedelta(days=7)

        end_date = data_end_date

        self.stdout.write(f"📅 Période simulée : {start_date.date()} -> {end_date.date()}")

        # 4. Chargement PANDAS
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
            self.stdout.write(self.style.ERROR("❌ DataFrame vide (Pas de données dans l'intervalle)."))
            return

        # 5. INTERPOLATION
        self.stdout.write("🧹 Nettoyage (Interpolation)...")
        numeric_cols = [
            'current_intensity', 'temperature_motor', 'vibration_motor',
            'temperature_opposite', 'vibration_opposite', 'opening_flaps'
        ]

        for col in numeric_cols:
            df[col] = pd.to_numeric(df[col], errors='coerce')
            df[col] = df[col].interpolate(method='linear').bfill().ffill()

        count = len(df)
        self.stdout.write(self.style.SUCCESS(f"✅ {count} points prêts."))

        # 6. Envoi
        records = df.to_dict('records')

        for i, point in enumerate(records):
            # --- CORRECTION ICI : ON AJOUTE LES CHAMPS MANQUANTS ---
            payload = {
                # Les champs réels de la base
                "current_intensity": point['current_intensity'],
                "temperature_motor": point['temperature_motor'],
                "vibration_motor": point['vibration_motor'],
                "temperature_opposite": point['temperature_opposite'],
                "vibration_opposite": point['vibration_opposite'],
                "opening_flaps": point['opening_flaps']
            }

            try:
                start_req = time.time()
                response = requests.post(API_URL, json=payload, timeout=5)
                duration = round(time.time() - start_req, 2)
                
                time_str = point['timestamp'].strftime('%d/%m %H:%M')

                if response.status_code == 200:
                    res = response.json()
                    status_ia = res.get('status')
                    prob = res.get('probability', 0)
                    
                    if status_ia == 'ANOMALY':
                        msg = self.style.ERROR(f"🚨 ANOMALIE ({prob:.1f}%)")
                    else:
                        msg = self.style.SUCCESS(f"✅ NORMAL ({prob:.1f}%)")
                    
                    print(f"[{i+1}/{count}] {time_str} | {msg} | Vib: {payload['vibration_motor']:.2f}")
                else:
                    # --- CORRECTION ICI : ON AFFICHE LA RAISON DE L'ERREUR ---
                    self.stdout.write(self.style.WARNING(f"⚠️ Erreur API {response.status_code}: {response.text}"))

            except Exception as e:
                self.stdout.write(self.style.ERROR(f"Erreur connexion: {e}"))

            time.sleep(speed)