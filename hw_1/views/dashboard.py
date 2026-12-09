import pandas as pd
import plotly.express as px
import streamlit as st

from core import DATA_FILE, DATA_URL, build_analytics, load_data, sidebar_filters, toggle_raw

st.title("🏦 Портфель и норматив Н6")
st.caption("Риск на одного заёмщика (аналог норматива Н6) и концентрация портфеля МСП.")

# _____обработка ошибок_____
try:
    df, report = load_data(DATA_FILE)
except FileNotFoundError:
    st.error("❌ Датасет не найден. Скачайте SBAnational.csv и положите в hw_1/data/")
    st.link_button("Открыть датасет на Kaggle", DATA_URL)
    st.stop()
except (ValueError, UnicodeDecodeError, pd.errors.ParserError) as e:
    st.error(f"❌ Некорректные данные в файле: {e}")
    st.stop()

with st.expander("📋 Качество данных после очистки"):
    st.json(report)

sidebar_filters(df)
s = st.session_state

res = build_analytics(DATA_FILE, s.years, tuple(s.states), tuple(s.industries),
                      s.bank, s.status, s.revolving, s.top_n)
k = res["kpis"]

if k["loans"] == 0:
    st.warning("Под выбранные фильтры не попал ни один кредит — ослабьте условия.")
    st.stop()

c = st.columns(4)
c[0].metric("Объём портфеля", f"{k['exposure'] / 1e9:.2f} млрд $")
c[1].metric("Заёмщиков", f"{int(k['borrowers']):,}")
c[2].metric("Доля дефолтов", f"{k['default_rate']:.2f} %")
c[3].metric("HHI по заёмщикам", f"{k['hhi_borrowers']:.0f}")

# Расчёт Н6
capital = s.capital * 1e6
b = res["borrowers"].copy()
b["Н6, %"] = b["exposure"] / capital * 100
b["Превышение"] = b["Н6, %"] > s.limit

st.subheader("Крупнейшие заёмщики и риск на одного заёмщика")
st.caption(f"Н6 = экспозиция заёмщика / капитал банка ({s.capital:,.0f} млн $) × 100%. "
           f"Порог: {s.limit:.1f}%")
viol = int(b["Превышение"].sum())
if viol:
    st.error(f"⚠️ Превышений порога в топ-{s.top_n}: {viol}")
else:
    st.success("Превышений порога в выбранной группе нет")

st.dataframe(
    b[["Name", "loans", "exposure", "share", "Н6, %", "Превышение"]].rename(
        columns={"Name": "Заёмщик", "loans": "Кредитов",
                 "exposure": "Exposure, $", "share": "Доля в портфеле, %"}),
    column_config={
        "Н6, %": st.column_config.ProgressColumn(
            "Н6, %", min_value=0.0, max_value=float(max(50.0, b["Н6, %"].max())),
            format="%.2f"),
        "Exposure , $": st.column_config.NumberColumn(format="compact"),
    },
    hide_index=True)

# _____динамичные графики Plotl_____
st.plotly_chart(px.bar(b.head(15), x="Name", y="exposure", color="Превышение",
                       title="Топ-15 заёмщиков по объёму экспозиции",
                       labels={"Name": "Заёмщик", "exposure": "Exposure, $"}))

c1, c2 = st.columns(2)
with c1:
    st.plotly_chart(px.treemap(res["industry"], path=["Industry"], values="exposure",
                               title="Отраслевая структура портфеля"))
with c2:
    sample = res["sample"]
    sample = sample[sample["DisbursementGross"] > 0]
    st.plotly_chart(px.scatter(sample, x="Term", y="DisbursementGross",
                               color="MIS_Status", log_y=True,
                               title="Срок и сумма кредита (выборка)",
                               labels={"Term": "Срок, мес.",
                                       "DisbursementGross": "Сумма, $"}))

st.divider()
st.button("👁️ Показать/скрыть исходные записи", on_click=toggle_raw)
if s.get("show_raw", False):          # session_state, сценарий 2
    st.dataframe(res["sample"], hide_index=True)