import duckdb
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

DATA_DIR = BASE_DIR / "data"
STRUCTURE_DIR = BASE_DIR / "db_structure"

DB_PATH = BASE_DIR / "analytics.duckdb"

con = duckdb.connect(str(DB_PATH))

print("СОЗДАНИЕ БАЗЫ ДАННЫХ")
print("=" * 50)

for file in sorted(DATA_DIR.glob("*.csv")):

    table_name = file.stem
    structure_file = STRUCTURE_DIR / file.name

    with structure_file.open(
        encoding="utf-8-sig"
    ) as f:
        columns = f.readline().strip().split(";")

    print(f"\nИмпорт таблицы: {table_name}")

    con.execute(
        f'''
        CREATE OR REPLACE TABLE "{table_name}" AS
        SELECT *
        FROM read_csv_auto(
            ?,
            header = false,
            names = ?
        )
        ''',
        [str(file), columns]
    ).fetchall()

    count = con.execute(
        f'SELECT COUNT(*) FROM "{table_name}"'
    ).fetchall()[0][0]

    print(f"Столбцов: {len(columns)}")
    print(f"Записей: {count:,}")

print("\nСписок созданных таблиц:")

for row in con.execute("SHOW TABLES").fetchall():
    print(row[0])

con.close()

print("\nБаза данных успешно создана!")
print(DB_PATH)