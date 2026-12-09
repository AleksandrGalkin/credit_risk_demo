#_____загрузка, очистка и аналитика данных SBA_____
import os
import pandas as pd
import streamlit as st

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
# DATA_FILE = "data/SBAnational.csv"   # путь относительно папки hw_1  #закоментил версию без сэмпл, это первая версия, без деплой сервиса, при выводе в деплой без чтения csv сервис не поднимется
DATA_FILE = os.path.join(BASE_DIR, "data", "sba_sample.csv")
DATA_URL = "https://www.kaggle.com/datasets/mirbektoktogaraev/should-this-loan-be-approved-or-denied"




USECOLS = ["LoanNr_ChkDgt", "Name", "State", "Bank", "NAICS", "ApprovalFY", "Term",
           "NoEmp", "RevLineCr", "DisbursementGross", "ChgOffPrinGr", "GrAppv",
           "SBA_Appv", "MIS_Status"]

MONEY = ["DisbursementGross", "ChgOffPrinGr", "GrAppv", "SBA_Appv"]

CHUNK_SIZE = 250_000    # читаем файл порциями — низкий пик памяти
SAMPLE_FRAC = 0.28      # берём 28% записей ≈ 250 тыс. (требование ≥100 тыс. соблюдено)
RANDOM_STATE = 42       # воспроизводимость выборки

# справочник взят с описания к датасету на kaggle
SECTORS = {11: "Сельское хозяйство", 21: "Добыча ПИ", 22: "Энергетика и ЖКХ",
           23: "Строительство", 31: "Производство", 32: "Производство", 33: "Производство",
           42: "Оптовая торговля", 44: "Розничная торговля", 45: "Розничная торговля",
           48: "Транспорт и склад", 49: "Транспорт и склад", 51: "Информация и связь",
           52: "Финансы и страхование", 53: "Недвижимость и аренда",
           54: "Профессиональные услуги", 55: "Управление компаниями",
           56: "Административные услуги", 61: "Образование", 62: "Здравоохранение",
           71: "Искусство и развлечения", 72: "Гостиницы и общепит",
           81: "Прочие услуги", 92: "Госуправление"}



# _____очистка данных_____

def _clean_chunk(ch, report):
    # денежные строки "$50,000.00 " -> числа, некорректное -> NaN
    for c in MONEY:
        ch[c] = pd.to_numeric(ch[c].astype(str).str.replace(r"[^0-9.\-]", "", regex=True),
                              errors="coerce")
        report["Некорректных денежных значений"] += int(ch[c].isna().sum())
    ch["ChgOffPrinGr"] = ch["ChgOffPrinGr"].fillna(0)

    # год "1976A" -> 1976
    ch["Year"] = pd.to_numeric(ch["ApprovalFY"].astype(str).str.extract(r"(\d{4})", expand=False),
                               errors="coerce")

    # обработка пропусков и некорректных строк
    report["Пропусков в MIS_Status"] += int(ch["MIS_Status"].isna().sum())
    ch["MIS_Status"] = ch["MIS_Status"].fillna("UNKNOWN").astype(str).str.replace(r"\s+", "", regex=True).str.upper()
    n0 = len(ch)
    ch = ch.dropna(subset=["Year", "DisbursementGross", "Name"])
    ch = ch[(ch["Year"] >= 1980) & (ch["Year"] <= 2020)].copy()
    ch["Year"] = ch["Year"].astype(int)
    report["Удалено некорректных строк"] += n0 - len(ch)

    # новые столбцы (признак дефолта, отрасль по NAICS)
    ch["Default"] = (ch["MIS_Status"] == "CHGOFF").astype("int8")
    ch["NAICS"] = pd.to_numeric(ch["NAICS"], errors="coerce").fillna(0).astype("int32")
    ch["Industry"] = (ch["NAICS"] // 10000).map(SECTORS).fillna("Не указано")
    ch["Term"] = pd.to_numeric(ch["Term"], errors="coerce").fillna(0).astype("int32")
    for c in ["State", "Bank", "RevLineCr"]:
        ch[c] = ch[c].fillna("UNKNOWN").astype(str).str.strip()
    return ch



#_____загрузка и обработка ошибок_____

# версия 1 без деплой приложения. закомментил! ниже версия 2
# @st.cache_data(ttl=3600, max_entries=2, show_spinner="Загрузка и очистка данных SBA…")
# def load_data(path_str):
#     """Читает CSV порциями, чистит и формирует репрезентативную подвыборку."""
#     report = {"Строк в файле": 0, "Некорректных денежных значений": 0,
#               "Пропусков в MIS_Status": 0, "Удалено некорректных строк": 0,
#               "Удалено дубликатов": 0}

#     # Если файла нет — pandas бросит FileNotFoundError (поймает страница).
#     # on_bad_lines="skip" — битые строки пропускаем, а не падаем.
#     reader = pd.read_csv(path_str, encoding="latin-1", usecols=USECOLS,
#                          chunksize=CHUNK_SIZE, on_bad_lines="skip")
#     # ЕСЛИ СНОВА УПАДЁТ ПРИ ЧТЕНИИ — замените две строки выше на эти
#     # (чистый Python-парсер: медленнее, но не может упасть на уровне C):
#     # reader = pd.read_csv(path_str, encoding="latin-1", usecols=USECOLS,
#     #                      engine="python", chunksize=CHUNK_SIZE, on_bad_lines="skip")

#     parts = []
#     for ch in reader:
#         report["Строк в файле"] += len(ch)
#         ch = _clean_chunk(ch, report)
#         # Равномерная выборка внутри каждой порции:
#         # распределение по годам, отраслям и банкам сохраняется
#         parts.append(ch.sample(frac=SAMPLE_FRAC, random_state=RANDOM_STATE))

#     df = pd.concat(parts, ignore_index=True)

#     n1 = len(df)
#     df = df.drop_duplicates(subset="LoanNr_ChkDgt")
#     report["Удалено дубликатов"] = n1 - len(df)

#     # Экономия памяти: повторяющиеся строки храним как категории
#     for c in ["State", "Bank", "RevLineCr", "MIS_Status", "Industry"]:
#         df[c] = df[c].astype("category")

#     report["Строк в анализе"] = len(df)
#     report["Память, МБ"] = round(df.memory_usage(deep=True).sum() / 1024 / 1024, 1)
#     return df, report

# версия 2 при деплой приложения
@st.cache_data(ttl=3600, max_entries=2, show_spinner="Загрузка данных…")
def load_data(path_str):
    """Читает подготовленную подвыборку и проверяет её пригодность."""
    df = pd.read_csv(path_str)
    report = {"Строк в файле": len(df)}

    need = {"Name", "Bank", "NAICS", "Year", "GrAppv",
            "DisbursementGross", "MIS_Status", "LoanNr_ChkDgt"}
    if need - set(df.columns):
        raise ValueError(f"В файле нет столбцов: {sorted(need - set(df.columns))}")

    # "P I F" -> "PIF": убираем внутренние пробелы в статусе иначе виджет не работает (считаю это ошибка качества данных)
    df["MIS_Status"] = df["MIS_Status"].astype(str).str.replace(r"\s+", "", regex=True).str.upper()

    n0 = len(df)
    df = df.dropna(subset=["Year", "DisbursementGross", "Name"])
    report["Удалено строк с пропусками"] = n0 - len(df)

    n1 = len(df)
    df = df.drop_duplicates(subset="LoanNr_ChkDgt")
    report["Удалено дубликатов"] = n1 - len(df)

    df["Year"] = df["Year"].astype(int)
    for c in ["State", "Bank", "RevLineCr", "MIS_Status", "Industry"]:
        df[c] = df[c].astype("category")

    report["Строк в анализе"] = len(df)
    report["Память, МБ"] = round(float(df.memory_usage(deep=True).sum() / 1024 / 1024), 1)
    return df, report


#_____аналитика_____

@st.cache_data(ttl=1800, max_entries=20)
def build_analytics(path_str, years, states, industries, bank, status, revolving, top_n):
    """Фильтрация портфеля и агрегаты для графиков и расчёта Н6."""
    df, _ = load_data(path_str)

    mask = df["Year"].between(years[0], years[1])
    if states:
        mask &= df["State"].isin(states)
    if industries:
        mask &= df["Industry"].isin(industries)
    if bank != "Все банки":
        mask &= df["Bank"].eq(bank)
    if status != "Все":
        mask &= df["MIS_Status"].eq(status)
    if revolving:
        mask &= df["RevLineCr"].eq("Y")
    f = df.loc[mask]

    agg = dict(loans=("LoanNr_ChkDgt", "count"),
               exposure=("DisbursementGross", "sum"),
               defaults=("Default", "sum"),
               losses=("ChgOffPrinGr", "sum"))

    # Группировка по заёмщику = риск на одного заёмщика (аналог Н6)
    borrowers = (f.groupby("Name", as_index=False, observed=True).agg(**agg)
                 .sort_values("exposure", ascending=False))
    total = float(borrowers["exposure"].sum())
    borrowers["share"] = borrowers["exposure"] / total * 100 if total else 0.0

    industry = (f.groupby("Industry", as_index=False, observed=True).agg(**agg)
                .sort_values("exposure", ascending=False))
    industry["share"] = industry["exposure"] / total * 100 if total else 0.0
    industry["default_rate"] = industry["defaults"] / industry["loans"] * 100

    years_df = (f.groupby("Year", as_index=False, observed=True).agg(**agg)
                .sort_values("Year"))

    banks = (f.groupby("Bank", as_index=False, observed=True).agg(**agg)
             .sort_values("exposure", ascending=False).head(15))

    kpis = {"loans": int(len(f)),
            "borrowers": int(len(borrowers)),
            "exposure": total,
            "default_rate": float(f["Default"].mean() * 100) if len(f) else 0.0,
            "losses": float(f["ChgOffPrinGr"].sum()),
            "top10_share": float(borrowers["share"].head(10).sum()),
            "hhi_borrowers": float(((borrowers["exposure"] / total) ** 2).sum() * 10000) if total else 0.0,
            "hhi_industry": float(((industry["exposure"] / total) ** 2).sum() * 10000) if total else 0.0}

    return {"borrowers": borrowers.head(top_n).reset_index(drop=True),
            "industry": industry,
            "years": years_df,
            "banks": banks,
            "kpis": kpis,
            "sample": f.head(300)}



# _____callback функции_____

def reset_filters():
    """Удаляем ключи виджетов — они пересоздадутся со значениями по умолчанию."""
    for k in ["capital", "limit", "years", "states", "industries",
              "bank", "status", "revolving", "top_n"]:
        st.session_state.pop(k, None)


def toggle_raw():
    """Показать/скрыть блок с исходными записями (session_state, сценарий 2)."""
    st.session_state.show_raw = not st.session_state.get("show_raw", False)



# _____виджеты_____

def sidebar_filters(df):
    """Единая панель фильтров для всех страниц."""
    st.sidebar.header("🏦 Параметры норматива")
    st.sidebar.number_input("Капитал банка, млн $", min_value=1.0, max_value=100000.0,
                            value=500.0, step=10.0, key="capital",
                            help="Знаменатель норматива Н6")
    st.sidebar.slider("Порог Н6, %", 5.0, 50.0, value=25.0, step=0.5, format="%.1f",
                      key="limit", help="Максимальный риск на одного заёмщика")

    st.sidebar.divider()
    st.sidebar.header("🔎 Фильтры портфеля")
    lo, hi = int(df["Year"].min()), int(df["Year"].max())
    st.sidebar.slider("Годы выдачи", lo, hi,
                      value=(max(lo, 1995), min(hi, 2010)), key="years")
    st.sidebar.multiselect("Штаты", sorted(df["State"].unique().tolist()),
                           key="states", placeholder="Все штаты")
    st.sidebar.multiselect("Отрасли", sorted(df["Industry"].unique().tolist()),
                           key="industries", placeholder="Все отрасли")
    st.sidebar.selectbox("Банк-кредитор",
                         ["Все банки"] + sorted(df["Bank"].unique().tolist()), key="bank")
    st.sidebar.radio("Статус кредита", ["Все", "PIF", "CHGOFF", "UNKNOWN"],
                     key="status", horizontal=True,
                     help="PIF — погашен, CHGOFF — списан (дефолт)")
    st.sidebar.checkbox("Только возобновляемые кредитные линии", key="revolving")
    st.sidebar.slider("Топ заёмщиков в таблице", 5, 50, value=15, key="top_n")
    st.sidebar.button("🔄 Сбросить фильтры", on_click=reset_filters)