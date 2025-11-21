import streamlit as st
from src.explain import top_features

def show():
    st.title('Maintenance Assistant')
    st.write('Ask simple questions about the current risk and recommendations.')
    if st.button('Why is risk high?'):
        feats = top_features()
        st.write('Top contributing features (model importance):')
        for n,v in feats:
            st.write(f"- {n}: {v:.3f}")
    if st.button('Generate sample report'):
        st.write('Report generation is available as a downloadable PDF in the reports/ folder (sample_report.pdf).')
