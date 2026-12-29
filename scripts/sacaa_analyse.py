import re
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

df = pd.read_csv("sacaa_extracted_v6.csv").merge(
    pd.read_csv("sacaa_labelled.csv"), on="file", validate="one_to_one").set_index("file")

# Corrections, each checked against the report PDF
CLASSIFICATION = {
    "Accident": ["2018_33", "2022_21", "2022_28", "2022_31", "2023_14", "2023_15", "2024_07"],
    "Incident": ["2019_24"],
}
for value, files in CLASSIFICATION.items():
    for f in files:
        df.loc[f + ".pdf", "classification"] = value

CAUSES = {  # summarised from the report where extraction picked up the wrong text
    "2008_03": "Pilot inadvertently switched off the hydraulics.",
    "2017_16": "Fire warning caused by hot oil and air leaking from a ruptured oil scavenge tube.",
    "2018_33": "Sudden downdraught during a mountain landing; helicopter struck a rock.",
    "2023_14": "Flight instructor lost directional control during landing.",
}
for f, cause in CAUSES.items():
    df.loc[f + ".pdf", "probable_cause"] = cause

# No one on board the drone
df.loc["2022_28.pdf", ["injured", "killed"]] = 0

# Cut footers and boilerplate that ran on after the cause
JUNK = r"\s*(Safety (Action|Message|Recommendation)|Purpose of the|IARC|SRP date|Reviewed by|CA ?12-).*"
df["probable_cause"] = df["probable_cause"].str.replace(JUNK, "", regex=True, flags=re.S)


def phase(label):
    for start, group in [("Landing", "Landing"), ("Cruise", "En route"), ("Climb", "Climb"),
                         ("Take-off", "Take-off"), ("Approach", "Approach"),
                         ("Go-around", "Approach")]:
        if label.startswith(start):
            return group
    return "Other"


# Report numbers (the part after the year in the file name) in each problem group
GROUPS = {
    "Loss of control (incl. rotor RPM)": [1, 3, 5, 8, 11, 18, 19, 37, 45, 48],
    "Gear, structure or component failure": [10, 21, 22, 23, 26, 38, 41, 43, 46],
    "Directional control or runway excursion": [6, 9, 13, 14, 20, 31, 40, 50],
    "Engine failure or fire": [16, 24, 35, 39, 44, 49],
    "Fuel": [2, 25, 34, 47],
    "Hard or bounced landing": [7, 15, 17, 27],
    "Collision (wire, bird, aircraft, tree)": [12, 28, 29, 32],
    "Other": [4, 30, 42],
    "Weather": [33, 36],
}
number_to_group = {n: group for group, numbers in GROUPS.items() for n in numbers}
df["phase_group"] = df["flight_phase"].apply(phase)
df["problem_group"] = [number_to_group[int(f[5:7])] for f in df.index]

df = df.drop(columns="needs_check")
df.to_csv("sacaa_analysis.csv", encoding="utf-8-sig")

Path("charts").mkdir(exist_ok=True)
for column, title, name in [("phase_group", "Flight phase", "5_phase.png"),
                            ("problem_group", "Main problem", "6_problem.png")]:
    counts = df[column].value_counts().sort_values()
    fig, ax = plt.subplots(figsize=(10, 5.5))
    ax.bar_label(ax.barh(counts.index, counts.values, color="#1f5f99"), padding=3)
    ax.set_title(f"{title} in a sample of {len(df)} SACAA reports")
    ax.set_xlabel("Reports")
    fig.tight_layout()
    fig.savefig(Path("charts") / name, dpi=150)
    plt.close(fig)
    print(counts.sort_values(ascending=False).to_string(), "\n")
