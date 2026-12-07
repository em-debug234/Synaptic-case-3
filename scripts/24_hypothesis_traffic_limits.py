import zipfile
import io
import re
from pathlib import Path
from collections import Counter

import pandas as pd
import matplotlib.pyplot as plt

BASE_DIR = Path(__file__).resolve().parent.parent

LOGS_PATH = BASE_DIR / "data" / "logs.zip"
RESULTS_DIR = BASE_DIR / "results"
CHARTS_DIR = BASE_DIR / "charts"

RESULTS_DIR.mkdir(exist_ok=True)
CHARTS_DIR.mkdir(exist_ok=True)

# Шаблон поиска числовых значений трафика

pattern = re.compile(
    r"Traffic info[^\r\n]*?:\s*"
    r"(\d+|null)\s+bytes\s+limit\s*,\s*"
    r"(\d+)\s+bytes\s+used",
    re.IGNORECASE
)

records = []
statistics = Counter()

print("ГИПОТЕЗА №9. АНАЛИЗ ТРАФИКА")
print("=" * 60)

with zipfile.ZipFile(LOGS_PATH) as outer:

    archives = [
        item for item in outer.infolist()
        if not item.is_dir()
        and item.filename.lower().endswith(".zip")
    ]

    for index, item in enumerate(archives, 1):

        if index % 25 == 0 or index == 1:
            print(
                f"Обработка: {index}/{len(archives)}"
            )

        archive_max = {}

        # Ограничение использования памяти
        if item.file_size > 100 * 1024**2:
            statistics["skipped_archives"] += 1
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

                    statistics["files_checked"] += 1

                    with inner.open(file) as f:

                        for raw_line in f:

                            # Быстрая предварительная проверка
                            if b"bytes limit" not in raw_line.lower():
                                continue

                            line = raw_line.decode(
                                "utf-8",
                                errors="replace"
                            )

                            match = pattern.search(line)

                            if not match:
                                statistics["unmatched_lines"] += 1
                                continue

                            statistics["traffic_records"] += 1

                            limit_raw = match.group(1)
                            used_bytes = int(match.group(2))

                            if limit_raw.lower() == "null":
                                statistics["null_limits"] += 1
                                continue

                            limit_bytes = int(limit_raw)

                            if limit_bytes <= 0:
                                statistics["invalid_limits"] += 1
                                continue

                            archive_max[limit_bytes] = max(
                                archive_max.get(limit_bytes, 0),
                                used_bytes
                            )

            statistics["archives_checked"] += 1

            if archive_max:
                statistics["archives_with_traffic"] += 1

            for limit_bytes, used_bytes in archive_max.items():

                records.append({
                    "archive_number": index,
                    "limit_bytes": limit_bytes,
                    "used_bytes": used_bytes,
                    "limit_mb": limit_bytes / 10**6,
                    "used_mb": used_bytes / 10**6,
                    "usage_percent":
                        used_bytes / limit_bytes * 100
                })

        except Exception as e:

            statistics["errors"] += 1

            print(
                "Ошибка обработки:",
                type(e).__name__
            )

lines = [
    "ГИПОТЕЗА №9",
    "Исследование лимитов трафика",
    "=" * 60,
    f"Всего архивов: {len(archives):,}",
    f"Обработано архивов: "
    f"{statistics['archives_checked']:,}",
    f"Прочитано файлов: "
    f"{statistics['files_checked']:,}",
    f"Архивов с числовыми лимитами: "
    f"{statistics['archives_with_traffic']:,}",
    f"Записей о трафике: "
    f"{statistics['traffic_records']:,}",
    f"Неопределённых лимитов: "
    f"{statistics['null_limits']:,}",
    f"Некорректных лимитов: "
    f"{statistics['invalid_limits']:,}",
    f"Нераспознанных строк: "
    f"{statistics['unmatched_lines']:,}",
    f"Пропущено архивов: "
    f"{statistics['skipped_archives']:,}",
    f"Ошибок обработки: "
    f"{statistics['errors']:,}"
]

if not records:

    lines.append(
        "\nПодходящие числовые данные не найдены."
    )

else:

    df = pd.DataFrame(records)

    # Статистика по каждому обнаруженному лимиту

    summary = df.groupby(
        ["limit_bytes", "limit_mb"]
    ).agg(
        archives_count=("archive_number", "nunique"),
        mean_used_mb=("used_mb", "mean"),
        median_used_mb=("used_mb", "median"),
        p75_used_mb=(
            "used_mb",
            lambda x: x.quantile(0.75)
        ),
        p90_used_mb=(
            "used_mb",
            lambda x: x.quantile(0.90)
        ),
        p95_used_mb=(
            "used_mb",
            lambda x: x.quantile(0.95)
        ),
        reached_limit=("usage_percent",
                       lambda x: (x >= 100).sum()),
        near_limit=("usage_percent",
                    lambda x: (x >= 90).sum())
    ).reset_index()

    summary["reached_percent"] = (
        summary["reached_limit"]
        / summary["archives_count"] * 100
    )

    summary["near_limit_percent"] = (
        summary["near_limit"]
        / summary["archives_count"] * 100
    )

    summary = summary.round(4)

    summary = summary.sort_values(
        "archives_count",
        ascending=False
    )

    lines.append("\nНАЙДЕННЫЕ ЛИМИТЫ:")
    lines.append(
        summary.head(25).to_string(index=False)
    )

    summary.to_csv(
        RESULTS_DIR / "hypothesis_09.csv",
        index=False,
        encoding="utf-8-sig"
    )

    # График наиболее распространённых лимитов

    top = summary.head(10)

    fig, ax = plt.subplots(figsize=(12, 7))

    labels = [
        f"{v:.2f}" for v in top["limit_mb"]
    ]

    bars = ax.bar(
        labels,
        top["near_limit_percent"],
        color="#4788cb"
    )

    ax.set_title(
        "Доля архивов с использованием "
        "не менее 90% лимита"
    )

    ax.set_xlabel("Установленный лимит, МБ")
    ax.set_ylabel("Доля архивов, %")

    ax.bar_label(
        bars,
        labels=[
            f"{v:.1f}%"
            for v in top["near_limit_percent"]
        ],
        padding=5
    )

    ax.set_ylim(0, 115)

    ax.grid(
        axis="y",
        linestyle="--",
        alpha=0.3
    )

    plt.tight_layout()

    plt.savefig(
        CHARTS_DIR / "hypothesis_09.png",
        dpi=300
    )

    plt.close()

text = "\n".join(lines)

print("\n" + text)

(
    RESULTS_DIR / "hypothesis_09_summary.txt"
).write_text(text, encoding="utf-8")

print("\nАнализ завершён!")
print("Результаты сохранены!") 