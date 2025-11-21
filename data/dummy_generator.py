import numpy as np
import pandas as pd
import os
from datetime import datetime, timedelta

def generate(dummy_csv='data/dummy_data.csv', breaks_csv='data/breakdowns.csv', freq='5T'):
    np.random.seed(0)
    start = datetime(2019,1,1)
    end = datetime(2020,3,31)
    timestamps = pd.date_range(start, end, freq=freq)
    N = len(timestamps)

    temp = 40 + 2*np.sin(np.linspace(0, 50, N)) + np.random.normal(0, 0.5, N)
    fan = 1200 + 30*np.sin(np.linspace(0, 20, N)) + np.random.normal(0, 5, N)
    vent = 10 + 5*np.sin(np.linspace(0, 8, N)) + np.random.normal(0, 0.8, N)
    vib = 0.5 + 0.1*np.sin(np.linspace(0, 100, N)) + np.random.normal(0, 0.02, N)

    # create a few breakdown events and pre-failure drifts
    breaks = []
    for b_start in [datetime(2019,3,10), datetime(2019,7,1), datetime(2019,11,20), datetime(2020,2,10)]:
        b_end = b_start + timedelta(hours=6)
        breaks.append({'start': b_start, 'end': b_end})
        ts_b_start = pd.Timestamp(b_start)
        mask = (timestamps >= (ts_b_start - pd.Timedelta(days=2))) & (timestamps < ts_b_start)
        temp[mask] += np.linspace(0, 5, mask.sum())
        vib[mask] += np.linspace(0, 0.4, mask.sum())

    df = pd.DataFrame({
        'timestamp': timestamps,
        'temperature': temp,
        'fan_speed': fan,
        'vent_opening': vent,
        'vibration': vib
    })

    os.makedirs('data', exist_ok=True)
    df.to_csv(dummy_csv, index=False)
    pd.DataFrame(breaks).to_csv(breaks_csv, index=False)
    print('Dummy data generated:', dummy_csv, breaks_csv)

if __name__ == '__main__':
    generate()
