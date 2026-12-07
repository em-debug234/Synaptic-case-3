import duckdb
import math
import matplotlib.pyplot as plt
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

DB_PATH = BASE_DIR / "analytics.duckdb"
RESULTS_DIR = BASE_DIR / "results"
CHARTS_DIR = BASE_DIR / "charts"

RESULTS_DIR.mkdir(exist_ok=True)
CHARTS_DIR.mkdir(exist_ok=True)

con = duckdb.connect(
    str(DB_PATH),
    read_only=True
)

query = """
WITH cohort AS (
    SELECT id, created_at
    FROM users
    WHERE created_at >= DATE '2025-07-01'
      AND created_at < DATE '2026-08-30'
),

user_events AS (
    SELECT
        u.id AS user_id,
        u.created_at,

        MIN(o.created_at) FILTER (
            WHERE o.trial = true
              AND o.amount > 0
        ) AS first_trial,

        MIN(o.created_at) FILTER (
            WHERE o.trial = false
              AND o.amount > 0
              AND o.product_id <> 1
        ) AS first_purchase

    FROM cohort u

    LEFT JOIN orders o
        ON u.id = o.user_id
        AND o.status = 'paid'
        AND o.created_at >= u.created_at
        AND o.created_at <
            u.created_at + INTERVAL '30 days'

    GROUP BY u.id, u.created_at
),

eligible_users AS (
    SELECT
        user_id,
        created_at,
        first_trial,
        first_purchase
    FROM user_events

    WHERE first_purchase IS NULL
       OR first_purchase >=
          created_at + INTERVAL '7 days'
),

user_groups AS (
    SELECT
        user_id,

        CASE
            WHEN first_trial <
                 created_at + INTERVAL '7 days'
                THEN 'С триалом'
            ELSE 'Без триала в первые 7 дней'
        END AS trial_group,

        first_purchase IS NOT NULL AS purchased

    FROM eligible_users
)

SELECT
    trial_group,
    COUNT(*) AS users_count,

    COUNT(*) FILTER (
        WHERE purchased
    ) AS buyers_count,

    ROUND(
        COUNT(*) FILTER (
            WHERE purchased
        ) * 100.0 / COUNT(*),
        4
    ) AS conversion_percent

FROM user_groups

GROUP BY trial_group
ORDER BY conversion_percent DESC
"""

df = con.execute(query).fetchdf()

con.close()

print("УТОЧНЕНИЕ ГИПОТЕЗЫ №1")
print("=" * 60)
print(df.to_string(index=False))

lines = [
    "ГИПОТЕЗА №1. УТОЧНЁННЫЙ АНАЛИЗ",
    "=" * 60,
    "Триал: первые 7 суток",
    "Покупка: с 7 до 30 суток",
    "",
    df.to_string(index=False),
    ""
]

# Статистическая проверка

trial = df[
    df["trial_group"] == "С триалом"
]

no_trial = df[
    df["trial_group"] ==
    "Без триала в первые 7 дней"
]

if not trial.empty and not no_trial.empty:

    n1 = int(trial.iloc[0]["users_count"])
    n2 = int(no_trial.iloc[0]["users_count"])

    x1 = int(trial.iloc[0]["buyers_count"])
    x2 = int(no_trial.iloc[0]["buyers_count"])

    p1 = x1 / n1
    p2 = x2 / n2

    difference = p1 - p2

    # Z-тест для сравнения двух долей

    pooled = (x1 + x2) / (n1 + n2)

    se = math.sqrt(
        pooled * (1 - pooled) *
        (1 / n1 + 1 / n2)
    )

    z = difference / se if se > 0 else 0

    p_value = math.erfc(
        abs(z) / math.sqrt(2)
    )

    # 95%-й доверительный интервал разницы

    se_difference = math.sqrt(
        p1 * (1 - p1) / n1 +
        p2 * (1 - p2) / n2
    )

    ci_lower = (
        difference - 1.96 * se_difference
    ) * 100

    ci_upper = (
        difference + 1.96 * se_difference
    ) * 100

    lines.extend([
        f"Всего пользователей: {n1 + n2:,}",
        f"Всего покупателей: {x1 + x2:,}",
        f"Конверсия с триалом: {p1 * 100:.4f}%",
        f"Конверсия без раннего триала: "
        f"{p2 * 100:.4f}%",
        f"Абсолютная разница: "
        f"{difference * 100:.4f} п.п.",
        f"Z-статистика: {z:.4f}",
        f"95%-й доверительный интервал: "
        f"[{ci_lower:.4f}; {ci_upper:.4f}] п.п."
    ])

    if p_value == 0:
        lines.append("p-value: < 1e-300")
    else:
        lines.append(f"p-value: {p_value:.6e}")

    if p2 > 0:
        ratio = p1 / p2

        lines.append(
            f"Отношение конверсий: {ratio:.4f}"
        )

    if difference > 0 and p_value < 0.05:

        lines.append(
            "\nГипотеза подтверждена "
            "по установленному критерию."
        )

    else:

        lines.append(
            "\nГипотеза не подтверждена "
            "по установленному критерию."
        )

else:

    lines.append(
        "Недостаточно данных для сравнения."
    )

# Сохранение результатов

text = "\n".join(lines)

print("\n" + text)

df.to_csv(
    RESULTS_DIR / "hypothesis_01_refined.csv",
    index=False,
    encoding="utf-8-sig"
)

(
    RESULTS_DIR /
    "hypothesis_01_refined_summary.txt"
).write_text(
    text,
    encoding="utf-8"
)

# Построение графика

if not df.empty:

    fig, ax = plt.subplots(figsize=(10, 6))

    bars = ax.bar(
        df["trial_group"],
        df["conversion_percent"],
        color="#4788cb",
        width=0.5
    )

    ax.set_title(
        "Связь триала с последующей покупкой подписки",
        fontsize=14
    )

    ax.set_ylabel("Конверсия, %")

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
            df["conversion_percent"].max() * 1.2
        )
    )

    ax.grid(
        axis="y",
        linestyle="--",
        alpha=0.3
    )

    plt.tight_layout()

    plt.savefig(
        CHARTS_DIR / "hypothesis_01_refined.png",
        dpi=300
    )

    plt.close()

print("\nАнализ завершён!")
print("Результаты и график сохранены!")