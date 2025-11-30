import time
import requests
import datetime
from django.core.management.base import BaseCommand
from core.models import SensorData, FailureEvent

class Command(BaseCommand):
    help = 'Simule du [7 jours avant dernière panne] jusqu\'à [la fin des données]'

    def add_arguments(self, parser):
        parser.add_argument('--speed', type=float, default=1.0, help='Secondes entre chaque envoi')

    def handle(self, *args, **options):
        # URL interne Docker (utilise 'localhost' si hors docker)
        API_URL = "http://web:8000/api/predict/"
        speed = options['speed']

        self.stdout.write(self.style.SUCCESS(f"📡 Configuration de la plage de simulation..."))

        # 1. Trouver la dernière panne significative (MM de préférence, sinon la dernière tout court)
        last_failure = FailureEvent.objects.filter(failure_type='MM').order_by('start_time').last()
        
        if not last_failure:
            self.stdout.write("⚠️ Pas de panne 'MM' trouvée, recherche de la dernière panne générique...")
            last_failure = FailureEvent.objects.order_by('start_time').last()

        if not last_failure:
            self.stdout.write(self.style.ERROR("❌ Aucune panne trouvée dans la base. Impossible de calculer le début."))
            return

        # 2. Définir le DÉBUT : 7 jours avant le début de cette panne
        simulation_start = last_failure.start_time - datetime.timedelta(days=7)

        # 3. Définir la FIN : Le tout dernier point de données disponible en base
        last_data_point = SensorData.objects.all().order_by('timestamp').last()
        
        if not last_data_point:
            self.stdout.write(self.style.ERROR("❌ Aucune donnée capteur trouvée."))
            return
            
        simulation_end = last_data_point.timestamp

        # 4. Récupérer les données
        self.stdout.write(f"📅 Début (Panne - 7j) : {simulation_start.strftime('%d/%m/%Y %H:%M')}")
        self.stdout.write(f"📅 Fin (Fin du dataset) : {simulation_end.strftime('%d/%m/%Y %H:%M')}")

        dataset = SensorData.objects.filter(
            timestamp__gte=simulation_start,
            timestamp__lte=simulation_end
        ).order_by('timestamp')

        count = dataset.count()
        if count == 0:
            self.stdout.write(self.style.ERROR("❌ Pas de données trouvées dans cette période."))
            return

        self.stdout.write(self.style.SUCCESS(f"✅ {count} points chargés. Démarrage de la lecture..."))
        self.stdout.write("-" * 50)

        # 5. Boucle de lecture
        for i, point in enumerate(dataset):
            # Payload avec données réelles
            payload = {
                "current_intensity": point.current_intensity or 0.0,
                "temperature_motor": point.temperature_motor or 0.0,
                "vibration_motor": point.vibration_motor or 0.0,
                "temperature_opposite": point.temperature_opposite or 0.0,
                "vibration_opposite": point.vibration_opposite or 0.0,
                "opening_flaps": point.opening_flaps or 0.0
            }

            try:
                start_req = time.time()
                response = requests.post(API_URL, json=payload, timeout=5)
                duration = round(time.time() - start_req, 2)
                
                time_str = point.timestamp.strftime('%d/%m %H:%M')

                if response.status_code == 200:
                    res = response.json()
                    status = res.get('status')
                    conf = res.get('confidence', '')

                    if status == 'ANOMALY':
                        msg = self.style.ERROR(f"🚨 ANOMALIE ({conf})")
                    else:
                        msg = self.style.SUCCESS(f"✅ NORMAL")
                    
                    print(f"[{i+1}/{count}] {time_str} | API: {duration}s | {msg} | Vib: {payload['vibration_motor']:.2f}")
                else:
                    print(f"⚠️ Erreur API: {response.status_code}")

            except Exception as e:
                print(f"❌ Erreur: {e}")

            time.sleep(speed)

        self.stdout.write(self.style.SUCCESS("\n🏁 Fin de la simulation (Fin des données atteinte)."))