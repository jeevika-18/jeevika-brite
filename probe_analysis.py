import re
from pathlib import Path
import pandas as pd

base = Path(__file__).resolve().parent
path = base / 'data' / 'case-export-2023-2025.csv'
df = pd.read_csv(path)

# 1) widen date parsing and cleaning rules

def parse_date_series(s):
    out = pd.Series(pd.NaT, index=s.index, dtype='datetime64[ns]')
    for idx, v in s.items():
        if pd.isna(v):
            continue
        val = str(v).strip()
        if val == '':
            continue
        # normalize weird value forms
        if re.fullmatch(r'\d{4}-\d{2}-\d{2}', val):
            out.loc[idx] = pd.to_datetime(val, errors='coerce')
        elif re.fullmatch(r'\d{1,2}/\d{1,2}/\d{4}', val):
            out.loc[idx] = pd.to_datetime(val, format='%m/%d/%Y', errors='coerce')
        elif re.fullmatch(r'\d{1,2}-\d{1,2}-\d{4}', val):
            out.loc[idx] = pd.to_datetime(val, format='%m-%d-%Y', errors='coerce')
        elif re.fullmatch(r'[A-Za-z]+ \d{1,2}, \d{4}', val):
            out.loc[idx] = pd.to_datetime(val, format='%B %d, %Y', errors='coerce')
        elif re.fullmatch(r'[A-Za-z]{3,9} \d{1,2}, \d{4}', val):
            out.loc[idx] = pd.to_datetime(val, format='%b %d, %Y', errors='coerce')
        else:
            out.loc[idx] = pd.to_datetime(val, errors='coerce')
    return out

# canonicalize categories
cat_map = {
    'standard': 'Standard',
    'standard - no issues': 'Standard',
    'standard case': 'Standard',
    'std.': 'Standard',
    'std': 'Standard',
    'normal': 'Standard',
    'routine': 'Standard',
    'simple': 'Standard',
    'complex': 'Complex',
    'complex case': 'Complex',
    'complex - multi agency': 'Complex',
    'complex (referred)': 'Complex',
    'cmplx': 'Complex',
    'complicated': 'Complex',
    'multi-agency': 'Complex',
    'expedited': 'Expedited',
    'exp': 'Expedited',
    'expedite': 'Expedited',
    'expedited - urgent': 'Expedited',
    'fast track': 'Expedited',
    'urgent': 'Expedited',
    'rush': 'Expedited',
    'annual review': 'Review',
    '12 month review': 'Review',
    'periodic review': 'Review',
    'review': 'Review',
    'rev': 'Review',
    'panel appeal': 'Appeal',
    'appeal': 'Appeal',
    'appeals': 'Appeal',
    'appeal - panel': 'Appeal',
    'app': 'Appeal',
}

def normalize_category(x):
    if pd.isna(x):
        return None
    s = str(x).strip().lower()
    return cat_map.get(s, s.title())

# priority canonicalization

def normalize_priority(x):
    if pd.isna(x):
        return None
    s = str(x).strip()
    if s.lower() in {'high', 'medium', 'low'}:
        return s.title()
    return s

# parse dates and normalize cols
work = df.copy()
work['intake_parsed'] = parse_date_series(work['intake_date'])
work['closure_parsed'] = parse_date_series(work['closure_date'])
work['category_std'] = work['category'].map(normalize_category)
work['priority_std'] = work['priority'].map(normalize_priority)

# valid closed cases
valid = work[(work['status'] == 'Closed') & work['intake_parsed'].notna() & work['closure_parsed'].notna()].copy()
valid['days_to_close'] = (valid['closure_parsed'] - valid['intake_parsed']).dt.days
valid = valid[valid['days_to_close'] >= 0].copy()

print('rows', len(df))
print('valid closed cases', len(valid))
print('year median days')
print(valid.assign(year=valid['intake_parsed'].dt.year).groupby('year')['days_to_close'].agg(['count','median','mean','min','max']).to_string())
print('\nby district median')
print(valid.groupby('district')['days_to_close'].agg(['count','median','mean']).to_string())
print('\nby category median')
print(valid.groupby('category_std')['days_to_close'].agg(['count','median','mean']).sort_values('median', ascending=False).head(12).to_string())
print('\nby priority median')
print(valid.groupby('priority_std')['days_to_close'].agg(['count','median','mean']).to_string())
print('\nby year x district median counts')
print(valid.assign(year=valid['intake_parsed'].dt.year).groupby(['year','district'])['days_to_close'].median().unstack().to_string())
print('\npriority values raw', work['priority'].value_counts(dropna=False).to_dict())
print('status counts', work['status'].value_counts(dropna=False).to_dict())
print('category mapped counts', valid['category_std'].value_counts().to_dict())

# compare 2023 vs 2025 median etc
by_year = valid.assign(year=valid['intake_parsed'].dt.year).groupby('year')['days_to_close'].agg(['median', 'mean', 'count'])
print('\nby_year summary\n', by_year.to_string())

# deduplicate normalized case IDs
normalized_ids = df['case_id'].astype(str).str.lower().str.replace(r'[^a-z0-9]+', '', regex=True)
print('\nnormalized duplicate entries', int(normalized_ids.duplicated().sum()))
print('normalized unique count', normalized_ids.nunique())

# date format counts
for col in ['intake_date','closure_date']:
    vals = work[col].astype(str)
    def fmt(x):
        s = str(x).strip()
        if s in {'nan',''}:
            return 'missing'
        if re.fullmatch(r'\d{4}-\d{2}-\d{2}', s):
            return 'iso'
        if re.fullmatch(r'\d{1,2}/\d{1,2}/\d{4}', s):
            return 'slash'
        if re.fullmatch(r'[A-Za-z]+ \d{1,2}, \d{4}', s):
            return 'month_day_year'
        if re.fullmatch(r'\d{1,2}-\d{1,2}-\d{4}', s):
            return 'dash'
        return 'other'
    print(col, pd.Series([fmt(v) for v in vals]).value_counts().to_dict())

# closure time for 2023 vs 2025 and maybe 2024
for y in [2023, 2024, 2025]:
    s = valid[valid['intake_parsed'].dt.year == y]['days_to_close']
    print('year', y, 'median', s.median(), 'mean', s.mean(), 'n', len(s), 'p90', s.quantile(0.9))
print('2023 median - 2025 median delta', by_year.loc[2025,'median'] - by_year.loc[2023,'median'])
