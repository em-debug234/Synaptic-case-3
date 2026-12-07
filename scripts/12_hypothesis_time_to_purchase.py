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

# Определяем время до первой покупки

query = """
WITH first_purchases AS (
    SELECT
        u.id AS user_id,
        u.created_at AS registration_date,
        MIN(o.created_at) AS first_purchase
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
    GROUP BY u.id, u.created_at
)

SELECT
    user_id,
    EPOCH(first_purchase - registration_date)
        / 86400.0 AS days_to_purchase
FROM first_purchases
"""

df = con.execute(query).fetchdf()

con.close()

if df.empty:
    raise ValueError("Покупатели не найдены")

total_buyers = len(df)

# Распределяем покупателей по группам

groups = [
    ("Менее 1 дня", 0, 1),
    ("1–3 дня", 1, 3),
    ("3–7 дней", 3, 7),
    ("7–14 дней", 7, 14),
    ("14–30 дней", 14, 30)
]

results = []

import pandas as pd

for label, lower, upper in groups:

    count = int(
        (
            (df["days_to_purchase"] >= lower)
            & (df["days_to_purchase"] < upper)
        ).sum()
    )

    percent = count / total_buyers * 100

    results.append({
        "period": label,
        "buyers_count": count,
        "percent": round(percent, 4)
    })

result_df = pd.DataFrame(results)

# Рассчитываем основные показатели

first_week = int(
    (df["days_to_purchase"] < 7).sum()
)

first_week_percent = (
    first_week / total_buyers * 100
)

mean_days = df["days_to_purchase"].mean()
median_days = df["days_to_purchase"].median()

lines = [
    "ГИПОТЕЗА №2",
    "Время до первой покупки подписки",
    "=" * 60,
    f"Всего покупателей: {total_buyers:,}",
    f"Купили в первые 7 дней: {first_week:,}",
    f"Доля покупок: {first_week_percent:.2f}%",
    f"Среднее время: {mean_days:.2f} дня",
    f"Медианное время: {median_days:.2f} дня",
    "",
    result_df.to_string(index=False),
    ""
]

if first_week_percent > 50:
    lines.append("Гипотеза подтверждена.")
else:
    lines.append("Гипотеза не подтверждена.")

text = "\n".join(lines)

print(text)

# Сохраняем результаты

result_df.to_csv(
    RESULTS_DIR / "hypothesis_02.csv",
    index=False,
    encoding="utf-8-sig"
)

(RESULTS_DIR / "hypothesis_02_summary.txt").write_text(
    text,
    encoding="utf-8"
)

# Построение графика

fig, ax = plt.subplots(figsize=(10, 6))

bars = ax.bar(
    result_df["period"],
    result_df["percent"],
    color="#4788cb",
    width=0.6
)

ax.set_title(
    "Время от регистрации до первой покупки",
    fontsize=14
)

ax.set_xlabel("Время после регистрации")
ax.set_ylabel("Доля покупателей, %")

ax.bar_label(
    bars,
    labels=[
        f"{v:.2f}%"
        for v in result_df["percent"]
    ],
    padding=5
)

ax.set_ylim(
    0,
    result_df["percent"].max() * 1.2
)

ax.grid(
    axis="y",
    linestyle="--",
    alpha=0.3
)

plt.tight_layout()

plt.savefig(
    CHARTS_DIR / "hypothesis_02.png",
    dpi=300
)

plt.show()

print("\nРезультаты и график сохранены!")