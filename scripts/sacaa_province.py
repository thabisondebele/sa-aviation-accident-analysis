import re

import pandas as pd

REGIONS = {"ZA-GT": "Gauteng", "ZA-WC": "Western Cape", "ZA-EC": "Eastern Cape",
           "ZA-NL": "KwaZulu-Natal", "ZA-FS": "Free State", "ZA-MP": "Mpumalanga",
           "ZA-LP": "Limpopo", "ZA-NW": "North West", "ZA-NC": "Northern Cape"}
TYPE = r"(?:airport|airfield|aerodrome|airstrip|aeropark|air ?strip|aero estate|heliport|helipad)"

reports = pd.read_csv("sacaa_clean.csv", encoding="utf-8-sig")
airports = pd.read_csv("airports.csv", dtype=str).fillna("")
airports = airports[(airports["iso_country"] == "ZA") & airports["iso_region"].isin(REGIONS)]

codes, names = {}, {}
for a in airports.to_dict("records"):
    province = REGIONS[a["iso_region"]]
    for code in (a["ident"], a["icao_code"], a["gps_code"]):
        if re.fullmatch(r"FA[A-Z]{2}", code):
            codes[code] = province
    core = re.sub(rf"\b{TYPE}\b|\binternational\b|\(.*?\)", "", a["name"], flags=re.I)
    core = " ".join(core.split()).lower()
    if len(core) >= 4:
        names.setdefault(core, set()).add(province)

# Skip names that exist in more than one province
patterns = [(re.compile(rf"\b{re.escape(n)}\s+(?:international\s+)?{TYPE}\b", re.I), p.pop())
            for n, p in names.items() if len(p) == 1]


def match(location):
    location = str(location)
    found = {codes[c] for c in re.findall(r"\bFA[A-Z]{2}\b", location) if c in codes}
    found |= {province for pattern, province in patterns if pattern.search(location)}
    return found.pop() if len(found) == 1 else "Unknown"


unknown = reports["province"] == "Unknown"
reports["province_source"] = "location text"
reports.loc[unknown, "province"] = reports.loc[unknown, "location"].apply(match)
matched = unknown & (reports["province"] != "Unknown")
reports.loc[matched, "province_source"] = "aerodrome match"
reports.loc[reports["province"] == "Unknown", "province_source"] = ""

reports.to_csv("sacaa_final.csv", index=False, encoding="utf-8-sig")
print(f"Matched {matched.sum()} more rows")
print(f"Unknown province: {(reports['province'] == 'Unknown').mean():.0%}")
print(reports["province"].value_counts().to_string())
print(reports.loc[matched, ["location", "province"]].sample(min(12, matched.sum()), random_state=1).to_string())
