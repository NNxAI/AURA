import os
import joblib
import pandas as pd
import numpy as np
from openai import OpenAI
from django.conf import settings
from rest_framework import status, viewsets, serializers
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.response import Response
from drf_yasg.utils import swagger_auto_schema

# Imports locaux
from .serializers import (
    SensorDataInputSerializer, 
    PersonnelSerializer, 
    TrainingFeedbackSerializer, 
    AlertSerializer
)
from .models import (
    MaintenancePersonnel, 
    TrainingFeedback, 
    SensorData, 
    Alert
)

# ==========================================
# 1. CHARGEMENT DES MODÈLES
# ==========================================
MODELS_DIR = os.path.join(settings.BASE_DIR, 'core/ml_models')

try:
    model = joblib.load(os.path.join(MODELS_DIR, 'model.pkl'))
    scaler = joblib.load(os.path.join(MODELS_DIR, 'aura_scaler.pkl'))
    encoder = joblib.load(os.path.join(MODELS_DIR, 'aura_label_encoder.pkl'))
    
    # On charge la liste des features pour être sûr de l'ordre
    features_path = os.path.join(MODELS_DIR, 'aura_features_list.pkl')
    if os.path.exists(features_path):
        model_features = joblib.load(features_path)
    else:
        model_features = []
        
    print(f"✅ Modèles IA chargés. Features attendues: {len(model_features)}")
except Exception as e:
    print(f"⚠️ Erreur chargement modèles : {e}")
    model = None
    model_features = []

# ==========================================
# 2. INTELLIGENCE ARTIFICIELLE (OLLAMA)
# ==========================================
def get_ai_advice(sensor_data, drift_data, confidence, status_label, raw_label):
    """
    Génère un diagnostic expert basé sur les RAW DATA + DRIFTS (Tendances) + RÈGLES PHYSIQUES.
    """
    OLLAMA_URL = "http://backend_ollama:11434/v1"
    MODEL_NAME = "qwen2.5:1.5b" 

    # 1. Extraction des données brutes
    temp_mot = sensor_data.get('temperature_motor', 0)
    vib_mot = sensor_data.get('vibration_motor', 0)
    intensite = sensor_data.get('current_intensity', 0)

    # 2. Analyse Linguistique des Drifts (Traduire les maths en mots)
    vib_drift = drift_data.get('vibration_motor_drift', 0)
    temp_drift = drift_data.get('temperature_motor_drift', 0)
    amp_drift = drift_data.get('current_intensity_drift', 0)

    behavior_desc = []
    
    # Contextualisation pour le LLM (Drifts + Seuils Absolus)
    if vib_drift > 0.5: behavior_desc.append("Vibration en hausse rapide")
    if temp_drift > 2.0: behavior_desc.append("Surchauffe progressive détectée")
    
    # Règles Physiques Explicites pour le contexte LLM
    if temp_mot > 90: behavior_desc.append("TEMPÉRATURE CRITIQUE (>90°C)") 
    if vib_mot > 7: behavior_desc.append("VIBRATION CRITIQUE (>7mm/s)") 

    if not behavior_desc: behavior_desc.append("Signaux stables")

    context_str = ", ".join(behavior_desc)

    # 3. Construction du Prompt
    if status_label == "ANOMALY":
        content = f"""Tu es un Expert Senior en Maintenance Industrielle chez OCP.
Alerte Système: {raw_label} (Confiance : {confidence}%).
Contexte Technique: {context_str}.

Données Actuelles :
- Température Moteur: {temp_mot}°C
- Vibration Moteur: {vib_mot} mm/s
- Ampérage: {intensite} A

TÂCHE :
Donne un diagnostic court et une action immédiate.
IMPORTANT : Si Temp > 90°C ou Vib > 7mm/s, ordonne l'arrêt immédiat pour sécurité.

FORMAT DE RÉPONSE :
Observation : [Analyse des valeurs]
Cause Probable : [Cause physique]
Action Requise : [Ordre technique]
"""
    else:
        # Mode Normal (Eco-Coach)
        content = f"""Tu es un Coach en Efficacité Énergétique.
La machine fonctionne normalement.
Données : Ampérage {intensite}A, Température {temp_mot}°C.
Donne un conseil court (1 phrase) pour optimiser la consommation ou la maintenance préventive.
"""

    try:
        client = OpenAI(base_url=OLLAMA_URL, api_key="ollama")
        response = client.chat.completions.create(
            model=MODEL_NAME,
            messages=[{"role": "user", "content": content}],
            max_tokens=200, 
            temperature=0.1, # Très bas pour éviter les hallucinations sur des données critiques
        )
        return response.choices[0].message.content
    except:
        return "Analyse IA indisponible (Service Ollama hors ligne)."

# ==========================================
# 3. FONCTION DE CALCUL (FEATURE ENGINEERING)
# ==========================================
def prepare_features(input_data):
    """
    Récupère l'historique et calcule les Drifts pour correspondre au modèle.
    Retourne le vecteur pour le modèle ET un dictionnaire pour le LLM.
    """
    base_cols = [
        'current_intensity', 'temperature_motor', 'vibration_motor',
        'temperature_opposite', 'vibration_opposite', 'opening_flaps'
    ]
    
    # 1. Historique (150 derniers points)
    history_qs = SensorData.objects.all().order_by('-timestamp')[:150]
    df = pd.DataFrame(list(history_qs.values(*base_cols)))
    
    if df.empty:
        df = pd.DataFrame(columns=base_cols)
    else:
        df = df.iloc[::-1].reset_index(drop=True)

    # 2. Ajout donnée actuelle
    current_row = pd.DataFrame([input_data])
    df = pd.concat([df, current_row], ignore_index=True)

    # 3. Calculs
    SHORT_WINDOW = 6
    LONG_WINDOW = 144

    final_vector = {k: input_data[k] for k in base_cols}
    drift_info = {}

    for col in ['vibration_motor', 'temperature_motor', 'current_intensity']:
        rolling_short = df[col].rolling(window=SHORT_WINDOW).mean()
        rolling_long = df[col].rolling(window=LONG_WINDOW).mean()
        
        val_short = rolling_short.iloc[-1]
        val_long = rolling_long.iloc[-1]
        
        # Cold Start fallback
        if pd.isna(val_short): val_short = input_data[col]
        if pd.isna(val_long): val_long = input_data[col]

        drift = val_short - val_long
        
        final_vector[f'{col}_drift'] = drift
        final_vector[f'{col}_short'] = val_short
        
        drift_info[f'{col}_drift'] = drift

    # 4. Ordre pour le ML
    ordered_values = []
    for feature_name in model_features:
        ordered_values.append(final_vector.get(feature_name, 0))

    return ordered_values, drift_info

# ==========================================
# 4. API PREDICTION (ENDPOINT PRINCIPAL)
# ==========================================
@swagger_auto_schema(method='post', request_body=SensorDataInputSerializer)
@api_view(['POST'])
@permission_classes([IsAuthenticated])
def predict_status_api(request):
    if not model:
        return Response({"error": "Modèle en cours de maintenance"}, status=503)

    serializer = SensorDataInputSerializer(data=request.data)
    if serializer.is_valid():
        data = serializer.validated_data
        
        try:
            # --- 0. OFF-LINE CHECK (Règle Métier 1) ---
            # Si l'ampérage est quasi nul, la machine est éteinte.
            if data['current_intensity'] < 1.0:
                return Response({
                    "status": "OFFLINE",
                    "type_detail": "STOPPED",
                    "confidence": "100.0%",
                    "alert": False,
                    "ai_diagnosis": "Machine à l'arrêt (Courant nul). Aucune analyse requise.",
                    "technician_alert": None
                })

            # --- 0.5 PHYSICS SAFETY NET (Règle Métier 2) ---
            # C'est ici qu'on force l'IA à respecter la physique.
            # Si ces seuils sont dépassés, on IGNORE le Random Forest et on crie au loup.
            
            forced_anomaly = None
            
            if data['temperature_motor'] > 90 or data['temperature_opposite'] > 90:
                forced_anomaly = "SURCHAUFFE_CRITIQUE"
            elif data['vibration_motor'] > 7.0 or data['vibration_opposite'] > 7.0:
                forced_anomaly = "VIBRATION_EXCESSIVE"
            
            # --- 1. Feature Engineering ---
            features_vector, drift_info = prepare_features(data)
            
            # --- 2. Prédiction ML (Si pas de forçage physique) ---
            if forced_anomaly:
                final_status = "ANOMALY"
                raw_label = forced_anomaly
                confidence = 100.0 # Certitude absolue car c'est une loi physique
                ai_input_label = forced_anomaly # On dit à l'IA que c'est une surchauffe
            else:
                # Sinon, on laisse le Random Forest décider basé sur les drifts
                features_scaled = scaler.transform(np.array([features_vector]))
                pred_idx = model.predict(features_scaled)[0]
                raw_label = str(encoder.inverse_transform([pred_idx])[0]).upper()
                
                confidence = 100.0
                if hasattr(model, "predict_proba"):
                    confidence = round(max(model.predict_proba(features_scaled)[0]) * 100, 2)

                final_status = "NORMAL" if raw_label in ["NORMAL", "PROGRAMME"] else "ANOMALY"
                ai_input_label = raw_label

            # --- 3. IA Générative (Conseil) ---
            ai_text = get_ai_advice(data, drift_info, confidence, final_status, ai_input_label)

            # --- 4. Gestion Technicien & Alerte ---
            assigned_tech = None
            if final_status == "ANOMALY":
                # Si c'est une surchauffe forcée, on assigne un Mécanicien (MM) par défaut
                speciality = "MM" if forced_anomaly else raw_label
                
                tech = MaintenancePersonnel.objects.filter(
                    specialization=speciality,
                    available=True
                ).first()

                # Nettoyage du message pour le SMS/Dashboard
                try:
                    short_reason = ai_text.split("Cause Probable :")[1].split('\n')[0].strip()
                except:
                    short_reason = f"Anomalie détectée : {raw_label}"

                if tech:
                    assigned_tech = {
                        "found": True,
                        "name": f"{tech.first_name} {tech.last_name}",
                        "phone": tech.phone_number,
                        "message": f"AURA URGENT: {raw_label} sur C-07. {short_reason}"
                    }
                else:
                    assigned_tech = {
                        "found": False,
                        "name": "Non assigné",
                        "message": "Aucun technicien disponible. Escalade requise."
                    }
                
                # Sauvegarde de l'alerte en BDD
                try:
                    Alert.objects.create(
                        asset_id="Ventilateur C-07",
                        temperature=data['temperature_motor'],
                        vibration=data['vibration_motor'],
                        severity='Critical' if (confidence > 80 or forced_anomaly) else 'Warning'
                    )
                except:
                    pass

            return Response({
                "status": final_status,
                "type_detail": raw_label,
                "confidence": f"{confidence}%",
                "alert": final_status != "NORMAL",
                "ai_diagnosis": ai_text,
                "technician_alert": assigned_tech
            })

        except Exception as e:
            import traceback
            traceback.print_exc()
            return Response({"error": str(e)}, status=500)

    return Response(serializer.errors, status=400)

# ==========================================
# 5. AUTRES VUES (Feedback, CRUD)
# ==========================================

class FeedbackSerializer(serializers.Serializer):
    features = serializers.DictField(help_text="JSON capteurs : {'current_intensity': 10, ...}")
    real_label = serializers.CharField(help_text="Le vrai statut (ex: MECANIQUE)")
    comment = serializers.CharField(required=False, help_text="Commentaire optionnel")

@swagger_auto_schema(method='post', request_body=FeedbackSerializer)
@api_view(['POST'])
@permission_classes([IsAuthenticated])
def submit_feedback_api(request):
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
    permission_classes = []

class FeedbackManagementViewSet(viewsets.ModelViewSet):
    queryset = TrainingFeedback.objects.all().order_by('-created_at')
    serializer_class = TrainingFeedbackSerializer
    permission_classes = [IsAuthenticated]

class AlertViewSet(viewsets.ModelViewSet):
    queryset = Alert.objects.all().order_by('-timestamp')
    serializer_class = AlertSerializer
    permission_classes = []