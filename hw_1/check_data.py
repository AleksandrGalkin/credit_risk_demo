from pathlib import Path
import pandas as pd

path = Path(__file__).resolve().parent / "data" / "SBAnational.csv"

if not path.exists():
    raise SystemExit(f"Файл не найден: {path}")

size_mb = path.stat().st_size / 1024 / 1024
with open(path, "r", encoding="latin-1") as f:
    rows = sum(1 for _ in f) - 1

df = pd.read_csv(path, nrows=5, encoding="latin-1")

print(f"Файл: {path.name}")
print(f"Размер: {size_mb:.1f} МБ | строк: {rows:,} | столбцов: {df.shape[1]}")
print("\nСтолбцы:", list(df.columns))
print("\nПример значений (обратите внимание на формат сумм):")
print(df[["Name", "ApprovalFY", "GrAppv", "DisbursementGross", "MIS_Status"]].to_string(index=False))