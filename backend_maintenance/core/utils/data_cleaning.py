"""
Module de nettoyage et préparation des données pour la maintenance prédictive.
Implémente le "Stratified Temporal Split" pour un échantillonnage représentatif.
"""

import pandas as pd
import numpy as np
from typing import Tuple, Dict, List


class SensorDataCleaner:
    """
    Nettoie les données capteurs avec validation stricte des seuils.
    """
    
    # Seuils logiques pour chaque capteur (min, max)
    # ✅ DONNÉES COMPLÈTES DISPONIBLES (à partir d'avril 2019)
    SENSOR_THRESHOLDS = {
        'current_intensity': (20, 30),        # Ampérage en A (plage observée: 22-25 A)
        'temperature_motor': (40, 60),        # Température en °C (plage observée: 44-49°C)
        'temperature_opposite': (40, 60),     # Température en °C (même équipement)
        'vibration_motor': (0, 50),           # Vibration en mm/s (valeurs positives)
        'vibration_opposite': (0, 50),        # Vibration en mm/s (valeurs positives)
        'opening_flaps': (0, 100),            # Ouverture en % (pourcentage valide)
    }
    
    # Types de pannes non pertinentes à exclure
    IRRELEVANT_FAILURE_TYPES = [
        'PROGRAMME',
        'EXTERNE',  # Causes externes (ex: manque vapeur BP)
        'PLANIFIE',
        'MAINTENANCE PREVENTIVE',
        'TEST',
        'ARRET NORMAL',
    ]
    
    def __init__(self, verbose: bool = True):
        self.verbose = verbose
        self.cleaning_stats = {
            'initial_rows': 0,
            'removed_missing': 0,
            'removed_out_of_range': 0,
            'removed_duplicates': 0,
            'final_rows': 0,
        }
    
    def clean_sensor_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Applique le nettoyage strict aux données capteurs.
        
        Args:
            df: DataFrame avec colonnes timestamp + capteurs
            
        Returns:
            DataFrame nettoyé
        """
        self.cleaning_stats['initial_rows'] = len(df)
        
        if self.verbose:
            print(f"📊 Données initiales: {len(df):,} lignes")
        
        # 1. Supprimer les valeurs manquantes (NaN/Null)
        initial_len = len(df)
        df = df.dropna(subset=list(self.SENSOR_THRESHOLDS.keys()))
        removed_missing = initial_len - len(df)
        self.cleaning_stats['removed_missing'] = removed_missing
        
        if self.verbose and removed_missing > 0:
            print(f"🧹 Supprimé {removed_missing:,} lignes avec valeurs manquantes")
        
        # 2. Supprimer les valeurs hors seuils
        initial_len = len(df)
        for sensor, (min_val, max_val) in self.SENSOR_THRESHOLDS.items():
            if sensor in df.columns:
                mask = (df[sensor] >= min_val) & (df[sensor] <= max_val)
                invalid_count = (~mask).sum()
                if invalid_count > 0 and self.verbose:
                    print(f"   ⚠️  {sensor}: {invalid_count} valeurs hors seuil [{min_val}, {max_val}]")
                df = df[mask]
        
        removed_out_of_range = initial_len - len(df)
        self.cleaning_stats['removed_out_of_range'] = removed_out_of_range
        
        if self.verbose and removed_out_of_range > 0:
            print(f"🔍 Supprimé {removed_out_of_range:,} lignes hors seuils logiques")
        
        # 3. Supprimer les doublons de timestamp
        initial_len = len(df)
        df = df.drop_duplicates(subset=['timestamp'], keep='first')
        removed_duplicates = initial_len - len(df)
        self.cleaning_stats['removed_duplicates'] = removed_duplicates
        
        if self.verbose and removed_duplicates > 0:
            print(f"🔄 Supprimé {removed_duplicates:,} doublons de timestamp")
        
        # 4. Trier par timestamp
        df = df.sort_values('timestamp').reset_index(drop=True)
        
        self.cleaning_stats['final_rows'] = len(df)
        
        if self.verbose:
            print(f"✅ Données nettoyées: {len(df):,} lignes")
            retention_rate = (len(df) / self.cleaning_stats['initial_rows'] * 100) if self.cleaning_stats['initial_rows'] > 0 else 0
            print(f"   📈 Taux de rétention: {retention_rate:.1f}%\n")
        
        return df
    
    def filter_failures(self, failures_queryset) -> List:
        """
        Filtre les pannes pour exclure les types non pertinents.
        
        Args:
            failures_queryset: QuerySet Django de FailureEvent
            
        Returns:
            Liste des pannes filtrées
        """
        filtered = [
            f for f in failures_queryset 
            if f.failure_type.upper() not in self.IRRELEVANT_FAILURE_TYPES
        ]
        
        excluded_count = len(failures_queryset) - len(filtered)
        
        if self.verbose:
            print(f"🔧 Pannes pertinentes: {len(filtered)}/{len(failures_queryset)}")
            if excluded_count > 0:
                print(f"   ⛔ Exclu {excluded_count} pannes non pertinentes (PROGRAMME, etc.)")
        
        return filtered
    
    def get_cleaning_report(self) -> Dict:
        """Retourne le rapport de nettoyage."""
        return self.cleaning_stats.copy()


class StratifiedTemporalSplitter:
    """
    Implémente le "Stratified Temporal Split" pour un échantillonnage représentatif.
    
    Méthode:
    - 5% des données du début (anciennes)
    - 10% des données du milieu (période intermédiaire)
    - Le reste pris aléatoirement pour compléter le training set
    - Split final: 75% train / 25% test
    """
    
    def __init__(
        self, 
        train_ratio: float = 0.75,
        early_portion: float = 0.05,
        middle_portion: float = 0.10,
        random_state: int = 42,
        verbose: bool = True
    ):
        """
        Args:
            train_ratio: Proportion pour le training set (ex: 0.75 = 75%)
            early_portion: Proportion du début à inclure (ex: 0.05 = 5%)
            middle_portion: Proportion du milieu à inclure (ex: 0.10 = 10%)
            random_state: Seed pour reproductibilité
            verbose: Afficher les informations
        """
        self.train_ratio = train_ratio
        self.early_portion = early_portion
        self.middle_portion = middle_portion
        self.random_state = random_state
        self.verbose = verbose
        
        if early_portion + middle_portion >= train_ratio:
            raise ValueError(
                f"early_portion ({early_portion}) + middle_portion ({middle_portion}) "
                f"doit être < train_ratio ({train_ratio})"
            )
    
    def split(self, df: pd.DataFrame) -> Tuple[pd.DataFrame, pd.DataFrame]:
        """
        Effectue le split stratifié temporel.
        
        Args:
            df: DataFrame trié par timestamp
            
        Returns:
            (train_df, test_df)
        """
        np.random.seed(self.random_state)
        
        total_size = len(df)
        train_size = int(total_size * self.train_ratio)
        test_size = total_size - train_size
        
        if self.verbose:
            print(f"\n📊 Stratified Temporal Split (Méthode)")
            print(f"   Total: {total_size:,} lignes")
            print(f"   Train: {train_size:,} lignes ({self.train_ratio*100:.0f}%)")
            print(f"   Test:  {test_size:,} lignes ({(1-self.train_ratio)*100:.0f}%)\n")
        
        # 1. Échantillon du DÉBUT (5% des données les plus anciennes)
        early_size = int(total_size * self.early_portion)
        early_indices = df.index[:early_size].tolist()
        
        if self.verbose:
            print(f"🔵 Début (anciennes données): {early_size:,} lignes ({self.early_portion*100:.0f}%)")
            print(f"   Période: {df.loc[early_indices[0], 'timestamp']} → {df.loc[early_indices[-1], 'timestamp']}")
        
        # 2. Échantillon du MILIEU (10% des données centrales)
        middle_start_idx = (total_size - early_size) // 2
        middle_size = int(total_size * self.middle_portion)
        middle_indices = df.index[middle_start_idx:middle_start_idx + middle_size].tolist()
        
        if self.verbose:
            print(f"🟡 Milieu (période intermédiaire): {middle_size:,} lignes ({self.middle_portion*100:.0f}%)")
            print(f"   Période: {df.loc[middle_indices[0], 'timestamp']} → {df.loc[middle_indices[-1], 'timestamp']}")
        
        # 3. Pool restant pour échantillonnage aléatoire
        used_indices = set(early_indices + middle_indices)
        remaining_pool = [idx for idx in df.index if idx not in used_indices]
        
        # Calculer combien il faut encore pour atteindre train_size
        already_selected = len(early_indices) + len(middle_indices)
        remaining_needed = train_size - already_selected
        
        if remaining_needed > len(remaining_pool):
            remaining_needed = len(remaining_pool)
        
        # 4. Sélection ALÉATOIRE du reste
        random_indices = np.random.choice(
            remaining_pool, 
            size=remaining_needed, 
            replace=False
        ).tolist()
        
        if self.verbose:
            print(f"🟢 Aléatoire (complément): {len(random_indices):,} lignes")
            print(f"   Sélectionné aléatoirement dans le pool restant\n")
        
        # 5. Construction des sets
        train_indices = early_indices + middle_indices + random_indices
        test_indices = [idx for idx in df.index if idx not in train_indices]
        
        train_df = df.loc[train_indices].sort_values('timestamp').reset_index(drop=True)
        test_df = df.loc[test_indices].sort_values('timestamp').reset_index(drop=True)
        
        if self.verbose:
            print(f"✅ Split terminé:")
            print(f"   Train: {len(train_df):,} lignes")
            print(f"   - Début:    {len(early_indices):,}")
            print(f"   - Milieu:   {len(middle_indices):,}")
            print(f"   - Aléatoire: {len(random_indices):,}")
            print(f"   Test:  {len(test_df):,} lignes")
            print(f"   Période test: {test_df['timestamp'].min()} → {test_df['timestamp'].max()}\n")
        
        return train_df, test_df
    
    def get_split_info(self) -> Dict:
        """Retourne les informations de configuration du split."""
        return {
            'method': 'Stratified Temporal Split',
            'train_ratio': self.train_ratio,
            'early_portion': self.early_portion,
            'middle_portion': self.middle_portion,
            'random_state': self.random_state,
        }


def clean_and_split_data(
    df: pd.DataFrame,
    failures_queryset = None,
    train_ratio: float = 0.75,
    verbose: bool = True
) -> Tuple[pd.DataFrame, pd.DataFrame, Dict]:
    """
    Pipeline complet: nettoyage + split stratifié temporel.
    
    Args:
        df: DataFrame brut
        failures_queryset: QuerySet de FailureEvent (optionnel)
        train_ratio: Ratio train/test (défaut 0.75)
        verbose: Afficher les logs
        
    Returns:
        (train_df, test_df, metadata)
    """
    # 1. Nettoyage
    cleaner = SensorDataCleaner(verbose=verbose)
    df_clean = cleaner.clean_sensor_data(df)
    
    # 2. Filtrage des pannes (si fourni)
    if failures_queryset is not None:
        filtered_failures = cleaner.filter_failures(failures_queryset)
    else:
        filtered_failures = []
    
    # 3. Split stratifié
    splitter = StratifiedTemporalSplitter(
        train_ratio=train_ratio,
        verbose=verbose
    )
    train_df, test_df = splitter.split(df_clean)
    
    # 4. Métadonnées
    metadata = {
        'cleaning_report': cleaner.get_cleaning_report(),
        'split_info': splitter.get_split_info(),
        'filtered_failures_count': len(filtered_failures),
    }
    
    return train_df, test_df, metadata
