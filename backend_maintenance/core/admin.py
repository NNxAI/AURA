from django.contrib import admin
from .models import SensorData, FailureEvent, MaintenancePersonnel  # <--- AJOUT DE L'IMPORT ICI

# ==========================================
# 1. VOS TABLES EXISTANTES (Ne pas toucher)
# ==========================================
@admin.register(SensorData)
class SensorDataAdmin(admin.ModelAdmin):
    list_display = (
        'timestamp', 
        'current_intensity', 
        'temperature_motor', 
        'vibration_motor',
        'temperature_opposite',
        'opening_flaps'
    )
    list_filter = ('timestamp',)
    search_fields = ('timestamp',)

@admin.register(FailureEvent)
class FailureEventAdmin(admin.ModelAdmin):
    list_display = ('failure_type', 'start_time', 'end_time', 'description')
    list_filter = ('failure_type', 'start_time')

# ==========================================
# 2. NOUVELLE TABLE : ÉQUIPE MAINTENANCE
# ==========================================
@admin.register(MaintenancePersonnel)
class PersonnelAdmin(admin.ModelAdmin):
    # Les colonnes que vous verrez dans le tableau
    list_display = ('first_name', 'last_name', 'specialization', 'phone_number', 'email', 'available')
    
    # Les filtres sur la droite (très pratique !)
    list_filter = ('specialization', 'available')
    
    # La barre de recherche en haut
    search_fields = ('first_name', 'last_name', 'email')