import duckdb
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

DB_PATH = BASE_DIR / "analytics.duckdb"
DATA_PATH = BASE_DIR / "data" / "adv_view_history.csv"
STRUCTURE_PATH = (
    BASE_DIR / "db_structure" / "adv_view_history.csv"
)

RESULTS_DIR = BASE_DIR / "results"
RESULTS_DIR.mkdir(exist_ok=True)

with STRUCTURE_PATH.open(encoding="utf-8-sig") as f:
    columns = f.readline().strip().split(";")

con = duckdb.connect(str(DB_PATH))

print("ИМПОРТ ИСТОРИИ ПРОСМОТРОВ РЕКЛАМЫ")
print("=" * 60)

con.execute("""
    CREATE OR REPLACE TABLE adv_view_history AS
    SELECT *
    FROM read_csv_auto(
        ?,
        header = false,
        names = ?
    )
""", [str(DATA_PATH), columns]).fetchall()

query = """
SELECT
    COUNT(*) AS total_views,
    COUNT(DISTINCT id) AS unique_ids,
    COUNT(DISTINCT user_id) AS unique_users,
    COUNT(*) - COUNT(user_id) AS missing_user_ids,
    COUNT(*) - COUNT(created_at) AS missing_dates,
    MIN(created_at) AS first_view,
    MAX(created_at) AS last_view
FROM adv_view_history
"""

df = con.execute(query).fetchdf()

print("\nОсновные показатели:")
print(df.to_string(index=False))

df.to_csv(
    RESULTS_DIR / "advertising_overview.csv",
    index=False,
    encoding="utf-8-sig"
)

# Распределение количества просмотров

distribution_query = """
WITH user_views AS (
    SELECT
        user_id,
        COUNT(*) AS views_count
    FROM adv_view_history
    WHERE user_id IS NOT NULL
    GROUP BY user_id
)

SELECT
    MIN(views_count) AS min_views,
    AVG(views_count) AS mean_views,
    MEDIAN(views_count) AS median_views,
    QUANTILE_CONT(views_count, 0.75) AS p75,
    QUANTILE_CONT(views_count, 0.90) AS p90,
    QUANTILE_CONT(views_count, 0.95) AS p95,
    QUANTILE_CONT(views_count, 0.99) AS p99,
    MAX(views_count) AS max_views
FROM user_views
"""

distribution = con.execute(
    distribution_query
).fetchdf()

print("\nРаспределение просмотров:")
print(distribution.to_string(index=False))

distribution.to_csv(
    RESULTS_DIR / "advertising_distribution.csv",
    index=False,
    encoding="utf-8-sig"
)

con.close()

print("\nТаблица успешно импортирована!")
print("Результаты сохранены!")