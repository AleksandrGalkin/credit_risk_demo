import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from core import DATA_FILE, DATA_URL, build_analytics, load_data, sidebar_filters

st.title("📈 Спрос на кредитные продукты и прогноз")

try:
    df, _ = load_data(DATA_FILE)
except FileNotFoundError:
    st.error("❌ Нет файла SBAnational.csv в папке hw_1/data/")
    st.link_button("Скачать с Kaggle", DATA_URL)
    st.stop()
except (ValueError, UnicodeDecodeError, pd.errors.ParserError) as e:
    st.error(f"❌ Некорректные данные: {e}")
    st.stop()

sidebar_filters(df)
s = st.session_state
res = build_analytics(DATA_FILE, s.years, tuple(s.states), tuple(s.industries),
                      s.bank, s.status, s.revolving, s.top_n)
y = res["years"].copy()

if len(y) < 3:
    st.warning("В выборке меньше трёх лет — расширьте диапазон годов в фильтрах.")
    st.stop()

metric = st.radio("Показатель спроса", ["Количество кредитов", "Объём выдач, $"],
                  horizontal=True, help="Что считаем спросом на кредитные продукты")
col = "loans" if metric.startswith("Количество") else "exposure"
horizon = st.slider("Горизонт прогноза, лет", 1, 5, 3,
                    help="Прогноз линейным трендом МНК по годам выдачи")
show_ma = st.checkbox("Показывать скользящее среднее (3 года)", value=True)

y["MA3"] = y[col].rolling(3, min_periods=1).mean()   # операция с DataFrame
xr, yv = y["Year"].to_numpy(), y[col].to_numpy()
a, b0 = np.polyfit(xr, yv, 1)
future = np.arange(xr[-1] + 1, xr[-1] + 1 + horizon)
pred = np.clip(a * future + b0, 0, None)

fig = go.Figure()
fig.add_trace(go.Scatter(x=xr, y=yv, mode="lines+markers", name="Факт"))
if show_ma:
    fig.add_trace(go.Scatter(x=xr, y=y["MA3"], mode="lines",
                             name="Скользящее среднее 3 г"))
fig.add_trace(go.Scatter(x=future, y=pred, mode="lines+markers",
                         name="Прогноз (тренд)", line=dict(dash="dash")))
fig.update_layout(title=f"Динамика и прогноз: {metric}",
                  xaxis_title="Год выдачи", yaxis_title=metric)
st.plotly_chart(fig)

c = st.columns(3)
c[0].metric("Тренд (изменение в год)", f"{a:,.0f}")
c[1].metric(f"Прогноз на {int(future[-1])} год", f"{pred[-1]:,.0f}")
c[2].metric("Списано по портфелю", f"{res['kpis']['losses'] / 1e6:,.1f} млн $")

c1, c2 = st.columns(2)
with c1:
    st.plotly_chart(px.bar(res["industry"].head(12), x="default_rate", y="Industry",
                           orientation="h", title="Уровень дефолтов по отраслям, %",
                           labels={"default_rate": "Дефолты, %", "Industry": "Отрасль"}))
with c2:
    st.plotly_chart(px.bar(res["banks"].head(10), x="exposure", y="Bank",
                           orientation="h", title="Топ-10 банков-кредиторов",
                           labels={"exposure": "Exposure, $", "Bank": "Банк"}))

st.subheader("Объем Exposure, количество кредитов, в разрезе года ")
st.dataframe(y.rename(columns={"Year": "Год", "loans": "Кредитов", "exposure": "Объём (Exposure), $",
                               "defaults": "Дефолтов", "losses": "Списано, $",
                               "MA3": "СС-3"}), hide_index=True)