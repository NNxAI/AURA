from django.contrib import admin
from .models import (
    SensorData, 
    FailureEvent, 
    MaintenancePersonnel, 
    TrainingFeedback,
    Alert,          
    PredictionLog   
)

# 1. CAPTEURS (On garde, ça semblait marcher)
@admin.register(SensorData)
class SensorDataAdmin(admin.ModelAdmin):
    list_display = (
        'timestamp', 
        'current_intensity', 
        'temperature_motor', 
        'vibration_motor',
        'temperature_opposite',
        'vibration_opposite', 
        'opening_flaps'
    )
    list_filter = ('timestamp',)

# 2. PANNES
@admin.register(FailureEvent)
class FailureEventAdmin(admin.ModelAdmin):
    list_display = ('failure_type', 'start_time', 'end_time', 'description')
    list_filter = ('failure_type',)

# 3. PERSONNEL
@admin.register(MaintenancePersonnel)
class PersonnelAdmin(admin.ModelAdmin):
    list_display = ('first_name', 'last_name', 'specialization', 'available')

# 4. FEEDBACK
@admin.register(TrainingFeedback)
class TrainingFeedbackAdmin(admin.ModelAdmin):
    list_display = ('created_at', 'corrected_label', 'expert_comment')

# ==========================================
# 5. ALERTES (VERSION SIMPLIFIÉE POUR RÉPARER LE CRASH)
# ==========================================
@admin.register(Alert)
class AlertAdmin(admin.ModelAdmin):
    # On laisse vide pour l'instant. Django affichera les colonnes par défaut.
    pass 

# ==========================================
# 6. PRÉDICTIONS (VERSION SIMPLIFIÉE POUR RÉPARER LE CRASH)
# ==========================================
@admin.register(PredictionLog)
class PredictionLogAdmin(admin.ModelAdmin):
    # On laisse vide pour l'instant.
    pass