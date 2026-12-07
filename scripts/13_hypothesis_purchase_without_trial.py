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
WITH first_purchases AS (
    SELECT
        u.id AS user_id,
        u.created_at AS registration_date,
        u.trial_used_at,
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
    GROUP BY u.id, u.created_at, u.trial_used_at
),

buyer_groups AS (
    SELECT
        p.user_id,
        CASE
            WHEN (
                p.trial_used_at >= p.registration_date
                AND p.trial_used_at <= p.first_purchase
            )
            OR EXISTS (
                SELECT 1
                FROM orders t
                WHERE t.user_id = p.user_id
                  AND t.trial = true
                  AND t.status = 'paid'
                  AND t.created_at >= p.registration_date
                  AND t.created_at <= p.first_purchase
            )
            THEN 'С триалом'
            ELSE 'Без триала'
        END AS buyer_group
    FROM first_purchases p
)

SELECT
    buyer_group,
    COUNT(*) AS buyers_count,
    ROUND(
        COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (),
        4
    ) AS percent
FROM buyer_groups
GROUP BY buyer_group
ORDER BY buyer_group
"""

df = con.execute(query).fetchdf()

con.close()

# Основные показатели

total_buyers = int(df["buyers_count"].sum())

if total_buyers == 0:
    raise ValueError("Покупатели не найдены")

without_trial = int(
    df.loc[
        df["buyer_group"] == "Без триала",
        "buyers_count"
    ].sum()
)

with_trial = total_buyers - without_trial

without_trial_percent = (
    without_trial / total_buyers * 100
)

with_trial_percent = (
    with_trial / total_buyers * 100
)

lines = [
    "ГИПОТЕЗА №3",
    "Покупка подписки без триала",
    "=" * 60,
    f"Всего покупателей: {total_buyers:,}",
    f"С триалом: {with_trial:,}",
    f"Без триала: {without_trial:,}",
    f"Доля с триалом: {with_trial_percent:.2f}%",
    f"Доля без триала: {without_trial_percent:.2f}%",
    "",
    df.to_string(index=False),
    ""
]

if without_trial_percent >= 20:
    lines.append("Гипотеза подтверждена.")
else:
    lines.append("Гипотеза не подтверждена.")

text = "\n".join(lines)

print(text)

# Сохранение результатов

df.to_csv(
    RESULTS_DIR / "hypothesis_03.csv",
    index=False,
    encoding="utf-8-sig"
)

(
    RESULTS_DIR / "hypothesis_03_summary.txt"
).write_text(text, encoding="utf-8")

# Построение круговой диаграммы

fig, ax = plt.subplots(figsize=(9, 7))

ax.pie(
    [with_trial, without_trial],
    labels=["С триалом", "Без триала"],
    colors=["#4788cb", "#299764"],
    autopct="%1.2f%%",
    startangle=90,
    wedgeprops={"edgecolor": "white"},
    textprops={"fontsize": 12}
)

ax.set_title(
    "Распределение покупателей по использованию триала",
    fontsize=14
)

plt.tight_layout()

plt.savefig(
    CHARTS_DIR / "hypothesis_03.png",
    dpi=300
)

plt.show()

print("\nРезультаты и график сохранены!")