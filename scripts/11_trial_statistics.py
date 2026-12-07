import math
import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

RESULTS_DIR = BASE_DIR / "results"
CHARTS_DIR = BASE_DIR / "charts"

CHARTS_DIR.mkdir(exist_ok=True)

df = pd.read_csv(
    RESULTS_DIR / "hypothesis_01.csv"
)

trial = df[df["trial_group"] == "С триалом"].iloc[0]
free = df[df["trial_group"] == "Без триала"].iloc[0]

n1 = int(trial["users_count"])
n2 = int(free["users_count"])

x1 = int(trial["buyers_count"])
x2 = int(free["buyers_count"])

p1 = x1 / n1
p2 = x2 / n2

# Объединённая доля покупателей
p = (x1 + x2) / (n1 + n2)

# Стандартная ошибка
se = math.sqrt(
    p * (1 - p) * (1 / n1 + 1 / n2)
)

# Z-статистика
z = (p1 - p2) / se

# Двустороннее p-value
p_value = math.erfc(
    abs(z) / math.sqrt(2)
)

alpha = 0.05

lines = [
    "СТАТИСТИЧЕСКАЯ ПРОВЕРКА ГИПОТЕЗЫ №1",
    "=" * 50,
    f"Конверсия с триалом: {p1 * 100:.4f}%",
    f"Конверсия без триала: {p2 * 100:.4f}%",
    f"Разница: {(p1 - p2) * 100:.4f} п.п.",
    f"Отношение конверсий: {p1 / p2:.2f}",
    f"Z-статистика: {z:.4f}",
    (
        "p-value < 1e-300"
        if p_value == 0
        else f"p-value: {p_value:.6e}"
    ),
    f"Уровень значимости: {alpha}"
]

if p_value < alpha:
    lines.append(
        "Разница статистически значима."
    )
else:
    lines.append(
        "Статистическая значимость не установлена."
    )

text = "\n".join(lines)

print(text)

(RESULTS_DIR / "hypothesis_01_statistics.txt").write_text(
    text,
    encoding="utf-8"
)

# Построение графика

labels = ["С триалом", "Без триала"]
values = [p1 * 100, p2 * 100]

fig, ax = plt.subplots(figsize=(9, 6))

bars = ax.bar(
    labels,
    values,
    color=["#299764", "#4788cb"],
    width=0.5
)

ax.set_title(
    "Конверсия в покупку платной подписки",
    fontsize=14
)

ax.set_ylabel("Конверсия, %")
ax.set_ylim(0, 65)

ax.bar_label(
    bars,
    labels=[f"{v:.2f}%" for v in values],
    padding=5,
    fontsize=12
)

ax.grid(
    axis="y",
    linestyle="--",
    alpha=0.3
)

plt.tight_layout()

plt.savefig(
    CHARTS_DIR / "hypothesis_01.png",
    dpi=300
)

plt.show()

print("\nРезультаты и график сохранены!")