import os
import sys
import streamlit as st
import pandas as pd
import joblib

# Ensure project root is on sys.path so top-level 'src' is importable
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from src.predict import predict, load_model

def show():
    st.title('AURA — Overview')
    st.write('Predictive Maintenance for Ventilator C07')
    uploaded = st.file_uploader('Upload processed CSV (processed_data.csv recommended)', type=['csv'])
    model = None
    if st.button('Load sample data & model'):
        uploaded = 'data/processed_data.csv'
    if uploaded:
        if isinstance(uploaded, str):
            df = pd.read_csv(uploaded)
        else:
            df = pd.read_csv(uploaded)
        try:
            model = load_model()
            out = predict(df, model)
            latest = out.iloc[-1]
            st.metric('Latest risk score', f"{latest['risk_score']:.2f}")
            st.line_chart(out.set_index('timestamp')['risk_score'].fillna(0))
        except Exception as e:
            st.error('Model prediction failed: ' + str(e))
    else:
        st.info('Upload a processed CSV file or click the button to load sample data.')
