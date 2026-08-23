# Decision log for Problem 2

## Purpose

This document records the analytical choices made when cleaning and analyzing the case export. The goal is to preserve transparency and to avoid silently changing the evidence.

## Source of truth

The analysis uses only the files in the workspace, especially the CSV export and the official questions in the problem pack.

## Key assumptions

- The raw CSV is the authoritative source and is not modified.
- `intake_date` and `closure_date` are the operational dates used for closure-time calculations.
- Cases are considered valid for closure-time analysis only when both dates parse successfully and the closure date is not earlier than the intake date.
- Case IDs are noisy and duplicate across punctuation/case differences; therefore, identity checks are performed with a normalized form while preserving the raw identifiers.
- Category values are highly inconsistent due to free-text entries; standardization is applied only when a defensible mapping can be made from the observed values in the dataset.

## Cleaning choices

### 1. Preserve raw data

The original CSV remains untouched. All changes are applied in notebook analysis code to a copied DataFrame.

### 2. Parse dates defensibly

Mixed date formats were identified in the raw export, including ISO `YYYY-MM-DD`, `MM/DD/YYYY`, and textual month-date-year variants. Dates were parsed using pandas with `errors='coerce'` so invalid values remain flagged rather than silently dropped. Where a closure date is before the intake date, the row is excluded from valid closure-duration calculations but retained in the audit log.

### 3. Standardize categories only when clearly equivalent

The category field contains a large number of free-text variants such as `Standard`, `standard`, `Std.`, `standard - no issues`, `Complex`, `complex case`, and `Expedited - urgent`. A standardization map was applied only for clear variants that obviously correspond to the same underlying category. Unmapped values were preserved as-is in the audit view and discussed as unresolved ambiguity.

### 4. Handle missing values without dropping silently

Missing values are recorded in the data quality assessment and retained in the cleaning log. Missing `priority` is not imputed because the raw data does not support a reliable replacement. Missing `closure_date` is expected for open cases, and those rows are not treated as invalid unless they affect the relevant question.

### 5. Document rows excluded from analysis

The analysis dataset excludes rows where:

- closure dates are invalid or missing when a valid duration is required
- closure date is earlier than intake date
- a row is a duplicate record under the same identity where the duplicate is not a meaningful distinct case

Each exclusion is recorded in the cleaning log with the reason.

## Records excluded

The notebook logs excluded records using the original row index and case identifier where practical. This is done to preserve traceability and prevent silent data loss.

## Handling impossible dates

Impossible dates are not corrected by assumption. Records with invalid parsed dates or closure dates earlier than intake are flagged and excluded only from duration-based calculations. They remain visible in the data-quality section so the challenge is transparent.

## Handling missing values

- `priority` is left as missing where no value is recorded.
- `closure_date` is kept as missing for open cases and not treated as a data error by itself.
- Invalid dates are retained in the audit trail and excluded only from certain analytical subsets.

## What was deliberately not done

- No fake data was invented.
- No raw records were silently dropped without logging.
- No causality claims were made from correlations.
- No triage effect was inferred without explicit evidence in the dataset.
- No unsupported improvement was assumed in the absence of a triage indicator.

## Limitations

The dataset is not a clean operational system export. It mixes date formats, has free-text categories, includes duplicate identities, and does not contain a clean record of triage start, exposure, or the triage treatment itself. Therefore, any answer that depends on triage effects or a causal explanation must be reported as limited or unanswerable.

## Surprise Challenge: Supplementary Export Reconciliation

### What the supplementary export contained

`case-export-supplementary.csv` contains 4,180 rows and eight fields: `reference`, `office`, `opened`, `closed`, `case_type`, `band`, `worker`, and `extract_date`. All rows have extract date 14 January 2026. It covers Calder Central, Weybridge, and Northgate, and contains no triage or process-treatment field.

### Matching and audit results

The cross-export matching key is the exact case identifier: supplementary `reference` to original `case_id`. This is supported by the shared `CC-YYYY-NNNNN` identifier pattern and exact matches on worker and priority where present. Date comparisons use parsed dates, so different representations such as `10/24/2023` and `2023-10-24` are not counted as substantive conflicts.

The executed notebook reports 3,425 overlapping rows after removing 28 exact duplicate original rows and collapsing only canonical duplicate rows. There are 11,606 original-only rows and 780 supplementary-only rows, yielding 15,811 reconciled rows. The original has 156 repeated exact-ID groups; 115 have more than one canonical record and are retained as duplicate/conflicting evidence rather than silently deleted. The audit contains 1,237 field-level conflict decisions: 845 category conflicts, 209 closure-date conflicts, and 183 district conflicts. Date-quality checks found no unparseable non-missing dates; the original has 796 missing closure dates, the supplementary has 345, and 573 original valid-date pairs are impossible because closure precedes intake.

### Source-of-truth rules

- The supplementary export is preferred for overlapping district, intake date, category, priority, and worker values because it is the later export and is explicitly a same-system overlap check.
- Supplementary dates are used in their supplied representation; the existing parser normalizes them for analysis.
- When supplementary `closed` is blank but the original closure date is present, the original closure date is retained as an explicit fallback and logged. There are 61 such overlap cases in the source comparison.
- Status and contact count remain from the original where available because the supplementary export does not provide those concepts. Supplementary-only status is derived only from whether `closed` is present; contact count remains missing.
- Supplementary-only rows are appended. No records are discarded solely because an ID repeats.

### What changed and what did not

The cleaning pipeline now runs after reconciliation, and both official graphs are regenerated from the reconciled valid-closure subset. The final valid analysis subset contains 14,479 rows; 478 impossible-date rows are logged by the post-reconciliation cleaning pipeline. The raw original and supplementary CSV files are read only and remain unchanged. No category, priority, status, contact count, or triage values were invented, and no causal driver was claimed.

### Updated answers

- **Q1:** Reconciled valid closed-case counts are 4,924, 5,227, and 4,328 for 2023, 2024, and 2025. Medians are 34, 37, and 39 days; means are 54.09, 48.22, and 49.29 days; p90 values are 91, 94, and 98 days. On the median measure, closure times increased from 2023 to 2025. The prior original-only calculation available in the project showed a 2025 median of 38 days, so reconciliation increased that endpoint to 39 days.
- **Q2:** The updated district, category, and priority tables provide descriptive comparisons. Weybridge, for example, changes from a 36-day median in 2023 to 66 days in 2025. These comparisons identify differences, not causes.
- **Q3:** Still not answerable. Neither export identifies triage treatment, exposure, process start, or a comparable untreated group for high-priority cases.

### Retrospective

If the second export had been expected, the project would have defined a cross-export schema contract and reconciliation audit from the start, retained stable source-row identifiers in a formal audit table, and avoided relying on hard-coded narrative summary values in the final conclusion.
