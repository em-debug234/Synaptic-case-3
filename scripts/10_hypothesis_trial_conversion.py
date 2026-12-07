import duckdb
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "analytics.duckdb"
RESULTS_DIR = BASE_DIR / "results"

con = duckdb.connect(str(DB_PATH), read_only=True)

query = """
WITH cohort AS (
    SELECT
        id,
        created_at,
        trial_used_at
    FROM users
    WHERE created_at >= DATE '2025-07-01'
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
      AND o.created_at < u.created_at + INTERVAL '30 days'
    GROUP BY u.id
),

user_groups AS (
    SELECT
        u.id,
        CASE
            WHEN u.trial_used_at IS NOT NULL
             AND u.trial_used_at >= u.created_at
             AND u.trial_used_at <
                 u.created_at + INTERVAL '30 days'
             AND (
                 p.first_purchase IS NULL
                 OR u.trial_used_at <= p.first_purchase
             )
            THEN 'С триалом'
            ELSE 'Без триала'
        END AS trial_group,

        p.first_purchase IS NOT NULL AS purchased

    FROM cohort u
    LEFT JOIN first_purchases p
        ON u.id = p.user_id
)

SELECT
    trial_group,
    COUNT(*) AS users_count,
    COUNT(*) FILTER (WHERE purchased) AS buyers_count,
    ROUND(
        100.0 * COUNT(*) FILTER (WHERE purchased)
        / COUNT(*),
        4
    ) AS conversion_percent
FROM user_groups
GROUP BY trial_group
ORDER BY trial_group
"""

df = con.execute(query).fetchdf()

print("ГИПОТЕЗА №1")
print("Влияние триала на конверсию")
print("=" * 60)

print(df.to_string(index=False))

RESULTS_DIR.mkdir(exist_ok=True)

df.to_csv(
    RESULTS_DIR / "hypothesis_01.csv",
    index=False,
    encoding="utf-8-sig"
)

con.close()

print("\nАнализ завершён!")
print("Результаты сохранены в hypothesis_01.csv")