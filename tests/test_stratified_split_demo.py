"""
Script de test pour démontrer l'utilisation du Stratified Temporal Split
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta

# Simuler la structure du module (pour démo sans Django)
class MockSensorDataCleaner:
    SENSOR_THRESHOLDS = {
        'current_intensity': (0, 500),
        'temperature_motor': (-20, 200),
        'vibration_motor': (0, 50),
        'temperature_opposite': (-20, 200),
        'vibration_opposite': (0, 50),
        'opening_flaps': (0, 100),
    }
    
    def clean_sensor_data(self, df):
        print("🧹 Nettoyage des données...")
        initial = len(df)
        
        # Supprimer les NaN
        df = df.dropna()
        print(f"   - Après suppression NaN: {len(df)} lignes ({len(df)/initial*100:.1f}%)")
        
        # Vérifier les seuils
        for sensor, (min_val, max_val) in self.SENSOR_THRESHOLDS.items():
            if sensor in df.columns:
                df = df[(df[sensor] >= min_val) & (df[sensor] <= max_val)]
        
        print(f"   - Après validation seuils: {len(df)} lignes ({len(df)/initial*100:.1f}%)")
        return df

class MockStratifiedTemporalSplitter:
    def __init__(self, train_ratio=0.75, early_portion=0.05, middle_portion=0.10, random_state=42):
        self.train_ratio = train_ratio
        self.early_portion = early_portion
        self.middle_portion = middle_portion
        self.random_state = random_state
    
    def split(self, df):
        np.random.seed(self.random_state)
        
        total_size = len(df)
        train_size = int(total_size * self.train_ratio)
        
        print(f"\n✂️ Stratified Temporal Split")
        print(f"   Total: {total_size:,} lignes")
        print(f"   Train: {train_size:,} ({self.train_ratio*100:.0f}%)")
        print(f"   Test:  {total_size - train_size:,} ({(1-self.train_ratio)*100:.0f}%)\n")
        
        # 1. Début
        early_size = int(total_size * self.early_portion)
        early_indices = df.index[:early_size].tolist()
        print(f"🔵 Début: {early_size:,} lignes ({self.early_portion*100:.0f}%)")
        print(f"   Période: {df.loc[early_indices[0], 'timestamp']} → {df.loc[early_indices[-1], 'timestamp']}")
        
        # 2. Milieu
        middle_start_idx = (total_size - early_size) // 2
        middle_size = int(total_size * self.middle_portion)
        middle_indices = df.index[middle_start_idx:middle_start_idx + middle_size].tolist()
        print(f"🟡 Milieu: {middle_size:,} lignes ({self.middle_portion*100:.0f}%)")
        print(f"   Période: {df.loc[middle_indices[0], 'timestamp']} → {df.loc[middle_indices[-1], 'timestamp']}")
        
        # 3. Aléatoire
        used_indices = set(early_indices + middle_indices)
        remaining_pool = [idx for idx in df.index if idx not in used_indices]
        remaining_needed = train_size - len(early_indices) - len(middle_indices)
        random_indices = np.random.choice(remaining_pool, size=remaining_needed, replace=False).tolist()
        print(f"🟢 Aléatoire: {len(random_indices):,} lignes\n")
        
        # Construction
        train_indices = early_indices + middle_indices + random_indices
        test_indices = [idx for idx in df.index if idx not in train_indices]
        
        train_df = df.loc[train_indices].sort_values('timestamp').reset_index(drop=True)
        test_df = df.loc[test_indices].sort_values('timestamp').reset_index(drop=True)
        
        print(f"✅ Split terminé:")
        print(f"   Train: {len(train_df):,} lignes")
        print(f"   Test:  {len(test_df):,} lignes")
        print(f"   Période test: {test_df['timestamp'].min()} → {test_df['timestamp'].max()}\n")
        
        return train_df, test_df


# =============================================================================
# DÉMONSTRATION
# =============================================================================

def generate_sample_data(n=10000):
    """Génère des données de test réalistes"""
    print("📊 Génération de données de test...")
    
    start_date = datetime(2019, 1, 1)
    timestamps = [start_date + timedelta(minutes=10*i) for i in range(n)]
    
    # Données avec quelques NaN et valeurs aberrantes
    data = {
        'timestamp': timestamps,
        'current_intensity': np.random.uniform(50, 300, n),
        'temperature_motor': np.random.uniform(40, 80, n),
        'vibration_motor': np.random.uniform(2, 10, n),
        'temperature_opposite': np.random.uniform(35, 75, n),
        'vibration_opposite': np.random.uniform(1, 8, n),
        'opening_flaps': np.random.uniform(50, 100, n),
    }
    
    df = pd.DataFrame(data)
    
    # Injecter quelques NaN (5%)
    for col in df.columns[1:]:
        nan_indices = np.random.choice(df.index, size=int(n*0.05), replace=False)
        df.loc[nan_indices, col] = np.nan
    
    # Injecter quelques valeurs aberrantes (2%)
    aberrant_indices = np.random.choice(df.index, size=int(n*0.02), replace=False)
    df.loc[aberrant_indices, 'temperature_motor'] = 999  # Hors seuil
    
    print(f"   Données générées: {len(df):,} lignes\n")
    return df


if __name__ == "__main__":
    print("=" * 60)
    print("DÉMONSTRATION DU PIPELINE DE DONNÉES AURA")
    print("Stratified Temporal Split + Nettoyage Strict")
    print("=" * 60)
    print()
    
    # 1. Génération de données
    df = generate_sample_data(n=10000)
    
    # 2. Nettoyage
    cleaner = MockSensorDataCleaner()
    df_clean = cleaner.clean_sensor_data(df)
    
    # 3. Split stratifié
    splitter = MockStratifiedTemporalSplitter(
        train_ratio=0.75,
        early_portion=0.05,
        middle_portion=0.10,
        random_state=42
    )
    
    train_df, test_df = splitter.split(df_clean)
    
    # 4. Résumé
    print("=" * 60)
    print("RÉSUMÉ")
    print("=" * 60)
    print(f"📥 Données initiales:     {10000:,} lignes")
    print(f"🧹 Après nettoyage:       {len(df_clean):,} lignes")
    print(f"📊 Taux de rétention:     {len(df_clean)/10000*100:.1f}%")
    print(f"")
    print(f"✂️  Training Set:          {len(train_df):,} lignes (75%)")
    print(f"   - Début (5%):          {int(len(df_clean)*0.05):,} lignes")
    print(f"   - Milieu (10%):        {int(len(df_clean)*0.10):,} lignes")
    print(f"   - Aléatoire (~60%):    {len(train_df) - int(len(df_clean)*0.15):,} lignes")
    print(f"")
    print(f"🧪 Test Set:              {len(test_df):,} lignes (25%)")
    print(f"")
    print("✅ Méthode: Stratified Temporal Split")
    print("=" * 60)
