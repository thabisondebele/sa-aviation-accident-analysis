import re

import pandas as pd

MONTHS = ["jan", "feb", "mar", "apr", "may", "jun",
          "jul", "aug", "sep", "oct", "nov", "dec"]

# A province name, or a well-known aerodrome or city, found in the location text
PROVINCES = {
    "Gauteng": r"gauteng|wonderboom|grand central|lanseria|rand airport|rand aerodrome|"
               r"pretoria|johannesburg|centurion|krugersdorp|brakpan|springs|vereeniging|"
               r"baragwanath|kitty hawk|rhino park|tedderfield|heidelberg|benoni",
    "Western Cape": r"western cape|cape town|stellenbosch|george (?:airport|aerodrome)|"
                    r"worcester|mossel bay|morningstar|plettenberg|saldanha|robertson",
    "Eastern Cape": r"eastern cape|port elizabeth|gqeberha|east london|port alfred|mthatha",
    "KwaZulu-Natal": r"kwa-?zulu|durban|virginia (?:airport|aerodrome)|pietermaritzburg|"
                     r"margate|richards bay|ballito",
    "Free State": r"free state|bloemfontein|bethlehem|kroonstad|welkom|new tempe",
    "Mpumalanga": r"mpumalanga|nelspruit|ermelo|secunda|witbank|middelburg|middleburg",
    "Limpopo": r"limpopo|polokwane|thabazimbi|hoedspruit|phalaborwa",
    "North West": r"north[- ]west province|, north[- ]west|rustenburg|potchefstroom|"
                  r"klerksdorp|mafikeng|mahikeng|brits|pilanesberg",
    "Northern Cape": r"northern cape|northen cape|kimberley|upington|springbok",
}

# First match wins. These cover the common makes; the rest are "Other"
MAKES = {
    "Cessna": r"cessna|\bc ?1[5-9]\d|\bc ?20\d|\bc ?210",
    "Piper": r"piper|\bpa[ -]?\d\d",
    "Robinson": r"robinson|\br ?22\b|\br ?44\b|\br ?66\b",
    "Beechcraft": r"beech|king air|\bbe[ -]?\d\d",
    "Jabiru": r"jabiru",
    "Sling": r"sling|airplane factory",
    "Bell": r"\bbell\b",
    "Van's RV": r"\bvan.?s\b|\brv[ -]?\d",
    "Bat Hawk": r"bat ?hawk",
    "Air Tractor": r"air ?tractor|\bat[ -]?[58]02",
    "Boeing": r"boeing",
    "Airbus": r"airbus",
}


def lookup(text, table, default):
    for label, pattern in table.items():
        if re.search(pattern, text, re.I):
            return label
    return default


def event_date(row):
    """Return (year, month, day); any part may be None."""
    text = row["date"].lower()
    year = re.search(r"\b(19|20)\d\d\b", text) or re.fullmatch(r"(19|20)\d\d", row["year"])
    month = next((i + 1 for i, m in enumerate(MONTHS) if m in text), None)
    day = re.match(r"\s*(\d{1,2})(?!\d)", text)
    return (int(year.group()) if year else None, month,
            int(day.group(1)) if day else None)


def report_type(row):
    text = f"{row['year']} {row['name']} {row['pdf_url']}".lower()
    if "prelim" in text:
        return "Preliminary"
    if "interim" in text:
        return "Interim"
    return "Final or unmarked"


df = pd.read_csv("sacaa_index.csv", dtype=str, encoding="utf-8-sig").fillna("")

parts = df.apply(event_date, axis=1)
df["event_year"] = pd.array([p[0] for p in parts], dtype="Int64")
df["event_month"] = pd.array([p[1] for p in parts], dtype="Int64")
df["event_date"] = pd.to_datetime(
    [f"{y}-{m:02d}-{d:02d}" if y and m and d else None for y, m, d in parts],
    errors="coerce")
df["report_type"] = df.apply(report_type, axis=1)
df["province"] = df["location"].apply(lambda t: lookup(t, PROVINCES, "Unknown"))
df["make"] = df["aircraft_type"].apply(lambda t: lookup(t, MAKES, "Other"))
df["registration"] = df["registration"].str.upper().str.strip(" .")

# Same aircraft on the same day = same event. Keep the most complete report type.
rank = {"Final or unmarked": 0, "Interim": 1, "Preliminary": 2}
df = df.sort_values("report_type", key=lambda s: s.map(rank), kind="stable")
specific = df["registration"].str.contains(r"-[A-Z]{3}") & df["event_date"].notna()
dupes = specific & df.duplicated(["registration", "event_date"])
print(f"Removed {dupes.sum()} repeat reports of the same event")
df = df[~dupes].sort_values("event_date", ascending=False)

df.to_csv("sacaa_clean.csv", index=False, encoding="utf-8-sig", date_format="%Y-%m-%d")
print(f"Saved {len(df)} rows")
print(f"No full date: {df['event_date'].isna().sum()}")
print(f"Unknown province: {(df['province'] == 'Unknown').mean():.0%}")
print(f"Other make: {(df['make'] == 'Other').mean():.0%}")
