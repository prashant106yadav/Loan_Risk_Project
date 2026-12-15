# Loan Default Analysis and Risk Dashboard — Comprehensive Project Documentation

**Project No.:** 6  
**Domain:** Banking and Finance  
**Core Stack:** Python (`pandas`, `numpy`, `matplotlib`, `seaborn`, `unittest`), Oracle SQL (Star Schema DDL, SQL\*Loader, Window Queries & Views), Power BI Desktop (`.pbix`, DAX, Power Query M)  
**Dataset:** Public Lending Club Vintage (`data/raw/loans_full_schema.csv`, `10,000` loans, `55` raw columns)  
**Repository:** `Loan_Risk_Project` (`https://github.com/Aayush3343/Loan_Risk_Project`)

---

## 1. Requirement Traceability Matrix (Project Specification Compliance)

| Specification Category | Required Scope | Implemented Solution & Evidence |
|---|---|---|
| **Core Python / Oracle SQL / Power BI Focus** | Python feature checks; SQL risk-band queries; Power BI default-rate visuals | Feature checks in [src/clean_and_engineer.py](../src/clean_and_engineer.py); Oracle risk-band queries in [sql/oracle/03_risk_band_queries.sql](../sql/oracle/03_risk_band_queries.sql); Power BI workbook in [powerbi/Loan_Risk_Dashboard.pbix](../powerbi/Loan_Risk_Dashboard.pbix) |
| **Data Source & Verification Approach** | Public loan dataset; reconcile default counts across tools | Public Lending Club dataset (`10,000` loans); cross-tool reconciliation via [src/reconcile_tools.py](../src/reconcile_tools.py) proving `100%` parity (`10,000` loans, `111` defaults, `\$163,619,225.00` volume, `\$1,822,734.25` EAD) across Raw CSV, Python, SQL, and Power BI |
| **Key Test Cases** | Missing income, extreme loan amounts, inconsistent status codes | Covered in [tests/test_data_quality_and_pipeline.py](../tests/test_data_quality_and_pipeline.py) (`5/5` tests passing) + remediated in raw data (`24` joint zero/near-zero primary incomes, `24` missing DTIs, `165` DTI `>50%`, `428` LTI `>60%`) |
| **Measurable Acceptance Criteria** | Default rate by grade, income band & purpose correct; risk bands defined & documented; at least 3 drill-downs | All `28` segments (`7` grades, `5` income bands, `12` purposes, `4` risk bands) reconciled in [reports/reconciliation_report.md](../reports/reconciliation_report.md); Risk Bands `RB1`–`RB4` documented; `3` multi-level drill-downs + drill-through built in Power BI & HTML dashboard |
| **Industry-Grade Deliverables** | Problem statement & KPIs; ER/star-schema; Python script & notebook; Oracle SQL (DDL, load, queries, views); Power BI `.pbix` with slicers & drill-downs; data-quality report; insights summary; README; GitHub repo; demo video script | All delivered inside `docs/`, `src/`, `notebooks/`, `tests/`, `sql/oracle/`, `powerbi/`, `dashboard/`, `reports/`, and `README.md` |

---

## 2. Problem Statement & KPI Definitions

### 2.1 Business Problem
Consumer credit portfolios face elevated credit losses when high-risk borrower profiles (lower credit grades, high debt-to-income ratios, high loan-to-income leverage, and riskier loan purposes) are evaluated without unified risk scoring or clean data ingestion. Specifically, raw Lending Club origination records contain joint applications with `$0` or `$1` primary income and missing primary DTI values, which distort affordability ratios (`loan_amount / annual_income`) unless handled systematically.

### 2.2 Standardized Default Definitions

| Classification | Canonical `loan_status` Values Included | Portfolio Count | Rate (%) |
|---|---|---:|---:|
| **Default / Non-Performing (`is_default`)** | `Charged Off`, `Late (31-120 days)`, `Late (16-30 days)` | 111 | **1.11%** |
| **Strict Default (`is_strict_default`)** | `Charged Off`, `Late (31-120 days)` | 73 | **0.73%** |
| **At-Risk Incl. Grace (`is_at_risk`)** | `Charged Off`, `Late (31-120 days)`, `Late (16-30 days)`, `In Grace Period` | 178 | **1.78%** |

### 2.3 Core KPI Formulas

| KPI | Definition / Formula | Verified Portfolio Value |
|---|---|---:|
| **Total Loans** | $\text{COUNT}(\text{loan\_id})$ | `10,000` |
| **Total Loan Volume** | $\sum \text{loan\_amount\_clean}$ | `\$163,619,225.00` |
| **Average Loan Amount** | $\text{AVERAGE}(\text{loan\_amount\_clean})$ | `\$16,361.92` |
| **Defaulted Loans** | $\sum \text{is\_default}$ | `111` |
| **Default Rate (%)** | $\frac{\sum \text{is\_default}}{\text{COUNT}(\text{loan\_id})} \times 100$ | `1.11%` |
| **Exposure at Default (EAD)** | $\sum (\text{balance} \times \text{is\_default})$ | `\$1,822,734.25` |
| **Weighted Avg Interest Rate (%)** | $\frac{\sum (\text{interest\_rate} \times \text{loan\_amount})}{\sum \text{loan\_amount}}$ | `12.63%` |
| **Average Effective DTI (%)** | $\text{AVERAGE}(\text{effective\_dti})$ | `19.30%` |

### 2.4 Income Bands & Composite Risk Band Policy (`RB1`–`RB4`)

**Income Bands (`effective_income`):**
- `Low (<$40K)`: `< $40,000`
- `Lower-Middle ($40K-$65K)`: `$40,000 – $64,999.99`
- `Upper-Middle ($65K-$100K)`: `$65,000 – $99,999.99`
- `High ($100K-$150K)`: `$100,000 – $149,999.99`
- `Affluent ($150K+)`: `>= $150,000`

**Composite Risk Score (`0–100`):** Combines Credit Grade Base (`A=10` to `G=92`), Interest Rate (max `15` pts), Capped DTI (max `12` pts), LTI Ratio (max `10` pts), Credit History (`delinq_2y`, `inquiries_last_12m`, `public_record_bankrupt`, max `15` pts), Term (`+4` for 60 months), and Verification (`+3` for Not Verified), clamped to `[0, 100]`.

| Risk Band Code | Name | Score Range | Typical Grades | Loans | Defaults | Default Rate | Policy Action |
|---|---|---:|---|---:|---:|---:|---|
| `RB1` | Low Risk | 0.00 – 29.99 | A – B | 2,227 | 8 | **0.36%** | Standard Auto-Approve / Prime Pricing |
| `RB2` | Moderate Risk | 30.00 – 49.99 | B – C | 3,376 | 27 | **0.80%** | Standard Underwriting / Income Check |
| `RB3` | High Risk | 50.00 – 69.99 | D – E | 2,685 | 35 | **1.30%** | Manual Review / Tighter DTI Cap |
| `RB4` | Critical Risk | 70.00 – 100.00 | E – G | 1,712 | 41 | **2.39%** | Senior Risk Sign-off / Collateral or Decline |

---

## 3. Star-Schema Architecture

The analytical data warehouse separates quantitative loan metrics (`FACT_LOANS`) from five conformed dimensions (`DIM_BORROWER`, `DIM_LOAN_PRODUCT`, `DIM_RISK_BAND`, `DIM_LOAN_STATUS`, `DIM_DATE`):

```mermaid
erDiagram
    DIM_BORROWER ||--o{ FACT_LOANS : "borrower_id (10,000)"
    DIM_LOAN_PRODUCT ||--o{ FACT_LOANS : "product_id (768)"
    DIM_RISK_BAND ||--o{ FACT_LOANS : "risk_band_id (4)"
    DIM_LOAN_STATUS ||--o{ FACT_LOANS : "status_id (6)"
    DIM_DATE ||--o{ FACT_LOANS : "date_key (3)"
```

---

## 4. Python Cleaning, Feature Engineering & Key Test Cases

Implemented in [src/clean_and_engineer.py](../src/clean_and_engineer.py) and demonstrated interactively in [notebooks/01_loan_default_eda_and_cleaning.ipynb](../notebooks/01_loan_default_eda_and_cleaning.ipynb):

### 4.1 Raw Data-Quality Findings (`loans_full_schema.csv`)
- **Zero / Near-Zero Primary Income (`24` rows):** `23` rows with `$0` and `1` row with `$1` primary `annual_income` were all `joint` applications. Resolved by falling back to `annual_income_joint` (`income_source = 'Joint Fallback'`, `income_anomaly_flag = 1`), eliminating division-by-zero in LTI/PTI calculations.
- **Missing DTI (`24` rows):** Populated from `debt_to_income_joint` (`dti_imputed_flag = 1`).
- **Extreme DTI Outliers (`165` rows `> 50%`):** Max raw DTI was `469.09%`. Raw values were preserved, flagged via `dti_outlier_flag`, and capped at `100%` (`effective_dti_capped`) for risk scoring.
- **Missing Employment Length (`817` rows):** Imputed with `-1` in `emp_length_clean` and tracked via `emp_length_missing_flag`.
- **High Leverage (`428` rows with `LTI > 60%`):** Flagged via `lti_outlier_flag`.

### 4.2 Automated Unit & Edge-Case Verification
Executed via `python -m unittest discover -s tests -v` (`5/5` tests passing in `0.188s`):
1. `test_missing_and_zero_income_handling`: Validates joint-income fallback, grade-median imputation for `NaN` and negative incomes, and finite LTI ratios.
2. `test_extreme_loan_amounts`: Validates detection and safe bounding of negative (`-$1,000`) and over-cap (`$500,000`) loan amounts.
3. `test_inconsistent_status_codes`: Validates canonical mapping and `status_anomaly_flag` for messy strings (`"  charged_off "`, `"DEFAULT"`, `"late 31-120"`, `"fully paid"`, `"Mystery_Status"`).
4. `test_income_band_and_risk_band_boundaries`: Validates exact threshold boundaries.
5. `test_processed_dataset_reconciliation_and_integrity`: Validates zero null foreign keys and strict monotonic default-rate growth across `RB1` → `RB4`.

---

## 5. Oracle SQL Implementation & Cross-Tool Reconciliation

- **DDL (`sql/oracle/01_ddl_star_schema.sql`):** Creates all 6 Oracle tables with primary keys, foreign keys, `CHECK` constraints, and analytical B-Tree indexes.
- **Load (`sql/oracle/02_load_data.sql` + `sql/oracle/sqlldr_control_files/*.ctl`):** Provides idempotent `MERGE` reference seeding, SQL\*Loader control files, and orphan-key verification queries.
- **Risk-Band Queries (`sql/oracle/03_risk_band_queries.sql`):** Implements portfolio summaries, default rates by grade/income/purpose/risk band, `GROUP BY ROLLUP (grade, income_band)`, `DENSE_RANK()`, and top-10 riskiest states (`HAVING COUNT(*) >= 50`).
- **Reporting Views (`sql/oracle/04_reporting_views.sql`):** Defines 6 views (`vw_portfolio_kpi_summary`, `vw_default_by_grade`, `vw_default_by_income_band`, `vw_default_by_purpose`, `vw_risk_band_performance`, `vw_drilldown_loan_detail`).

### Cross-Tool Reconciliation Summary (`28/28` Segments PASS)
Executed via `python src/reconcile_tools.py` (full matrix in [reports/reconciliation_report.md](../reports/reconciliation_report.md)):

| Segment Group | Segments Checked | Raw vs. Python vs. SQL Parity | Key Verified Highlights |
|---|---:|---|---|
| **Portfolio Totals** | 1 | **100% PASS** | `10,000` loans, `111` defaults (`1.11%`), `\$163,619,225.00` volume, `\$1,822,734.25` EAD |
| **Credit Grade (`A`–`G`)** | 7 | **100% PASS** | Grade `A`: `0.37%` (`9/2,459`) → Grade `D`: `2.14%` (`31/1,446`) → Grade `F`: `10.34%` (`6/58`) |
| **Income Band** | 5 | **100% PASS** | `Low (<$40K)`: `1.51%`, `Lower-Middle`: `0.80%`, `Upper-Middle`: `1.16%`, `High`: `0.98%`, `Affluent`: `1.48%` |
| **Loan Purpose** | 12 | **100% PASS** | `house`: `3.97%`, `moving`: `2.90%`, `medical`: `2.47%` vs. `credit_card`: `0.67%` |
| **Risk Band (`RB1`–`RB4`)** | 4 | **100% PASS** | `RB1`: `0.36%` → `RB2`: `0.80%` → `RB3`: `1.30%` → `RB4`: `2.39%` (**6.6x** risk lift) |

---

## 6. Power BI Dashboard & Interactive Visualizations

Implemented in [powerbi/Loan_Risk_Dashboard.pbix](../powerbi/Loan_Risk_Dashboard.pbix) (plus offline interactive web version in [dashboard/loan_risk_dashboard.html](../dashboard/loan_risk_dashboard.html)):

- **Page 1 — `Executive Overview`:**
  - **6 KPI Cards:** `Total Loans (10K)`, `Default Rate % (1.11%)`, `Defaulted Loans (111)`, `Total Loan Volume (\$163.62M)`, `Exposure at Default (\$1.82M)`, `Weighted Avg Interest Rate % (12.63%)`.
  - **5 Slicers:** `grade`, `income_band`, `loan_purpose_clean`, `risk_band_name`, `term`.
  - **Drill-Down 1:** `grade` → `sub_grade` → `loan_purpose_clean` (Line & Clustered Column Chart).
  - **Drill-Down 2:** `risk_band_name` → `income_band` → `homeownership` (Clustered Bar Chart).
- **Page 2 — `Risk Matrix & Trends`:**
  - **Drill-Down 3:** `issue_month` (`Year → Quarter → Month`) → `state` → `loan_status_clean`.
  - **Heatmap Matrix:** `grade × income_band` default-rate matrix (Green–Yellow–Red conditional scale).
  - **Loan Purpose Breakdown:** Ranked bar chart by default rate.
- **Page 3 — `Loan Detail` (Drill-Through):**
  - Configured with `grade` and `risk_band_name` drill-through filters, a `Back` navigation button, and loan-level underwriting table (`loan_id`, `sub_grade`, `loan_purpose_clean`, `income_band`, `risk_score`, `loan_status_clean`, `exposure_at_default`, `loan_amount`, `effective_dti`).

### 6.1 Power BI Dashboard Screenshots

![Power BI Page 1 — Executive Overview](../reports/figures/pbi_01_executive_overview.png)

![Power BI Page 2 — Risk Matrix & Trends](../reports/figures/pbi_02_risk_matrix_and_trends.png)

![Power BI Page 3 — Loan Detail](../reports/figures/pbi_03_loan_detail.jpg)

---

## 7. Key Analytical Insights & Recommendations

1. **Grades `C` and `D` Drive `57.7%` of Total Defaults (`64` of `111`):** While Grade `F` has the highest rate (`10.34%`), mid-tier Grades `C` and `D` carry the largest absolute default volume and require disciplined pricing and DTI screening.
2. **Risk Bands `RB3` + `RB4` Isolate `68.5%` of All Defaults (`76` of `111`):** Concentrating manual underwriting and income verification on `RB3`–`RB4` (`43.97%` of loans) targets over two-thirds of credit losses.
3. **Purpose & Leverage Targeting:** `house` (`3.97%`), `moving` (`2.90%`), and `medical` (`2.47%`) loans exhibit more than double the portfolio default rate and warrant stricter LTI (`<= 40%`) checks.
4. **Origination Data Controls:** Enforcing non-zero joint-income validation at loan application prevents missing-income distortions in downstream risk models.
