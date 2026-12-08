import streamlit as st

st.set_page_config(page_title="Кредитный риск: концентрация и спрос",
                   page_icon="🏦", layout="wide")

# _____навигация_____
pg = st.navigation([
    st.Page("views/dashboard.py", title="Портфель и Н6", icon="🏦", default=True),
    st.Page("views/demand.py", title="Спрос и прогноз", icon="📈"),
    st.Page("views/editor.py", title="Редактор значений", icon="✏️"),
])
pg.run()