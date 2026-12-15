# Demo Video Walkthrough Script (4 Minutes)

Use this scene-by-scene script when recording your portfolio demo video (OBS Studio, Loom, or PowerPoint Screen Recording).

---

## Scene 1: Business Problem & Architecture (0:00 – 0:45)
- **On Screen:** `README.md` + `docs/02_star_schema_diagram.md`
- **Talking Points:**
  - Introduce Project No. 6: **Loan Default Analysis and Risk Dashboard** in Banking & Finance.
  - Highlight the 10,000-loan Lending Club vintage (`\$163.62M` total volume, `1.11%` default rate, `\$1.82M` Exposure at Default).
  - Show the Star Schema (`FACT_LOANS` + 5 conformed dimensions).

## Scene 2: Python Cleaning, Feature Engineering & Edge-Case Tests (0:45 – 1:45)
- **On Screen:** Terminal running:
  ```powershell
  python src/clean_and_engineer.py
  python -m unittest discover -s tests -v
  ```
- **Talking Points:**
  - Explain the 24 joint-applicant `$0`/`$1` primary income records resolved via `annual_income_joint` fallback, 24 missing DTIs resolved, and 165 extreme DTI outliers (`>50%`) flagged.
  - Show the 5 automated unit tests validating missing income, extreme loan amounts, and inconsistent status codes.

## Scene 3: Oracle SQL & Cross-Tool Reconciliation (1:45 – 2:45)
- **On Screen:** `sql/oracle/01_ddl_star_schema.sql`, `sql/oracle/03_risk_band_queries.sql`, and terminal running `python src/reconcile_tools.py` + `reports/reconciliation_report.md`.
- **Talking Points:**
  - Show Oracle DDL constraints, SQL*Loader control files, window-function risk queries (`DENSE_RANK`, `ROLLUP`), and Power BI reporting views.
  - Show `reconciliation_report.md`: **28/28 segments PASS** with exact match (`10,000` loans, `111` defaults, `\$163,619,225.00` volume) across Raw CSV, Python, and SQL.

## Scene 4: Interactive Dashboard & 3 Drill-Downs (2:45 – 4:00)
- **On Screen:** Open `dashboard/loan_risk_dashboard.html` (and Power BI `.pbix` if built in Power BI Desktop).
- **Actions to Demonstrate Live:**
  1. Filter slicers (e.g., Term = `60` months or Income Band = `Low (<$40K)`).
  2. **Drill-Down 1:** Click Grade `D` -> inspect Sub-Grades `D1–D5` -> click `D4` to see Loan Purposes.
  3. **Drill-Down 2:** Click `RB4 - Critical Risk` -> inspect Income Bands -> inspect Homeownership.
  4. **Drill-Down 3:** Click `Jan-2018` -> inspect top states -> inspect Loan Status breakdown.
  5. Conclude with top 3 actionable risk insights from `reports/02_insights_summary.md`.
