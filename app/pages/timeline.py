import streamlit as st
import pandas as pd
from src.predict import predict, load_model

def show():
    st.title('Digital Twin — Timeline')
    uploaded = st.file_uploader('Upload processed CSV', type=['csv'], key='timeline')
    if st.button('Load sample data'):
        uploaded = 'data/processed_data.csv'
    if uploaded:
        if isinstance(uploaded, str):
            df = pd.read_csv(uploaded)
        else:
            df = pd.read_csv(uploaded)
        model = load_model()
        out = predict(df, model)
        out = out.set_index(pd.to_datetime(out['timestamp']))
        st.line_chart(out[['temperature','vibration','fan_roll_mean_6']].fillna(0))
        st.subheader('Risk score')
        st.area_chart(out['risk_score'].fillna(0))
