import duckdb
import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

DB_PATH = BASE_DIR / "analytics.duckdb"
RESULTS_DIR = BASE_DIR / "results"
CHARTS_DIR = BASE_DIR / "charts"

RESULTS_DIR.mkdir(exist_ok=True)
CHARTS_DIR.mkdir(exist_ok=True)

con = duckdb.connect(str(DB_PATH), read_only=True)

query = """
WITH device_accounts AS (
    SELECT DISTINCT
        TRIM(CAST(device_identifier AS VARCHAR)) AS device_key,
        user_id
    FROM devices
    WHERE device_identifier IS NOT NULL
      AND user_id IS NOT NULL
      AND LOWER(TRIM(CAST(device_identifier AS VARCHAR)))
          NOT IN (
              '', 'null', 'none', 'unknown',
              'undefined', '0',
              '00000000-0000-0000-0000-000000000000'
          )
),

trial_orders AS (
    SELECT
        user_id,
        MIN(created_at) AS trial_date
    FROM orders
    WHERE status = 'paid'
      AND trial = true
    GROUP BY user_id
),

paid_users AS (
    SELECT DISTINCT user_id
    FROM orders
    WHERE status = 'paid'
      AND trial = false
      AND amount > 0
      AND product_id <> 1
),

account_info AS (
    SELECT
        d.device_key,
        d.user_id,
        u.created_at AS registration_date,
        t.trial_date,
        p.user_id IS NOT NULL AS has_purchase
    FROM device_accounts d
    JOIN users u
        ON d.user_id = u.id
    LEFT JOIN trial_orders t
        ON d.user_id = t.user_id
    LEFT JOIN paid_users p
        ON d.user_id = p.user_id
),

device_stats AS (
    SELECT
        device_key,
        COUNT(*) AS accounts_count,
        COUNT(trial_date) AS trial_accounts,
        COUNT(*) FILTER (
            WHERE trial_date IS NOT NULL
              AND has_purchase
        ) AS paid_trial_accounts
    FROM account_info
    GROUP BY device_key
),

trial_sequence AS (
    SELECT
        device_key,
        registration_date,
        trial_date,
        LAG(trial_date) OVER (
            PARTITION BY device_key
            ORDER BY trial_date, user_id
        ) AS previous_trial
    FROM account_info
    WHERE trial_date IS NOT NULL
      AND trial_date >= registration_date
),

suspicious_devices AS (
    SELECT
        device_key,
        COUNT(*) AS repeated_trials
    FROM trial_sequence
    WHERE trial_date >=
          previous_trial + INTERVAL '2 days'
      AND trial_date <=
          previous_trial + INTERVAL '7 days'
      AND registration_date > previous_trial
    GROUP BY device_key
)

SELECT
    s.accounts_count,
    s.trial_accounts,
    s.paid_trial_accounts,
    COALESCE(t.repeated_trials, 0) AS repeated_trials
FROM device_stats s
LEFT JOIN suspicious_devices t
    ON s.device_key = t.device_key
"""

df = con.execute(query).fetchdf()

con.close()

total_devices = len(df)

if total_devices == 0:
    raise ValueError("Идентификаторы устройств не найдены")

# Уровень 1: несколько аккаунтов

multiple_accounts = df[
    df["accounts_count"] >= 2
]

# Уровень 2: несколько аккаунтов с триалом

multiple_trials = df[
    df["trial_accounts"] >= 2
]

# Уровень 3: последовательное использование триала

repeated_trials = multiple_trials[
    multiple_trials["repeated_trials"] > 0
]

# Уровень 4: отсутствие полноценных покупок
# среди связанных аккаунтов с триалом

high_risk = repeated_trials[
    repeated_trials["paid_trial_accounts"] == 0
]

# Формируем итоговую таблицу

results = [
    {
        "category": "Все пригодные идентификаторы",
        "count": total_devices
    },
    {
        "category": "Несколько аккаунтов",
        "count": len(multiple_accounts)
    },
    {
        "category": "Несколько аккаунтов с триалом",
        "count": len(multiple_trials)
    },
    {
        "category": "Последовательные триалы",
        "count": len(repeated_trials)
    },
    {
        "category": "Без полноценных покупок",
        "count": len(high_risk)
    }
]

result_df = pd.DataFrame(results)

result_df["percent"] = (
    result_df["count"] / total_devices * 100
).round(4)

# Дополнительные показатели

lines = [
    "ГИПОТЕЗА №6",
    "Повторное использование триала",
    "=" * 60,
    f"Всего идентификаторов: {total_devices:,}",
    f"С несколькими аккаунтами: {len(multiple_accounts):,}",
    f"С несколькими триалами: {len(multiple_trials):,}",
    f"С последовательными триалами: {len(repeated_trials):,}",
    f"С дополнительным признаком риска: {len(high_risk):,}",
    f"Максимум аккаунтов на идентификатор: "
    f"{df['accounts_count'].max():,}",
    f"Максимум аккаунтов с триалом: "
    f"{df['trial_accounts'].max():,}",
    f"Идентификаторов со 100 и более аккаунтами: "
    f"{(df['accounts_count'] >= 100).sum():,}",
    "",
    result_df.to_string(index=False),
    ""
]

# Проверяем чувствительность результатов
# к массовым совпадениям идентификаторов

for limit in [10, 50, 100]:
    subset = high_risk[
        high_risk["accounts_count"] <= limit
    ]

    lines.append(
        f"Кандидатов с максимум {limit} аккаунтами: "
        f"{len(subset):,}"
    )

if len(high_risk) > 0:
    lines.append(
        "\nОбнаружены косвенные признаки "
        "повторного использования триала."
    )
else:
    lines.append(
        "\nПо выбранным критериям признаки "
        "не обнаружены."
    )

text = "\n".join(lines)

print(text)

# Сохранение результатов

result_df.to_csv(
    RESULTS_DIR / "hypothesis_06.csv",
    index=False,
    encoding="utf-8-sig"
)

(
    RESULTS_DIR / "hypothesis_06_summary.txt"
).write_text(text, encoding="utf-8")

# Построение графика

fig, ax = plt.subplots(figsize=(12, 7))

bars = ax.barh(
    result_df["category"],
    result_df["count"],
    color="#4788cb"
)

ax.invert_yaxis()

ax.set_title(
    "Признаки повторного использования триала",
    fontsize=14
)

ax.set_xlabel("Количество идентификаторов устройств")

ax.bar_label(
    bars,
    labels=[
        f"{v:,}" for v in result_df["count"]
    ],
    padding=5
)

ax.set_xlim(
    0,
    result_df["count"].max() * 1.25
)

ax.grid(
    axis="x",
    linestyle="--",
    alpha=0.3
)

plt.tight_layout()

plt.savefig(
    CHARTS_DIR / "hypothesis_06.png",
    dpi=300
)

plt.show()

print("\nРезультаты и график сохранены!")