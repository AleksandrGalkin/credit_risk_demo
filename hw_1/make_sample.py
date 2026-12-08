# _____Одноразовый ETL-скрипт: готовит воспроизводимую подвыборку для приложения и деплоя_____
import pandas as pd
import core

SRC = "data/SBAnational.csv"
DST = "data/sba_sample.csv"

report = {"Некорректных денежных значений": 0,
          "Пропусков в MIS_Status": 0,
          "Удалено некорректных строк": 0}

parts = []
for ch in pd.read_csv(SRC, encoding="latin-1", usecols=core.USECOLS,
                      chunksize=core.CHUNK_SIZE, on_bad_lines="skip"):
    ch = core._clean_chunk(ch, report)
    parts.append(ch.sample(frac=core.SAMPLE_FRAC, random_state=core.RANDOM_STATE))

df = pd.concat(parts, ignore_index=True).drop_duplicates(subset="LoanNr_ChkDgt")
df.to_csv(DST, index=False)
print(report)
print("Сохранено:", DST, df.shape)