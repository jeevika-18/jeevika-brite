from pathlib import Path
import re

import nbformat as nbf
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

project_root = Path(r'd:\brite\brite-spark-problem-2')
project_root.mkdir(parents=True, exist_ok=True)
project_root.joinpath('analysis').mkdir(exist_ok=True)
project_root.joinpath('data').mkdir(exist_ok=True)

source_csv = project_root / 'data' / 'case-export-2023-2025.csv'
raw = pd.read_csv(source_csv)
nb_path = project_root / 'analysis' / 'problem2.ipynb'


def parse_date(value):
    if pd.isna(value):
        return pd.NaT
    s = str(value).strip()
    if s == '':
        return pd.NaT
    for fmt in ['%Y-%m-%d', '%m/%d/%Y', '%m-%d-%Y', '%B %d, %Y', '%b %d, %Y']:
        try:
            return pd.to_datetime(s, format=fmt)
        except Exception:
            pass
    try:
        return pd.to_datetime(s)
    except Exception:
        return pd.NaT

category_map = {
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

# Baseline metrics for notebook reporting
parsed_intake = raw['intake_date'].map(parse_date)
parsed_closure = raw['closure_date'].map(parse_date)
valid_dates = parsed_intake.notna() & parsed_closure.notna()
valid_closed = raw[(raw['status'] == 'Closed') & parsed_intake.notna() & parsed_closure.notna()].copy()
valid_closed['days_to_close'] = (parsed_closure[valid_closed.index] - parsed_intake[valid_closed.index]).dt.days
valid_closed = valid_closed[valid_closed['days_to_close'] >= 0].copy()

# Primary notebook structure
nb = nbf.v4.new_notebook()

cells = []

cells.append(nbf.v4.new_markdown_cell(r'''# Brite Spark Problem 2: Dirty Data, Real Decisions

This notebook uses the official workspace files as the source of truth and does not invent data or conclusions.

It covers:
- data quality assessment
- reproducible cleaning pipeline
- analysis dataset definition
- answers to the three official questions
- explicit documentation of any question the data cannot answer
'''))

cells.append(nbf.v4.new_code_cell(r'''from pathlib import Path
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

project_root = Path(r'd:/brite/brite-spark-problem-2')
csv_path = Path(r'd:/brite/2/data pack/case-export-2023-2025.csv')
supplementary_csv_path = project_root / 'data' / 'case-export-supplementary.csv'
raw = pd.read_csv(project_root / 'data' / 'case-export-2023-2025.csv')
supplementary_raw = pd.read_csv(supplementary_csv_path)
raw.head()
'''))

cells.append(nbf.v4.new_markdown_cell(r'''## 1. Source validation and dataset profile

This is the exact dataset in the workspace. The analysis uses the raw CSV as the source of truth and leaves it untouched.
'''))

cells.append(nbf.v4.new_code_cell(r'''print('shape:', raw.shape)
print('columns:', list(raw.columns))
print('\ndtypes:\n', raw.dtypes.to_string())
print('\nmissing values:\n', raw.isna().sum().to_string())
print('\nduplicate rows:', int(raw.duplicated().sum()))
print('duplicate case_id rows:', int(raw['case_id'].duplicated().sum()))
print('\nstatus counts:\n', raw['status'].value_counts(dropna=False).to_string())
print('\npriority counts:\n', raw['priority'].value_counts(dropna=False).to_string())
print('\ncategory top 20:\n', raw['category'].value_counts(dropna=False).head(20).to_string())
'''))

cells.append(nbf.v4.new_markdown_cell(r'''## 2. Detailed data quality assessment

The dataset shows multiple classes of data quality issues that matter for the official questions and the closure-time analysis.
'''))

cells.append(nbf.v4.new_code_cell(r'''import re

def parse_date(value):
    if pd.isna(value):
        return pd.NaT
    s = str(value).strip()
    if s == '':
        return pd.NaT
    for fmt in ['%Y-%m-%d', '%m/%d/%Y', '%m-%d-%Y', '%B %d, %Y', '%b %d, %Y']:
        try:
            return pd.to_datetime(s, format=fmt)
        except Exception:
            pass
    try:
        return pd.to_datetime(s)
    except Exception:
        return pd.NaT

parsed_intake = raw['intake_date'].map(parse_date)
parsed_closure = raw['closure_date'].map(parse_date)
print('intake invalid dates:', int(parsed_intake.isna().sum()))
print('closure invalid dates:', int(parsed_closure.isna().sum()))
print('intake missing dates:', int(raw['intake_date'].isna().sum()))
print('closure missing dates:', int(raw['closure_date'].isna().sum()))
print('intake unparseable non-missing dates:', int((raw['intake_date'].notna() & parsed_intake.isna()).sum()))
print('closure unparseable non-missing dates:', int((raw['closure_date'].notna() & parsed_closure.isna()).sum()))
valid_dates = parsed_intake.notna() & parsed_closure.notna()
print('closure before intake (impossible pairs):', int((parsed_closure[valid_dates] < parsed_intake[valid_dates]).sum()))
print('status = Closed but closure_date is missing:', int(((raw['status'] == 'Closed') & raw['closure_date'].isna()).sum()))
print('status = Open but closure_date is present:', int(((raw['status'] == 'Open') & raw['closure_date'].notna()).sum()))

intake_formats = []
for v in raw['intake_date'].astype(str):
    s = str(v).strip()
    if s in {'nan', ''}:
        intake_formats.append('missing')
    elif re.fullmatch(r'\d{4}-\d{2}-\d{2}', s):
        intake_formats.append('iso')
    elif re.fullmatch(r'\d{1,2}/\d{1,2}/\d{4}', s):
        intake_formats.append('slash')
    elif re.fullmatch(r'[A-Za-z]+ \d{1,2}, \d{4}', s):
        intake_formats.append('month_day_year')
    else:
        intake_formats.append('other')

closure_formats = []
for v in raw['closure_date'].astype(str):
    s = str(v).strip()
    if s in {'nan', ''}:
        closure_formats.append('missing')
    elif re.fullmatch(r'\d{4}-\d{2}-\d{2}', s):
        closure_formats.append('iso')
    elif re.fullmatch(r'\d{1,2}/\d{1,2}/\d{4}', s):
        closure_formats.append('slash')
    elif re.fullmatch(r'[A-Za-z]+ \d{1,2}, \d{4}', s):
        closure_formats.append('month_day_year')
    else:
        closure_formats.append('other')

print('\nintake format counts:\n', pd.Series(intake_formats).value_counts().to_string())
print('\nclosure format counts:\n', pd.Series(closure_formats).value_counts().to_string())

normalized_id = raw['case_id'].astype(str).str.lower().str.replace(r'[^a-z0-9]+', '', regex=True)
print('\nnormalized unique case_ids:', normalized_id.nunique())
print('normalized duplicate rows:', int(normalized_id.duplicated().sum()))
unique_categories = raw['category'].astype(str).str.strip().str.lower().value_counts()
print('\ncategory normalized counts (top 20):\n', unique_categories.head(20).to_string())
print('priority missing rows:', int(raw['priority'].isna().sum()))
print('priority values:\n', raw['priority'].value_counts(dropna=False).to_string())

print('\nSupplementary profile:')
print('shape:', supplementary_raw.shape)
print('columns:', list(supplementary_raw.columns))
print('dtypes:\n', supplementary_raw.dtypes.to_string())
print('missing values:\n', supplementary_raw.isna().sum().to_string())
print('exact duplicate rows:', int(supplementary_raw.duplicated().sum()))
print('duplicate references:', int(supplementary_raw['reference'].duplicated().sum()))
print('unique references:', int(supplementary_raw['reference'].nunique()))
print('extract dates:', supplementary_raw['extract_date'].value_counts(dropna=False).to_dict())
for column in ['opened', 'closed']:
    parsed = supplementary_raw[column].map(parse_date)
    print(column, 'missing:', int(supplementary_raw[column].isna().sum()), 'unparseable non-missing:', int((supplementary_raw[column].notna() & parsed.isna()).sum()), 'parseable:', int(parsed.notna().sum()))
'''))

cells.append(nbf.v4.new_markdown_cell(r'''### Data quality findings summary

The following code reports the actual counts for missing dates, unparseable non-missing dates, impossible date pairs, duplicates, and mixed-but-valid date formats. Mixed representations such as ISO, slash, and month-name dates are not called invalid when they parse successfully.
'''))

cells.append(nbf.v4.new_markdown_cell(r'''## Surprise Challenge: Supplementary Export Reconciliation

The supplementary export is loaded separately and the two raw files remain unchanged. `reference` maps to `case_id`; the match is validated against office/district, dates, category, priority, and worker. The supplementary export is the newer extract (14 January 2026), so it is preferred for substantive overlapping values. Original closure dates are retained only when the newer export is blank, and every disagreement is recorded.
'''))

cells.append(nbf.v4.new_code_cell(r'''def normalized_id(series):
    return series.astype(str).str.strip().str.lower().str.replace(r'[^a-z0-9]+', '', regex=True)

exact_duplicate_rows = raw.loc[raw.duplicated(keep='first'), ['case_id']].copy()
exact_duplicate_rows['reason'] = 'Exact duplicate original record'
original_dedup = raw.drop_duplicates().copy()
original_dedup['case_id_norm'] = normalized_id(original_dedup['case_id'])
supplementary = supplementary_raw.rename(columns={
    'reference': 'case_id', 'office': 'district', 'opened': 'intake_date',
    'closed': 'closure_date', 'case_type': 'category', 'band': 'priority',
    'worker': 'caseworker_id'
}).copy()
supplementary['case_id_norm'] = normalized_id(supplementary['case_id'])

# Duplicate IDs are collapsed only for matching after checking their canonical values.
original_dedup['_intake_key'] = original_dedup['intake_date'].map(parse_date)
original_dedup['_closure_key'] = original_dedup['closure_date'].map(parse_date)
original_dedup['_category_key'] = original_dedup['category'].astype(str).str.strip().str.lower()
match_fields = ['client_ref', 'district', '_intake_key', '_closure_key', 'status', '_category_key', 'priority', 'caseworker_id', 'contact_count']
duplicate_id_groups = original_dedup[original_dedup['case_id'].duplicated(False)].groupby('case_id')
duplicate_conflicts = []
for key, group in duplicate_id_groups:
    duplicate_conflicts.append({'case_id_norm': key, 'rows': len(group), 'distinct_canonical_records': group[match_fields].drop_duplicates().shape[0]})
duplicate_conflicts_df = pd.DataFrame(duplicate_conflicts)
canonical_fields = ['case_id'] + match_fields
original_for_match = original_dedup.drop_duplicates(subset=canonical_fields, keep='first').copy()

merged = original_for_match.merge(supplementary, on='case_id', how='outer', suffixes=('_orig', '_supp'), indicator=True)
overlap = merged[merged['_merge'] == 'both'].copy()
original_only = merged[merged['_merge'] == 'left_only'].copy()
supplementary_only = merged[merged['_merge'] == 'right_only'].copy()

reconciliation_log = []
comparison_fields = {
    'district': ('district_orig', 'district_supp'),
    'intake_date': ('_intake_key', 'intake_date_supp'),
    'closure_date': ('_closure_key', 'closure_date_supp'),
    'category': ('_category_key', 'category_supp'),
    'priority': ('priority_orig', 'priority_supp'),
    'caseworker_id': ('caseworker_id_orig', 'caseworker_id_supp'),
}
for _, row in overlap.iterrows():
    for field, (left, right) in comparison_fields.items():
        left_value = row[left]
        right_value = parse_date(row[right]) if field in {'intake_date', 'closure_date'} else row[right]
        if field == 'category' and pd.notna(right_value):
            right_value = str(right_value).strip().lower()
        equal = (pd.isna(left_value) and pd.isna(right_value)) or (pd.notna(left_value) and pd.notna(right_value) and left_value == right_value)
        if not equal:
            decision = 'supplementary'
            if field == 'closure_date' and pd.isna(right_value) and pd.notna(left_value):
                decision = 'original fallback (supplementary blank)'
            reconciliation_log.append({
                'case_id': row['case_id'], 'field': field,
                'original_value': left_value, 'supplementary_value': row[right],
                'decision': decision,
            })

reconciled = original_for_match[['case_id_norm', 'case_id', 'client_ref', 'district', 'intake_date', 'closure_date', 'status', 'category', 'priority', 'caseworker_id', 'contact_count']].copy()
for field in ['district', 'intake_date', 'category', 'priority', 'caseworker_id']:
    supp_values = supplementary.set_index('case_id')[field]
    reconciled[field] = reconciled['case_id'].map(supp_values).combine_first(reconciled[field])
closure_values = supplementary.set_index('case_id')['closure_date']
reconciled['closure_date'] = reconciled['case_id'].map(closure_values).combine_first(reconciled['closure_date'])
reconciled['source'] = 'original'
reconciled.loc[reconciled['case_id'].isin(overlap['case_id']), 'source'] = 'supplementary with logged fallbacks'

supp_only_rows = supplementary_only[['case_id', 'district_supp', 'intake_date_supp', 'closure_date_supp', 'category_supp', 'priority_supp', 'caseworker_id_supp']].copy()
supp_only_rows.columns = ['case_id', 'district', 'intake_date', 'closure_date', 'category', 'priority', 'caseworker_id']
supp_only_rows['client_ref'] = np.nan
supp_only_rows['status'] = np.where(supp_only_rows['closure_date'].notna(), 'Closed', 'Open')
supp_only_rows['contact_count'] = np.nan
supp_only_rows['case_id_norm'] = normalized_id(supp_only_rows['case_id'])
supp_only_rows['source'] = 'supplementary only'
reconciled = pd.concat([reconciled, supp_only_rows[reconciled.columns]], ignore_index=True)
reconciliation_df = pd.DataFrame(reconciliation_log)
reconciliation_df.to_csv(project_root / 'analysis' / 'reconciliation_audit.csv', index=False)
duplicate_conflicts_df.to_csv(project_root / 'analysis' / 'duplicate_id_audit.csv', index=False)
exact_duplicate_rows.to_csv(project_root / 'analysis' / 'exact_duplicate_audit.csv', index=False)
reconciled.to_csv(project_root / 'analysis' / 'reconciled_dataset.csv', index=False)

print('original rows:', len(raw), 'supplementary rows:', len(supplementary_raw))
print('exact duplicate original rows:', int(raw.duplicated().sum()))
print('duplicate original ID groups:', len(duplicate_conflicts_df), 'with canonical conflicts:', int((duplicate_conflicts_df['distinct_canonical_records'] > 1).sum()) if not duplicate_conflicts_df.empty else 0)
print('overlapping matched cases:', len(overlap))
print('original-only cases:', len(original_only))
print('supplementary-only cases:', len(supplementary_only))
print('conflicting field decisions:', len(reconciliation_log))
print('reconciled rows:', len(reconciled))
print('reconciliation audit rows saved:', len(reconciliation_df))
print('duplicate audit rows saved:', len(duplicate_conflicts_df), 'exact duplicate rows saved:', len(exact_duplicate_rows))
print('\nconflicts by field:\n', pd.DataFrame(reconciliation_log).groupby('field').size().to_string() if reconciliation_log else 'none')
print('\nreconciliation audit sample:\n', pd.DataFrame(reconciliation_log).head(15).to_string(index=False) if reconciliation_log else 'none')
'''))

cells.append(nbf.v4.new_markdown_cell(r'''## 3. Cleaning pipeline

The notebook keeps the raw CSV unchanged and applies a reproducible, transparent cleaning workflow to a working DataFrame.
'''))

cells.append(nbf.v4.new_code_cell(r'''category_map = {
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

cleaned = reconciled.copy()
cleaned['case_id_norm'] = normalized_id(cleaned['case_id'])
cleaned['intake_parsed'] = cleaned['intake_date'].map(parse_date)
cleaned['closure_parsed'] = cleaned['closure_date'].map(parse_date)
cleaned['category_std'] = cleaned['category'].map(lambda x: category_map.get(str(x).strip().lower(), str(x).strip().title()) if pd.notna(x) else np.nan)

cleaning_log = []
exact_dup_mask = cleaned.duplicated(subset=list(cleaned.columns), keep='first')
for idx in cleaned.index[exact_dup_mask]:
    cleaning_log.append({
        'case_id': cleaned.at[idx, 'case_id'],
        'action': 'drop',
        'reason': 'Exact duplicate record',
        'issue': 'duplicate case record',
    })
cleaned = cleaned.loc[~exact_dup_mask].copy()

for idx, row in cleaned.iterrows():
    if row['status'] == 'Closed' and pd.isna(row['closure_parsed']):
        cleaning_log.append({
            'case_id': row['case_id'],
            'action': 'flag',
            'reason': 'Closed status with missing closure_date',
            'issue': 'inconsistent status/closure metadata',
        })
    if pd.notna(row['intake_parsed']) and pd.notna(row['closure_parsed']) and row['closure_parsed'] < row['intake_parsed']:
        cleaning_log.append({
            'case_id': row['case_id'],
            'action': 'drop_from_duration_analysis',
            'reason': 'closure_date before intake_date',
            'issue': 'impossible dates',
        })

valid_closed = cleaned[(cleaned['status'] == 'Closed') & cleaned['intake_parsed'].notna() & cleaned['closure_parsed'].notna()].copy()
valid_closed['days_to_close'] = (valid_closed['closure_parsed'] - valid_closed['intake_parsed']).dt.days
valid_closed = valid_closed[valid_closed['days_to_close'] >= 0].copy()
print('exact duplicate rows dropped:', int(exact_dup_mask.sum()))
print('rows retained for valid closure-duration subset:', len(valid_closed))
print('cleaning log rows:', len(cleaning_log))
print(cleaning_log[:5])
'''))

cells.append(nbf.v4.new_code_cell(r'''cleaning_df = pd.DataFrame(cleaning_log, columns=['case_id', 'action', 'reason', 'issue'])
print(cleaning_df.head(10).to_string(index=False))
print('\ncounts by reason:\n', cleaning_df['reason'].value_counts().to_string())
'''))

cells.append(nbf.v4.new_markdown_cell(r'''## 4. Analysis dataset definition

The analytical dataset for closure-time work includes rows where the case is closed, both dates parse successfully, and the closure date is not earlier than the intake date. The notebook does not silently correct or drop invalid rows without logging them.
'''))

cells.append(nbf.v4.new_code_cell(r'''analysis_df = valid_closed.copy()
analysis_df['year'] = analysis_df['intake_parsed'].dt.year
print('analysis rows:', len(analysis_df))
print('analysis columns:', list(analysis_df.columns))
print('\nclosure duration summary:\n', analysis_df['days_to_close'].describe().to_string())
print('\nclosure duration by intake year:\n', analysis_df.groupby('year')['days_to_close'].agg(['count', 'median', 'mean', 'max']).to_string())
'''))

cells.append(nbf.v4.new_markdown_cell(r'''## 5. Question 1: Have case closure times increased between 2023 and 2025?

This uses valid closed cases only.
'''))

cells.append(nbf.v4.new_code_cell(r'''year_summary = analysis_df.groupby('year')['days_to_close'].agg(['count', 'median', 'mean']).reset_index()
year_summary['p90'] = analysis_df.groupby('year')['days_to_close'].quantile(0.9).reindex(year_summary['year']).to_numpy()
print(year_summary.to_string(index=False))

fig, ax = plt.subplots(figsize=(7, 4))
ax.plot(year_summary['year'], year_summary['median'], marker='o', linewidth=2)
ax.set_title('Median closure time by intake year')
ax.set_xlabel('Intake year')
ax.set_ylabel('Median days to close')
ax.grid(True, alpha=0.3)
plt.tight_layout()
plt.savefig(project_root / 'analysis' / 'q1_year_median.png', dpi=150)
plt.close(fig)
'''))

cells.append(nbf.v4.new_markdown_cell(r'''## 6. Question 2: If closure times changed, what is driving the change?

The dataset supports a descriptive comparison by district, category, and priority. It does not support a causal claim from these variables alone.
'''))

cells.append(nbf.v4.new_code_cell(r'''district_summary = analysis_df.groupby('district')['days_to_close'].agg(['count', 'median', 'mean']).sort_values('median')
category_summary = analysis_df.groupby('category_std')['days_to_close'].agg(['count', 'median', 'mean']).sort_values('median', ascending=False)
priority_summary = analysis_df.groupby('priority')['days_to_close'].agg(['count', 'median', 'mean']).sort_values('median', ascending=False)

print('district summary:\n', district_summary.to_string())
print('\ncategory summary:\n', category_summary.to_string())
print('\npriority summary:\n', priority_summary.to_string())

by_year_district = analysis_df.groupby(['year', 'district'])['days_to_close'].median().unstack()
print('\nmedian days by year and district:\n', by_year_district.to_string())

by_year_category = analysis_df.groupby(['year', 'category_std'])['days_to_close'].median().unstack()
print('\nmedian days by year and category:\n', by_year_category.to_string())

fig, axes = plt.subplots(1, 2, figsize=(12, 4))
by_year_district.plot(kind='line', ax=axes[0], marker='o')
axes[0].set_title('Median closure time by district and year')
axes[0].set_ylabel('Median days')
axes[0].legend(title='District')
by_year_category[['Standard', 'Complex', 'Expedited', 'Review', 'Appeal']].plot(kind='line', ax=axes[1], marker='o')
axes[1].set_title('Median closure time by category and year')
axes[1].set_ylabel('Median days')
axes[1].legend(title='Category')
plt.tight_layout()
plt.savefig(project_root / 'analysis' / 'q2_drivers.png', dpi=150)
plt.close(fig)
'''))

cells.append(nbf.v4.new_markdown_cell(r'''## 7. Question 3: Did the case triage process introduced during 2024 reduce closure times for high-priority cases?

This question is not answerable from this dataset. There is no triage variable, no treatment indicator, and no evidence regarding which cases received triage.
'''))

cells.append(nbf.v4.new_code_cell(r'''triage_columns = [c for c in list(raw.columns) + list(supplementary_raw.columns) if any(term in c.lower() for term in ['triage', 'treatment', 'process', 'intervention', 'exposure'])]
print('triage-related columns present:', triage_columns)
print('supplementary columns inspected:', list(supplementary_raw.columns))
'''))

cells.append(nbf.v4.new_markdown_cell(r'''## 8. Final conclusions

The notebook makes the dataset-specific conclusions below from the reconciled and cleaned analysis dataset. Q2 is descriptive, not causal. Q3 is assessed against both exports and is not answerable without a triage exposure or treatment indicator.

| Question | Conclusion | Confidence | Can data answer it? |
|---|---|---:|---|
| 1. Have closure times increased between 2023 and 2025? | See the reconciled medians printed below. | High | Yes |
| 2. What is driving the change? | See reconciled district, category, and priority comparisons above; these are descriptive only. | Moderate | Yes, descriptively only |
| 3. Did triage reduce closure times for high-priority cases? | Cannot be answered because neither export contains triage treatment, exposure, or process-start information. | High | No |
'''))

cells.append(nbf.v4.new_code_cell(r'''print('Q1 median 2023:', float(analysis_df[analysis_df['year'] == 2023]['days_to_close'].median()))
print('Q1 median 2024:', float(analysis_df[analysis_df['year'] == 2024]['days_to_close'].median()))
print('Q1 median 2025:', float(analysis_df[analysis_df['year'] == 2025]['days_to_close'].median()))
print('Q2 Weybridge median 2023 vs 2025:', float(analysis_df[(analysis_df['district'] == 'Weybridge') & (analysis_df['year'] == 2023)]['days_to_close'].median()), float(analysis_df[(analysis_df['district'] == 'Weybridge') & (analysis_df['year'] == 2025)]['days_to_close'].median()))
print('Q3 triage-related columns present:', triage_columns)
print('\nFinal reconciliation summary:')
print('matched / original-only / supplementary-only:', len(overlap), len(original_only), len(supplementary_only))
print('conflict decisions:', len(reconciliation_log))
print('Q1 reconciled medians:', year_summary[['year', 'median']].to_dict('records'))
print('Q3 answer: not answerable from either export; no triage treatment or exposure variable is present.')
'''))

cells.append(nbf.v4.new_markdown_cell(r'''## Final Reconciliation Summary

All official results below use the reconciled dataset after the existing cleaning pipeline. The summary values are calculated at execution time.
'''))

cells.append(nbf.v4.new_code_cell(r'''print('overlap:', len(overlap))
print('original-only:', len(original_only))
print('supplementary-only:', len(supplementary_only))
print('conflicting fields:', len(reconciliation_log))
print('duplicate/conflicting original ID groups:', len(duplicate_conflicts_df), int((duplicate_conflicts_df['distinct_canonical_records'] > 1).sum()) if not duplicate_conflicts_df.empty else 0)
print('final reconciled rows:', len(reconciled))
print('final analysis rows:', len(analysis_df))
print('Q1:', year_summary.to_dict('records'))
print('Q2 district medians:', district_summary['median'].to_dict())
print('Q2 category medians:', category_summary['median'].to_dict())
print('Q2 priority medians:', priority_summary['median'].to_dict())
print('Q3: NOT ANSWERABLE; neither export contains triage treatment, exposure, process-start, or intervention information.')
'''))

nb.cells = cells
nbf.write(nb, nb_path)
print(f'Notebook written to {nb_path}')
