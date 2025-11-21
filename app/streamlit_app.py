import streamlit as st
from pages import overview, timeline, alerts, assistant

st.set_page_config(page_title='AURA - Predictive Maintenance', layout='wide')

st.sidebar.title('AURA')
page = st.sidebar.radio('Page', ['Overview','Timeline','Alerts','Assistant'])

if page == 'Overview':
    overview.show()
elif page == 'Timeline':
    timeline.show()
elif page == 'Alerts':
    alerts.show()
else:
    assistant.show()
