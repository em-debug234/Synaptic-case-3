import zipfile
import io
import re
from pathlib import Path
from collections import Counter, deque

import pandas as pd
import matplotlib.pyplot as plt

BASE_DIR = Path(__file__).resolve().parent.parent

LOGS_PATH = BASE_DIR / "data" / "logs.zip"
RESULTS_DIR = BASE_DIR / "results"
CHARTS_DIR = BASE_DIR / "charts"

RESULTS_DIR.mkdir(exist_ok=True)
CHARTS_DIR.mkdir(exist_ok=True)

error_marker = re.compile(
    r"\b(error|exception|failed|timeout|"
    r"refused|failure)\b|connection reset",
    re.IGNORECASE
)

# Категории ошибок.
# Порядок определяет приоритет классификации.

patterns = [
    (
        "DNS error",
        r"\bdns\b"
    ),
    (
        "Connection timeout",
        r"\btimeout\b|timed out"
    ),
    (
        "Connection reset",
        r"connection reset"
    ),
    (
        "Connection refused",
        r"connection refused"
    ),
    (
        "Network exception",
        r"network exception|"
        r"network is unreachable|"
        r"network error|socketexception"
    ),
    (
        "Authentication error",
        r"authentication|authorization|"
        r"unauthorized|forbidden"
    ),
    (
        "API error",
        r"\bapi\b|status code|http error"
    )
]

patterns = [
    (name, re.compile(pattern, re.IGNORECASE))
    for name, pattern in patterns
]

network_categories = {
    "DNS error",
    "Connection timeout",
    "Connection reset",
    "Connection refused",
    "Network exception"
}

action_patterns = [
    (
        "Повторное подключение",
        re.compile(
            r"\breconnecting\b|"
            r"\breconnect attempt\b|"
            r"\btrying to reconnect\b",
            re.IGNORECASE
        )
    ),
    (
        "Попытка подключения",
        re.compile(
            r"\bconnecting\b|"
            r"\btrying to connect\b|"
            r"\bconnect attempt\b|"
            r"\bstart connection\b",
            re.IGNORECASE
        )
    )
]

errors_count = Counter()
archives_by_error = Counter()
statistics = Counter()

actions_count = Counter()
actions_with_error = Counter()
sequences = Counter()

print("ГИПОТЕЗА №10")
print("АНАЛИЗ ОШИБОК ПРИЛОЖЕНИЯ")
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

        if item.file_size > 100 * 1024**2:
            statistics["skipped_archives"] += 1
            continue

        local_errors = Counter()
        local_actions = Counter()
        local_actions_with_error = Counter()
        local_sequences = Counter()

        local_files = 0
        local_lines = 0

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

                    local_files += 1

                    # Храним незавершённые окна наблюдения
                    # отдельно для каждого файла.

                    pending_actions = deque()

                    with inner.open(file) as f:

                        for line_number, raw_line in enumerate(
                            f, 1
                        ):

                            local_lines += 1

                            line = raw_line.decode(
                                "utf-8",
                                errors="replace"
                            )

                            # Закрываем окна из 10 строк,
                            # для которых ошибок не найдено.

                            while (
                                pending_actions
                                and line_number
                                - pending_actions[0][0] > 10
                            ):
                                pending_actions.popleft()

                            if error_marker.search(line):

                                category = "Other errors"

                                for name, pattern in patterns:

                                    if pattern.search(line):
                                        category = name
                                        break

                                local_errors[category] += 1

                                # Учитываем первую ошибку
                                # после каждого действия.

                                for _, action in pending_actions:

                                    local_actions_with_error[
                                        action
                                    ] += 1

                                    local_sequences[
                                        (action, category)
                                    ] += 1

                                pending_actions.clear()

                            else:

                                for action, pattern in action_patterns:

                                    if pattern.search(line):

                                        local_actions[action] += 1

                                        pending_actions.append(
                                            (line_number, action)
                                        )

                                        break

            # Добавляем результаты только успешно
            # обработанных архивов.

            statistics["archives_checked"] += 1
            statistics["files_checked"] += local_files
            statistics["lines_checked"] += local_lines

            errors_count.update(local_errors)
            archives_by_error.update(local_errors.keys())

            actions_count.update(local_actions)

            actions_with_error.update(
                local_actions_with_error
            )

            sequences.update(local_sequences)

            if local_errors:
                statistics["archives_with_errors"] += 1

        except Exception as e:

            statistics["processing_errors"] += 1

            print(
                "Ошибка обработки:",
                type(e).__name__
            )

# Общие результаты

total_errors = sum(errors_count.values())

network_errors = sum(
    count
    for category, count in errors_count.items()
    if category in network_categories
)

network_percent = (
    network_errors / total_errors * 100
    if total_errors else 0
)

results = []

for category, count in errors_count.most_common():

    results.append({
        "error_category": category,
        "errors_count": count,
        "percent": round(
            count / total_errors * 100, 4
        ),
        "archives_count":
            archives_by_error[category]
    })

df = pd.DataFrame(
    results,
    columns=[
        "error_category",
        "errors_count",
        "percent",
        "archives_count"
    ]
)

df.to_csv(
    RESULTS_DIR / "hypothesis_10.csv",
    index=False,
    encoding="utf-8-sig"
)

# Анализ последовательностей событий

sequence_rows = []

for (action, error), count in sequences.most_common():

    sequence_rows.append({
        "action": action,
        "next_error": error,
        "count": count
    })

sequence_df = pd.DataFrame(
    sequence_rows,
    columns=["action", "next_error", "count"]
)

sequence_df.to_csv(
    RESULTS_DIR / "hypothesis_10_sequences.csv",
    index=False,
    encoding="utf-8-sig"
)

# Формирование отчёта

lines = [
    "ГИПОТЕЗА №10",
    "Анализ типовых ошибок приложения",
    "=" * 60,
    f"Всего архивов: {len(archives):,}",
    f"Обработано архивов: "
    f"{statistics['archives_checked']:,}",
    f"Пропущено архивов: "
    f"{statistics['skipped_archives']:,}",
    f"Ошибок обработки: "
    f"{statistics['processing_errors']:,}",
    f"Прочитано файлов: "
    f"{statistics['files_checked']:,}",
    f"Прочитано строк: "
    f"{statistics['lines_checked']:,}",
    f"Архивов с ошибками: "
    f"{statistics['archives_with_errors']:,}",
    f"Всего строк с признаками ошибок: "
    f"{total_errors:,}",
    f"Сетевые ошибки: {network_errors:,}",
    f"Доля сетевых ошибок: {network_percent:.2f}%",
    "",
    "РАСПРЕДЕЛЕНИЕ ОШИБОК:",
    df.to_string(index=False),
    "",
    "АНАЛИЗ ДЕЙСТВИЙ:"
]

for action, count in actions_count.most_common():

    with_error = actions_with_error[action]

    percent = with_error / count * 100

    lines.extend([
        f"\nДействие: {action}",
        f"Количество: {count:,}",
        f"После действия найдена ошибка: "
        f"{with_error:,}",
        f"Доля: {percent:.2f}%"
    ])

lines.extend([
    "",
    "ПОСЛЕДОВАТЕЛЬНОСТИ СОБЫТИЙ:",
    sequence_df.to_string(index=False)
])

text = "\n".join(lines)

print("\n" + text)

(
    RESULTS_DIR / "hypothesis_10_summary.txt"
).write_text(text, encoding="utf-8")

# Построение графика

if not df.empty:

    fig, ax = plt.subplots(figsize=(12, 7))

    bars = ax.barh(
        df["error_category"],
        df["percent"],
        color="#4788cb"
    )

    ax.invert_yaxis()

    ax.set_title(
        "Распределение типовых ошибок приложения",
        fontsize=14
    )

    ax.set_xlabel("Доля строк с ошибками, %")

    ax.bar_label(
        bars,
        labels=[
            f"{v:.2f}%"
            for v in df["percent"]
        ],
        padding=5
    )

    ax.set_xlim(
        0,
        df["percent"].max() * 1.25
    )

    ax.grid(
        axis="x",
        linestyle="--",
        alpha=0.3
    )

    plt.tight_layout()

    plt.savefig(
        CHARTS_DIR / "hypothesis_10.png",
        dpi=300
    )

    plt.close()

print("\nАнализ завершён!")
print("Результаты и график сохранены!") 