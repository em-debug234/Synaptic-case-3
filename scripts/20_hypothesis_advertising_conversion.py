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
WITH cohort AS (
    SELECT id, created_at
    FROM users
    WHERE created_at >= DATE '2025-12-01'
      AND created_at < DATE '2026-08-30'
),

first_purchases AS (
    SELECT
        u.id AS user_id,
        MIN(o.created_at) AS first_purchase
    FROM cohort u
    JOIN orders o
        ON u.id = o.user_id
    WHERE o.status = 'paid'
      AND o.trial = false
      AND o.amount > 0
      AND o.product_id <> 1
      AND o.created_at >= u.created_at
      AND o.created_at <
          u.created_at + INTERVAL '30 days'
    GROUP BY u.id
),

eligible_users AS (
    SELECT
        u.id,
        u.created_at,
        p.first_purchase
    FROM cohort u
    LEFT JOIN first_purchases p
        ON u.id = p.user_id
    WHERE p.first_purchase IS NULL
       OR p.first_purchase >=
          u.created_at + INTERVAL '7 days'
),

advertising AS (
    SELECT
        u.id AS user_id,
        COUNT(a.id) AS views_count
    FROM eligible_users u
    JOIN adv_view_history a
        ON u.id = a.user_id
    WHERE a.created_at >= u.created_at
      AND a.created_at <
          u.created_at + INTERVAL '7 days'
    GROUP BY u.id
),

user_groups AS (
    SELECT
        u.id,
        COALESCE(a.views_count, 0) AS views_count,
        u.first_purchase IS NOT NULL AS purchased,

        CASE
            WHEN COALESCE(a.views_count, 0) = 0
                THEN 1
            WHEN a.views_count <= 5
                THEN 2
            WHEN a.views_count <= 20
                THEN 3
            WHEN a.views_count <= 50
                THEN 4
            ELSE 5
        END AS group_id

    FROM eligible_users u
    LEFT JOIN advertising a
        ON u.id = a.user_id
)

SELECT
    group_id,

    CASE group_id
        WHEN 1 THEN '0'
        WHEN 2 THEN '1–5'
        WHEN 3 THEN '6–20'
        WHEN 4 THEN '21–50'
        WHEN 5 THEN 'Более 50'
    END AS views_group,

    COUNT(*) AS users_count,

    COUNT(*) FILTER (
        WHERE purchased
    ) AS buyers_count,

    ROUND(
        100.0 * COUNT(*) FILTER (
            WHERE purchased
        ) / COUNT(*),
        4
    ) AS conversion_percent

FROM user_groups

GROUP BY group_id
ORDER BY group_id
"""

df = con.execute(query).fetchdf()

con.close()

# Расчёт основных показателей

total_users = int(df["users_count"].sum())
total_buyers = int(df["buyers_count"].sum())

if total_users == 0:
    raise ValueError("Пользователи не найдены")

overall_conversion = (
    total_buyers / total_users * 100
)

low_activity = df[df["group_id"] == 2]
high_activity = df[df["group_id"] >= 4]

low_users = int(
    low_activity["users_count"].sum()
)

low_buyers = int(
    low_activity["buyers_count"].sum()
)

high_users = int(
    high_activity["users_count"].sum()
)

high_buyers = int(
    high_activity["buyers_count"].sum()
)

lines = [
    "ГИПОТЕЗА №8",
    "Связь рекламы с покупкой подписки",
    "=" * 60,
    f"Всего пользователей: {total_users:,}",
    f"Всего покупателей: {total_buyers:,}",
    f"Общая конверсия: {overall_conversion:.4f}%",
    "",
    df.to_string(index=False),
    ""
]

if low_users > 0 and high_users > 0:

    low_conversion = (
        low_buyers / low_users * 100
    )

    high_conversion = (
        high_buyers / high_users * 100
    )

    lines.extend([
        f"Конверсия группы 1–5: "
        f"{low_conversion:.4f}%",

        f"Конверсия группы 21 и более: "
        f"{high_conversion:.4f}%",

        f"Разница: "
        f"{high_conversion - low_conversion:.4f} п.п."
    ])

    if low_conversion > 0:

        ratio = high_conversion / low_conversion

        lines.append(
            f"Отношение конверсий: {ratio:.4f}"
        )

    if high_conversion > low_conversion:
        lines.append(
            "Основной критерий гипотезы выполнен."
        )
    else:
        lines.append(
            "Основной критерий гипотезы не выполнен."
        )

else:
    lines.append(
        "Недостаточно данных для сравнения групп."
    )

text = "\n".join(lines)

print(text)

# Сохранение результатов

df.to_csv(
    RESULTS_DIR / "hypothesis_08.csv",
    index=False,
    encoding="utf-8-sig"
)

(
    RESULTS_DIR / "hypothesis_08_summary.txt"
).write_text(text, encoding="utf-8")

# Построение графика

fig, ax = plt.subplots(figsize=(10, 6))

bars = ax.bar(
    df["views_group"],
    df["conversion_percent"],
    color="#4788cb",
    width=0.6
)

ax.set_title(
    "Связь количества просмотров рекламы с конверсией",
    fontsize=14
)

ax.set_xlabel(
    "Количество просмотров за первые 7 дней"
)

ax.set_ylabel("Конверсия в покупку, %")

ax.bar_label(
    bars,
    labels=[
        f"{v:.3f}%"
        for v in df["conversion_percent"]
    ],
    padding=5
)

ax.set_ylim(
    0,
    max(
        0.1,
        df["conversion_percent"].max() * 1.25
    )
)

ax.grid(
    axis="y",
    linestyle="--",
    alpha=0.3
)

plt.tight_layout()

plt.savefig(
    CHARTS_DIR / "hypothesis_08.png",
    dpi=300
)

plt.show()

print("\nРезультаты и график сохранены!")