import json
import re
import zipfile
from pathlib import Path

import pandas as pd

base = Path(__file__).resolve().parent

# --- official text ---
for p in sorted((base / '2').glob('*.docx')):
    with zipfile.ZipFile(p) as z:
        xml = z.read('word/document.xml')
    text = re.sub(r'<.*?>', ' ', xml.decode('utf-8', 'ignore'))
    text = re.sub(r'\s+', ' ', text).strip()
    print('DOCX AVAILABLE:', p.name)
    print(text[:2000])
    print('\n---DOCX END---\n')

csv_path = base / 'data' / 'case-export-2023-2025.csv'
df = pd.read_csv(csv_path)
print('SHAPE', df.shape)
print('COLUMNS', list(df.columns))
print('\nDTYPES')
print(df.dtypes.to_string())
print('\nMISSING')
print(df.isna().sum().to_string())
print('\nDUPLICATE_ROWS', int(df.duplicated().sum()))
print('DUPLICATE_CASE_IDS', int(df['case_id'].duplicated().sum()))

# Raw counts by key fields.
print('\nSTATUS_COUNTS')
print(df['status'].value_counts(dropna=False).to_string())
print('\nPRIORITY_COUNTS')
print(df['priority'].value_counts(dropna=False).to_string())
print('\nCATEGORY_COUNTS_TOP20')
print(df['category'].value_counts(dropna=False).head(20).to_string())
print('\nDISTRICT_COUNTS')
print(df['district'].value_counts(dropna=False).to_string())
print('\nYEAR_COUNTS')
print(df['intake_date'].astype(str).str[:4].value_counts().sort_index().to_string())

# Date parsing issues.
parsed_intake = pd.to_datetime(df['intake_date'], errors='coerce')
parsed_closure = pd.to_datetime(df['closure_date'], errors='coerce')
print('\nINTAKE_INVALID_PARSE', int(parsed_intake.isna().sum()))
print('CLOSURE_INVALID_PARSE', int(parsed_closure.isna().sum()))
valid = parsed_intake.notna() & parsed_closure.notna()
print('CLOSURE_BEFORE_INTAKE', int((parsed_closure[valid] < parsed_intake[valid]).sum()))
print('STATUS_CLOSED_WITHOUT_CLOSURE', int(((df['status'] == 'Closed') & df['closure_date'].isna()).sum()))
print('STATUS_OPEN_WITH_CLOSURE', int(((df['status'] == 'Open') & df['closure_date'].notna()).sum()))

# Duplicate ID normalization variants.
normalized = df['case_id'].astype(str).str.lower().str.replace(r'[^a-z0-9]+', '', regex=True)
print('\nNORMALIZED_CASE_ID_UNIQUE', normalized.nunique())
print('CASE_ID_REPEAT_ROWS', int(normalized.duplicated().sum()))

# Date format categories.
intake_formats = []
for v in df['intake_date'].astype(str):
    if re.match(r'^\d{4}-\d{2}-\d{2}$', v):
        intake_formats.append('iso')
    elif re.match(r'^[A-Za-z]+ \d{1,2}, \d{4}$', v):
        intake_formats.append('month_day_year')
    else:
        intake_formats.append('other')
closure_formats = []
for v in df['closure_date'].astype(str):
    if v == 'nan':
        closure_formats.append('missing')
    elif re.match(r'^\d{4}-\d{2}-\d{2}$', v):
        closure_formats.append('iso')
    elif re.match(r'^[A-Za-z]+ \d{1,2}, \d{4}$', v):
        closure_formats.append('month_day_year')
    else:
        closure_formats.append('other')
print('\nINTAKE_FORMAT_COUNTS')
print(pd.Series(intake_formats).value_counts().to_string())
print('\nCLOSURE_FORMAT_COUNTS')
print(pd.Series(closure_formats).value_counts().to_string())

# Category normalization rough check.
cat_clean = df['category'].astype(str).str.strip().str.lower()
print('\nCATEGORY_NORMALIZED_TOP20')
print(cat_clean.value_counts().head(20).to_string())

# Explore closure duration for valid closed cases.
valid_closed = df.loc[(df['status'] == 'Closed') & parsed_intake.notna() & parsed_closure.notna()].copy()
valid_closed['days_to_close'] = (parsed_closure[valid_closed.index] - parsed_intake[valid_closed.index]).dt.days
print('\nVALID_CLOSED_CASES', len(valid_closed))
print('CLOSURE_DAYS_SUMMARY')
print(valid_closed['days_to_close'].describe().to_string())
print('\nCLOSURE_DAYS_BY_INTAKE_YEAR')
print(valid_closed.assign(year=parsed_intake[valid_closed.index].dt.year).groupby('year')['days_to_close'].agg(['count','median','mean','max']).to_string())

# Check if there are suspiciously large or negative durations.
print('\nNEGATIVE_DURATIONS', int((valid_closed['days_to_close'] < 0).sum()))
print('MAX_DAYS', int(valid_closed['days_to_close'].max()))
print('DAYS_ABOVE_365', int((valid_closed['days_to_close'] > 365).sum()))
print('TOP_10_LONGEST', valid_closed.nlargest(10, 'days_to_close')[['case_id','intake_date','closure_date','days_to_close','district','category','priority']].to_dict('records'))

# Save a compact summary JSON.
out = {
    'shape': {'rows': int(df.shape[0]), 'columns': int(df.shape[1])},
    'columns': list(df.columns),
    'dtypes': {k: str(v) for k, v in df.dtypes.items()},
    'missing': df.isna().sum().to_dict(),
    'duplicate_rows': int(df.duplicated().sum()),
    'duplicate_case_ids': int(df['case_id'].duplicated().sum()),
    'status_counts': df['status'].value_counts(dropna=False).to_dict(),
    'priority_counts': df['priority'].value_counts(dropna=False).to_dict(),
    'date_invalid_intake': int(parsed_intake.isna().sum()),
    'date_invalid_closure': int(parsed_closure.isna().sum()),
    'closure_before_intake': int((parsed_closure[valid] < parsed_intake[valid]).sum()),
    'normalized_case_id_unique': int(normalized.nunique()),
}
(base / 'problem2_summary.json').write_text(json.dumps(out, indent=2), encoding='utf-8')
print('\nSUMMARY_JSON_WRITTEN', base / 'problem2_summary.json')
