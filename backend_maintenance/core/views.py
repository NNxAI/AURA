import os
import joblib
import pandas as pd
import numpy as np
from django.conf import settings
from django.db.models import Q
from rest_framework import status, viewsets, serializers
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.response import Response
from drf_yasg.utils import swagger_auto_schema
from django.utils import timezone
from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from .models import PredictionLog

# OpenAI import for chatbot
try:
    from openai import OpenAI
except ImportError:
    OpenAI = None

# Imports locaux
from .serializers import (
    SensorDataInputSerializer, 
    PersonnelSerializer, 
    NewFailureEventSerializer, 
    AlertSerializer,
    SensorDataSerializer,
    ReportDataSerializer,
    FailureEventSerializer
)
from .models import (
    MaintenancePersonnel,  
    SensorData, 
    NewFailureEvent,
    Alert,
    FailureEvent,
    RULPrediction,
    AutoencoderModel
)

# ==========================================
# 1. CHARGEMENT DES MODÈLES
# ==========================================
MODELS_DIR = os.path.join(settings.BASE_DIR, 'core/ml_models')

# Variables globales pour ensemble model
ensemble_autoencoder = None
ensemble_encoder = None
ensemble_rf = None
ensemble_scaler = None
ensemble_le = None
ensemble_metadata = None

# Linear model variables
linear_model = None
linear_scaler = None
linear_features = None
linear_thresholds = None
use_linear_model = False

try:
    # First try to load LINEAR MODEL (simple vibration/temperature based)
    linear_model_path = os.path.join(MODELS_DIR, 'linear_model.pkl')
    linear_scaler_path = os.path.join(MODELS_DIR, 'linear_scaler.pkl')
    linear_features_path = os.path.join(MODELS_DIR, 'linear_features.pkl')
    linear_thresholds_path = os.path.join(MODELS_DIR, 'linear_thresholds.pkl')
    
    if all(os.path.exists(p) for p in [linear_model_path, linear_scaler_path, linear_features_path]):
        linear_model = joblib.load(linear_model_path)
        linear_scaler = joblib.load(linear_scaler_path)
        linear_features = joblib.load(linear_features_path)
        if os.path.exists(linear_thresholds_path):
            linear_thresholds = joblib.load(linear_thresholds_path)
        use_linear_model = True
        print(f"✅ Linear Model loaded. Features: {len(linear_features)}")
        
        # Set as main model
        model = linear_model
        scaler = linear_scaler
        model_features = linear_features
        encoder = None  # Linear model outputs 0/1 directly
    else:
        # Fallback: Try ENSEMBLE model
        ensemble_rf_path = os.path.join(MODELS_DIR, 'ensemble_random_forest.pkl')
        ensemble_scaler_path = os.path.join(MODELS_DIR, 'ensemble_scaler.pkl')
        ensemble_le_path = os.path.join(MODELS_DIR, 'ensemble_label_encoder.pkl')
        ensemble_metadata_path = os.path.join(MODELS_DIR, 'ensemble_metadata.json')
        
        if all(os.path.exists(p) for p in [ensemble_rf_path, ensemble_scaler_path, ensemble_le_path]):
            try:
                import json
                
                ensemble_rf = joblib.load(ensemble_rf_path)
                ensemble_scaler = joblib.load(ensemble_scaler_path)
                ensemble_le = joblib.load(ensemble_le_path)
                
                with open(ensemble_metadata_path, 'r') as f:
                    ensemble_metadata = json.load(f)
                
                n_features = ensemble_metadata.get('n_features', ensemble_metadata.get('n_features_ensemble', 0))
                print(f"✅ Modèle ENSEMBLE chargé. Features: {n_features}")
                model = ensemble_rf
                scaler = ensemble_scaler
                encoder = ensemble_le
                model_features = ensemble_metadata['feature_cols']
            except Exception as e:
                print(f"⚠️ Erreur chargement ensemble: {e}")
                ensemble_rf = None
        
        # Fallback: Modèle Random Forest simple
        if not use_linear_model and ensemble_rf is None:
            model = joblib.load(os.path.join(MODELS_DIR, 'model.pkl'))
            scaler = joblib.load(os.path.join(MODELS_DIR, 'aura_scaler.pkl'))
            encoder = joblib.load(os.path.join(MODELS_DIR, 'aura_label_encoder.pkl'))
            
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
# 2. INTELLIGENCE ARTIFICIELLE (CONTEXT-AWARE RAG)
# ==========================================

def get_historical_context(failure_type, sensor_data):
    """
    RAG INTELLIGENT : Cherche les pannes passées avec les MÊMES SYMPTÔMES.
    """
    # 1. Définition des Symptômes Actuels
    keywords = []
    
    # Vibration
    if sensor_data.get('vibration_motor', 0) > 5 or sensor_data.get('vibration_opposite', 0) > 5:
        keywords.extend(['vibration', 'vibrations', 'palier', 'roulement', 'vis', 'serrage'])
        
    # Température
    if sensor_data.get('temperature_motor', 0) > 75 or sensor_data.get('temperature_opposite', 0) > 75:
        keywords.extend(['température', 'chauffe', 'thermique', 'refroidissement'])
        
    # Ampérage
    if sensor_data.get('current_intensity', 0) < 10: 
        keywords.extend(['courroie', 'accouplement', 'vide'])
    elif sensor_data.get('current_intensity', 0) > 35: 
        keywords.extend(['charge', 'blocage', 'encrassement'])

    # Si aucun symptôme critique évident (ex: dérive lente), on cherche des termes génériques
    if not keywords:
        keywords.extend(['bruit', 'anomalie', 'maintenance'])

    # Requête DB
    query = Q(failure_type=failure_type) & ~Q(description__exact='') & ~Q(description__isnull=True)
    keyword_query = Q()
    for word in keywords:
        keyword_query |= Q(description__icontains=word)
    
    # On combine : Il faut que ce soit le bon type ET que ça parle du bon symptôme
    final_query = query & keyword_query

    # 3. Exécution
    relevant_failures = FailureEvent.objects.filter(final_query).order_by('-start_time')[:3]

    # Fallback : Si on ne trouve rien avec les mots clés, on prend les derniers MM génériques
    if not relevant_failures:
        # Fallback générique
        relevant_failures = FailureEvent.objects.filter(failure_type=failure_type).order_by('-start_time')[:2]

    if not relevant_failures:
        return "Aucun historique similaire trouvé."

    # 4. Formatage
    history_text = ""
    for f in relevant_failures:
        clean_desc = f.description.replace('\n', ' ').strip()
        history_text += f"- [{f.start_time.strftime('%Y-%m-%d')}] : {clean_desc}\n"
    
    return history_text

# Assure-toi d'avoir cet import en haut du fichier
import os 

def calculate_rul_estimate(drift_data, vib_mot, vib_opp, temp_mot, temp_opp):
    """
    Estime la durée avant panne en heures basé sur les drifts et valeurs absolues.
    Modèle simplifié avant autoencoder complet.
    
    Retourne: heures avant panne estimées (float)
    """
    # Extraction des drifts
    vib_drift = drift_data.get('vibration_motor_drift', 0)
    vib_opp_drift = drift_data.get('vibration_opposite_drift', 0)
    temp_drift = drift_data.get('temperature_motor_drift', 0)
    temp_opp_drift = drift_data.get('temperature_opposite_drift', 0)
    
    # Score de dégradation (0-100)
    degradation_score = 0
    
    # Vibration (40% du score)
    if vib_mot > 8 or vib_opp > 8:
        degradation_score += 40
    elif vib_mot > 6 or vib_opp > 6:
        degradation_score += 30
    elif vib_drift > 0.5 or vib_opp_drift > 0.5:
        degradation_score += 15
    
    # Température (35% du score)
    if temp_mot > 95 or temp_opp > 95:
        degradation_score += 35
    elif temp_mot > 85 or temp_opp > 85:
        degradation_score += 25
    elif temp_drift > 2.0 or temp_opp_drift > 2.0:
        degradation_score += 10
    
    # Tendances croisées (25% du score)
    if (vib_drift > 0.3 and temp_drift > 1.0):
        degradation_score += 25  # Double dégradation = critique
    
    # Conversion score -> RUL
    # Score 0 = 720h (30 jours), Score 100 = 2h (critique imminent)
    if degradation_score >= 80:
        rul_hours = 2 + (100 - degradation_score) * 0.5  # 2-12h
    elif degradation_score >= 60:
        rul_hours = 12 + (80 - degradation_score) * 1.4  # 12-40h
    elif degradation_score >= 40:
        rul_hours = 40 + (60 - degradation_score) * 4.0  # 40-120h (5j)
    elif degradation_score >= 20:
        rul_hours = 120 + (40 - degradation_score) * 10.0  # 120-320h (13j)
    else:
        rul_hours = 320 + (20 - degradation_score) * 20.0  # 320-720h (30j)
    
    return max(2.0, min(720.0, rul_hours))  # Clamp entre 2h et 30j

def get_ai_advice(sensor_data, drift_data, confidence, status_label, raw_label):
    """
    Génère un diagnostic expert via OpenRouter (GPT-4o-mini / Gemini / Llama 3).
    """
    # Configuration OpenRouter
    OPENROUTER_API_KEY = os.environ.get("OPENROUTER_API_KEY")
    # URL officielle d'OpenRouter
    API_BASE_URL = "https://openrouter.ai/api/v1" 
    
    # Choix du modèle : 
    # "openai/gpt-4o-mini" (Rapide, intelligent, pas cher)
    # "google/gemini-2.0-flash-exp:free" (Gratuit actuellement sur OpenRouter)
    MODEL_NAME = "openai/gpt-4o-mini"

     # Si pas de clé, on renvoie un message par défaut pour ne pas planter
    if not OPENROUTER_API_KEY:
        return "⚠️ Clé API OpenRouter manquante. Vérifiez votre .env ou docker-compose."
    
    # Extract all 6 sensor values
    temp_mot = sensor_data.get('temperature_motor', 0)
    temp_opp = sensor_data.get('temperature_opposite', 0)
    vib_mot = sensor_data.get('vibration_motor', 0)
    vib_opp = sensor_data.get('vibration_opposite', 0)
    intensite = sensor_data.get('current_intensity', 0)
    flaps = sensor_data.get('opening_flaps', 0)
    
    # Analyse Drifts (all 6 sensors)
    vib_drift = drift_data.get('vibration_motor_drift', 0)
    vib_opp_drift = drift_data.get('vibration_opposite_drift', 0)
    temp_drift = drift_data.get('temperature_motor_drift', 0)
    temp_opp_drift = drift_data.get('temperature_opposite_drift', 0)
    amp_drift = drift_data.get('current_intensity_drift', 0)
    flaps_drift = drift_data.get('opening_flaps_drift', 0)
    
    behavior_desc = []
    # Vibration analysis
    if vib_drift > 0.5 or vib_opp_drift > 0.5: behavior_desc.append("Vibration en hausse")
    if vib_mot > 7 or vib_opp > 7: behavior_desc.append("VIBRATION CRITIQUE")
    # Temperature analysis
    if temp_drift > 2.0 or temp_opp_drift > 2.0: behavior_desc.append("Surchauffe détectée")
    if temp_mot > 90 or temp_opp > 90: behavior_desc.append("TEMPÉRATURE CRITIQUE")
    # Current analysis
    if amp_drift > 5.0: behavior_desc.append("Ampérage en hausse")
    if intensite < 5: behavior_desc.append("Sous-charge détectée")
    elif intensite > 40: behavior_desc.append("Surcharge détectée")
    # Flaps analysis
    if abs(flaps_drift) > 10: behavior_desc.append("Variation trappes anormale")
    
    context_str = ", ".join(behavior_desc) if behavior_desc else "Signaux stables"

    # Récupération de l'historique
    historical_context = "N/A"
    if status_label == "ANOMALY":
        historical_context = get_historical_context(raw_label, sensor_data)

    # Prompt optimisé avec les 6 capteurs + RUL
    if status_label == "ANOMALY":
        # Calcul RUL approximatif basé sur les drifts
        rul_hours = calculate_rul_estimate(drift_data, vib_mot, vib_opp, temp_mot, temp_opp)
        rul_days = rul_hours / 24
        
        content = f"""Tu es un Expert Maintenance chez OCP. Agis vite.
Alerte '{raw_label}' (Confiance: {confidence}%).
Capteurs Moteur: Temp {temp_mot}°C, Vib {vib_mot}mm/s
Capteurs Palier Opposé: Temp {temp_opp}°C, Vib {vib_opp}mm/s
Électrique: Ampérage {intensite}A | Trappes: {flaps}%
Tendances: {context_str}.

⏰ DURÉE AVANT PANNE ESTIMÉE: {rul_hours:.1f} heures ({rul_days:.1f} jours)

Historique similaire:
{historical_context}

Analyse la cause racine et donne 1 action précise.
Format :
OBSERVATION: [Quoi]
CAUSE: [Pourquoi]
DURÉE AVANT PANNE: {rul_hours:.1f}h ({rul_days:.1f}j)
ACTION: [Comment]
"""
    else:
        content = f"""Machine en bon état (Confiance: {confidence}%).
Capteurs: Temp Moteur {temp_mot}°C, Temp Opposé {temp_opp}°C, Vib Moteur {vib_mot}mm/s, Vib Opposé {vib_opp}mm/s, Amp {intensite}A, Trappes {flaps}%
Tendances: {context_str}.

Confirme que tout est normal et donne 1 conseil préventif bref.
Format:
STATUT: [OK] Fonctionnement normal
CONSEIL: [Recommandation préventive]
"""

    try:
		# 1. Create OpenAI client pointing to OpenRouter
        client = OpenAI(
			base_url=API_BASE_URL,           # "https://openrouter.ai/api/v1"
			api_key=OPENROUTER_API_KEY,      # Your API key from .env
		)
		
		# 2. Send the prompt to the LLM
        response = client.chat.completions.create(
			model=MODEL_NAME,                # "openai/gpt-4o-mini"
			messages=[
				{"role": "system", "content": "Tu es un assistant industriel concis."},
				{"role": "user", "content": content}  # The prompt built earlier
			],
			max_tokens=200,                  # Max response length
			temperature=0.1,                 # Low = more deterministic/focused
			extra_headers={                  # OpenRouter tracking (optional)
				"HTTP-Referer": "https://github.com/NNxAI/AURA",
				"X-Title": "AURA Maintenance",
			},
		)
		
		# 3. Nettoyer la réponse pour enlever les emojis AVANT de la stocker
        raw_response = response.choices[0].message.content
        # Remplacer les emojis par du texte simple
        cleaned_response = raw_response.replace('✅', '[OK]').replace('⚠️', '[ALERTE]').replace('❗', '[!]')
        return cleaned_response
	
    except Exception as e:
		# 4. If API fails, return fallback message
        print(f"❌ Erreur OpenRouter : {e}")
        return "Analyse IA indisponible (Erreur API)."

# ==========================================
# 3a. LINEAR MODEL FEATURE ENGINEERING (Simple)
# ==========================================
def prepare_linear_features(input_data):
    """
    Prepare features for the Linear Model.
    Uses vibration and temperature with 1h rolling stats.
    """
    warnings = []
    key_sensors = ['vibration_motor', 'vibration_opposite', 'temperature_motor', 'temperature_opposite']
    
    # Get historical data for rolling calculations
    history_qs = SensorData.objects.all().order_by('-timestamp')[:60]  # 1h of data
    
    if history_qs.count() < 10:
        # Not enough history - use current values with defaults
        warnings.append("Insufficient history for rolling stats")
        
    df = pd.DataFrame(list(history_qs.values(
        'current_intensity', 'temperature_motor', 'vibration_motor',
        'temperature_opposite', 'vibration_opposite'
    )))
    
    # Add current reading
    current_row = pd.DataFrame([{
        'current_intensity': input_data.get('current_intensity', 0),
        'temperature_motor': input_data.get('temperature_motor', 0),
        'vibration_motor': input_data.get('vibration_motor', 0),
        'temperature_opposite': input_data.get('temperature_opposite', 0),
        'vibration_opposite': input_data.get('vibration_opposite', 0),
    }])
    
    if not df.empty:
        df = df.iloc[::-1].reset_index(drop=True)  # Reverse to chronological order
        df = pd.concat([df, current_row], ignore_index=True)
    else:
        df = current_row
    
    # Convert to numeric
    for col in df.columns:
        df[col] = pd.to_numeric(df[col], errors='coerce').fillna(0)
    
    # Build feature vector based on linear_features order
    WINDOW = min(60, len(df))
    feature_vector = []
    drift_info = {}
    
    for feature_name in linear_features:
        if feature_name in ['vibration_motor', 'vibration_opposite', 'temperature_motor', 'temperature_opposite', 'current_intensity']:
            # Base sensor value
            val = df[feature_name].iloc[-1]
        elif feature_name.endswith('_mean_1h'):
            # Rolling mean
            base_col = feature_name.replace('_mean_1h', '')
            if base_col == 'amp':
                base_col = 'current_intensity'
            val = df[base_col].rolling(window=WINDOW, min_periods=1).mean().iloc[-1]
        elif feature_name.endswith('_max_1h'):
            # Rolling max
            base_col = feature_name.replace('_max_1h', '')
            val = df[base_col].rolling(window=WINDOW, min_periods=1).max().iloc[-1]
        elif feature_name.endswith('_std_1h'):
            # Rolling std
            base_col = feature_name.replace('_std_1h', '')
            val = df[base_col].rolling(window=WINDOW, min_periods=1).std().iloc[-1]
            if pd.isna(val):
                val = 0.0
        elif feature_name == 'amp_mean_1h':
            val = df['current_intensity'].rolling(window=WINDOW, min_periods=1).mean().iloc[-1]
        else:
            val = 0.0
            warnings.append(f"Unknown feature: {feature_name}")
        
        feature_vector.append(float(val) if not pd.isna(val) else 0.0)
    
    # Store drift info for AI diagnosis
    drift_info['vibration_motor_drift'] = df['vibration_motor'].iloc[-1] - df['vibration_motor'].mean() if len(df) > 1 else 0
    drift_info['temperature_motor_drift'] = df['temperature_motor'].iloc[-1] - df['temperature_motor'].mean() if len(df) > 1 else 0
    
    return feature_vector, drift_info, warnings

# ==========================================
# 3b. FEATURE ENGINEERING (Original for RF)
# ==========================================
# ==========================================
def prepare_features(input_data):
    """
    Prepare features for prediction.
    Supports both Linear Model (simple) and Random Forest (complex).
    """
    warnings = []
    
    # If using LINEAR MODEL - simpler feature engineering
    if use_linear_model and linear_features:
        return prepare_linear_features(input_data)
    
    # FALLBACK: Original complex feature engineering for RF
    base_cols = [
        'current_intensity', 'temperature_motor', 'vibration_motor',
        'temperature_opposite', 'vibration_opposite', 'opening_flaps'
    ]
    
    # Récupération de l'historique
    history_qs = SensorData.objects.all().order_by('-timestamp')[:150]
    df = pd.DataFrame(list(history_qs.values(*base_cols)))
    
    # Gestion du cas "Base vide"
    if df.empty:
        df = pd.DataFrame([input_data], columns=base_cols) # On s'utilise soi-même comme historique
        has_history = False
    else:
        has_history = True
        df = df.iloc[::-1].reset_index(drop=True)
        current_row = pd.DataFrame([input_data])
        df = pd.concat([df, current_row], ignore_index=True)

    SHORT_WINDOW = 6
    LONG_WINDOW = 144

    # Validate input - use last known value if None
    final_vector = {}
    for k in base_cols:
        value = input_data.get(k)
        if value is None:
            # Try to get last known value from history
            if has_history and k in df.columns and len(df) > 1:
                last_known = df[k].iloc[-2]  # -2 because we just added current row
                warnings.append(f"Missing '{k}', using last known: {last_known}")
                value = last_known
            else:
                # No history available - skip this reading entirely
                warnings.append(f"Missing '{k}' with no history - skipping to next reading")
                # Return empty but valid response so simulation continues
                return [], {}, warnings
        final_vector[k] = float(value)
    
    drift_info = {}

    # Calculate drift for ALL 6 sensors (must match train_model.py)
    for col in base_cols:
        # Conversion forcée en numérique pour éviter les erreurs de type
        series = pd.to_numeric(df[col], errors='coerce').fillna(method='ffill').fillna(method='bfill')
        
        rolling_short = series.rolling(window=SHORT_WINDOW, min_periods=1).mean()
        rolling_long = series.rolling(window=LONG_WINDOW, min_periods=1).mean()
        
        val_short = rolling_short.iloc[-1]
        val_long = rolling_long.iloc[-1]
        
        drift = val_short - val_long
        
        final_vector[f'{col}_drift'] = drift
        final_vector[f'{col}_short'] = val_short
        drift_info[f'{col}_drift'] = drift

    ordered_values = []
    # Construction du vecteur final selon l'ordre appris par l'IA
    for feature_name in model_features:
        val = final_vector.get(feature_name)
        # --- PROTECTION ANTI-PLANTAGE ---
        if val is None or pd.isna(val) or np.isinf(val):
            # Try last known value from history
            if has_history and feature_name in df.columns:
                val = float(df[feature_name].iloc[-1])
                warnings.append(f"Invalid '{feature_name}', using last known: {val}")
            else:
                # Can't compute this feature - use 0 as last resort but warn
                val = 0.0
                warnings.append(f"Cannot compute '{feature_name}', defaulting to 0 (no history)")
        ordered_values.append(val)

    return ordered_values, drift_info, warnings
# ==========================================
# 4. API PREDICTION
# ==========================================

class NewFailureEventViewSet(viewsets.ModelViewSet):
    queryset = NewFailureEvent.objects.all().order_by('-created_at')
    serializer_class = NewFailureEventSerializer
    permission_classes = [AllowAny]
    authentication_classes = []


class FailureEventViewSet(viewsets.ModelViewSet):
    """ViewSet for historical failure events (from Excel data)"""
    queryset = FailureEvent.objects.all().order_by('-start_time')
    serializer_class = FailureEventSerializer
    permission_classes = [AllowAny]
    authentication_classes = []


@api_view(['GET'])
@permission_classes([AllowAny])
def all_failures_api(request):
    """
    Combined endpoint returning both historical failures (Excel) and 
    manually reported failures (NewFailureEvent) in a unified format.
    """
    # Get historical failures from Excel
    historical = FailureEvent.objects.all().order_by('-start_time')
    historical_data = [{
        'id': f'hist_{f.id}',
        'failure_type': f.failure_type,
        'description': f.description or '',
        'start_time': f.start_time.isoformat() if f.start_time else None,
        'end_time': f.end_time.isoformat() if f.end_time else None,
        'source': 'historical',
        'integrated_in_training': True,
        'confidence_score': 1.0,
    } for f in historical]
    
    # Get manually reported failures
    manual = NewFailureEvent.objects.all().order_by('-created_at')
    manual_data = [{
        'id': f'new_{f.id}',
        'failure_type': f.failure_type,
        'description': f.description or '',
        'start_time': f.start_time.isoformat() if f.start_time else None,
        'end_time': f.end_time.isoformat() if f.end_time else None,
        'source': f.source,
        'integrated_in_training': f.integrated_in_training,
        'confidence_score': f.confidence_score,
        'created_at': f.created_at.isoformat() if f.created_at else None,
    } for f in manual]
    
    # Combine and sort by start_time (newest first)
    all_failures = historical_data + manual_data
    all_failures.sort(key=lambda x: x['start_time'] or '', reverse=True)
    
    return Response({
        'total': len(all_failures),
        'historical_count': len(historical_data),
        'manual_count': len(manual_data),
        'results': all_failures
    })


class PersonnelViewSet(viewsets.ModelViewSet):
    queryset = MaintenancePersonnel.objects.all().order_by('-created_at')
    serializer_class = PersonnelSerializer
    permission_classes = [AllowAny]
    authentication_classes = []


class AlertViewSet(viewsets.ModelViewSet):
    queryset = Alert.objects.all().order_by('-timestamp')
    serializer_class = AlertSerializer
    permission_classes = [AllowAny]
    authentication_classes = []

class SensorDataViewSet(viewsets.ModelViewSet):
    queryset = SensorData.objects.all().order_by('-timestamp')
    serializer_class = SensorDataSerializer
    permission_classes = [AllowAny]
    authentication_classes = []
    
    def get_queryset(self):
        queryset = super().get_queryset()
        # Allow filtering by limit for recent data
        limit = self.request.query_params.get('limit', None)
        if limit:
            queryset = queryset[:int(limit)]
        return queryset

@swagger_auto_schema(method='post', request_body=SensorDataInputSerializer)
@api_view(['POST'])
@permission_classes([AllowAny]) # <-- IMPORTANT: AllowAny pour faciliter le script de simulation
def predict_status_api(request):
    """
    Version complète avec enregistrement live + toutes les fonctionnalités.
    """
    if not model:
        return Response({"error": "Modèle non chargé"}, status=503)

    serializer = SensorDataInputSerializer(data=request.data)
    if serializer.is_valid():
        data = serializer.validated_data
        current_time = timezone.now()
        
        # === 1. ENREGISTREMENT "LIVE" (Simulation Capteur Réel) ===
        # On sauvegarde la donnée entrante comme si elle venait d'être lue
        # Cela permet au Feature Engineering de calculer le "Drift" par rapport à "maintenant"
        sensor_entry = SensorData.objects.create(
            timestamp=current_time,
            current_intensity=data['current_intensity'],
            temperature_motor=data['temperature_motor'],
            vibration_motor=data['vibration_motor'],
            temperature_opposite=data['temperature_opposite'],
            vibration_opposite=data['vibration_opposite'],
            opening_flaps=data['opening_flaps']
        )
        
        # === BROADCAST SENSOR DATA VIA WEBSOCKET ===
        channel_layer = get_channel_layer()
        if channel_layer:
            async_to_sync(channel_layer.group_send)(
                'sensor_stream',
                {
                    'type': 'sensor_update',
                    'data': {
                        'timestamp': current_time.isoformat(),
                        'current_intensity': data['current_intensity'],
                        'temperature_motor': data['temperature_motor'],
                        'vibration_motor': data['vibration_motor'],
                        'temperature_opposite': data['temperature_opposite'],
                        'vibration_opposite': data['vibration_opposite'],
                        'opening_flaps': data['opening_flaps']
                    }
                }
            )

        try:
            # --- 0. OFF-LINE CHECK ---
            if data['current_intensity'] < 1.0:
                final_status = "OFFLINE"
                confidence = 100.0
                ai_text = "Machine à l'arrêt (Courant nul)."
                # On sauvegarde quand même le log
                PredictionLog.objects.create(
                    temperature=data['temperature_motor'],
                    vibration=data['vibration_motor'],
                    amp=data['current_intensity'],
                    status=final_status,
                    confidence=confidence,
                    ai_diagnosis=ai_text
                )
                return Response({
                    "status": "OFFLINE",
                    "type_detail": "STOPPED",
                    "confidence": "100.0%",
                    "alert": False,
                    "ai_diagnosis": ai_text,
                    "technician_alert": None
                })

            # --- 0.5 HARD RULES ---
            forced_anomaly = None
            if data['temperature_motor'] > 90 or data['temperature_opposite'] > 90:
                forced_anomaly = "SURCHAUFFE_CRITIQUE"
            elif data['vibration_motor'] > 7.0 or data['vibration_opposite'] > 7.0:
                forced_anomaly = "VIBRATION_EXCESSIVE"

            # --- 1. Feature Engineering ---
            features_vector, drift_info, warnings = prepare_features(data)
            
            # Check if feature engineering failed completely
            if features_vector is None or len(features_vector) == 0:
                # Log the skip but don't crash - continue to next reading
                print(f"⚠️ Skipping reading due to missing data: {warnings}")
                
                # Log skipped entry to dashboard for visibility
                PredictionLog.objects.create(
                    temperature=data['temperature_motor'],
                    vibration=data['vibration_motor'],
                    amp=data['current_intensity'],
                    status="SKIPPED",
                    confidence=0.0,
                    ai_diagnosis=f"Données manquantes: {', '.join(warnings)}"
                )
                
                return Response({
                    "status": "SKIPPED",
                    "warnings": warnings,
                    "message": "Reading skipped - waiting for more data"
                }, status=200)  # 200 so simulation continues
            
            # --- 2. Prédiction ML ---
            if forced_anomaly:
                final_status = "ANOMALY"
                raw_label = forced_anomaly
                confidence = 100.0 
                ai_input_label = forced_anomaly
            elif use_linear_model:
                # LINEAR MODEL PREDICTION (Simple vibration/temperature based)
                features_scaled = scaler.transform(np.array([features_vector]))
                
                # Predict: 0 = Normal, 1 = Pre-Failure
                prediction = model.predict(features_scaled)[0]
                
                # Get probability of failure
                if hasattr(model, "predict_proba"):
                    failure_prob = model.predict_proba(features_scaled)[0][1]  # Probability of class 1
                    confidence = round(failure_prob * 100, 2)
                else:
                    confidence = 100.0 if prediction == 1 else 0.0
                
                if prediction == 1:
                    final_status = "ANOMALY"
                    raw_label = "PRE_FAILURE"
                    ai_input_label = "PANNE_IMMINENTE"
                else:
                    final_status = "NORMAL"
                    raw_label = "NORMAL"
                    ai_input_label = "NORMAL"
                
                # Also check thresholds for early warning
                if linear_thresholds:
                    vib_motor = data.get('vibration_motor', 0)
                    temp_motor = data.get('temperature_motor', 0)
                    
                    vib_warning = linear_thresholds.get('vibration_motor', {}).get('warning', 3.0)
                    vib_critical = linear_thresholds.get('vibration_motor', {}).get('critical', 5.0)
                    temp_warning = linear_thresholds.get('temperature_motor', {}).get('warning', 70)
                    temp_critical = linear_thresholds.get('temperature_motor', {}).get('critical', 85)
                    
                    if vib_motor > vib_critical or temp_motor > temp_critical:
                        final_status = "ANOMALY"
                        raw_label = "SEUIL_CRITIQUE"
                        confidence = max(confidence, 90.0)
                    elif vib_motor > vib_warning or temp_motor > temp_warning:
                        if final_status == "NORMAL":
                            raw_label = "ATTENTION"
                            confidence = max(confidence, 60.0)
                
            else:
                # Utiliser ENSEMBLE model si disponible
                if ensemble_encoder is not None:
                    # ENSEMBLE PREDICTION
                    features_scaled = scaler.transform(np.array([features_vector]))
                    
                    # 1. Extraire features latentes
                    latent_features = ensemble_encoder.predict(features_scaled, verbose=0)
                    
                    # 2. Calculer reconstruction error
                    reconstructed = ensemble_autoencoder.predict(features_scaled, verbose=0) if ensemble_autoencoder else np.zeros_like(features_scaled)
                    recon_error = np.mean(np.square(features_scaled - reconstructed), axis=1).reshape(-1, 1)
                    
                    # 3. Fusionner: original + latent + error
                    features_ensemble = np.hstack([features_scaled, latent_features, recon_error])
                    
                    # 4. Prédire avec Random Forest
                    pred_idx = model.predict(features_ensemble)[0]
                    raw_label = str(encoder.inverse_transform([pred_idx])[0]).upper()
                    
                    confidence = 100.0
                    if hasattr(model, "predict_proba"):
                        confidence = round(max(model.predict_proba(features_ensemble)[0]) * 100, 2)
                else:
                    # FALLBACK: Random Forest simple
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

            # === 4. SAUVEGARDE DU LOG POUR LE DASHBOARD LIVE ===
            PredictionLog.objects.create(
                temperature=data['temperature_motor'],
                vibration=data['vibration_motor'],
                amp=data['current_intensity'],
                status=final_status,
                confidence=confidence,
                ai_diagnosis=ai_text
            )
            
            # === BROADCAST PREDICTION VIA WEBSOCKET ===
            if channel_layer:
                async_to_sync(channel_layer.group_send)(
                    'sensor_stream',
                    {
                        'type': 'prediction_update',
                        'data': {
                            'timestamp': current_time.isoformat(),
                            'status': final_status,
                            'type_detail': raw_label,
                            'confidence': confidence,
                            'ai_diagnosis': ai_text,
                            'alert': final_status != "NORMAL",
                            'sensor_data': {
                                'vibration': data['vibration_motor'],
                                'temperature': data['temperature_motor'],
                                'current': data['current_intensity']
                            }
                        }
                    }
                )

            # --- 5. SEMANTIC DISPATCH (Assignation par mots-clés) ---
            assigned_tech = None
            if final_status == "ANOMALY":
                
                # Analyse sémantique de la réponse de l'IA
                diagnosis_text = ai_text.lower()
                target_speciality = "MECANIQUE" # Défaut (MM)

                # Mots clés pour dérouter vers d'autres spécialistes
                keywords_elec = ['electrique', 'électrique', 'bobinage', 'tension', 'intensité', 'câble', 'disjoncteur', 'alimentation']
                keywords_hydra = ['hydraulique', 'huile', 'fuite', 'pression', 'débit', 'graissage']
                
                if any(k in diagnosis_text for k in keywords_elec):
                    target_speciality = "ELECTRIQUE"
                elif any(k in diagnosis_text for k in keywords_hydra):
                    target_speciality = "HYDRAULIQUE"
                
                # Si l'IA détecte une cause électrique, on cherche un électricien
                # Sinon on garde le mécanicien (MM / MECANIQUE)
                
                # Note: Assurez-vous d'avoir des techniciens avec "ELECTRIQUE", "HYDRAULIQUE", "MECANIQUE" (ou "MM") dans la BDD
                tech = MaintenancePersonnel.objects.filter(
                    specialization__in=[target_speciality, "MM" if target_speciality == "MECANIQUE" else target_speciality],
                    available=True
                ).first()

                try:
                    short_reason = ai_text.split("ACTION:")[1].split('\n')[0].strip()
                except:
                    try:
                        short_reason = ai_text.split("Action Requise :")[1].split('\n')[0].strip()
                    except:
                        short_reason = f"Vérification : {ai_input_label}"

                if tech:
                    assigned_tech = {
                        "found": True,
                        "name": f"{tech.first_name} {tech.last_name}",
                        "phone": tech.phone_number,
                        "message": f"AURA URGENT: {ai_input_label}. IA: {short_reason[:60]}..."
                    }
                else:
                    assigned_tech = {
                        "found": False,
                        "name": "Non assigné",
                        "message": f"Aucun technicien ({target_speciality}) disponible."
                    }
                
                try:
                    Alert.objects.create(
                        asset_id="Ventilateur C07",
                        temperature=data['temperature_motor'],
                        vibration=data['vibration_motor'],
                        severity='Critical' if (confidence > 80 or forced_anomaly) else 'Warning',
                        type_detail=raw_label,
                        ai_diagnosis=ai_text,
                        technician_name=assigned_tech["name"],
                        technician_role=tech.specialization if tech else target_speciality
                    )
                    print(f"✅ Alert created: {raw_label} - Technician: {assigned_tech['name']}")
                except Exception as e:
                    print(f"⚠️ Failed to create alert: {e}")
                    import traceback
                    traceback.print_exc()

            return Response({
                "status": final_status,
                "type_detail": raw_label,
                "confidence": f"{confidence}%",
                "alert": final_status != "NORMAL",
                "ai_diagnosis": ai_text,
                "technician_alert": assigned_tech,
                "warnings": warnings if warnings else None
            })

        except Exception as e:
            import traceback
            traceback.print_exc()
            return Response({"error": str(e)}, status=500)

    return Response(serializer.errors, status=400)

# === NOUVELLE API POUR LE GRAPHIQUE EN TEMPS RÉEL ===
@api_view(['GET'])
@permission_classes([AllowAny])
def live_dashboard_data(request):
    """
    Retourne les 20 derniers points pour le Dashboard.
    """
    logs = PredictionLog.objects.all().order_by('-timestamp')[:20]
    data = []
    for log in reversed(logs):
        data.append({
            "time": log.timestamp.strftime("%H:%M:%S"),
            "temperature": log.temperature,
            "vibration": log.vibration,
            
            # --- AJOUTE CES LIGNES ICI ---
            "amp": log.amp,                  # L'ampérage
            "confidence": log.confidence,    # Le pourcentage de confiance (ex: 99.9%)
            "diagnosis": log.ai_diagnosis,   
            "status": log.status
        })
    return Response(data)

# ==========================================
# 5. CHATBOT LOGIC (HYBRID: AI + RULE BASED FALLBACK)
# ==========================================

from .models import ChatMessage 

def get_chatbot_context():
    """
    Rassemble le contexte de la base de données pour le chatbot.
    Retourne un contexte structuré.
    """
    context_parts = {
        'live_status': "Données non disponibles",
        'alerts': "Aucune alerte récente",
        'failures': "Aucune panne récente",
        'technicians': "Aucun technicien disponible",
        'last_log': None
    }
    
    # 1. Dernier statut de prédiction (Statut EN DIRECT)
    latest_log = PredictionLog.objects.last()
    if latest_log:
        context_parts['last_log'] = latest_log
        context_parts['live_status'] = (
            f"Statut: {latest_log.status}, Confiance: {latest_log.confidence}%, "
            f"Temp: {latest_log.temperature}°C, Vib: {latest_log.vibration}mm/s, "
            f"Amp: {latest_log.amp}A. "
            f"Dernier diagnostic IA: {latest_log.ai_diagnosis}"
        )

    # 2. Alertes actives (Dernières 24h)
    recent_alerts = Alert.objects.filter(
        timestamp__gte=timezone.now() - timezone.timedelta(hours=24)
    ).order_by('-timestamp')[:5]
    
    if recent_alerts.exists():
        alerts_list = [f"- {a.severity}: {a.type_detail} ({a.timestamp.strftime('%H:%M')})" for a in recent_alerts]
        context_parts['alerts'] = "\n".join(alerts_list)

    # 3. Pannes récentes
    recent_failures = FailureEvent.objects.order_by('-start_time')[:3]
    if recent_failures.exists():
        failures_list = [f"- {f.start_time.strftime('%Y-%m-%d')}: {f.failure_type}" for f in recent_failures]
        context_parts['failures'] = "\n".join(failures_list)

    # 4. Techniciens disponibles
    technicians = MaintenancePersonnel.objects.filter(available=True)
    if technicians.exists():
        tech_list = [f"- {t.first_name} {t.last_name} ({t.specialization})" for t in technicians]
        context_parts['technicians'] = "\n".join(tech_list)

    return context_parts


def get_offline_response(user_message, context):
    """
    FALLBACK: Logique basée sur des règles (Mots-clés) quand l'IA n'est pas disponible.
    """
    user_lower = user_message.lower().strip()
    
    # Mots-clés
    status_keywords = ['statut', 'état', 'comment', 'ça va', 'situation', 'données']
    alert_keywords = ['alerte', 'problème', 'anomalie', 'danger']
    tech_keywords = ['technicien', 'qui', 'personnel', 'équipe']
    fail_keywords = ['panne', 'historique', 'casse']
    
    if any(k in user_lower for k in status_keywords):
        return f"📊 **Statut Actuel**:\n{context['live_status']}"
    
    elif any(k in user_lower for k in alert_keywords):
        return f"⚠️ **Alertes Récentes**:\n{context['alerts']}"
    
    elif any(k in user_lower for k in tech_keywords):
        return f"👥 **Techniciens Disponibles**:\n{context['technicians']}"
    
    elif any(k in user_lower for k in fail_keywords):
        return f"📉 **Historique Pannes**:\n{context['failures']}"
    
    else:
        return (
            "Je suis en mode hors-ligne (Maintenance). "
            "Je peux afficher le statut, les alertes, ou les techniciens. "
            "Essayez des mots clés simples."
        )


def get_online_ai_response(user_message, context):
    """
    Appelle OpenRouter/OpenAI pour générer une réponse conversationnelle intelligente.
    """
    OPENROUTER_API_KEY = os.environ.get("OPENROUTER_API_KEY")
    if not OPENROUTER_API_KEY or OpenAI is None:
        raise Exception("Clé API manquante ou module OpenAI non installé.")

    # Construction du Prompt Système avec les données réelles
    system_prompt = f"""Tu es AURA, l'assistant IA de maintenance prédictive pour OCP.
Tu parles aux opérateurs de maintenance. Sois professionnel, concis et utile.

VOICI LES DONNÉES EN TEMPS RÉEL DU SYSTÈME :
1. STATUT LIVE : {context['live_status']}
2. ALERTES (24h) :
{context['alerts']}
3. TECHNICIENS DISPOS :
{context['technicians']}
4. HISTORIQUE PANNES :
{context['failures']}

INSTRUCTIONS :
- Utilise ces données pour répondre à la question de l'utilisateur.
- Si le statut est ANOMALY, sois vigilant et propose des actions.
- Si l'utilisateur dit "Bonjour", présente-toi brièvement et donne le statut global.
- Utilise le format Markdown pour le gras (**texte**) ou les listes.
"""

    client = OpenAI(
        base_url="https://openrouter.ai/api/v1",
        api_key=OPENROUTER_API_KEY,
    )

    response = client.chat.completions.create(
        model="openai/gpt-4o-mini", # Ou google/gemini-2.0-flash-exp:free
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_message}
        ],
        max_tokens=300,
        temperature=0.3
    )
    
    return response.choices[0].message.content


@api_view(['POST'])
@permission_classes([AllowAny])
def chat_api(request):
    """
    Endpoint Chatbot Intelligent.
    Essaie l'IA en ligne -> Tombe en panne sur les règles hors ligne.
    """
    user_message = request.data.get('message', '')
    language = request.data.get('language', 'fr')
    
    if not user_message:
        return Response({"error": "Message requis"}, status=400)

    # 1. Sauvegarde message utilisateur
    ChatMessage.objects.create(sender='user', text=user_message, language=language)

    # 2. Récupération des données Live
    context = get_chatbot_context()
    
    response_text = ""
    source = "AI"

    # 3. Tentative IA (Online)
    try:
        response_text = get_online_ai_response(user_message, context)
    except Exception as e:
        print(f"⚠️ Chatbot AI Error: {e}. Fallback to offline mode.")
        # 4. Fallback Règles (Offline)
        response_text = get_offline_response(user_message, context)
        source = "Rule-Based"

    # 5. Sauvegarde réponse système
    ChatMessage.objects.create(sender='system', text=response_text, language=language)

    return Response({
        "response": response_text,
        "language": language,
        "source": source
    })
# === API POUR RÉCUPÉRER LES DONNÉES DU RAPPORT ===
@api_view(['GET'])
@permission_classes([AllowAny])
def get_report_data(request):
    """
    Retourne les données pour générer le rapport PDF côté frontend.
    Le frontend garde son design, mais utilise les données réelles.
    """
    # Chercher une alerte critique ou la dernière alerte
    alert = Alert.objects.filter(severity='Critical').order_by('-timestamp').first()
    
    if not alert:
        alert = Alert.objects.order_by('-timestamp').first()
    
    # Si aucune alerte, créer des données par défaut
    if not alert:
        last_prediction = PredictionLog.objects.order_by('-timestamp').first()
        last_sensor = SensorData.objects.order_by('-timestamp').first()
        
        # Nettoyer le diagnostic pour enlever les caractères mal encodés
        diagnosis = last_prediction.ai_diagnosis if last_prediction else 'System operating within normal parameters.'
        # Remplacer les emojis et caractères spéciaux sans perdre les accents
        diagnosis = diagnosis.replace('✅', '[OK]').replace('⚠️', '[ALERTE]').replace('❗', '[!]')
        # Nettoyer les caractères de replacement Unicode (�, etc.)
        import unicodedata
        diagnosis = ''.join(c if c.isprintable() or c in '\n\r\t' else '' for c in diagnosis)
        # Reconstruire si le format est cassé
        if 'STATUT:' in diagnosis and 'Fonctionnement' in diagnosis:
            if 'anormal' in diagnosis:
                conseil_part = diagnosis.split('CONSEIL:')[-1].strip() if 'CONSEIL:' in diagnosis else 'Surveillance requise'
                diagnosis = f'STATUT: [ALERTE] Fonctionnement anormal - {conseil_part}'
            else:
                conseil_part = diagnosis.split('CONSEIL:')[-1].strip() if 'CONSEIL:' in diagnosis else 'Système opérationnel'
                diagnosis = f'STATUT: [OK] Fonctionnement normal - {conseil_part}'
        
        return Response({
            'id': 0,
            'asset_id': 'Ventilator C-07',
            'timestamp': last_sensor.timestamp.isoformat() if last_sensor else timezone.now().isoformat(),
            'temperature': last_sensor.temperature_motor if last_sensor else 75.0,
            'vibration': last_sensor.vibration_motor if last_sensor else 4.2,
            'severity': 'Optimal',
            'status': 'pending',
            'type_detail': 'NORMAL',
            'ai_diagnosis': diagnosis,
            'technician_name': None,
            'technician_role': None,
            'confidence': str(last_prediction.confidence) + '%' if last_prediction else '95%'
        })
    
    # Serializer l'alerte
    serializer = ReportDataSerializer(alert)
    data = serializer.data
    
    # Nettoyer le diagnostic pour enlever les caractères mal encodés
    if data.get('ai_diagnosis'):
        diagnosis = data['ai_diagnosis']
        # Remplacer les emojis sans perdre les accents
        diagnosis = diagnosis.replace('✅', '[OK]').replace('⚠️', '[ALERTE]').replace('❗', '[!]')
        import unicodedata
        diagnosis = ''.join(c if c.isprintable() or c in '\n\r\t' else '' for c in diagnosis)
        if 'STATUT:' in diagnosis and 'Fonctionnement' in diagnosis:
            if 'anormal' in diagnosis:
                conseil_part = diagnosis.split('CONSEIL:')[-1].strip() if 'CONSEIL:' in diagnosis else 'Surveillance requise'
                diagnosis = f'STATUT: [ALERTE] Fonctionnement anormal - {conseil_part}'
            else:
                conseil_part = diagnosis.split('CONSEIL:')[-1].strip() if 'CONSEIL:' in diagnosis else 'Système opérationnel'
                diagnosis = f'STATUT: [OK] Fonctionnement normal - {conseil_part}'
        data['ai_diagnosis'] = diagnosis
    
    # Ajouter confidence si disponible
    last_pred = PredictionLog.objects.filter(
        timestamp__lte=alert.timestamp
    ).order_by('-timestamp').first()
    
    if last_pred:
        data['confidence'] = f"{last_pred.confidence}%"
    else:
        data['confidence'] = '95%'
    
    return Response(data)
