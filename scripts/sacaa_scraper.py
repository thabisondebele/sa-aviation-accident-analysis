import csv
import sys
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

BASE = "https://www.caa.co.za/industry-information/accidents-and-incidents/"
PAGES = [
    BASE,
    BASE + "accidents-and-incident-reports/",
    BASE + "accidents-and-incidents-archive/",
]
FIELDS = ["year", "date", "aircraft_type", "location", "name",
          "registration", "pdf_url", "source_page"]
# Page header (lowercase, no spaces) -> CSV column. "Occurence" is the site's spelling.
HEADERS = {
    "year": "year", "date": "date", "dateofoccurence": "date",
    "aircrafttype": "aircraft_type", "location": "location",
    "name": "name", "title": "name",
    "aircraftregistration": "registration", "file": "pdf_url",
}


def parse(html, page_url):
    """Return one dict per report row found in the page's tables."""
    rows = []
    for table in BeautifulSoup(html, "html.parser").find_all("table"):
        columns = None
        for tr in table.find_all("tr"):
            cells = tr.find_all(["th", "td"])
            texts = [c.get_text(" ", strip=True) for c in cells]
            keys = [HEADERS.get("".join(t.lower().split())) for t in texts]
            if "pdf_url" in keys and "registration" in keys:  # header row
                columns = keys
                continue
            if not columns:
                continue
            row = dict.fromkeys(FIELDS, "")
            for key, cell, text in zip(columns, cells, texts):
                if key == "pdf_url":
                    link = cell.find("a", href=True)
                    row[key] = urljoin(page_url, link["href"]) if link else ""
                elif key:
                    row[key] = text
            if row["pdf_url"]:
                row["source_page"] = page_url
                rows.append(row)
    return rows


def main():
    reports = {}
    for url in PAGES:
        try:
            resp = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=60)
            resp.raise_for_status()
        except requests.RequestException as err:
            print(f"FAILED {url}: {err}", file=sys.stderr)
            continue
        rows = parse(resp.text, url)
        print(f"{len(rows):5d} rows from {url}")
        for row in rows:
            old = reports.get(row["pdf_url"])
            # Keep whichever copy of a report has the most fields filled in
            if not old or sum(map(bool, row.values())) > sum(map(bool, old.values())):
                reports[row["pdf_url"]] = row

    if not reports:
        sys.exit("No reports found, so nothing was saved.")
    with open("sacaa_index.csv", "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(reports.values())
    print(f"Saved {len(reports)} reports to sacaa_index.csv")


if __name__ == "__main__":
    main()
