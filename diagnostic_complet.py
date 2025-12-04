"""
DIAGNOSTIC COMPLET DU PIPELINE ML
==================================
Script pour analyser TOUTES les étapes et trouver le vrai problème
"""
import os
import sys
import django
import pandas as pd
import numpy as np

# Setup Django
sys.path.append('/mnt/c/Users/L13/Desktop/AURA/backend_maintenance')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from core.models import SensorData, FailureEvent, NewFailureEvent
from core.utils.data_cleaning import SensorDataCleaner, StratifiedTemporalSplitter

print("=" * 80)
print("🔍 DIAGNOSTIC COMPLET DU PIPELINE ML")
print("=" * 80)

# ============================================================================
# ÉTAPE 1: ANALYSE DES PANNES BRUTES
# ============================================================================
print("\n📊 ÉTAPE 1: ANALYSE DES PANNES RÉELLES")
print("-" * 80)

historical_failures = FailureEvent.objects.filter(failure_type='MM')
new_failures = NewFailureEvent.objects.filter(failure_type='MM')
all_failures = list(historical_failures) + list(new_failures)

print(f"✅ Pannes MM trouvées: {len(all_failures)}")

if all_failures:
    for i, f in enumerate(all_failures[:5], 1):
        duration = (f.end_time - f.start_time) if f.end_time else "En cours"
        print(f"   Panne {i}: {f.start_time} → {f.end_time} (Durée: {duration})")
        if hasattr(f, 'description') and f.description:
            print(f"      Description: {f.description[:100]}")

# ============================================================================
# ÉTAPE 2: ANALYSE DES DONNÉES CAPTEURS
# ============================================================================
print("\n📊 ÉTAPE 2: ANALYSE DES DONNÉES CAPTEURS BRUTES")
print("-" * 80)

base_cols = ['current_intensity', 'temperature_motor', 'temperature_opposite',
             'vibration_motor', 'vibration_opposite', 'opening_flaps']

qs = SensorData.objects.all().order_by('timestamp')
total_count = qs.count()
print(f"✅ Total lignes capteurs: {total_count:,}")

if total_count > 0:
    # Charger un échantillon
    data = list(qs.values('timestamp', *base_cols)[:100000])
    df_raw = pd.DataFrame(data)
    df_raw['timestamp'] = pd.to_datetime(df_raw['timestamp'])
    
    print(f"\n📈 Statistiques descriptives (échantillon 100k):")
    print(df_raw[base_cols].describe())
    
    print(f"\n🔍 Valeurs manquantes:")
    print(df_raw[base_cols].isnull().sum())
    
    print(f"\n⚠️ Valeurs aberrantes (0 ou négatives):")
    for col in base_cols:
        zero_count = (df_raw[col] <= 0).sum()
        if zero_count > 0:
            print(f"   {col}: {zero_count} valeurs <= 0 ({zero_count/len(df_raw)*100:.2f}%)")

# ============================================================================
# ÉTAPE 3: ANALYSE DU NETTOYAGE
# ============================================================================
print("\n📊 ÉTAPE 3: IMPACT DU NETTOYAGE")
print("-" * 80)

data_full = list(qs.values('timestamp', *base_cols))
df_before = pd.DataFrame(data_full)
df_before['timestamp'] = pd.to_datetime(df_before['timestamp'])

print(f"✅ Avant nettoyage: {len(df_before):,} lignes")

cleaner = SensorDataCleaner()
df_after = cleaner.clean_sensor_data(df_before.copy())

print(f"✅ Après nettoyage: {len(df_after):,} lignes")
print(f"❌ Lignes supprimées: {len(df_before) - len(df_after):,} ({(len(df_before) - len(df_after))/len(df_before)*100:.2f}%)")

# ============================================================================
# ÉTAPE 4: ANALYSE DE L'ÉTIQUETAGE (24H WINDOW)
# ============================================================================
print("\n📊 ÉTAPE 4: ANALYSE DE L'ÉTIQUETAGE (FENÊTRE 24H)")
print("-" * 80)

df_after['status'] = 'NORMAL'
PREDICTION_WINDOW = pd.Timedelta(hours=24)

for failure in all_failures:
    start = failure.start_time
    end = failure.end_time if failure.end_time else pd.Timestamp.now(tz=start.tzinfo)
    danger_start = start - PREDICTION_WINDOW
    
    mask_danger = (df_after['timestamp'] >= danger_start) & (df_after['timestamp'] <= end)
    points_marked = mask_danger.sum()
    
    df_after.loc[mask_danger, 'status'] = 'MM'
    
    if points_marked > 0:
        print(f"   Panne du {start.date()}: {points_marked} points marqués MM (24h avant + durée)")

mm_total = (df_after['status'] == 'MM').sum()
normal_total = (df_after['status'] == 'NORMAL').sum()
print(f"\n✅ Distribution finale:")
print(f"   MM: {mm_total:,} ({mm_total/len(df_after)*100:.2f}%)")
print(f"   NORMAL: {normal_total:,} ({normal_total/len(df_after)*100:.2f}%)")

# ============================================================================
# ÉTAPE 5: COMPARAISON MM vs NORMAL (VALEURS MOYENNES)
# ============================================================================
print("\n📊 ÉTAPE 5: COMPARAISON STATISTIQUE MM vs NORMAL")
print("-" * 80)

df_mm = df_after[df_after['status'] == 'MM']
df_normal = df_after[df_after['status'] == 'NORMAL']

if len(df_mm) > 0:
    print("\n🔴 DONNÉES MM (24h avant panne):")
    print(df_mm[base_cols].describe().loc[['mean', 'std']])
    
    print("\n🟢 DONNÉES NORMAL:")
    print(df_normal[base_cols].describe().loc[['mean', 'std']])
    
    print("\n📊 DIFFÉRENCE RELATIVE (MM vs NORMAL):")
    for col in base_cols:
        mm_mean = df_mm[col].mean()
        normal_mean = df_normal[col].mean()
        diff_pct = ((mm_mean - normal_mean) / normal_mean * 100) if normal_mean != 0 else 0
        print(f"   {col:25s}: MM={mm_mean:7.2f} | NORMAL={normal_mean:7.2f} | Diff={diff_pct:+6.1f}%")

# ============================================================================
# ÉTAPE 6: ANALYSE TEMPORELLE AUTOUR DES PANNES
# ============================================================================
print("\n📊 ÉTAPE 6: ÉVOLUTION TEMPORELLE AUTOUR D'UNE PANNE")
print("-" * 80)

if all_failures:
    # Prendre la première panne comme exemple
    failure = all_failures[0]
    start = failure.start_time
    
    # Extraire 7 jours avant → 1 jour après
    window_start = start - pd.Timedelta(days=7)
    window_end = start + pd.Timedelta(days=1)
    
    mask = (df_after['timestamp'] >= window_start) & (df_after['timestamp'] <= window_end)
    df_window = df_after[mask].copy()
    
    if len(df_window) > 0:
        print(f"\n🔍 Analyse autour de la panne du {start.date()}:")
        print(f"   Points dans fenêtre [-7j, +1j]: {len(df_window)}")
        
        # Calculer moyenne par jour
        df_window['days_to_failure'] = (df_window['timestamp'] - start).dt.total_seconds() / 86400
        
        print("\n📈 Évolution des capteurs (moyenne par jour):")
        for day in range(-7, 2):
            mask_day = (df_window['days_to_failure'] >= day) & (df_window['days_to_failure'] < day+1)
            df_day = df_window[mask_day]
            
            if len(df_day) > 0:
                vib = df_day['vibration_motor'].mean()
                temp = df_day['temperature_motor'].mean()
                amp = df_day['current_intensity'].mean()
                print(f"   J{day:+3d}: Vib={vib:5.2f} | Temp={temp:5.1f}°C | Amp={amp:5.1f}A")

# ============================================================================
# ÉTAPE 7: DIAGNOSTIC FINAL
# ============================================================================
print("\n" + "=" * 80)
print("🎯 DIAGNOSTIC FINAL")
print("=" * 80)

issues_found = []

# Check 1: Trop peu de pannes
if len(all_failures) < 10:
    issues_found.append("⚠️ PROBLÈME: Moins de 10 pannes MM → Pas assez de données pour apprendre")

# Check 2: Ratio MM/NORMAL trop faible
mm_ratio = mm_total / len(df_after) if len(df_after) > 0 else 0
if mm_ratio < 0.01:
    issues_found.append(f"⚠️ PROBLÈME: Ratio MM trop faible ({mm_ratio*100:.2f}%) → Classe extrêmement rare")

# Check 3: Signaux MM vs NORMAL trop similaires
if len(df_mm) > 0:
    similar_signals = 0
    for col in base_cols:
        mm_mean = df_mm[col].mean()
        normal_mean = df_normal[col].mean()
        diff_pct = abs((mm_mean - normal_mean) / normal_mean * 100) if normal_mean != 0 else 0
        if diff_pct < 5:  # Moins de 5% de différence
            similar_signals += 1
    
    if similar_signals >= 4:
        issues_found.append(f"⚠️ PROBLÈME: {similar_signals}/6 capteurs ont des valeurs quasi-identiques entre MM et NORMAL")
        issues_found.append("   → Les 24h avant panne ressemblent trop au fonctionnement normal!")

# Check 4: Nettoyage trop agressif
cleaning_loss = (len(df_before) - len(df_after)) / len(df_before)
if cleaning_loss > 0.1:
    issues_found.append(f"⚠️ ATTENTION: Le nettoyage supprime {cleaning_loss*100:.1f}% des données")

if issues_found:
    print("\n❌ PROBLÈMES IDENTIFIÉS:")
    for issue in issues_found:
        print(issue)
else:
    print("\n✅ Aucun problème majeur détecté dans les données")

print("\n" + "=" * 80)
print("✅ ANALYSE TERMINÉE")
print("=" * 80)
