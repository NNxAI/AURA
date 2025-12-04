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

# Predictive Maintenance Task
_predictor = None

@shared_task
def run_maintenance_scan():
    """
    Background task that runs predictive maintenance scanning.
    """
    global _predictor
    
    try:
        # Try to import PyTorch-based predictor
        from core.services.prediction_service import MaintenancePredictor
        
        if _predictor is None:
            _predictor = MaintenancePredictor()
        
        result = _predictor.predict_and_alert()
        logger.info(result)
        return result
        
    except ImportError as e:
        # Fall back to trend-based PREDICTIVE model (24h ahead)
        logger.warning(f"PyTorch not available, using trend-based PREDICTIVE model: {e}")
        from core.services.predictive_model import PredictiveMaintenanceModel
        
        predictor = PredictiveMaintenanceModel()
        result = predictor.predict_and_alert()
        logger.info(result)
        return result
        
    except Exception as e:
        logger.error(f"Prediction failed: {e}")
        import traceback
        traceback.print_exc()
        return f"Error: {e}"