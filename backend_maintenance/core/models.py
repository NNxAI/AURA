from django.db import models

class SensorData(models.Model):
    timestamp = models.DateTimeField(unique=True, db_index=True)
    
    # --- MOTEUR ---
    current_intensity = models.FloatField(null=True, blank=True, verbose_name="Ampérage Moteur")
    temperature_motor = models.FloatField(null=True, blank=True, verbose_name="Temp. Moteur")
    vibration_motor = models.FloatField(null=True, blank=True, verbose_name="Vib. Moteur")
    
    # --- COTÉ OPPOSÉ ---
    temperature_opposite = models.FloatField(null=True, blank=True, verbose_name="Temp. Opposé")
    vibration_opposite = models.FloatField(null=True, blank=True, verbose_name="Vib. Opposé")
    
    # --- AUTRES ---
    opening_flaps = models.FloatField(null=True, blank=True, verbose_name="Ouverture Volets")
    
    extra_data = models.JSONField(default=dict, blank=True)

    class Meta:
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['timestamp']),
        ]

    def __str__(self):
        return f"SensorData {self.timestamp}"

class FailureEvent(models.Model):
    """
    Pannes historiques importées depuis le fichier Excel (2019).
    """
    start_time = models.DateTimeField()
    end_time = models.DateTimeField(null=True, blank=True)
    
    # Structure de référence
    failure_type = models.CharField(max_length=100, default='AUTRE', db_index=True)
    description = models.TextField(blank=True, null=True)

    class Meta:
        ordering = ['-start_time']
    
    def __str__(self):
        return f"HISTORIQUE: {self.failure_type} ({self.start_time})"

class NewFailureEvent(models.Model):
    """
    NOUVEAU : Pannes signalées manuellement par l'opérateur.
    Structure IDENTIQUE à FailureEvent pour faciliter le ré-entraînement.
    """
    # Exactement les mêmes champs que FailureEvent
    start_time = models.DateTimeField(verbose_name="Début de la panne")
    end_time = models.DateTimeField(null=True, blank=True, verbose_name="Fin de la panne")
    
    failure_type = models.CharField(max_length=100, default='AUTRE', db_index=True, verbose_name="Type (ex: MM)")
    description = models.TextField(blank=True, null=True, verbose_name="Observation")
    
    # On garde juste created_at pour savoir QUAND l'utilisateur l'a ajouté (pour le tri)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"SIGNALEMENT: {self.failure_type} - {self.start_time}"

class MaintenancePersonnel(models.Model):
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    specialization = models.CharField(max_length=100)
    phone_number = models.CharField(max_length=20)
    email = models.EmailField(blank=True, null=True)
    available = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.first_name} {self.last_name} ({self.specialization})"

class Alert(models.Model):
    SEVERITY_CHOICES = [
        ('Critical', 'Critical'),
        ('Warning', 'Warning'),
        ('Optimal', 'Optimal'),
    ]
    
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('assigned', 'Assigned'),
        ('resolved', 'Resolved'),
    ]

    asset_id = models.CharField(max_length=100)
    timestamp = models.DateTimeField(auto_now_add=True)
    temperature = models.FloatField()
    vibration = models.FloatField()
    severity = models.CharField(max_length=20, choices=SEVERITY_CHOICES)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    type_detail = models.CharField(max_length=100, blank=True, null=True)
    ai_diagnosis = models.TextField(blank=True, null=True)
    technician_name = models.CharField(max_length=100, blank=True, null=True)
    technician_role = models.CharField(max_length=100, blank=True, null=True)
    is_manual = models.BooleanField(default=False)
    
    # Store full sensor data for manual alerts
    current_intensity = models.FloatField(null=True, blank=True)
    temperature_motor = models.FloatField(null=True, blank=True)
    vibration_motor = models.FloatField(null=True, blank=True)
    temperature_opposite = models.FloatField(null=True, blank=True)
    vibration_opposite = models.FloatField(null=True, blank=True)
    opening_flaps = models.FloatField(null=True, blank=True)

    class Meta:
        ordering = ['-timestamp']

    def __str__(self):
        return f"Alert {self.asset_id} - {self.severity} ({self.timestamp})"
    
class PredictionLog(models.Model):
    timestamp = models.DateTimeField(auto_now_add=True)
    
    # Les données d'entrée
    temperature = models.FloatField()
    vibration = models.FloatField()
    amp = models.FloatField()
    
    # Le résultat de l'IA
    status = models.CharField(max_length=20) 
    confidence = models.FloatField()
    ai_diagnosis = models.TextField(blank=True, null=True)
    
    # Info technicien
    technician_info = models.JSONField(null=True, blank=True)

    class Meta:
        ordering = ['-timestamp']

    def __str__(self):
        return f"{self.timestamp.strftime('%H:%M:%S')} - {self.status} ({self.confidence}%)"