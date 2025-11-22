from django.core.management.base import BaseCommand
from core.models import SensorData, FailureEvent

class Command(BaseCommand):
    help = 'Cherche une panne MM qui possède VRAIMENT des données capteurs'

    def handle(self, *args, **options):
        self.stdout.write("Recherche d'une panne avec données capteurs...")

        # 1. Récupérer toutes les pannes de type MM (ou le type que tu as)
        # Essaie 'MM' ou 'MECANIQUE' selon ce que tu as dans ta base
        pannes = FailureEvent.objects.filter(failure_type__in=['MM', 'MECANIQUE']).order_by('start_time')

        found_data = None
        found_panne = None

        # 2. Boucler jusqu'à trouver une correspondance
        for panne in pannes:
            # On cherche une donnée capteur PENDANT cette panne
            data = SensorData.objects.filter(
                timestamp__gte=panne.start_time,
                timestamp__lte=panne.end_time
            ).first()

            if data:
                found_data = data
                found_panne = panne
                break # On a trouvé, on arrête de chercher !

        if not found_data:
            self.stdout.write(self.style.ERROR("❌ Impossible de trouver des données capteurs correspondant à une panne 'MM'.").
            self.stdout.write("Vérifie que tes dates SensorData et FailureEvent se chevauchent."))
            return

        # 3. Afficher le résultat
        self.stdout.write(self.style.SUCCESS(f"✅ Trouvé ! Panne du {found_panne.start_time}"))
        self.stdout.write("Copie ce JSON dans Swagger :")
        self.stdout.write("---------------------------------------------------")
        print("{")
        print(f'  "current_intensity": {found_data.current_intensity},')
        print(f'  "temperature_motor": {found_data.temperature_motor},')
        print(f'  "vibration_motor": {found_data.vibration_motor},')
        print(f'  "temperature_opposite": {found_data.temperature_opposite},')
        print(f'  "vibration_opposite": {found_data.vibration_opposite},')
        print(f'  "opening_flaps": {found_data.opening_flaps}')
        print("}")
        self.stdout.write("---------------------------------------------------")