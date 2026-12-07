import duckdb
import pandas as pd
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "analytics.duckdb"
RESULTS_DIR = BASE_DIR / "results"

con = duckdb.connect(str(DB_PATH), read_only=True)

tables = con.execute("SHOW TABLES").fetchall()

results = []

print("ПРОВЕРКА ДУБЛИКАТОВ")
print("=" * 60)

for (table_name,) in tables:

    total, unique, null_ids = con.execute(
        f'''
        SELECT
            COUNT(*),
            COUNT(DISTINCT id),
            COUNT(*) - COUNT(id)
        FROM "{table_name}"
        '''
    ).fetchall()[0]

    duplicates = total - unique - null_ids

    percent = duplicates / total * 100 if total else 0

    results.append({
        "table": table_name,
        "total_rows": total,
        "unique_ids": unique,
        "null_ids": null_ids,
        "duplicates": duplicates,
        "duplicate_percent": round(percent, 4)
    })

    print(f"\nТаблица: {table_name}")
    print(f"Всего записей: {total:,}")
    print(f"Уникальных ID: {unique:,}")
    print(f"Пропущенных ID: {null_ids:,}")
    print(f"Повторных ID: {duplicates:,}")
    print(f"Доля повторов: {percent:.4f}%")

df = pd.DataFrame(results)

RESULTS_DIR.mkdir(exist_ok=True)

df.to_csv(
    RESULTS_DIR / "duplicates.csv",
    index=False,
    encoding="utf-8-sig"
)

con.close()

print("\nПроверка завершена!")
print("Результаты сохранены в duplicates.csv")

