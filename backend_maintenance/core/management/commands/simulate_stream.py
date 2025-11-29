import time
import requests
import random
import datetime
from django.core.management.base import BaseCommand
from core.models import SensorData, FailureEvent

class Command(BaseCommand):
    help = 'Simule un flux de données capteurs en temps réel (MODE DEMO FORCE)'

    def add_arguments(self, parser):
        parser.add_argument('--speed', type=float, default=2.0, help='Secondes entre chaque envoi')
        parser.add_argument('--mode', type=str, default='anomaly', help='normal ou anomaly')

    def handle(self, *args, **options):
        API_URL = "http://127.0.0.1:8000/api/predict/"
        speed = options['speed']
        mode = options['mode']

        self.stdout.write(self.style.SUCCESS(f"📡 Démarrage de la simulation ({mode})..."))
        self.stdout.write("Appuyez sur CTRL+C pour arrêter.")

        # --- 1. RÉCUPÉRATION DES DONNÉES (Version "Fail-Safe") ---
        # On essaie de trouver des données liées à une panne
        dataset = None
        
        if mode == 'anomaly':
            failure = FailureEvent.objects.filter(failure_type__icontains='MM').last()
            if failure:
                # On cherche large autour de la panne
                start = failure.start_time - datetime.timedelta(hours=4)
                dataset = SensorData.objects.filter(timestamp__gte=start, timestamp__lte=failure.start_time)
        
        # SI PAS DE DONNÉES TROUVÉES (Le problème que tu avais)
        # On prend simplement les 500 dernières lignes de la base, peu importe la date
        if not dataset or not dataset.exists():
            self.stdout.write(self.style.WARNING("⚠️ Pas de correspondance exacte Date/Panne. Utilisation des données brutes disponibles."))
            dataset = SensorData.objects.all().order_by('-timestamp')[:500]
            # On les remet dans l'ordre chronologique pour que le graphe soit joli
            dataset = list(reversed(dataset))

        if not dataset:
            self.stdout.write(self.style.ERROR("❌ La base de données est vide. Lance 'ingest_full_data' d'abord."))
            return

        self.stdout.write(f"✅ {len(dataset)} points de données chargés pour la simulation.")

        # --- 2. BOUCLE DE STREAMING ---
        for point in dataset:
            # On prépare les données
            vib = point.vibration_motor or 0.5
            temp = point.temperature_motor or 60.0
            amp = point.current_intensity or 25.0

            # === LA TOUCHE MAGIQUE "DEMO" ===
            # Si on veut montrer une anomalie mais que les données sont "calmes",
            # on triche un peu pour forcer l'IA à réagir.
            if mode == 'anomaly':
                vib = vib + random.uniform(5.0, 8.0)  # On ajoute +5 à +8 de vibration -> CRITIQUE
                temp = temp + random.uniform(10.0, 20.0) # On chauffe le moteur
            
            payload = {
                "current_intensity": amp,
                "temperature_motor": temp,
                "vibration_motor": vib,
                "temperature_opposite": point.temperature_opposite or 40,
                "vibration_opposite": point.vibration_opposite or 0.5,
                "opening_flaps": point.opening_flaps or 100
            }

            try:
                start_req = time.time()
                response = requests.post(API_URL, json=payload)
                duration = round(time.time() - start_req, 2)

                if response.status_code == 200:
                    res_json = response.json()
                    status = res_json.get('status', 'UNKNOWN')
                    conf = res_json.get('confidence', '0%')
                    
                    # Affichage cool dans le terminal
                    if status == 'ANOMALY':
                        msg = self.style.ERROR(f"🚨 ANOMALIE | Vib: {vib:.2f} | Temp: {temp:.1f} | Conf: {conf}")
                    else:
                        msg = self.style.SUCCESS(f"✅ NORMAL   | Vib: {vib:.2f} | Temp: {temp:.1f}")
                    
                    self.stdout.write(f"[{duration}s] Envoi... {msg}")
                else:
                    self.stdout.write(self.style.WARNING(f"⚠️ Erreur API: {response.status_code}"))

            except Exception as e:
                self.stdout.write(self.style.ERROR(f"Erreur connexion: {e}"))

            # Pause
            time.sleep(speed)