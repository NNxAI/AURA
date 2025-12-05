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
    Implémente un split HYBRIDE: Temporal + Time-Stratified Shuffling.
    
    Méthode:
    1. Split temporel strict (Train=75% anciennes, Test=25% récentes)
    2. Découpage du train en N blocs temporels
    3. Échantillonnage aléatoire dans chaque bloc temporel
    
    Avantages:
    ✅ Pas de data leakage (séparation temporelle train/test)
    ✅ Diversité dans le training set (shuffling stratifié)
    ✅ Représentativité de toutes les périodes du train
    """
    
    def __init__(
        self, 
        train_ratio: float = 0.75,
        n_temporal_blocks: int = 4,
        sampling_rate: float = 0.9,
        random_state: int = 42,
        verbose: bool = True
    ):
        """
        Args:
            train_ratio: Proportion pour le training set (ex: 0.75 = 75%)
            n_temporal_blocks: Nombre de blocs temporels dans le train (ex: 4 = quartiles)
            sampling_rate: % de données à garder par bloc (0.9 = 90%)
            random_state: Seed pour reproductibilité
            verbose: Afficher les informations
        """
        self.train_ratio = train_ratio
        self.n_temporal_blocks = n_temporal_blocks
        self.sampling_rate = sampling_rate
        self.random_state = random_state
        self.verbose = verbose
    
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
            print(f"\n📊 Split Hybride: Temporal + Stratified Shuffling")
            print(f"   Total: {total_size:,} lignes")
            print(f"   Train: {train_size:,} lignes ({self.train_ratio*100:.0f}%) - Données ANCIENNES")
            print(f"   Test:  {test_size:,} lignes ({(1-self.train_ratio)*100:.0f}%) - Données RÉCENTES\n")
        
        # ÉTAPE 1: Split temporel strict (train = anciennes, test = récentes)
        train_pool_indices = df.index[:train_size].tolist()
        test_indices = df.index[train_size:].tolist()
        
        if self.verbose:
            print(f"🔹 Étape 1: Séparation temporelle stricte")
            print(f"   Train pool: indices 0 → {train_size-1}")
            print(f"   Test: indices {train_size} → {total_size-1}")
            print(f"   ✅ Aucun chevauchement temporel\n")
        
        # ÉTAPE 2: Découpage du train en blocs temporels
        block_size = len(train_pool_indices) // self.n_temporal_blocks
        train_blocks = []
        
        if self.verbose:
            print(f"🔹 Étape 2: Découpage en {self.n_temporal_blocks} blocs temporels")
        
        for i in range(self.n_temporal_blocks):
            start_idx = i * block_size
            end_idx = (i + 1) * block_size if i < self.n_temporal_blocks - 1 else len(train_pool_indices)
            block_indices = train_pool_indices[start_idx:end_idx]
            
            # ÉTAPE 3: Échantillonnage aléatoire dans chaque bloc
            n_samples = int(len(block_indices) * self.sampling_rate)
            np.random.seed(self.random_state + i)  # Seed différent par bloc
            sampled_indices = np.random.choice(block_indices, size=n_samples, replace=False).tolist()
            train_blocks.append(sampled_indices)
            
            if self.verbose:
                block_start = df.loc[block_indices[0], 'timestamp']
                block_end = df.loc[block_indices[-1], 'timestamp']
                print(f"   Bloc {i+1}: {len(block_indices):,} lignes → {n_samples:,} échantillonnées ({self.sampling_rate*100:.0f}%)")
                print(f"           Période: {block_start} → {block_end}")
        
        # ÉTAPE 4: Fusion de tous les blocs échantillonnés
        train_indices = [idx for block in train_blocks for idx in block]
        
        if self.verbose:
            print(f"\n🔹 Étape 3: Fusion des blocs échantillonnés")
            print(f"   Train final: {len(train_indices):,} lignes")
            print(f"   Test final: {len(test_indices):,} lignes")
            print(f"   📊 Diversité: échantillons de {self.n_temporal_blocks} périodes temporelles\n")
        
        train_df = df.loc[train_indices].sort_values('timestamp').reset_index(drop=True)
        test_df = df.loc[test_indices].sort_values('timestamp').reset_index(drop=True)
        
        if self.verbose:
            cutoff_date = test_df['timestamp'].min()
            print(f"✅ Split terminé (Méthode Hybride):")
            print(f"   Train: {len(train_df):,} lignes (échantillonnées de {self.n_temporal_blocks} blocs)")
            print(f"   Test:  {len(test_df):,} lignes")
            print(f"   📅 Date de coupure: {cutoff_date}")
            print(f"   Période train: {train_df['timestamp'].min()} → {train_df['timestamp'].max()}")
            print(f"   Période test: {test_df['timestamp'].min()} → {test_df['timestamp'].max()}")
            print(f"   ✅ Pas de data leakage (séparation temporelle stricte)")
            print(f"   🔀 Shuffling stratifié ({self.sampling_rate*100:.0f}% par bloc temporel)\n")
        
        return train_df, test_df
    
    def get_split_info(self) -> Dict:
        """Retourne les informations de configuration du split."""
        return {
            'method': 'Hybrid: Temporal Split + Time-Stratified Shuffling',
            'train_ratio': self.train_ratio,
            'n_temporal_blocks': self.n_temporal_blocks,
            'sampling_rate': self.sampling_rate,
            'random_state': self.random_state,
            'description': 'Split temporel strict + échantillonnage aléatoire par bloc temporel'
        }


def clean_and_split_data(
    df: pd.DataFrame,
    failures_queryset = None,
    train_ratio: float = 0.75,
    verbose: bool = True
) -> Tuple[pd.DataFrame, pd.DataFrame, Dict]:
    """
    Pipeline complet: nettoyage + split avec shuffling pur.
    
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
    
    # 3. Split avec shuffling pur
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
