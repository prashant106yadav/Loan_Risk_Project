# Data Quality Audit Report

**Source Dataset:** `data/raw/loans_full_schema.csv` (10,000 rows, 55 columns)  
**Cleaned Output:** `data/processed/loans_cleaned.csv` (10,000 rows, 87 columns)  
**Pipeline Script:** [src/clean_and_engineer.py](../src/clean_and_engineer.py)

---

## 1. Executive Summary of Data Quality Checks

All 10,000 raw loan records were retained (`0` duplicate rows dropped), while domain anomalies in borrower income, debt-to-income (DTI), employment length, loan-to-income (LTI) leverage, and status standardization were detected, remediated, and tracked via explicit audit flags.

| Check Category | Raw Finding | Remediation Applied | Records Affected | Audit Flag Column |
|---|---|---|---:|---|
| **Duplicate Rows** | 0 exact duplicates | Verified uniqueness; assigned deterministic `loan_id` (`LC100001`–`LC110000`) | 0 | — |
| **Zero / Near-Zero Primary Income** | 23 rows with `annual_income = $0` and 1 row with `$1` (all `joint` applications) | Substituted `annual_income_joint` into `effective_income`; prevented infinite LTI/PTI ratios | **24** | `income_anomaly_flag`, `income_source = 'Joint Fallback'` |
| **Missing Debt-to-Income (`debt_to_income`)** | 24 `NaN` DTI rows (matching the 24 zero/near-zero joint apps) | Populated `effective_dti` from `debt_to_income_joint` (or grade median fallback) | **24** | `dti_imputed_flag` |
| **Extreme DTI Outliers (`> 50%`)** | Max raw DTI observed at `469.09%` | Preserved raw value, flagged extreme DTI (`>50%`), and created `effective_dti_capped` (`<=100%`) for scoring | **165** | `dti_outlier_flag` |
| **Missing Employment Length (`emp_length`)** | Missing `emp_length` values | Imputed `-1` sentinel in `emp_length_clean` and flagged missingness | **817** | `emp_length_missing_flag` |
| **Extreme / Invalid Loan Amounts** | Range `$1,000` – `$40,000` (0 domain-invalid or IQR outliers in raw; edge-case logic unit-tested for `<=0` and `>$40K`) | Verified `0` out-of-bounds records in raw; unit-tested negative & `$500K` inputs | **0** (in raw) | `extreme_loan_amount_flag`, `invalid_loan_amount_flag` |
| **High Leverage (`LTI > 60%`)** | Loans exceeding 60% of annual effective income | Flagged high-leverage borrowers for risk scoring & underwriting review | **428** | `lti_outlier_flag` |
| **Inconsistent Loan Status Codes** | All 10,000 raw rows matched canonical set; pipeline normalizes case/whitespace/typos | Unit-tested malformed inputs (`"  charged_off "`, `"DEFAULT"`, `"late 31-120"`, `"Mystery_Status"`) | **0** (in raw) | `status_anomaly_flag` |

---

## 2. Before vs. After Remediation Impact

| Metric | Before Cleaning (Raw) | After Cleaning (`loans_cleaned.csv`) |
|---|---:|---:|
| Minimum `annual_income` / `effective_income` | `$0.00` | `> $10.00` (all joint fallbacks valid) |
| Missing `debt_to_income` count | 24 | 0 (`effective_dti` 100% populated) |
| Infinite / Undefined LTI Ratios | 23 (`loan_amount / 0`) | 0 (100% finite `loan_to_income_ratio`) |
| Missing `emp_length` nulls | 817 | 0 (`-1` sentinel + flag) |
| Missing `emp_title` nulls | Present | 0 (`'Not Provided'`) |

---

## 3. Automated Edge-Case Verification

All key test cases are continuously verified by [tests/test_data_quality_and_pipeline.py](../tests/test_data_quality_and_pipeline.py):
- `test_missing_and_zero_income_handling`: Verifies joint fallback, grade-median imputation for `NaN` and negative incomes, and finite LTI ratios.
- `test_extreme_loan_amounts`: Verifies negative and `$500,000` loan amounts are flagged and safely bounded.
- `test_inconsistent_status_codes`: Verifies whitespace, underscore, case variations, and unknown statuses map cleanly with accurate `status_anomaly_flag` and `is_default` indicators.
