"""
Script pour analyser la disponibilité des capteurs à différentes périodes
du fichier Dataframemin.csv
"""

import pandas as pd
import os

def analyze_sensor_availability(filepath, sample_size=10000):
    """Analyse la disponibilité des capteurs par tranches."""
    print("="*80)
    print("📊 ANALYSE DE DISPONIBILITÉ DES CAPTEURS PAR PÉRIODE")
    print("="*80)
    print(f"Fichier: {filepath}\n")
    
    if not os.path.exists(filepath):
        print(f"❌ Fichier introuvable: {filepath}")
        return
    
    # Compter le nombre total de lignes
    print("⏳ Comptage des lignes...")
    with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
        total_lines = sum(1 for _ in f) - 1  # -1 pour header
    
    print(f"   Total: {total_lines:,} lignes\n")
    
    # Analyser différentes tranches
    tranches = [
        ("DÉBUT (1-10k)", 0, 10000),
        ("10k-50k", 10000, 50000),
        ("50k-100k", 50000, 100000),
        ("100k-200k", 100000, 200000),
        ("200k-300k", 200000, 300000),
        ("MILIEU (250k-260k)", 250000, 260000),
        ("400k-410k", 400000, 410000),
        ("FIN (derniers 10k)", total_lines - 10000, total_lines),
    ]
    
    results = []
    
    for nom, start, end in tranches:
        if start >= total_lines:
            continue
            
        print(f"\n{'='*80}")
        print(f"📍 {nom} (lignes {start:,} → {end:,})")
        print(f"{'='*80}")
        
        # Lire la tranche
        df = pd.read_csv(
            filepath,
            skiprows=range(1, start + 1) if start > 0 else None,
            nrows=min(end - start, 10000),
            on_bad_lines='skip'
        )
        
        print(f"\n📊 Lignes lues: {len(df)}")
        print(f"\n📅 Période:")
        if 'Date' in df.columns:
            print(f"   De: {df['Date'].iloc[0]}")
            print(f"   À:  {df['Date'].iloc[-1]}")
        
        print(f"\n🔍 Disponibilité par capteur:")
        
        capteurs = {
            '307II546': 'Ampérage',
            '307TI178A': 'Temp. Opposé',
            '307TI178B': 'Temp. Moteur',
            '307VI746A': 'Vib. Opposé',
            '307VI746B': 'Vib. Moteur',
            '307ZI717': 'Volets'
        }
        
        tranche_result = {'nom': nom, 'start': start, 'end': end}
        
        for code, nom_capteur in capteurs.items():
            if code in df.columns:
                # Compter "No Data"
                no_data_count = (df[code] == 'No Data').sum()
                no_data_pct = (no_data_count / len(df)) * 100
                
                # Compter les valeurs numériques valides
                valid_count = pd.to_numeric(df[code], errors='coerce').notna().sum()
                valid_pct = (valid_count / len(df)) * 100
                
                status = "❌" if valid_pct < 10 else "⚠️" if valid_pct < 90 else "✅"
                
                print(f"   {status} {nom_capteur:20s} : {valid_pct:5.1f}% valide ({valid_count:,}/{len(df):,})")
                
                tranche_result[code] = valid_pct
            else:
                print(f"   ❓ {nom_capteur:20s} : Colonne absente")
                tranche_result[code] = 0
        
        results.append(tranche_result)
    
    # Résumé
    print(f"\n{'='*80}")
    print("📊 RÉSUMÉ - DISPONIBILITÉ PAR PÉRIODE")
    print(f"{'='*80}\n")
    
    df_results = pd.DataFrame(results)
    
    print("\nTABLEAU RÉCAPITULATIF (% de données valides):")
    print("-"*80)
    print(f"{'Période':<20s} | {'Amp':<5s} | {'T.Opp':<5s} | {'T.Mot':<5s} | {'V.Opp':<5s} | {'V.Mot':<5s} | {'Volets':<5s}")
    print("-"*80)
    
    for _, row in df_results.iterrows():
        print(f"{row['nom']:<20s} | "
              f"{row.get('307II546', 0):5.1f} | "
              f"{row.get('307TI178A', 0):5.1f} | "
              f"{row.get('307TI178B', 0):5.1f} | "
              f"{row.get('307VI746A', 0):5.1f} | "
              f"{row.get('307VI746B', 0):5.1f} | "
              f"{row.get('307ZI717', 0):5.1f}")
    
    print("\n" + "="*80)
    print("✅ ANALYSE TERMINÉE")
    print("="*80)
    
    # Recommandation
    print("\n💡 RECOMMANDATION:")
    
    # Trouver où les capteurs deviennent disponibles
    for code, nom_capteur in capteurs.items():
        valides = [r for r in results if r.get(code, 0) > 50]
        if valides:
            premiere = valides[0]
            print(f"\n   {nom_capteur}:")
            print(f"   → Devient disponible à partir de la ligne ~{premiere['start']:,}")
            if 'Date' in df.columns:
                # Relire pour avoir la date
                df_check = pd.read_csv(
                    filepath,
                    skiprows=range(1, premiere['start'] + 1) if premiere['start'] > 0 else None,
                    nrows=1,
                    on_bad_lines='skip'
                )
                if not df_check.empty and 'Date' in df_check.columns:
                    print(f"   → Date approximative: {df_check['Date'].iloc[0]}")


def main():
    filepath = r"c:\Users\L13\Desktop\AURA\backend_maintenance\OCP Docs\Dataframemin.csv"
    analyze_sensor_availability(filepath)


if __name__ == "__main__":
    main()
