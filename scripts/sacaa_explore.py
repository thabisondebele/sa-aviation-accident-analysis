from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

OUT = Path("charts")
OUT.mkdir(exist_ok=True)
df = pd.read_csv("sacaa_final.csv", encoding="utf-8-sig")


def save(series, kind, title, filename, note=""):
    fig, ax = plt.subplots(figsize=(10, 5.5))
    series.plot(kind=kind, ax=ax, color="#1f5f99")
    ax.set_title(title)
    ax.set_xlabel("Reports" if kind == "barh" else "")
    ax.set_ylabel("" if kind == "barh" else "Reports")
    if note:
        fig.text(0.01, 0.01, note, fontsize=8, color="grey")
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    fig.savefig(OUT / filename, dpi=150)
    plt.close(fig)


years = df["event_year"].dropna().astype(int)
years = years[years.between(1998, 2025)].value_counts().sort_index()
save(years.reindex(range(1998, 2026), fill_value=0), "bar",
     "Published reports by year of event, 1998-2025", "1_by_year.png",
     "Counts reflect published reports, not necessarily all occurrences.")

months = df["event_month"].dropna().astype(int).value_counts().reindex(range(1, 13), fill_value=0)
months.index = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
save(months, "bar", "Reports by month of event", "2_by_month.png")

for column, title, filename, other in [
        ("make", "Top aircraft makes", "3_makes.png", "Other"),
        ("province", "Reports by province", "4_provinces.png", "Unknown")]:
    share = (df[column] == other).mean()
    counts = df.loc[df[column] != other, column].value_counts().head(10).sort_values()
    save(counts, "barh", title, filename, f"Excludes '{other}' ({share:.0%} of all rows).")

print(f"Saved 4 charts to {OUT.resolve()}")
