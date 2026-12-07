import duckdb
import pandas as pd
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "analytics.duckdb"
RESULTS_DIR = BASE_DIR / "results"

con = duckdb.connect(str(DB_PATH), read_only=True)

date_fields = [
    ("users", "created_at"),
    ("users", "trial_used_at"),
    ("users", "deleted_at"),
    ("orders", "created_at"),
    ("subscribe", "created_at"),
    ("subscribe", "expired_time"),
    ("transactions", "created_at")
]

results = []

print("АНАЛИЗ ПЕРИОДА НАБЛЮДЕНИЯ")
print("=" * 60)

for table, column in date_fields:

    min_date, max_date, count = con.execute(
        f'''
        SELECT
            MIN("{column}"),
            MAX("{column}"),
            COUNT("{column}")
        FROM "{table}"
        '''
    ).fetchall()[0]

    results.append({
        "table": table,
        "column": column,
        "min_date": min_date,
        "max_date": max_date,
        "filled_count": count
    })

    print(f"\nТаблица: {table}")
    print(f"Поле: {column}")
    print(f"Минимальная дата: {min_date}")
    print(f"Максимальная дата: {max_date}")
    print(f"Заполненных значений: {count:,}")

df = pd.DataFrame(results)

RESULTS_DIR.mkdir(exist_ok=True)

df.to_csv(
    RESULTS_DIR / "date_range.csv",
    index=False,
    encoding="utf-8-sig"
)

con.close()

print("\nАнализ завершён!")
print("Результаты сохранены в date_range.csv")
