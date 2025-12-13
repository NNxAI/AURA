"""
SIGNALS POUR RETRAINING AUTOMATIQUE
=====================================
Déclenche le retraining incrémental quand une alerte est validée
"""
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.core.management import call_command
from .models import NewFailureEvent
import logging

logger = logging.getLogger(__name__)


@receiver(post_save, sender=NewFailureEvent)
def trigger_incremental_retrain(sender, instance, created, **kwargs):
    """
    Signal déclenché quand une nouvelle panne est ajoutée manuellement
    """
    if created and instance.source == 'manual_validation':
        # Compter combien de pannes manuelles non encore intégrées
        pending_count = NewFailureEvent.objects.filter(
            source='manual_validation',
            integrated_in_training=False  # Ajoutez ce champ au modèle
        ).count()
        
        logger.info(f"Nouvelle panne manuelle ajoutée. Total en attente: {pending_count}")
        
        # Retraining automatique si >= 5 pannes
        if pending_count >= 5:
            logger.info("🚀 Déclenchement RETRAINING AUTOMATIQUE")
            
            try:
                # Lancer retraining en arrière-plan (Celery recommandé en prod)
                # from .tasks import retrain_model_task
                # retrain_model_task.delay()
                
                # Pour dev: lancer directement (bloquant)
                call_command('train_ensemble')
                
                # Marquer comme intégrées
                NewFailureEvent.objects.filter(
                    source='manual_validation',
                    integrated_in_training=False
                ).update(integrated_in_training=True)
                
                logger.info("✅ Retraining terminé")
            except Exception as e:
                logger.error(f"❌ Erreur retraining: {e}")
