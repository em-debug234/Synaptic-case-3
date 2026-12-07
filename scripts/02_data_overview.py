import duckdb
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"

con = duckdb.connect()

print("ПРЕДВАРИТЕЛЬНЫЙ АНАЛИЗ ДАННЫХ")
print("=" * 50)

for file in sorted(DATA_DIR.glob("*.csv")):

    count = con.execute(
        "SELECT COUNT(*) FROM read_csv_auto(?)",
        [str(file)]
    ).fetchone()[0]

    print(f"{file.stem}: {count:,} записей")

con.close()