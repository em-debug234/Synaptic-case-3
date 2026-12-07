import zipfile
from pathlib import Path
from collections import Counter

BASE_DIR = Path(__file__).resolve().parent.parent

DATA_DIR = BASE_DIR / "data"
RESULTS_DIR = BASE_DIR / "results"

LOGS_PATH = DATA_DIR / "logs.zip"

RESULTS_DIR.mkdir(exist_ok=True)

print("ПРЕДВАРИТЕЛЬНЫЙ АНАЛИЗ ЛОГОВ")
print("=" * 60)

with zipfile.ZipFile(LOGS_PATH, "r") as archive:

    files = [
        item for item in archive.infolist()
        if not item.is_dir()
    ]

    extensions = Counter(
        Path(item.filename).suffix.lower()
        or "Без расширения"
        for item in files
    )

    total_size = sum(
        item.file_size for item in files
    )

    lines = [
        "ПРЕДВАРИТЕЛЬНЫЙ АНАЛИЗ ЛОГОВ",
        "=" * 60,
        f"Количество файлов: {len(files):,}",
        f"Размер после распаковки: "
        f"{total_size / 1024**3:.2f} ГБ",
        "",
        "РАСПРЕДЕЛЕНИЕ ПО РАСШИРЕНИЯМ:"
    ]

    for extension, count in extensions.most_common():

        lines.append(
            f"{extension}: {count:,}"
        )

    # Размеры файлов по расширениям

    lines.append("\nРАЗМЕРЫ ФАЙЛОВ:")

    for extension, count in extensions.most_common():

        sizes = [
            item.file_size
            for item in files
            if (
                Path(item.filename).suffix.lower()
                or "Без расширения"
            ) == extension
        ]

        lines.append(
            f"{extension}: "
            f"средний размер "
            f"{sum(sizes) / len(sizes) / 1024:.2f} КБ"
        )

text = "\n".join(lines)

print(text)

result_file = RESULTS_DIR / "logs_overview.txt"

result_file.write_text(
    text,
    encoding="utf-8"
)

print("\nАнализ завершён!")
print("Результаты сохранены:", result_file)