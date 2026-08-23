# Brite Spark Problem 2 — Dirty Data, Real Decisions

This project analyzes the case-export dataset for Problem 2, following the official brief in the workspace. The goal is to assess data quality, clean the export in a reproducible way, and answer the three official questions while being explicit about what the data cannot support.

## Project purpose

The dataset is a messy case management export from 2023–2025. It contains duplicate identities, mixed date formats, inconsistent categories, missing priority values, and contradictory status/closure rows. The analysis therefore includes both:

- a formal data quality assessment
- an answer to each official question, with confidence levels and noted limitations

## Requirements

- Python 3.10+
- pandas
- numpy
- matplotlib
- jupyter

## Installation

From a clean environment:

```bash
python -m pip install pandas numpy matplotlib jupyter nbformat ipykernel
```

## Expected file structure

```text
brite-spark-problem-2/
├── data/
│   └── case-export-2023-2025.csv
├── analysis/
│   └── problem2.ipynb
├── README.md
├── DECISIONS.md
├── AI-USAGE.md
└── .ipynb_checkpoints/
```

## How to run the notebook

From the project root:

```bash
jupyter notebook analysis/problem2.ipynb
```

Or execute it non-interactively:

```bash
jupyter nbconvert --to notebook --execute --inplace analysis/problem2.ipynb
```

## How to reproduce the analysis

1. Confirm that the raw source file is in the workspace.
2. Copy or reference the CSV in the project `data/` folder.
3. Open the notebook in `analysis/problem2.ipynb`.
4. Run all cells in order.
5. Review the data-quality section, cleaning log, and final conclusions.

The notebook is designed to preserve the original raw data and to create a separate cleaned analysis dataset for the question answering work.

## Source of truth

This project uses only the files already available in the workspace as the evidence base, especially:

- `2 - Dirty Data, Real Decisions.docx`
- `questions.md`
- `README.md`
- `case-export-2023-2025.csv`

No values were invented. Every result is produced from the actual dataset.
