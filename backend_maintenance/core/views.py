import os
import joblib
import numpy as np
from openai import OpenAI
from django.conf import settings
from rest_framework import status, viewsets, serializers
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from drf_yasg.utils import swagger_auto_schema
from .serializers import SensorDataInputSerializer, PersonnelSerializer
from .serializers import SensorDataInputSerializer, PersonnelSerializer, TrainingFeedbackSerializer, AlertSerializer
from .models import MaintenancePersonnel, TrainingFeedback, Alert

# ==========================================
# 1. CHARGEMENT DES MODÈLES (Random Forest)
# ==========================================
MODELS_DIR = os.path.join(settings.BASE_DIR, 'core/ml_models')

try:
    model = joblib.load(os.path.join(MODELS_DIR, 'model.pkl'))
    scaler = joblib.load(os.path.join(MODELS_DIR, 'aura_scaler.pkl'))
    encoder = joblib.load(os.path.join(MODELS_DIR, 'aura_label_encoder.pkl'))
    print(f"✅ Modèles IA chargés avec succès.")
except Exception as e:
    print(f"⚠️ Erreur chargement modèles : {e}")
    model = None

# ==========================================
# 2. FONCTION INTELLIGENTE (OLLAMA LOCAL)
# ==========================================
from openai import OpenAI

def get_ai_advice(sensor_data, confidence, status_label):
    """
    Appelle Ollama (Qwen 2.5) pour générer un diagnostic ou un conseil.
    """
    # Configuration
    OLLAMA_URL = "http://backend_ollama:11434/v1"  # Assurez-vous que c'est le bon nom du service Docker
    MODEL_NAME = "qwen2.5:1.5b"

    # 1. Formatage des données (Extraction sécurisée avec valeurs par défaut)
    intensite = sensor_data.get('current_intensity', 0)
    temp_mot = sensor_data.get('temperature_motor', 0)
    vib_mot = sensor_data.get('vibration_motor', 0)
    volets = sensor_data.get('opening_flaps', 0)

    # Création du bloc de texte pour l'IA
    formatted_data = (
        f"- Température Moteur : {temp_mot}°C\n"
        f"- Ouverture Volets : {volets}%\n"
        f"- Vibration : {vib_mot} mm/s\n"
        f"- Intensité : {intensite} A"
    )

    # 2. Construction du Prompt
    if status_label == "ANOMALY":
        content = f"""Tu es un expert senior en maintenance industrielle.
Une anomalie technique a été détectée sur une machine rotative (Confiance IA : {confidence}%).

Données techniques actuelles :
{formatted_data}

Tâche :
1. Analyse les données pour trouver la cause racine.
2. Donne un diagnostic technique bref et une action préventive.

CONTRAINTES STRICTES :
- Réponds UNIQUEMENT en Français.
- Respecte EXACTEMENT le format ci-dessous.

Format de réponse obligatoire :
[Composant suspect : (ex: Roulement, Axe, Bobinage)]
[Action recommandée : (ex: Graisser, Serrer, Remplacer)]
"""
    else:
        # Mode Eco-Coach (Status NORMAL)
        content = f"""Rôle : Expert en efficacité énergétique.
Données machine :
{formatted_data}

Tâche :
Vérifie si la consommation d'énergie est optimale (Corrélation Température vs Volets).
Réponds UNIQUEMENT en Français.
Fais une seule phrase de conseil professionnel et concis.
"""

    # 3. Appel API
    try:
        # On utilise le client OpenAI compatible avec Ollama
        client = OpenAI(base_url=OLLAMA_URL, api_key="ollama")

        response = client.chat.completions.create(
            model=MODEL_NAME,
            messages=[{"role": "user", "content": content}],
            max_tokens=150,
            temperature=0.2  # Température basse pour des réponses plus factuelles/stables
        )
        
        # Retourne le contenu du message
        return response.choices[0].message.content

    except Exception as e:
        print(f"❌ Erreur lors de l'appel Ollama : {e}")
        # Retourne un message par défaut pour ne pas faire planter le front-end
        return "⚠️ Analyse IA indisponible (Vérifiez la connexion au service Ollama)."

# ==========================================
# 3. API PREDICTION
# ==========================================
@swagger_auto_schema(method='post', request_body=SensorDataInputSerializer)
@api_view(['POST'])
@permission_classes([IsAuthenticated])
def predict_status_api(request):
    
    if not model:
        return Response({"error": "Modèles ML non chargés"}, status=503)

    serializer = SensorDataInputSerializer(data=request.data)
    
    if serializer.is_valid():
        data = serializer.validated_data
        features = [
            data['current_intensity'], data['temperature_motor'], 
            data['vibration_motor'], data['temperature_opposite'], 
            data['vibration_opposite'], data['opening_flaps']
        ]
        
        try:
            # 1. Prédiction Mathématique (Random Forest)
            features_scaled = scaler.transform(np.array([features]))
            pred_idx = model.predict(features_scaled)[0]
            raw_label = encoder.inverse_transform([pred_idx])[0]
            
            if hasattr(model, "predict_proba"):
                confidence = round(max(model.predict_proba(features_scaled)[0]) * 100, 2)
            else:
                confidence = 100.0

            final_status = "NORMAL" if str(raw_label).upper() == "NORMAL" else "ANOMALY"
            
            # 2. Diagnostic Linguistique (Ollama)
            ai_text = get_ai_advice(data, confidence, final_status)

            # 3. Assignation et Génération du Message d'Alerte
            assigned_tech_info = None
            
            if final_status == "ANOMALY":
                # Recherche du spécialiste disponible
                tech = MaintenancePersonnel.objects.filter(
                    specialization=str(raw_label).upper(), 
                    available=True
                ).first()

                if tech:
                    # --- CRÉATION DU MESSAGE AUTOMATIQUE ---
                    # On nettoie un peu le texte de l'IA pour qu'il tienne dans un message court
                    short_diagnosis = ai_text.split('\n')[0] if ai_text else "Vérification requise."
                    
                    sms_content = (
                        f"🚨 AURA ALERTE : Panne {raw_label} détectée.\n"
                        f"Bonjour {tech.first_name}, intervention requise.\n"
                        f"Confiance IA: {confidence}%\n"
                        f"Conseil: {short_diagnosis}"
                    )

                    assigned_tech_info = {
                        "found": True,
                        "id": tech.id,
                        "name": f"{tech.first_name} {tech.last_name}",
                        "phone": tech.phone_number,
                        "auto_message": sms_content  # <--- LE MESSAGE EST ICI
                    }
                else:
                    # Cas critique : Personne n'est dispo
                    assigned_tech_info = {
                        "found": False,
                        "name": "Aucun technicien disponible",
                        "auto_message": f"URGENT : Panne {raw_label} critique. Aucun technicien dispo. Contacter le superviseur."
                    }

                # Create Alert Record
                try:
                    Alert.objects.create(
                        asset_id="Moteur Principal", # Default for now, or pass from request
                        temperature=data['temperature_motor'],
                        vibration=data['vibration_motor'],
                        severity='Critical' if confidence > 80 else 'Warning'
                    )
                except Exception as e:
                    print(f"Failed to create alert: {e}")

            # 4. Réponse API
            return Response({
                "status": final_status,
                "type_detail": raw_label,
                "confidence": f"{confidence}%",
                "alert": final_status != "NORMAL",
                "ai_diagnosis": ai_text,
                "technician_alert": assigned_tech_info # On renvoie le tout au Front
            }, status=status.HTTP_200_OK)

        except Exception as e:
            return Response({"error": str(e)}, status=500)
    
    return Response(serializer.errors, status=400)

# ==========================================
# 4. API FEEDBACK (POUR SWAGGER)
# ==========================================

class FeedbackSerializer(serializers.Serializer):
    features = serializers.DictField(help_text="JSON capteurs : {'current_intensity': 10, ...}")
    real_label = serializers.CharField(help_text="Le vrai statut (ex: MECANIQUE)")
    comment = serializers.CharField(required=False, help_text="Commentaire optionnel")

@swagger_auto_schema(method='post', request_body=FeedbackSerializer)
@api_view(['POST'])
@permission_classes([IsAuthenticated])
def submit_feedback_api(request):
    """
    Enregistre la correction humaine.
    """
    data = request.data
    try:
        features = data.get('features', {})
        TrainingFeedback.objects.create(
            current_intensity=features.get('current_intensity', 0),
            temperature_motor=features.get('temperature_motor', 0),
            vibration_motor=features.get('vibration_motor', 0),
            temperature_opposite=features.get('temperature_opposite', 0),
            vibration_opposite=features.get('vibration_opposite', 0),
            opening_flaps=features.get('opening_flaps', 0),
            corrected_label=data.get('real_label', 'NORMAL'),
            expert_comment=data.get('comment', '')
        )
        return Response({"message": "Feedback enregistré !"}, status=200)
    except Exception as e:
        return Response({"error": str(e)}, status=400)

class PersonnelViewSet(viewsets.ModelViewSet):
    queryset = MaintenancePersonnel.objects.all().order_by('-created_at')
    serializer_class = PersonnelSerializer
    # Allow unauthenticated access for dev; add IsAuthenticated for production
    permission_classes = []

# ==========================================
# 5. GESTION COMPLÈTE FEEDBACK (CRUD)
# ==========================================
class FeedbackManagementViewSet(viewsets.ModelViewSet):
    """
    Permet de :
    - VOIR la liste des feedbacks (GET)
    - MODIFIER un feedback (PUT /api/feedbacks/ID/)
    - SUPPRIMER un feedback (DELETE /api/feedbacks/ID/)
    """
    queryset = TrainingFeedback.objects.all().order_by('-created_at')
    serializer_class = TrainingFeedbackSerializer
    permission_classes = [IsAuthenticated]

class AlertViewSet(viewsets.ModelViewSet):
    queryset = Alert.objects.all().order_by('-timestamp')
    serializer_class = AlertSerializer
    permission_classes = [] # Allow open access for now, similar to PersonnelViewSet
