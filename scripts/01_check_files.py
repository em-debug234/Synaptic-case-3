from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"

files = sorted(DATA_DIR.glob("*.csv"))

total_size = 0

print("Список исходных файлов:\n")

for file in files:
    size = file.stat().st_size / 1024 ** 2
    total_size += size

    print(f"{file.name}: {size:.2f} МБ")

print("\nКоличество файлов:", len(files))
print(f"Общий размер: {total_size:.2f} МБ")