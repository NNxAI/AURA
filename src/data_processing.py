import pandas as pd
import os

def label_risk(df, breaks_df, ahead_hours=24):
    df = df.copy()
    df['timestamp'] = pd.to_datetime(df['timestamp'])
    df['risk_in_next_24h'] = 0
    for _, row in breaks_df.iterrows():
        start = pd.to_datetime(row['start'])
        risk_window = (df['timestamp'] >= (start - pd.Timedelta(hours=ahead_hours))) & (df['timestamp'] < start)
        df.loc[risk_window, 'risk_in_next_24h'] = 1
    return df

def preprocess(input_csv='data/dummy_data.csv', breaks_csv='data/breakdowns.csv', out_csv='data/processed_data.csv'):
    df = pd.read_csv(input_csv)
    breaks = pd.read_csv(breaks_csv)
    df_labeled = label_risk(df, breaks)
    df_labeled.to_csv(out_csv, index=False)
    print('Processed data saved to', out_csv)
    return out_csv

if __name__ == '__main__':
    os.makedirs('data', exist_ok=True)
    preprocess()
