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
    start_time = models.DateTimeField()
    end_time = models.DateTimeField(null=True, blank=True)
    
    # CHANGED: Removed 'choices', added db_index for faster searching
    failure_type = models.CharField(max_length=100, default='AUTRE', db_index=True)
    
    description = models.TextField(blank=True, null=True)

    class Meta:
        ordering = ['-start_time']
    
    def __str__(self):
        return f"{self.failure_type} ({self.start_time})"

class MaintenancePersonnel(models.Model):
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    
    # CHANGED: Removed 'choices', accepts raw strings like 'MM', 'ELEC'
    specialization = models.CharField(max_length=100)
    
    phone_number = models.CharField(max_length=20)
    email = models.EmailField(blank=True, null=True)
    available = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.first_name} {self.last_name} ({self.specialization})"

class TrainingFeedback(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    current_intensity = models.FloatField(default=0)
    temperature_motor = models.FloatField(default=0)
    vibration_motor = models.FloatField(default=0)
    temperature_opposite = models.FloatField(default=0)
    vibration_opposite = models.FloatField(default=0)
    opening_flaps = models.FloatField(default=0)
    corrected_label = models.CharField(max_length=50)
    expert_comment = models.TextField(blank=True, null=True)

    def __str__(self):
        return f"Feedback {self.corrected_label} - {self.created_at}"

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
    status = models.CharField(max_length=20) # NORMAL / ANOMALY
    confidence = models.FloatField()
    ai_diagnosis = models.TextField(blank=True, null=True)

    class Meta:
        ordering = ['-timestamp']

    def __str__(self):
        return f"{self.timestamp.strftime('%H:%M:%S')} - {self.status} ({self.confidence}%)"