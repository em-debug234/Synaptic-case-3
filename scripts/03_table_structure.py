import duckdb
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
RESULTS_DIR = BASE_DIR / "results"

con = duckdb.connect()

output = []

for file in sorted(DATA_DIR.glob("*.csv")):

    title = f"\nТАБЛИЦА: {file.stem}"
    print(title)
    print("=" * 60)

    structure = con.execute(
        "DESCRIBE SELECT * FROM read_csv_auto(?)",
        [str(file)]
    ).fetchdf()

    structure = structure[["column_name", "column_type"]]

    text = structure.to_string(index=False)

    print(text)

    output.append(title)
    output.append(text)

RESULTS_DIR.mkdir(exist_ok=True)

result_file = RESULTS_DIR / "table_structure.txt"

result_file.write_text(
    "\n".join(output),
    encoding="utf-8"
)

con.close()

print("\nРезультаты сохранены:", result_file)