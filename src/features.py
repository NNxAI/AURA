import pandas as pd

def add_rolling_features(df, windows=[6,12,24]):
    df = df.copy()
    df['timestamp'] = pd.to_datetime(df['timestamp'])
    df = df.set_index('timestamp').sort_index()
    for w in windows:
        df[f'temp_roll_mean_{w}'] = df['temperature'].rolling(w).mean()
        df[f'temp_roll_std_{w}'] = df['temperature'].rolling(w).std()
        df[f'vib_roll_mean_{w}'] = df['vibration'].rolling(w).mean()
        df[f'fan_roll_mean_{w}'] = df['fan_speed'].rolling(w).mean()
    df = df.reset_index()
    return df
