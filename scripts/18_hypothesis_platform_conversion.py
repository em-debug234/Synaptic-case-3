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

con = duckdb.connect(str(DB_PATH), read_only=True)

query = """
WITH cohort AS (
    SELECT id, created_at
    FROM users
    WHERE created_at >= DATE '2025-07-01'
      AND created_at < DATE '2026-08-30'
),

normalized_devices AS (
    SELECT DISTINCT
        user_id,
        CASE
            WHEN LOWER(TRIM(os)) = 'android'
                THEN 'Android'
            WHEN LOWER(TRIM(os)) = 'ios'
                THEN 'iOS'
            ELSE NULL
        END AS platform
    FROM devices
),

user_platforms AS (
    SELECT
        user_id,
        CASE
            WHEN COUNT(DISTINCT platform) > 1
                THEN 'Несколько платформ'
            WHEN COUNT(DISTINCT platform) = 1
                THEN MAX(platform)
            ELSE 'Не определена'
        END AS platform
    FROM normalized_devices
    GROUP BY user_id
),

buyers AS (
    SELECT DISTINCT u.id AS user_id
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
)

SELECT
    COALESCE(
        p.platform, 'Не определена'
    ) AS platform,

    COUNT(*) AS users_count,

    COUNT(b.user_id) AS buyers_count,

    ROUND(
        COUNT(b.user_id) * 100.0 / COUNT(*),
        4
    ) AS conversion_percent

FROM cohort u

LEFT JOIN user_platforms p
    ON u.id = p.user_id

LEFT JOIN buyers b
    ON u.id = b.user_id

GROUP BY 1
ORDER BY users_count DESC
"""

df = con.execute(query).fetchdf()

con.close()

# Выбираем две основные мобильные платформы

mobile = df[
    df["platform"].isin(["Android", "iOS"])
].copy()

lines = [
    "ГИПОТЕЗА №7",
    "Конверсия по мобильным платформам",
    "=" * 60,
    "",
    df.to_string(index=False),
    ""
]

if len(mobile) == 2:

    android = mobile[
        mobile["platform"] == "Android"
    ].iloc[0]

    ios = mobile[
        mobile["platform"] == "iOS"
    ].iloc[0]

    n1 = int(android["users_count"])
    n2 = int(ios["users_count"])

    x1 = int(android["buyers_count"])
    x2 = int(ios["buyers_count"])

    p1 = x1 / n1
    p2 = x2 / n2

    difference = abs(p1 - p2) * 100

    ratio = (
        max(p1, p2) / min(p1, p2)
        if min(p1, p2) > 0
        else None
    )

    # Статистическая проверка

    p = (x1 + x2) / (n1 + n2)

    se = math.sqrt(
        p * (1 - p) * (1 / n1 + 1 / n2)
    )

    z = (p1 - p2) / se if se > 0 else 0

    p_value = math.erfc(
        abs(z) / math.sqrt(2)
    )

    lines.extend([
        f"Конверсия Android: {p1 * 100:.4f}%",
        f"Конверсия iOS: {p2 * 100:.4f}%",
        f"Абсолютная разница: {difference:.4f} п.п.",
        f"Z-статистика: {z:.4f}",
        f"p-value: {p_value:.6e}"
    ])

    if ratio is not None:

        lines.append(
            f"Отношение конверсий: {ratio:.4f}"
        )

        if ratio >= 1.2 and p_value < 0.05:
            lines.append("Гипотеза подтверждена.")
        else:
            lines.append(
                "Гипотеза не подтверждена "
                "по установленным критериям."
            )
    else:
        lines.append(
            "Отношение конверсий не определено."
        )

else:
    lines.append(
        "Недостаточно данных для сравнения."
    )

text = "\n".join(lines)

print(text)

# Сохранение результатов

df.to_csv(
    RESULTS_DIR / "hypothesis_07.csv",
    index=False,
    encoding="utf-8-sig"
)

(
    RESULTS_DIR / "hypothesis_07_summary.txt"
).write_text(text, encoding="utf-8")

# Построение графика

if not mobile.empty:

    fig, ax = plt.subplots(figsize=(9, 6))

    bars = ax.bar(
        mobile["platform"],
        mobile["conversion_percent"],
        color="#4788cb",
        width=0.5
    )

    ax.set_title(
        "Конверсия по мобильным платформам",
        fontsize=14
    )

    ax.set_xlabel("Операционная система")
    ax.set_ylabel("Конверсия, %")

    ax.bar_label(
        bars,
        labels=[
            f"{v:.2f}%"
            for v in mobile["conversion_percent"]
        ],
        padding=5
    )

    ax.set_ylim(
        0,
        max(
            0.1,
            mobile["conversion_percent"].max() * 1.2
        )
    )

    ax.grid(
        axis="y",
        linestyle="--",
        alpha=0.3
    )

    plt.tight_layout()

    plt.savefig(
        CHARTS_DIR / "hypothesis_07.png",
        dpi=300
    )

    plt.show()

print("\nАнализ завершён!")