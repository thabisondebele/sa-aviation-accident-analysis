from pathlib import Path

import pandas as pd
import requests

OUT = Path("sample_pdfs")
OUT.mkdir(exist_ok=True)

df = pd.read_csv("sacaa_final.csv", encoding="utf-8-sig")
df = df[(df["report_type"] == "Final or unmarked")
        & df["event_year"].between(2000, 2025) & df["pdf_url"].notna()]
df = df.sample(frac=1, random_state=42)          # shuffle, same result every run
# Five periods (2000-2004, 2005-2009, ... 2020-2025), so layouts from each are covered
df["period"] = ((df["event_year"] - 2000) // 5).clip(upper=4)

saved, counts = [], {}
for row in df.to_dict("records"):
    period = row["period"]
    if counts.get(period, 0) == 10:
        continue
    try:
        resp = requests.get(row["pdf_url"], headers={"User-Agent": "Mozilla/5.0"}, timeout=60)
        resp.raise_for_status()
    except requests.RequestException as err:
        print(f"Skipped {row['pdf_url']}: {err}")
        continue
    if not resp.content.startswith(b"%PDF"):
        print(f"Skipped (not a PDF): {row['pdf_url']}")
        continue
    counts[period] = counts.get(period, 0) + 1
    name = f"{int(row['event_year'])}_{len(saved) + 1:02d}.pdf"
    (OUT / name).write_bytes(resp.content)
    saved.append({"file": name, **row})
    print(f"Saved {name}")
    if len(saved) == 50:
        break

pd.DataFrame(saved).to_csv("sample_list.csv", index=False)
print(f"Done: {len(saved)} PDFs in {OUT.resolve()}")
