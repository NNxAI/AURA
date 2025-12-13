from django.contrib import admin
from .models import (
    SensorData, 
    FailureEvent, 
    MaintenancePersonnel, 
    NewFailureEvent,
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

#4. New Failure Events lire et ajouter
@admin.register(NewFailureEvent)
class NewFailureEventAdmin(admin.ModelAdmin):
    list_display = ('failure_type', 'start_time', 'end_time', 'description', 'created_at')
    list_filter = ('failure_type',)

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