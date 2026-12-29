import re
from pathlib import Path
import pandas as pd
import pdfplumber

PDF_DIR = Path("sample_pdfs")
OUT_CSV = Path("sacaa_extracted_v6.csv")
SAMPLE_LIST = Path("sample_list.csv")

VALUE = r'(?:Nil|None|N/A|\d+(?:\s*\+\s*\d+)?|[-–—])'
CELL = r'(?:\d+|[-–—]|Nil|None|N/A)'


def get_text(path):
    parts = []
    with pdfplumber.open(path) as pdf:
        for page in pdf.pages:
            t = page.extract_text()
            if t:
                parts.append(t)
    return "\n".join(parts)


def strip_toc(text):
    return '\n'.join(l for l in text.split('\n') if '....' not in l)


def norm_val(v):
    if v is None:
        return None
    v = v.strip()
    if not v:
        return None
    if v.lower() in ('nil', 'none', 'n/a', 'na', '-', '–', '—'):
        return 0
    if '+' in v:
        try:
            return sum(int(p) for p in re.split(r'\s*\+\s*', v) if p.isdigit())
        except ValueError:
            return None
    if v.isdigit():
        return int(v)
    return None


def cell_val(c):
    c = c.strip().lower()
    if c in ('-', '–', '—', 'nil', 'none', 'n/a', ''):
        return 0
    return int(c)


def parse_header_table(text):
    injured = killed = None
    m = re.search(
        rf'(?:No\s*\.?|Number)\s*of\s*people\s*injured\s*[:]?\s*({VALUE})',
        text, re.I
    )
    if m:
        injured = norm_val(m.group(1))
    m = re.search(
        rf'(?:No\s*\.?|Number)\s*of\s*people\s*killed\s*[:]?\s*({VALUE})',
        text, re.I
    )
    if m:
        killed = norm_val(m.group(1))
    if killed is None and injured is not None:
        m = re.search(rf'({VALUE})\s+killed\b', text, re.I)
        if m:
            killed = norm_val(m.group(1))
    return injured, killed


def parse_new_format(text):
    m = re.search(
        rf'Injuries\s*[:]?\s*({VALUE})\s+Fatalities\s*[:]?\s*({VALUE})',
        text, re.I
    )
    if m:
        return norm_val(m.group(1)), norm_val(m.group(2))
    return None, None


def parse_ca12_41(text):
    injured = killed = None
    m = re.search(rf'\bInjuries\s*[:]\s*({VALUE})', text, re.I)
    if m:
        injured = norm_val(m.group(1))
    m = re.search(rf'\b(?:Fatalities|Killed)\s*[:]\s*({VALUE})', text, re.I)
    if m:
        killed = norm_val(m.group(1))
    return injured, killed


def parse_injuries_table(text):
    m = re.search(r'Injuries\s+to\s+Persons(.{0,3000})', text, re.S | re.I)
    if not m:
        return None, None
    sec = m.group(1)

    def row_sum(label):
        pat = rf'\b{label}\b\s*[:]?\s*({CELL})\s+({CELL})\s+({CELL})\s+({CELL})'
        mm = re.search(pat, sec, re.I)
        if not mm:
            return None
        return sum(cell_val(c) for c in mm.groups())

    fatal = row_sum(r'Fatal(?:ities)?(?:\s+injur(?:y|ies))?')
    serious = row_sum(r'Serious(?:\s+injur(?:y|ies))?')
    minor = row_sum(r'Minor(?:\s+injur(?:y|ies))?')

    killed = fatal
    injured = None
    if serious is not None or minor is not None:
        injured = (serious or 0) + (minor or 0)
    return injured, killed


def parse_narrative(text):
    injured = killed = None

    if re.search(
        r'\b(?:were|was)\s+not\s+injured\b'
        r'|\bno\s+(?:one|persons?|occupants?|people)?\s*(?:was|were)?\s*(?:seriously\s+)?injured\b'
        r'|\bno\s+injuries\b'
        r'|\bNone\s+of\s+the\s+occupants\s+sustained\s+injury\b',
        text, re.I
    ):
        injured = 0

    m = re.search(
        r'(\d+)\s+(?:persons?|occupants?|people|pilots?|passengers?)?\s*'
        r'(?:was|were)?\s*(?:seriously\s+)?injured',
        text, re.I
    )
    if m:
        injured = int(m.group(1))

    if re.search(
        r'\bsustained\s+fatal\s+injuries\b'
        r'|\bwas\s+killed\b|\bwere\s+killed\b|\bdied\b|\bfatal\s+injuries\b',
        text, re.I
    ):
        killed = 1
        if injured is None:
            injured = 0

    m = re.search(
        r'(\d+)\s+(?:persons?|occupants?|people)?\s*(?:was|were)?\s*'
        r'(?:killed|fatally\s+injured)',
        text, re.I
    )
    if m:
        killed = int(m.group(1))

    if killed is None and re.search(r'\bno\s+(?:fatalities|deaths)\b', text, re.I):
        killed = 0

    return injured, killed


def has_positive_fatality(text):
    if re.search(r'\bno\s+fatal(?:ities| injuries)?\b', text, re.I):
        return False
    patterns = [
        r'\b\d+\s+(?:persons?|occupants?|people)?\s*(?:was|were)?\s*(?:killed|died|fatally\s+injured)',
        r'\bsustained\s+fatal\s+injuries\b',
        r'\bfatal\s+injuries\b',
        r'\b\d+\s+fatalities\b',
        r'\bwas\s+killed\b', r'\bwere\s+killed\b',
    ]
    return any(re.search(p, text, re.I) for p in patterns)


def parse_injuries(text):
    t = strip_toc(text)

    injured, killed = parse_header_table(t)
    if injured is None or killed is None:
        i2, k2 = parse_new_format(t)
        injured = injured if injured is not None else i2
        killed = killed if killed is not None else k2
    if injured is None or killed is None:
        i3, k3 = parse_ca12_41(t)
        injured = injured if injured is not None else i3
        killed = killed if killed is not None else k3
    if injured is None or killed is None:
        i4, k4 = parse_injuries_table(t)
        injured = injured if injured is not None else i4
        killed = killed if killed is not None else k4
    if injured is None or killed is None:
        i5, k5 = parse_narrative(t)
        injured = injured if injured is not None else i5
        killed = killed if killed is not None else k5

    if killed is None and not has_positive_fatality(t):
        killed = 0

    return injured, killed


def parse_probable_cause(text):
    for pat in (
        r'3\.2\s+Probable\s+Cause[s]?\s*/?s?\s*\n',
        r'Probable\s+Cause[s]?\s*/?s?\s*\n',
        r'Probable\s+Cause[s]?\s*[:]\s*',
        r'PROBABLE\s+CAUSE[^:]*[:]\s*',
    ):
        m = re.search(pat, text, re.I)
        if m:
            rest = text[m.end():]
            stop = re.search(r'(?:Page\s+\d+\s+of|\n\s*\d+\.\d*\s+[A-Z]|APPENDIX|REFERENCES)', rest)
            cause = rest[:stop.start()] if stop else rest[:2000]
            cause = ' '.join(cause.split())
            if len(cause) > 20:
                return cause
    m = re.search(r'CONCLUSION\s*\n(.*?)(?:\n\s*\d+\.|\Z)', text, re.S | re.I)
    if m:
        paras = [p.strip() for p in m.group(1).split('\n\n') if p.strip()]
        if paras:
            return ' '.join(paras[-1].split())[:2000]
    return None


def detect_classification(text):
    head = text[:4000].lower()
    if 'serious incident' in head:
        return 'Serious Incident'
    if 'incident report' in head:
        return 'Incident'
    if 'accident report' in head:
        return 'Accident'
    if re.search(r'\baccident\b', head) and not re.search(r'\bincident\b', head):
        return 'Accident'
    if re.search(r'\bincident\b', head) and not re.search(r'\baccident\b', head):
        return 'Incident'
    return 'Unknown'


def detect_form(text):
    m = re.search(r'CA\s*12[-–]\s*\d+[a-z]?', text)
    if m:
        return m.group(0).replace(' ', '')
    return 'no form code'


def injury_debug(text):
    lines = []
    for kw in ('No. of people', 'Number of people', 'Injuries', 'Fatal', 'killed'):
        m = re.search(rf'.{{0,40}}{re.escape(kw)}.{{0,80}}', text, re.S | re.I)
        if m:
            lines.append(' '.join(m.group(0).split()))
    return ' || '.join(lines)[:500]


def extract_one(pdf_path):
    text = get_text(pdf_path)
    injured, killed = parse_injuries(text)
    cause = parse_probable_cause(text)

    has_injury_section = bool(re.search(r'\bInjur(?:y|ies)\b', strip_toc(text), re.I))
    has_any_people_word = bool(re.search(r'\b(?:killed|fatal|injured|casualt)', text, re.I))

    if injured is None and killed is None and not has_injury_section and not has_any_people_word:
        needs = 'not_in_report'
    elif injured is None or killed is None or cause is None:
        needs = 'yes'
    else:
        needs = ''

    return {
        'classification': detect_classification(text),
        'file': pdf_path.name,
        'form': detect_form(text),
        'injured': injured,
        'killed': killed,
        'probable_cause': cause,
        'needs_check': needs,
    }, injury_debug(text)


def main():
    sample = pd.read_csv(SAMPLE_LIST)
    rows, debug = [], {}
    for fname in sample['file']:
        p = PDF_DIR / fname
        if not p.exists():
            print(f"Missing {fname}")
            continue
        try:
            row, dbg = extract_one(p)
        except Exception as e:
            print(f"Error on {fname}: {e}")
            row = {'classification': 'error', 'file': fname, 'form': 'error',
                   'injured': None, 'killed': None, 'probable_cause': None,
                   'needs_check': 'yes'}
            dbg = f'ERROR: {e}'
        rows.append(row)
        debug[fname] = dbg

    df = pd.DataFrame(rows)
    df.to_csv(OUT_CSV, index=False)

    n_yes = (df['needs_check'] == 'yes').sum()
    n_none = (df['needs_check'] == 'not_in_report').sum()
    print(f"Extracted {len(df)} reports; {n_yes} need checking, {n_none} have no injury info")
    print(f"Saved {OUT_CSV}")
    if n_yes:
        print("\nStill flagged:")
        for _, r in df[df['needs_check'] == 'yes'].iterrows():
            print(f"  {r['file']}  injured={r['injured']}  killed={r['killed']}  "
                  f"cause={'ok' if r['probable_cause'] else 'MISSING'}")
            print(f"    debug: {debug.get(r['file'], '')[:300]}")
    if n_none:
        print("\nMarked not_in_report:")
        for _, r in df[df['needs_check'] == 'not_in_report'].iterrows():
            print(f"  {r['file']}  form={r['form']}")


if __name__ == '__main__':
    main()