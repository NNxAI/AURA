from .models import TrainingFeedback 
import os
import joblib
import numpy as np
from openai import OpenAI
from django.conf import settings
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from drf_yasg.utils import swagger_auto_schema
from .serializers import SensorDataInputSerializer
from rest_framework import viewsets
from .models import MaintenancePersonnel
from .serializers import PersonnelSerializer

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
def get_ai_advice(sensor_data, confidence, status_label):
    """
    Appelle Ollama (Qwen 2.5) avec un style DIRECT et IMPÉRATIF.
    """
    OLLAMA_URL = "http://ollama:11434/v1"
    MODEL_NAME = "qwen2.5:1.5b"

    # 1. Formatage des données
    intensite = sensor_data.get('current_intensity', 0)
    temp_mot = sensor_data.get('temperature_motor', 0)
    vib_mot = sensor_data.get('vibration_motor', 0)
    volets = sensor_data.get('opening_flaps', 0)

    formatted_data = (
        f"- Température Moteur : {temp_mot}°C\n"
        f"- Ouverture Volets : {volets}%\n"
        f"- Vibration : {vib_mot} mm/s"
    )

    # 2. Construction du Prompt STRICT
    if status_label == "ANOMALY":
        content = f"""
        Tu es un système d'alerte automatique.
        Situation : PANNE DÉTECTÉE (Confiance {confidence}%).
        Données :
        {formatted_data}

        CONSIGNES DE RÉPONSE :
        - Ne dis PAS "Bonjour" ni "Voici".
        - Sois télégraphique et urgent.
        - Structure : [CAUSE PROBABLE] -> [ACTION 1] -> [ACTION 2].
        """
    else:
        # Mode Eco-Coach : Optimisation Énergétique
        content = f"""
        Tu es un expert en efficacité énergétique industrielle.
        Données actuelles :
        {formatted_data}

        RÈGLES MÉTIER :
        - Les volets servent à refroidir. 
        - Si Temp < 70°C et Volets > 80% => C'est de la SUR-VENTILATION (Gaspillage).
        
        CONSIGNES STRICTES :
        1. Ne mets JAMAIS de guillemets "".
        2. Ne dis pas "Bonjour".
        3. Structure : [Constat Température] + [Critique Volets] + [Action Chiffrée].
        4. Utilise le terme "énergie de ventilation".

        
        """

    try:
        client = OpenAI(base_url=OLLAMA_URL, api_key="ollama")

        response = client.chat.completions.create(
            model=MODEL_NAME,
            messages=[{"role": "user", "content": content}],
            max_tokens=150,
            temperature=0.1 # Température très basse = Robotique / Pas de créativité
        )
        return response.choices[0].message.content

    except Exception as e:
        print(f"Erreur Ollama : {e}")
        return "⚠️ IA non disponible (Vérifiez Docker)."

# ==========================================
# 3. API PREDICTION
# ==========================================
@swagger_auto_schema(method='post', request_body=SensorDataInputSerializer)
@api_view(['POST'])
@permission_classes([IsAuthenticated])
def predict_status_api(request):
    
    # Vérif si modèle chargé
    if not model:
        return Response({"error": "Modèles ML non chargés"}, status=503)

    serializer = SensorDataInputSerializer(data=request.data)
    
    if serializer.is_valid():
        data = serializer.validated_data
        
        # A. Préparation Données
        features = [
            data['current_intensity'], data['temperature_motor'], 
            data['vibration_motor'], data['temperature_opposite'], 
            data['vibration_opposite'], data['opening_flaps']
        ]
        
        # B. Prédiction Random Forest (Maths)
        try:
            features_scaled = scaler.transform(np.array([features]))
            pred_idx = model.predict(features_scaled)[0]
            raw_label = encoder.inverse_transform([pred_idx])[0]
            
            # Confiance
            if hasattr(model, "predict_proba"):
                confidence = round(max(model.predict_proba(features_scaled)[0]) * 100, 2)
            else:
                confidence = 100.0

            # Statut Binaire
            final_status = "NORMAL" if str(raw_label).upper() == "NORMAL" else "ANOMALY"
            
            # C. Appel IA (Langage)
            ai_text = get_ai_advice(data, confidence, final_status)

            # D. Réponse Finale
            return Response({
                "status": final_status,
                "confidence": f"{confidence}%",
                "alert": final_status != "NORMAL",
                "ai_diagnosis": ai_text
            }, status=status.HTTP_200_OK)

        except Exception as e:
            return Response({"error": str(e)}, status=500)
    
    return Response(serializer.errors, status=400)




@api_view(['POST'])
@permission_classes([IsAuthenticated])
def submit_feedback_api(request):
    """
    API appelée par le Dashboard quand l'utilisateur corrige le ML.
    Reçoit: { features: {...}, label: 'MECANIQUE', comment: '...' }
    """
    data = request.data
    
    try:
        # On extrait les données capteurs envoyées par le front
        features = data.get('features', {})
        
        TrainingFeedback.objects.create(
            current_intensity=features.get('current_intensity', 0),
            temperature_motor=features.get('temperature_motor', 0),
            vibration_motor=features.get('vibration_motor', 0),
            temperature_opposite=features.get('temperature_opposite', 0),
            vibration_opposite=features.get('vibration_opposite', 0),
            opening_flaps=features.get('opening_flaps', 0),
            
            corrected_label=data.get('real_label', 'NORMAL'), # La correction
            expert_comment=data.get('comment', '')
        )
        
        return Response({"message": "Feedback enregistré pour le futur entraînement !"}, status=200)

    except Exception as e:
        return Response({"error": str(e)}, status=400)

class PersonnelViewSet(viewsets.ModelViewSet):
    """
    API pour gérer l'équipe de maintenance.
    Permet de : lister, ajouter, modifier et supprimer des techniciens.
    """
    queryset = MaintenancePersonnel.objects.all().order_by('-created_at')
    serializer_class = PersonnelSerializer
    permission_classes = [IsAuthenticated] # Sécurité : il faut être connecté