import zipfile
import io
from pathlib import Path
from collections import Counter

BASE_DIR = Path(__file__).resolve().parent.parent

LOGS_PATH = BASE_DIR / "data" / "logs.zip"
RESULTS_DIR = BASE_DIR / "results"

RESULTS_DIR.mkdir(exist_ok=True)

extensions = Counter()
keywords_count = Counter()

keywords = [
    "traffic",
    "bytes",
    "received",
    "transmitted",
    "download",
    "upload",
    "limit",
    "quota",
    "bandwidth",
    "daily",
    "monthly",
    "usage",
    "error",
    "exception",
    "failed",
    "timeout",
    "connect",
    "disconnect"
]

total_inner_files = 0
checked_files = 0
checked_archives = 0
errors = 0

print("АНАЛИЗ ВЛОЖЕННЫХ АРХИВОВ")
print("=" * 60)

with zipfile.ZipFile(LOGS_PATH) as outer:

    archives = [
        item for item in outer.infolist()
        if not item.is_dir()
        and item.filename.lower().endswith(".zip")
    ]

    sample_count = min(20, len(archives))

    if sample_count == 0:
        raise ValueError("Вложенные архивы не найдены")

    indices = [
        i * len(archives) // sample_count
        for i in range(sample_count)
    ]

    for number, index in enumerate(indices, 1):

        item = archives[index]

        print(
            f"Обработка архива "
            f"{number} из {sample_count}"
        )

        try:
            # Не загружаем слишком крупные
            # вложенные архивы в память
            if item.file_size > 100 * 1024**2:
                errors += 1
                continue

            archive_data = outer.read(item)

            with zipfile.ZipFile(
                io.BytesIO(archive_data)
            ) as inner:

                checked_archives += 1

                files = [
                    f for f in inner.infolist()
                    if not f.is_dir()
                ]

                total_inner_files += len(files)

                for file in files:

                    extension = (
                        Path(file.filename).suffix.lower()
                        or "Без расширения"
                    )

                    extensions[extension] += 1

                    if extension not in [
                        ".txt", ".log", ".json",
                        ".csv", ".xml", ".jsonl",
                        "Без расширения"
                    ]:
                        continue

                    # Читаем только первые 256 КБ
                    # каждого подходящего файла

                    with inner.open(file) as f:
                        content = f.read(256 * 1024)

                    text = content.decode(
                        "utf-8",
                        errors="replace"
                    ).lower()

                    checked_files += 1

                    for keyword in keywords:
                        keywords_count[keyword] += (
                            text.count(keyword)
                        )

        except Exception as e:
            errors += 1
            print(
                "Ошибка обработки:",
                type(e).__name__
            )

lines = [
    "АНАЛИЗ ВЛОЖЕННЫХ АРХИВОВ",
    "=" * 60,
    f"Всего архивов: {len(archives)}",
    f"Исследовано архивов: {checked_archives}",
    f"Найдено внутренних файлов: {total_inner_files}",
    f"Прочитано фрагментов файлов: {checked_files}",
    f"Пропущено или ошибок: {errors}",
    "",
    "РАСШИРЕНИЯ ФАЙЛОВ:"
]

for extension, count in extensions.most_common():
    lines.append(f"{extension}: {count:,}")

lines.append("\nКЛЮЧЕВЫЕ СЛОВА:")

for keyword in keywords:
    lines.append(
        f"{keyword}: {keywords_count[keyword]:,}"
    )

text = "\n".join(lines)

print("\n" + text)

result_path = (
    RESULTS_DIR / "nested_logs_overview.txt"
)

result_path.write_text(
    text,
    encoding="utf-8"
)

print("\nРезультаты сохранены!")