from django.contrib import admin
# J'ai ajouté TrainingFeedback dans les imports 👇
from .models import SensorData, FailureEvent, MaintenancePersonnel, TrainingFeedback

# ==========================================
# 1. DONNÉES CAPTEURS (Historique)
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

# ==========================================
# 2. GESTION DES PANNES
# ==========================================
@admin.register(FailureEvent)
class FailureEventAdmin(admin.ModelAdmin):
    list_display = ('failure_type', 'start_time', 'end_time', 'description')
    list_filter = ('failure_type', 'start_time')

# ==========================================
# 3. ÉQUIPE MAINTENANCE
# ==========================================
@admin.register(MaintenancePersonnel)
class PersonnelAdmin(admin.ModelAdmin):
    list_display = ('first_name', 'last_name', 'specialization', 'phone_number', 'email', 'available')
    list_filter = ('specialization', 'available')
    search_fields = ('first_name', 'last_name', 'email')

# ==========================================
# 4. FEEDBACK UTILISATEUR (NOUVEAU)
# ==========================================
@admin.register(TrainingFeedback)
class TrainingFeedbackAdmin(admin.ModelAdmin):
    """
    Permet de voir les corrections envoyées par le Dashboard.
    C'est ici que tu verras les données qui serviront au ré-entraînement.
    """
    # On affiche la date, le label corrigé (la vérité) et le commentaire
    list_display = ('created_at', 'corrected_label', 'expert_comment')
    
    # Filtres utiles pour voir combien de "MECANIQUE" ont été signalés par exemple
    list_filter = ('corrected_label', 'created_at')
    
    # Recherche par commentaire
    search_fields = ('expert_comment', 'corrected_label')