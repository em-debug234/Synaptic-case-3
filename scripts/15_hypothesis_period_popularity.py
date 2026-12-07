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
        o.period_id,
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
    SELECT user_id, period_id
    FROM ranked_purchases
    WHERE purchase_number = 1
)

SELECT
    COALESCE(
        p.name, 'Не указан'
    ) AS period_name,
    p.duration_months,
    COUNT(*) AS buyers_count,
    ROUND(
        COUNT(*) * 100.0 /
        SUM(COUNT(*)) OVER (),
        4
    ) AS percent
FROM first_purchases f
LEFT JOIN product_periods p
    ON f.period_id = p.id
GROUP BY p.name, p.duration_months
ORDER BY p.duration_months NULLS LAST
"""

df = con.execute(query).fetchdf()

con.close()

# Расчёт основных показателей

total_buyers = int(df["buyers_count"].sum())

if total_buyers == 0:
    raise ValueError("Покупатели не найдены")

monthly_buyers = int(
    df.loc[
        df["duration_months"] == 1,
        "buyers_count"
    ].sum()
)

monthly_percent = (
    monthly_buyers / total_buyers * 100
)

long_term_buyers = int(
    df.loc[
        df["duration_months"] > 1,
        "buyers_count"
    ].sum()
)

long_term_percent = (
    long_term_buyers / total_buyers * 100
)

unknown_buyers = total_buyers - (
    monthly_buyers + long_term_buyers
)

lines = [
    "ГИПОТЕЗА №5",
    "Популярность периодов подписки",
    "=" * 60,
    f"Всего покупателей: {total_buyers:,}",
    f"Выбрали 1 месяц: {monthly_buyers:,}",
    f"Доля месячных подписок: {monthly_percent:.2f}%",
    f"Долгосрочные подписки: {long_term_buyers:,}",
    f"Доля долгосрочных: {long_term_percent:.2f}%",
    f"Период не указан: {unknown_buyers:,}",
    "",
    df.to_string(index=False),
    ""
]

if monthly_percent > 50:
    lines.append("Гипотеза подтверждена.")
else:
    lines.append("Гипотеза не подтверждена.")

text = "\n".join(lines)

print(text)

# Сохранение результатов

df.to_csv(
    RESULTS_DIR / "hypothesis_05.csv",
    index=False,
    encoding="utf-8-sig"
)

(
    RESULTS_DIR / "hypothesis_05_summary.txt"
).write_text(text, encoding="utf-8")

# Построение графика

fig, ax = plt.subplots(figsize=(10, 6))

colors = [
    "#299764" if name == "1 месяц" else "#4788cb"
    for name in df["period_name"]
]

bars = ax.bar(
    df["period_name"],
    df["percent"],
    color=colors,
    width=0.6
)

ax.set_title(
    "Популярность периодов подписки",
    fontsize=14
)

ax.set_xlabel("Период подписки")
ax.set_ylabel("Доля покупателей, %")

ax.bar_label(
    bars,
    labels=[
        f"{v:.2f}%"
        for v in df["percent"]
    ],
    padding=5
)

ax.set_ylim(0, 110)

ax.grid(
    axis="y",
    linestyle="--",
    alpha=0.3
)

plt.tight_layout()

plt.savefig(
    CHARTS_DIR / "hypothesis_05.png",
    dpi=300
)

plt.show()

print("\nРезультаты и график сохранены!")