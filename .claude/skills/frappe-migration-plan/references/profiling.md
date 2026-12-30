# Profiling a source extract

Goal: know the data as it really is before you map it. Spend ten minutes here to
save hours of failed imports.

## Keep the sample safe

Real HR/payroll data is PII. Work on it in a gitignored dir (e.g.
`.employee_import/`), never commit it, never send it to an external service.
Treat a downloaded export as untrusted: put it in its own empty folder and pass
its path as an argument; don't run interpreters from inside that folder.

## Quick profile (pandas)

Run with isolation (`python -I`) so a stray file next to the data can't shadow a
module:

```python
import pandas as pd
df = pd.read_excel("/path/to/export.xlsx", dtype=str)   # read as text first
for col in df.columns:
    s = df[col]
    print(col,
          "| fill:", f"{s.notna().mean():.0%}",
          "| distinct:", s.nunique(),
          "| sample:", list(s.dropna().unique()[:3]))
```

Read as **text** first so you see the raw formats (a date stored as
`45231`, a currency as `"$1,200 "`), not pandas' guesses.

## What to look for

- **Fill rate** — which columns have blanks, and how many. Blanks drive the
  "missing value" rules.
- **Distinct values** — a "department" column with 40 spellings of 6
  departments needs a normalization map.
- **Format drift** — dates in two formats, numbers with/without thousands
  separators, emails with trailing spaces, mixed casing.
- **Junk rows** — header rows repeated mid-file, totals rows, merged-cell
  artifacts, fully blank rows.
- **Duplicates** on the intended natural key — decide which wins.
- **Encoding** — stray `Â`/mojibake means a wrong encoding on read.

## Output

A short profile table per column (type, fill, distinct, format, issues) that
goes into the plan doc's "profile summary". Flag every column you can't map
cleanly as an open question for the user rather than guessing a transform.
