import duckdb
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

DB_PATH = BASE_DIR / "analytics.duckdb"
DATA_PATH = BASE_DIR / "data" / "devices.csv"
STRUCTURE_PATH = BASE_DIR / "db_structure" / "devices.csv"

with STRUCTURE_PATH.open(encoding="utf-8-sig") as f:
    columns = f.readline().strip().split(";")

con = duckdb.connect(str(DB_PATH))

print("ИМПОРТ ТАБЛИЦЫ DEVICES")
print("=" * 60)

con.execute("""
    CREATE OR REPLACE TABLE devices AS
    SELECT *
    FROM read_csv_auto(
        ?,
        header = false,
        names = ?
    )
""", [str(DATA_PATH), columns]).fetchall()

query = """
SELECT
    COUNT(*) AS total_rows,
    COUNT(DISTINCT id) AS unique_ids,
    COUNT(DISTINCT user_id) AS unique_users,
    COUNT(DISTINCT NULLIF(TRIM(
        CAST(device_identifier AS VARCHAR)
    ), '')) AS unique_devices,
    COUNT(*) FILTER (
        WHERE device_identifier IS NULL
        OR TRIM(CAST(device_identifier AS VARCHAR)) = ''
    ) AS missing_identifiers
FROM devices
"""

df = con.execute(query).fetchdf()

print("\nОсновные показатели:")
print(df.to_string(index=False))

print("\nРаспределение по операционным системам:")

os_df = con.execute("""
    SELECT os, COUNT(*) AS count
    FROM devices
    GROUP BY os
    ORDER BY count DESC
""").fetchdf()

print(os_df.to_string(index=False))

df.to_csv(
    BASE_DIR / "results" / "devices_overview.csv",
    index=False,
    encoding="utf-8-sig"
)

os_df.to_csv(
    BASE_DIR / "results" / "devices_os.csv",
    index=False,
    encoding="utf-8-sig"
)

con.close()

print("\nТаблица devices успешно импортирована!")