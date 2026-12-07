import duckdb
import pandas as pd
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "analytics.duckdb"
RESULTS_DIR = BASE_DIR / "results"

con = duckdb.connect(str(DB_PATH), read_only=True)

relations = [
    ("orders", "user_id", "users", "id"),
    ("orders", "product_id", "product", "id"),
    ("orders", "period_id", "product_periods", "id"),
    ("subscribe", "user_id", "users", "id"),
    ("subscribe", "product_id", "product", "id"),
    ("subscribe", "order_id", "orders", "id"),
    ("subscribe", "next_product_id", "product", "id"),
    ("subscribe", "next_period_id", "product_periods", "id"),
    ("transactions", "order_id", "orders", "id"),
    ("product_trial", "product_id", "product", "id"),
    ("users", "referrer_user_id", "users", "id")
]

results = []

print("ПРОВЕРКА СВЯЗЕЙ МЕЖДУ ТАБЛИЦАМИ")
print("=" * 60)

for source, foreign_key, target, primary_key in relations:

    query = f'''
        SELECT
            COUNT(*),
            COUNT(s."{foreign_key}"),
            COUNT(t."{primary_key}")
        FROM "{source}" s
        LEFT JOIN "{target}" t
            ON s."{foreign_key}" = t."{primary_key}"
    '''

    total, filled, matched = con.execute(
        query
    ).fetchall()[0]

    missing = total - filled
    unmatched = filled - matched

    percent = matched / filled * 100 if filled else None

    relation_name = (
        f"{source}.{foreign_key} -> "
        f"{target}.{primary_key}"
    )

    results.append({
        "relation": relation_name,
        "total_rows": total,
        "filled_keys": filled,
        "null_keys": missing,
        "matched": matched,
        "unmatched": unmatched,
        "match_percent": (
            round(percent, 4)
            if percent is not None else None
        )
    })

    print(f"\nСвязь: {relation_name}")
    print(f"Всего записей: {total:,}")
    print(f"Заполненных ключей: {filled:,}")
    print(f"Пустых ключей: {missing:,}")
    print(f"Найдено соответствий: {matched:,}")
    print(f"Не найдено соответствий: {unmatched:,}")

    if percent is not None:
        print(f"Доля соответствий: {percent:.4f}%")
    else:
        print("Нет заполненных ключей для проверки")

df = pd.DataFrame(results)

RESULTS_DIR.mkdir(exist_ok=True)

df.to_csv(
    RESULTS_DIR / "relations.csv",
    index=False,
    encoding="utf-8-sig"
)

con.close()

print("\nПроверка завершена!")
print("Результаты сохранены в relations.csv")
