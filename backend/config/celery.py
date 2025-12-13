import os
from celery import Celery
from celery.schedules import crontab

# On définit les settings Django par défaut
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')

app = Celery('aura_maintenance')

# On charge la config depuis settings.py (tout ce qui commence par CELERY_)
app.config_from_object('django.conf:settings', namespace='CELERY')

# On découvre automatiquement les tâches dans les dossiers 'tasks.py'
app.autodiscover_tasks()

# === LE PLANNING (C'est ici que tu codes l'heure) ===
app.conf.beat_schedule = {
    'retrain-every-night': {
        'task': 'core.tasks.auto_retrain_task',
        'schedule': crontab(hour=3, minute=0),  # Tous les jours à 3h du matin
        # 'schedule': 60.0,                         # Toutes les 60 secondes
    },
}