"""
RETRAINING INCRÉMENTAL AUTOMATIQUE
====================================
Déclenché quand un utilisateur valide manuellement une alerte.
Vérifie la cohérence avec l'historique avant d'ajouter aux données d'entraînement.
"""
import os
import numpy as np
import pandas as pd
import joblib
import json
from datetime import timedelta
from django.core.management.base import BaseCommand
from django.conf import settings
from django.utils import timezone
from core.models import SensorData, NewFailureEvent, FailureEvent, Alert
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import StandardScaler, LabelEncoder
from imblearn.over_sampling import SMOTE


class Command(BaseCommand):
    help = 'Retraining incrémental quand nouvelle alerte validée'

    def add_arguments(self, parser):
        parser.add_argument(
            '--alert-id',
            type=int,
            help='ID de l\'alerte à valider et ajouter au training'
        )
        parser.add_argument(
            '--auto',
            action='store_true',
            help='Traiter toutes les alertes non validées'
        )

    def validate_alert_logic(self, alert_data, historical_failures):
        """
        Vérifie si l'alerte est cohérente avec l'historique
        Returns: (is_valid, confidence_score, reason)
        """
        vibration = alert_data.get('vibration', 0)
        temperature = alert_data.get('temperature', 0)
        
        # Règle 1: Vibration critique (seuil basé sur diagnostic +65%)
        if vibration > 6.0:
            return True, 0.95, "Vibration critique confirmée"
        
        # Règle 2: Température + Vibration élevées
        if temperature > 85 and vibration > 4.0:
            return True, 0.85, "Température et vibration anormales"
        
        # Règle 3: Comparer avec pannes similaires passées
        similar_failures = [f for f in historical_failures 
                           if hasattr(f, 'description') and 'vibration' in f.description.lower()]
        
        if similar_failures and vibration > 3.0:
            return True, 0.75, f"Pattern similaire à {len(similar_failures)} pannes passées"
        
        # Règle 4: Seuil bas - suspicion faible
        if vibration < 2.5 and temperature < 70:
            return False, 0.30, "Signaux trop faibles - probable fausse alerte"
        
        # Par défaut: accepter avec confiance modérée
        return True, 0.60, "Alerte acceptée par défaut"

    def get_sensor_window(self, alert_timestamp, window_hours=48):
        """Récupère les données capteurs dans une fenêtre autour de l'alerte"""
        start = alert_timestamp - timedelta(hours=window_hours)
        end = alert_timestamp + timedelta(hours=2)
        
        data = SensorData.objects.filter(
            timestamp__gte=start,
            timestamp__lte=end
        ).order_by('timestamp').values(
            'timestamp', 'current_intensity', 'temperature_motor',
            'temperature_opposite', 'vibration_motor', 'vibration_opposite',
            'opening_flaps'
        )
        
        return pd.DataFrame(list(data))

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('>>> 🔄 RETRAINING INCRÉMENTAL'))
        
        # Mode auto ou alerte spécifique
        if options['auto']:
            # Traiter toutes les alertes Critical non encore ajoutées
            alerts = Alert.objects.filter(
                severity='Critical',
                status='pending'  # Pas encore traitée
            )
            self.stdout.write(f'🔍 Mode AUTO: {alerts.count()} alertes à vérifier')
        elif options['alert_id']:
            alerts = Alert.objects.filter(id=options['alert_id'])
            if not alerts.exists():
                self.stdout.write(self.style.ERROR(f'❌ Alerte #{options["alert_id"]} introuvable'))
                return
        else:
            self.stdout.write(self.style.ERROR('❌ Usage: --alert-id <ID> ou --auto'))
            return

        # Charger historique des pannes
        historical_failures = list(FailureEvent.objects.filter(failure_type='MM'))
        new_failures = list(NewFailureEvent.objects.filter(failure_type='MM'))
        all_failures = historical_failures + new_failures
        
        self.stdout.write(f'📚 Historique: {len(all_failures)} pannes MM connues')

        # Traiter chaque alerte
        validated_count = 0
        rejected_count = 0
        
        for alert in alerts:
            self.stdout.write(f'\n📋 Alerte #{alert.id} du {alert.timestamp}')
            self.stdout.write(f'   Asset: {alert.asset_id} | Sévérité: {alert.severity}')
            self.stdout.write(f'   Temp: {alert.temperature}°C | Vib: {alert.vibration} mm/s')
            
            # Préparer données de l'alerte
            alert_data = {
                'vibration': alert.vibration,
                'temperature': alert.temperature,
                'timestamp': alert.timestamp
            }
            
            # Validation logique
            is_valid, confidence, reason = self.validate_alert_logic(alert_data, all_failures)
            
            self.stdout.write(f'   🎯 Validation: {"✅ OK" if is_valid else "❌ REJETÉ"}')
            self.stdout.write(f'   📊 Confiance: {confidence*100:.1f}%')
            self.stdout.write(f'   💡 Raison: {reason}')
            
            if is_valid:
                # Créer nouvelle panne validée
                new_failure = NewFailureEvent.objects.create(
                    start_time=alert.timestamp - timedelta(hours=48),  # 48h avant
                    end_time=alert.timestamp + timedelta(hours=2),     # Panne jusqu'à +2h
                    failure_type='MM',
                    description=f'Panne validée manuellement - Alerte #{alert.id}\n'
                               f'Vibration: {alert.vibration} mm/s | Température: {alert.temperature}°C\n'
                               f'Confiance: {confidence*100:.1f}% | {reason}',
                    source='manual_validation',
                    confidence_score=confidence
                )
                
                # Marquer l'alerte comme traitée
                alert.status = 'validated'
                alert.save()
                
                validated_count += 1
                self.stdout.write(self.style.SUCCESS(f'   ✅ NewFailureEvent #{new_failure.id} créé'))
            else:
                # Marquer comme fausse alerte
                alert.status = 'rejected'
                alert.save()
                rejected_count += 1
                self.stdout.write(self.style.WARNING(f'   ❌ Alerte rejetée'))

        # Résumé
        self.stdout.write(f'\n{"="*80}')
        self.stdout.write(f'📊 RÉSUMÉ:')
        self.stdout.write(f'   ✅ Validées: {validated_count}')
        self.stdout.write(f'   ❌ Rejetées: {rejected_count}')
        
        # Déclencher retraining si au moins 5 nouvelles pannes
        if validated_count >= 5:
            self.stdout.write(f'\n🚀 Déclenchement du RETRAINING (seuil: {validated_count} >= 5)...')
            self.stdout.write('   Lancer: python manage.py train_ensemble')
            
            # Option: lancer automatiquement
            # from django.core.management import call_command
            # call_command('train_ensemble')
        else:
            self.stdout.write(f'\n⏸️  Pas de retraining (besoin de {5-validated_count} validations supplémentaires)')
        
        self.stdout.write(self.style.SUCCESS('\n✅ TERMINÉ'))
