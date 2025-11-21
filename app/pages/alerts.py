import streamlit as st
import pandas as pd
from src.predict import predict, load_model

def show():
    st.title('Alerts')
    uploaded = st.file_uploader('Upload processed CSV', type=['csv'], key='alerts')
    if st.button('Load sample data'):
        uploaded = 'data/processed_data.csv'
    if uploaded:
        if isinstance(uploaded, str):
            df = pd.read_csv(uploaded)
        else:
            df = pd.read_csv(uploaded)
        model = load_model()
        out = predict(df, model)
        out['severity'] = out['risk_score'].apply(lambda x: 'High' if x>0.6 else ('Medium' if x>0.3 else 'Low'))
        alerts = out[out['risk_score']>0.3].sort_values('risk_score', ascending=False).head(10)
        for _, row in alerts.iterrows():
            st.warning(f"{row['timestamp']}: {row['severity']} risk ({row['risk_score']:.2f})") 
            st.write('Recommended action: Inspect ventilation and fan assemblies.')
