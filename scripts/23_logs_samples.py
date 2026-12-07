import zipfile
import io
import re
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

LOGS_PATH = BASE_DIR / "data" / "logs.zip"
RESULTS_DIR = BASE_DIR / "results"

RESULTS_DIR.mkdir(exist_ok=True)

keywords = [
    "traffic",
    "limit",
    "bytes",
    "usage",
    "error",
    "exception",
    "failed",
    "timeout"
]

samples = {
    keyword: [] for keyword in keywords
}

seen = {
    keyword: set() for keyword in keywords
}

MAX_SAMPLES = 15

# Слова, которые разрешено сохранять
# в обезличенных примерах

allowed = set("""
traffic limit bytes usage error exception
failed timeout daily monthly day month
received sent transmitted download upload
connect disconnect connection connected
network server client request response
status code message subscription subscribe
free basic lite premium exceeded remaining
used total available reset quota bandwidth
incoming outgoing rx tx data count
size value current maximum minimum max min
success failure invalid null true false
debug info warning warn fatal
http https api kb mb gb mib gib
byte kilobytes megabytes gigabytes
read write socket refused closed
authentication authorization expired
dns vpn io cancelled canceled
""".split())


def anonymize(line):

    tokens = re.findall(
        r"[A-Za-z]+|\d+|[=:,.;()\[\]{}_\-]",
        line
    )

    result = []

    for token in tokens:

        if token.lower() in allowed:
            result.append(token)

        elif token.isdigit():
            result.append("<NUM>")

        elif len(token) == 1 and not token.isalnum():
            result.append(token)

        else:
            result.append("<TEXT>")

    return " ".join(result)


print("ИЗУЧЕНИЕ ФОРМАТА ЛОГОВ")
print("=" * 60)

with zipfile.ZipFile(LOGS_PATH) as outer:

    archives = [
        item for item in outer.infolist()
        if not item.is_dir()
        and item.filename.lower().endswith(".zip")
    ]

    sample_count = min(20, len(archives))

    if sample_count == 0:
        raise ValueError("Архивы не найдены")

    indices = [
        i * len(archives) // sample_count
        for i in range(sample_count)
    ]

    for number, index in enumerate(indices, 1):

        item = archives[index]

        print(
            f"Архив {number} из {sample_count}"
        )

        if item.file_size > 100 * 1024**2:
            continue

        try:

            archive_data = outer.read(item)

            with zipfile.ZipFile(
                io.BytesIO(archive_data)
            ) as inner:

                for file in inner.infolist():

                    if file.is_dir():
                        continue

                    if not file.filename.lower().endswith(
                        (".log", ".txt")
                    ):
                        continue

                    with inner.open(file) as f:

                        content = f.read(
                            512 * 1024
                        ).decode(
                            "utf-8",
                            errors="replace"
                        )

                    for line in content.splitlines():

                        lower_line = line.lower()

                        for keyword in keywords:

                            if len(samples[keyword]) >= MAX_SAMPLES:
                                continue

                            if not re.search(
                                rf"\b{keyword}\b",
                                lower_line
                            ):
                                continue

                            safe_line = anonymize(line)

                            if safe_line in seen[keyword]:
                                continue

                            seen[keyword].add(safe_line)

                            samples[keyword].append(
                                safe_line[:600]
                            )

        except Exception as e:
            print(
                "Ошибка:",
                type(e).__name__
            )

lines = [
    "ОБЕЗЛИЧЕННЫЕ ПРИМЕРЫ ЛОГОВ",
    "=" * 60
]

for keyword in keywords:

    lines.append(
        "\n" + "=" * 60
    )

    lines.append(
        f"КЛЮЧЕВОЕ СЛОВО: {keyword}"
    )

    lines.append(
        f"Найдено примеров: {len(samples[keyword])}"
    )

    for i, sample in enumerate(
        samples[keyword], 1
    ):
        lines.append(f"{i}. {sample}")

text = "\n".join(lines)

result_file = (
    RESULTS_DIR / "logs_samples.txt"
)

result_file.write_text(
    text,
    encoding="utf-8"
)

print("\nАнализ завершён!")
print("Результаты сохранены:", result_file)