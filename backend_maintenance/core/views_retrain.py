"""
ENDPOINT API POUR VALIDER UNE ALERTE
======================================
POST /api/alerts/<id>/validate/
"""
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
from core.models import Alert
from django.core.management import call_command
import subprocess


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def validate_alert(request, alert_id):
    """
    Valide une alerte et déclenche le retraining incrémental
    
    POST /api/alerts/123/validate/
    Body: {
        "is_real_failure": true/false,
        "notes": "Commentaire technicien"
    }
    """
    try:
        alert = Alert.objects.get(id=alert_id)
    except Alert.DoesNotExist:
        return Response(
            {"error": f"Alerte #{alert_id} introuvable"},
            status=status.HTTP_404_NOT_FOUND
        )
    
    is_real = request.data.get('is_real_failure', True)
    notes = request.data.get('notes', '')
    
    if is_real:
        # Lancer validation + ajout dans NewFailureEvent
        try:
            # En arrière-plan pour ne pas bloquer l'API
            subprocess.Popen([
                'python', 'manage.py', 'incremental_retrain',
                '--alert-id', str(alert_id)
            ])
            
            return Response({
                "success": True,
                "message": f"Alerte #{alert_id} validée. Retraining programmé.",
                "alert_id": alert_id,
                "status": "processing"
            })
        except Exception as e:
            return Response(
                {"error": f"Erreur validation: {str(e)}"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
    else:
        # Marquer comme fausse alerte
        alert.status = 'rejected'
        alert.ai_diagnosis += f"\n\n[TECHNICIEN] Fausse alerte: {notes}"
        alert.save()
        
        return Response({
            "success": True,
            "message": f"Alerte #{alert_id} marquée comme fausse alerte",
            "alert_id": alert_id,
            "status": "rejected"
        })


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def trigger_batch_validation(request):
    """
    Valide toutes les alertes pending en batch
    
    POST /api/alerts/validate-batch/
    """
    try:
        # Lancer en arrière-plan
        subprocess.Popen([
            'python', 'manage.py', 'incremental_retrain', '--auto'
        ])
        
        pending_count = Alert.objects.filter(
            severity='Critical',
            status='pending'
        ).count()
        
        return Response({
            "success": True,
            "message": f"Validation de {pending_count} alertes lancée",
            "pending_alerts": pending_count
        })
    except Exception as e:
        return Response(
            {"error": str(e)},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )
