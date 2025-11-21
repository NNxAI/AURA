from django.contrib import admin
from .models import SensorData, FailureEvent

@admin.register(SensorData)
class SensorDataAdmin(admin.ModelAdmin):
    # On affiche les nouvelles colonnes précises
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