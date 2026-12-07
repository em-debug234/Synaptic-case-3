import duckdb
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "analytics.duckdb"
RESULTS_DIR = BASE_DIR / "results"

con = duckdb.connect(str(DB_PATH), read_only=True)

queries = {
    "ТАРИФЫ": """
        SELECT id, name, amount, currency
        FROM product
        ORDER BY id
    """,

    "НАСТРОЙКИ ТРИАЛА": """
        SELECT *
        FROM product_trial
    """,

    "ПЕРИОДЫ ПОДПИСОК": """
        SELECT *
        FROM product_periods
        ORDER BY id
    """,

    "СТАТУСЫ ЗАКАЗОВ": """
        SELECT
            status,
            COUNT(*) AS count
        FROM orders
        GROUP BY status
        ORDER BY count DESC
    """,

    "СТАТУСЫ ТРАНЗАКЦИЙ": """
        SELECT
            status,
            COUNT(*) AS count
        FROM transactions
        GROUP BY status
        ORDER BY count DESC
    """,

    "ЗАКАЗЫ С ТРИАЛОМ И БЕЗ": """
        SELECT
            trial,
            status,
            COUNT(*) AS count
        FROM orders
        GROUP BY trial, status
        ORDER BY trial, count DESC
    """,

    "ЗАКАЗЫ ПО ТАРИФАМ": """
        SELECT
            p.name AS product_name,
            o.status,
            COUNT(*) AS count
        FROM orders o
        JOIN product p
            ON o.product_id = p.id
        GROUP BY p.name, o.status
        ORDER BY p.name, count DESC
    """,

    "СОПОСТАВЛЕНИЕ СТАТУСОВ ОПЛАТЫ": """
        SELECT
            o.status AS order_status,
            t.status AS transaction_status,
            COUNT(*) AS count
        FROM transactions t
        JOIN orders o
            ON t.order_id = o.id
        GROUP BY o.status, t.status
        ORDER BY count DESC
    """
}

output = []

for title, query in queries.items():

    df = con.execute(query).fetchdf()

    text = (
        "\n" + "=" * 60 + "\n"
        + title + "\n"
        + "=" * 60 + "\n"
        + df.to_string(index=False)
    )

    print(text)
    output.append(text)

RESULTS_DIR.mkdir(exist_ok=True)

result_file = RESULTS_DIR / "business_logic.txt"

result_file.write_text(
    "\n".join(output),
    encoding="utf-8"
)

con.close()

print("\nАнализ завершён!")
print("Результаты сохранены:", result_file)