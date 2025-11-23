from django.db import models

class SensorData(models.Model):
    timestamp = models.DateTimeField(unique=True, db_index=True)
    
    # --- MOTEUR (Prioritaire) ---
    current_intensity = models.FloatField(null=True, blank=True, verbose_name="Ampérage Moteur")
    temperature_motor = models.FloatField(null=True, blank=True, verbose_name="Temp. Moteur")
    vibration_motor = models.FloatField(null=True, blank=True, verbose_name="Vib. Moteur")
    
    # --- COTÉ OPPOSÉ (Nouveaux champs) ---
    temperature_opposite = models.FloatField(null=True, blank=True, verbose_name="Temp. Opposé")
    vibration_opposite = models.FloatField(null=True, blank=True, verbose_name="Vib. Opposé")
    
    # --- AUTRES ---
    opening_flaps = models.FloatField(null=True, blank=True, verbose_name="Ouverture Volets")
    
    # Le reste ira ici (s'il y a d'autres colonnes imprévues)
    extra_data = models.JSONField(default=dict, blank=True)

    class Meta:
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['timestamp']),
        ]

    def __str__(self):
        return f"SensorData {self.timestamp}"

class FailureEvent(models.Model):
    FAILURE_TYPES = [
        ('MECANIQUE', 'Panne Mécanique'),
        ('ELECTRIQUE', 'Panne Électrique'),
        ('HYDRAULIQUE', 'Panne Hydraulique'),
        ('AUTRE', 'Autre'),
    ]
    start_time = models.DateTimeField()
    end_time = models.DateTimeField(null=True, blank=True)
    failure_type = models.CharField(max_length=50, choices=FAILURE_TYPES, default='AUTRE')
    description = models.TextField(blank=True, null=True)

    class Meta:
        ordering = ['-start_time']

# core/models.py

class MaintenancePersonnel(models.Model):
    SPECIALIZATION_CHOICES = [
        ('MECANIQUE', 'Mécanique'),
        ('ELECTRIQUE', 'Électrique'),
        ('HYDRAULIQUE', 'Hydraulique'),
        ('AUTOMATISME', 'Automatisme'),
        ('SUPERVISEUR', 'Superviseur'),
    ]

    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    specialization = models.CharField(max_length=50, choices=SPECIALIZATION_CHOICES)
    phone_number = models.CharField(max_length=20)
    email = models.EmailField(blank=True, null=True)
    available = models.BooleanField(default=True)  # Utile pour savoir s'il peut intervenir
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.first_name} {self.last_name} ({self.specialization})"


class AlertLog(models.Model):
    SEVERITY_CHOICES = [
        ('Critical', 'Critical'),
        ('Warning', 'Warning'),
        ('Optimal', 'Optimal'),
    ]
    
    asset_id = models.CharField(max_length=100, verbose_name="Asset ID")
    timestamp = models.DateTimeField(auto_now_add=True)
    temperature = models.FloatField(verbose_name="Temperature (°C)")
    vibration = models.FloatField(verbose_name="Vibration Level")
    severity = models.CharField(max_length=20, choices=SEVERITY_CHOICES, default='Optimal')
    
    class Meta:
        ordering = ['-timestamp']
    
    def __str__(self):
        return f"{self.asset_id} - {self.severity} at {self.timestamp}"