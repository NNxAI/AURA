from celery import shared_task
from django.core.management import call_command
import logging

logger = logging.getLogger(__name__)

@shared_task
def auto_retrain_task():
    """
    Tâche de fond qui lance le ré-entraînement du modèle.
    """
    logger.info("🤖 CELERY : Démarrage de l'entraînement automatique...")
    
    try:
        # Appelle ta commande existante train_model.py
        call_command('train_model')
        logger.info("✅ CELERY : Entraînement terminé avec succès.")
        return "Entraînement OK"
    except Exception as e:
        logger.error(f"❌ CELERY : Erreur pendant l'entraînement : {str(e)}")
        return f"Erreur: {str(e)}"