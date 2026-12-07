import duckdb
import pandas as pd
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "analytics.duckdb"
RESULTS_DIR = BASE_DIR / "results"

con = duckdb.connect(str(DB_PATH), read_only=True)

tables = con.execute("SHOW TABLES").fetchall()

results = []

print("АНАЛИЗ ПРОПУЩЕННЫХ ЗНАЧЕНИЙ")
print("=" * 60)

for (table_name,) in tables:

    columns = con.execute(
        f'DESCRIBE "{table_name}"'
    ).fetchdf()["column_name"].tolist()

    expressions = [
        f'COUNT(*) - COUNT("{column}")'
        for column in columns
    ]

    query = (
        "SELECT COUNT(*), "
        + ", ".join(expressions)
        + f' FROM "{table_name}"'
    )

    values = con.execute(query).fetchall()[0]

    total = values[0]

    print(f"\nТаблица: {table_name}")
    print("-" * 60)

    for column, missing in zip(columns, values[1:]):

        percent = missing / total * 100 if total else 0

        results.append({
            "table": table_name,
            "column": column,
            "total_rows": total,
            "missing": missing,
            "missing_percent": round(percent, 2)
        })

        print(
            f"{column:30} "
            f"{missing:10,} "
            f"({percent:6.2f}%)"
        )

df = pd.DataFrame(results)

RESULTS_DIR.mkdir(exist_ok=True)

df.to_csv(
    RESULTS_DIR / "missing_values.csv",
    index=False,
    encoding="utf-8-sig"
)

con.close()

print("\nАнализ завершён!")
print("Результаты сохранены в missing_values.csv")