# Problem Statement & KPI Definitions

## 1. Business Context & Problem Statement

Consumer lending portfolios depend on accurate early identification of borrower segments with elevated delinquency and default risk. When underwriting grades, borrower income tiers, debt-to-income ratios, and loan purposes are analyzed only in isolation—or when raw data quality issues such as joint-applicant zero primary income and inconsistent status codes go unchecked—credit risk teams underprice high-risk segments and misallocate collections resources.

**Objective:** Build an end-to-end, reconciled credit risk analytics pipeline across **Python**, **Oracle SQL**, and **Power BI** using a 10,000-loan public Lending Club vintage (`Q1 2018`) to:
1. Audit and remediate raw borrower/loan data-quality anomalies.
2. Engineer transparent, deterministic **Credit Risk Bands (`RB1`–`RB4`)**.
3. Reconcile loan counts, default counts, default rates, and **Exposure at Default (EAD)** across Raw CSV, Python, SQL, and BI views with zero discrepancy.
4. Deliver an executive dashboard supporting multi-slicer filtering and at least three multi-level drill-downs.

---

## 2. Core Stakeholders & Decision Questions

- **Chief Risk Officer / Credit Policy:** Which credit grades (`A`–`G`) and composite risk bands (`RB1`–`RB4`) drive the highest default concentration?
- **Underwriting Team:** How do borrower income bands, verified income status, DTI, and loan-to-income (LTI) ratios interact with credit grades?
- **Portfolio & Collections:** Which loan purposes and geographic markets exhibit elevated default rates and Exposure at Default (EAD)?

---

## 3. Standardized Default & Risk Status Definitions

Because Q1 2018 originations are an active vintage, observed non-performing statuses include both charged-off accounts and active late delinquencies:

| Status Definition | Included Canonical `loan_status` Values | Portfolio Count | Portfolio Rate | Usage |
|---|---|---:|---:|---|
| **Default / Non-Performing (`is_default`)** | `Charged Off`, `Late (31-120 days)`, `Late (16-30 days)` | 111 | **1.11%** | Primary default KPI across Python, SQL, and BI |
| **Strict Default (`is_strict_default`)** | `Charged Off`, `Late (31-120 days)` | 73 | **0.73%** | Severe 31+ DPD / Charge-off benchmark |
| **At-Risk Incl. Grace (`is_at_risk`)** | `Charged Off`, `Late (31-120 days)`, `Late (16-30 days)`, `In Grace Period` | 178 | **1.78%** | Early-warning collections watchlist |

---

## 4. Formal KPI Definitions & Formulas

| KPI Name | Formula | Business Interpretation |
|---|---|---|
| **Total Loans** | $\text{COUNT}(\text{loan\_id})$ | Total originated loan accounts in scope |
| **Total Loan Volume (USD)** | $\sum \text{loan\_amount\_clean}$ | Total originated principal committed |
| **Defaulted Loans** | $\sum \text{is\_default}$ | Count of non-performing loans (`Charged Off` + `Late`) |
| **Default Rate (%)** | $\frac{\sum \text{is\_default}}{\text{COUNT}(\text{loan\_id})} \times 100$ | Share of loans entering default/delinquency |
| **Strict Default Rate (%)** | $\frac{\sum \text{is\_strict\_default}}{\text{COUNT}(\text{loan\_id})} \times 100$ | Share of loans 31+ days past due or charged off |
| **Exposure at Default (EAD, USD)** | $\sum (\text{balance} \times \text{is\_default})$ | Remaining unpaid principal on defaulted loans |
| **Weighted Avg Interest Rate (%)** | $\frac{\sum (\text{interest\_rate} \times \text{loan\_amount})}{\sum \text{loan\_amount}}$ | Principal-weighted portfolio yield |
| **Loan-to-Income Ratio (LTI)** | $\frac{\text{loan\_amount\_clean}}{\text{effective\_income}}$ | Leverage burden relative to borrower income |
| **Payment-to-Income Ratio (PTI)** | $\frac{\text{installment} \times 12}{\text{effective\_income}}$ | Annual debt service burden on this loan |

---

## 5. Income Band & Composite Risk Band Definitions

### A. Borrower Income Bands (`effective_income`)
1. **Low (<$40K):** `effective_income < 40,000`
2. **Lower-Middle ($40K-$65K):** `40,000 <= effective_income < 65,000`
3. **Upper-Middle ($65K-$100K):** `65,000 <= effective_income < 100,000`
4. **High ($100K-$150K):** `100,000 <= effective_income < 150,000`
5. **Affluent ($150K+):** `effective_income >= 150,000`

### B. Composite Credit Risk Score (`0–100`)
$$\text{Risk Score} = \text{clip}\Big(\text{GradeBase} + \text{RatePts} + \text{DTIPts} + \text{LTIPts} + \text{CreditHistPts} + \text{TermPts} + \text{VerifPts},\; 0,\; 100\Big)$$

Where:
- **Grade Base:** `A=10, B=22, C=36, D=52, E=68, F=82, G=92`
- **Interest Rate Points (max 15):** $\min((\text{interest\_rate} / 35) \times 15,\; 15)$
- **DTI Points (max 12):** $\min((\text{effective\_dti\_capped} / 50) \times 12,\; 12)$
- **LTI Points (max 10):** $\min((\text{loan\_to\_income\_ratio} / 0.60) \times 10,\; 10)$
- **Credit History Points (max 15):** $\min(\text{delinq\_2y} \times 3 + \text{inquiries\_last\_12m} \times 1 + \text{public\_record\_bankrupt} \times 5,\; 15)$
- **Term Adjustment:** `+4` for `60`-month loans, `0` for `36`-month loans
- **Verification Adjustment:** `+3` if `verified_income = 'Not Verified'`

### C. Risk Band Policy Matrix

| Risk Band Code | Risk Band Name | Score Range | Typical Grades | Policy Action |
|---|---|---:|---|---|
| `RB1` | Low Risk | 0.00 – 29.99 | A – B | Standard Auto-Approve / Prime Pricing |
| `RB2` | Moderate Risk | 30.00 – 49.99 | B – C | Standard Underwriting / Income Check |
| `RB3` | High Risk | 50.00 – 69.99 | D – E | Manual Review / Tighter DTI Cap |
| `RB4` | Critical Risk | 70.00 – 100.00 | E – G | Senior Risk Sign-off / Collateral or Decline |
