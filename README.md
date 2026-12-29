# South African Aviation Accident Analysis

I wanted to know what the South African Civil Aviation Authority's (SACAA) published reports show about when and why things go wrong. I chose this project to build my data skills on real, messy data about a field I want to work in.

## Key findings
In my sample of 50 reports (41 accidents, 7 incidents, 2 serious incidents):

- **Landing** was the most common flight phase (15 of 50), followed by en route (11).
- **Loss of control** was the most common problem group (10), followed by gear, structure or component failure (9) and directional control or runway excursion (8).
- The reports record 22 people injured and 21 killed.

These describe my sample only. They are not accident rates and do not show which phase or aircraft is most dangerous.

![Flight phase](charts/5_phase.png)
![Main problem](charts/6_problem.png)

## The wider dataset
The report listings gave me 3,014 records after I removed 81 repeats.

- Cessna (525), Piper (425) and Robinson (269) appear most often. 42% of records fall under "Other" make.
- Gauteng has the most records with a known province (722). Province is unknown for 36%.
- Monthly totals show little variation.

![Reports by year](charts/1_by_year.png)
![Reports by month](charts/2_by_month.png)
![Aircraft makes](charts/3_makes.png)
![Provinces](charts/4_provinces.png)

## Method: what I did, why and how

**1. Collecting the listings.** *Why:* I needed one dataset, but the reports are listed across web pages. *How:* I used Python with `requests` and `BeautifulSoup` to read the tables and save each report link to a CSV.

**2. Cleaning.** *Why:* dates and aircraft names were inconsistent, and some events appeared more than once. *How:* I used `pandas` to standardise dates, group aircraft makes, and remove reports sharing a registration and event date.

**3. Adding provinces.** *Why:* the listings give a location but no province field. *How:* I matched province and place names, then aerodrome names and codes from [OurAirports](https://ourairports.com/data/).

**4. Exploring.** *Why:* to see patterns and gaps before going deeper. *How:* I charted reports by year, month, make and province with `matplotlib`.

**5. Sampling.** *Why:* the listings do not give causes, and reading thousands of PDFs was not practical. *How:* I randomly chose 50 final or unmarked reports from 2000 to 2025, 10 from each of five periods, to cover different report layouts.

**6. Extracting.** *Why:* copying values by hand is slow and hard to repeat. *How:* I used `pdfplumber` and text patterns to pull out classification, injuries and probable cause, then corrected errors by checking reports.

**7. Labelling and grouping.** *Why:* causes are free text, so they cannot be counted directly. *How:* flight phase and main problem were labelled from each synopsis and cause, with AI assistance, then grouped into broader categories.

## Limitations
- Published reports may not include every occurrence. The sharp change in yearly counts around 2020 and 2021 has not been explained.
- The sample is small and gives each period equal weight, so it is not proportional to the full dataset.
- Not every extracted value or label has been checked by hand. Labels involve judgement.
- I have no data on flying hours or number of flights, so I cannot compare risk.

## Files
The scripts are in `scripts/`, the CSV files in `data/` and the images in `charts/`.

| Script | Purpose |
|---|---|
| `sacaa_scraper.py` | Collect report listings |
| `sacaa_clean.py` | Clean the listings |
| `sacaa_province.py` | Fill in provinces (needs `airports.csv` from OurAirports) |
| `sacaa_explore.py` | Charts 1 to 4 |
| `sacaa_sample.py` | Download the sample PDFs |
| `sacaa_extract_v6.py` | Extract data from the PDFs |
| `sacaa_analyse.py` | Apply corrections and create charts 5 and 6 |

`sacaa_labelled.csv` holds the labels and `sacaa_analysis.csv` the final sample data.

## Running it
I used AI assistance to write the code. To run it, install the libraries:

```
pip install requests beautifulsoup4 pandas matplotlib pdfplumber
```

Then run the scripts from inside the `data` folder, in the order listed above, like this:

```
cd data
python ../scripts/sacaa_scraper.py
```

New charts will be saved in `data/charts`. The SACAA website changes over time, so a new run may give different numbers.

## About me
I'm Thabiso, a data analyst.
