import re, zipfile
from pathlib import Path
import pandas as pd

base = Path(__file__).resolve().parent
# Extract problem docx text
for p in sorted((base / '2').glob('*.docx')):
    print('DOCX:', p)
    with zipfile.ZipFile(p) as z:
        xml = z.read('word/document.xml')
    text = re.sub(r'<.*?>', ' ', xml.decode('utf-8', 'ignore'))
    text = re.sub(r'\s+', ' ', text).strip()
    print(text[:4000])
    print('\n---END DOCX TEXT---\n')

csv_path = base / 'data' / 'case-export-2023-2025.csv'
print('CSV:', csv_path)
df = pd.read_csv(csv_path)
print('shape:', df.shape)
print('columns:', list(df.columns))
print('\nDTYPES')
print(df.dtypes.to_string())
print('\nMISSING VALUES')
print(df.isna().sum().to_string())
print('\nDUPLICATE ROWS:', int(df.duplicated().sum()))
print('DUPLICATE CASE_ID:', int(df['case_id'].duplicated().sum()))
print('\nHEAD')
print(df.head(5).to_string(index=False))
print('\nUNIQUE COUNTS')
for c in df.columns:
    print(c, df[c].nunique(dropna=True))
