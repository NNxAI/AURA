from django.core.management.base import BaseCommand
from core.models import SensorData, FailureEvent

class Command(BaseCommand):
    help = 'Cherche une panne MM (Maintenance Mécanique) qui possède des données capteurs'

    def handle(self, *args, **options):
        self.stdout.write("Recherche d'une panne avec données capteurs...")

        # Update: We explicitly look for 'MM' based on your Excel screenshot
        target_types = ['MM']
        
        pannes = FailureEvent.objects.filter(failure_type__in=target_types).order_by('start_time')

        if not pannes.exists():
             self.stdout.write(self.style.WARNING(f"Aucune panne trouvée avec le type : {target_types}"))
             self.stdout.write("Types disponibles : " + str(list(FailureEvent.objects.values_list('failure_type', flat=True).distinct())))
             return

        found_data = None
        found_panne = None

        for panne in pannes:
            # We look for sensor data specifically within the downtime window
            data = SensorData.objects.filter(
                timestamp__gte=panne.start_time,
                timestamp__lte=panne.end_time if panne.end_time else panne.start_time
            ).first()

            if data:
                found_data = data
                found_panne = panne
                break 

        if not found_data:
            self.stdout.write(self.style.ERROR("❌ Impossible de trouver des données capteurs correspondant à une panne MM."))
            self.stdout.write("Conseil : Vérifiez que les dates du CSV capteurs couvrent l'année 2019 (dates de votre Excel).")
            return

        self.stdout.write(self.style.SUCCESS(f"✅ Trouvé ! Panne '{found_panne.failure_type}' du {found_panne.start_time}"))
        self.stdout.write("JSON pour Swagger/Postman :")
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