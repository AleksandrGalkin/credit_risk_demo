from datetime import datetime

import pandas as pd
import plotly.express as px
import streamlit as st

from core import DATA_FILE, build_analytics, load_data, sidebar_filters

st.title("✏️ Редактор Exposure заёмщика")
st.caption("Скорректируйте сумму требований (например, добавьте внебалансовые "
           "обязательства) и пересчитайте Н6.")

try:
    df, _ = load_data(DATA_FILE)
except (FileNotFoundError, ValueError, UnicodeDecodeError, pd.errors.ParserError) as e:
    st.error(f"❌ Ошибка данных: {e}")
    st.stop()

sidebar_filters(df)
s = st.session_state
res = build_analytics(DATA_FILE, s.years, tuple(s.states), tuple(s.industries),
                      s.bank, s.status, s.revolving, s.top_n)

base = res["borrowers"][["Name", "loans", "exposure", "defaults"]].copy()
saved = s.get("edited")
if saved is not None:                 # session_state, сценарий 3
    base = saved.copy()
    st.info(f"Используются сохранённые корректировки от {s.get('saved_at')}")

# _____редактирование датасета онлайн_____
edited = st.data_editor(
    base, hide_index=True, num_rows="fixed",
    column_config={
        "Name": st.column_config.TextColumn("Заёмщик", disabled=True),
        "loans": st.column_config.NumberColumn("Кредитов", disabled=True),
        "defaults": st.column_config.NumberColumn("Дефолтов", disabled=True),
        "exposure": st.column_config.NumberColumn(
            "Exposure, $", min_value=0.0, step=1000.0, format="%.2f",
            help="Единственное редактируемое поле"),
    })

c1, c2 = st.columns(2)
with c1:
    if st.button("💾 Сохранить корректировки Exposure"):
        s.edited = edited.copy()
        s.saved_at = datetime.now().strftime("%d.%m.%Y %H:%M:%S")
        st.success("Сохранено в session_state")
with c2:
    if saved is not None and st.button("↩️ Вернуть исходные значения"):
        s.edited = None
        s.saved_at = None
        st.rerun()

calc = edited.copy()
calc["Н6, %"] = calc["exposure"] / (s.capital * 1e6) * 100
calc["Превышение"] = calc["Н6, %"] > s.limit

st.metric("Заёмщиков с превышением порога", int(calc["Превышение"].sum()))
st.plotly_chart(px.bar(calc, x="Name", y="Н6, %", color="Превышение",
                       title="Н6 после корректировки значенийй"))
st.download_button("⬇️ Выгрузить расчёт Н6 (CSV)",
                   calc.to_csv(index=False).encode("utf-8"),
                   "n6_report.csv", "text/csv")