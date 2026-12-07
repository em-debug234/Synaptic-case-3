import duckdb
import matplotlib.pyplot as plt
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

DB_PATH = BASE_DIR / "analytics.duckdb"
RESULTS_DIR = BASE_DIR / "results"
CHARTS_DIR = BASE_DIR / "charts"

RESULTS_DIR.mkdir(exist_ok=True)
CHARTS_DIR.mkdir(exist_ok=True)

con = duckdb.connect(str(DB_PATH), read_only=True)

query = """
WITH ranked_purchases AS (
    SELECT
        u.id AS user_id,
        o.product_id,
        ROW_NUMBER() OVER (
            PARTITION BY u.id
            ORDER BY o.created_at, o.id
        ) AS purchase_number
    FROM users u
    JOIN orders o
        ON u.id = o.user_id
    WHERE u.created_at >= DATE '2025-07-01'
      AND u.created_at < DATE '2026-08-30'
      AND o.status = 'paid'
      AND o.trial = false
      AND o.amount > 0
      AND o.product_id <> 1
      AND o.created_at >= u.created_at
      AND o.created_at <
          u.created_at + INTERVAL '30 days'
),

first_purchases AS (
    SELECT user_id, product_id
    FROM ranked_purchases
    WHERE purchase_number = 1
)

SELECT
    p.name AS product_name,
    p.amount AS base_price,
    COUNT(f.user_id) AS buyers_count,
    ROUND(
        COUNT(f.user_id) * 100.0 /
        NULLIF(SUM(COUNT(f.user_id)) OVER (), 0),
        4
    ) AS percent
FROM product p
LEFT JOIN first_purchases f
    ON p.id = f.product_id
WHERE p.id <> 1
GROUP BY p.id, p.name, p.amount
ORDER BY buyers_count DESC
"""

df = con.execute(query).fetchdf()

con.close()

total_buyers = int(df["buyers_count"].sum())

if total_buyers == 0:
    raise ValueError("Покупатели не найдены")

lite_buyers = int(
    df.loc[
        df["product_name"] == "Lite",
        "buyers_count"
    ].sum()
)

lite_percent = lite_buyers / total_buyers * 100

popular_product = df.iloc[0]["product_name"]

lines = [
    "ГИПОТЕЗА №4",
    "Популярность платных тарифов",
    "=" * 60,
    f"Всего покупателей: {total_buyers:,}",
    f"Выбрали Lite: {lite_buyers:,}",
    f"Доля Lite: {lite_percent:.2f}%",
    f"Самый популярный тариф: {popular_product}",
    "",
    df.to_string(index=False),
    ""
]

if lite_percent > 50:
    lines.append("Гипотеза подтверждена.")
else:
    lines.append("Гипотеза не подтверждена.")

text = "\n".join(lines)

print(text)

# Сохраняем результаты

df.to_csv(
    RESULTS_DIR / "hypothesis_04.csv",
    index=False,
    encoding="utf-8-sig"
)

(
    RESULTS_DIR / "hypothesis_04_summary.txt"
).write_text(text, encoding="utf-8")

# Построение графика

fig, ax = plt.subplots(figsize=(10, 6))

colors = [
    "#299764" if name == "Lite" else "#4788cb"
    for name in df["product_name"]
]

bars = ax.bar(
    df["product_name"],
    df["percent"],
    color=colors,
    width=0.6
)

ax.set_title(
    "Популярность тарифов при первой покупке",
    fontsize=14
)

ax.set_xlabel("Тариф")
ax.set_ylabel("Доля покупателей, %")

ax.bar_label(
    bars,
    labels=[
        f"{v:.2f}%"
        for v in df["percent"]
    ],
    padding=5
)

ax.set_ylim(
    0,
    df["percent"].max() * 1.2
)

ax.grid(
    axis="y",
    linestyle="--",
    alpha=0.3
)

plt.tight_layout()

plt.savefig(
    CHARTS_DIR / "hypothesis_04.png",
    dpi=300
)

plt.show()

print("\nРезультаты и график сохранены!")