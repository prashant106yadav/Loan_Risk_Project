# Credit Risk & Loan Default Insights Summary

**Portfolio Scope:** 10,000 Lending Club Loans (`Jan-2018` – `Mar-2018`) | **Total Volume:** \$163,619,225.00  
**Overall Default Rate (`Charged Off` + `Late`):** **1.11%** (`111` loans) | **Strict Default Rate (31+ DPD / Charge-off):** **0.73%** (`73` loans) | **Exposure at Default (EAD):** **\$1,822,734.25**

---

## 1. Key Executive Insights

### Insight 1: Default Risk Escalates Nearly 28x from Grade A to Grade F
Credit grade is the strongest single monotonic predictor of default in this vintage:
- **Grade A** (`2,459` loans) experiences just **0.37%** default (`9` defaults).
- **Grade B** (`3,037` loans) doubles to **0.72%** (`22` defaults).
- **Grade C** (`2,653` loans) reaches **1.24%** (`33` defaults) and **Grade D** (`1,446` loans) rises to **2.14%** (`31` defaults).
- **Grade F** (`58` loans) peaks at **10.34%** (`6` defaults), while **Grade G** (`12` loans) stands at **8.33%** (`1` default).
- **Volume Concentration:** Grades **C and D** together account for **64 of the 111 defaulted loans (57.7%)**, making mid-tier underwriting discipline critical for total loss containment.

![Loan Volume & Default Rate by Credit Grade](figures/01_default_rate_by_grade.png)

---

### Insight 2: Composite Risk Bands (`RB1`–`RB4`) Isolate 68.5% of Defaults in 44.0% of Loans
Our 0–100 composite risk score combines credit grade, interest rate, capped DTI, LTI ratio, delinquency/inquiry history, term, and income verification into four actionable bands:
- **RB1 – Low Risk (`2,227` loans, 22.3%):** **0.36%** default rate (`8` defaults)
- **RB2 – Moderate Risk (`3,376` loans, 33.8%):** **0.80%** default rate (`27` defaults)
- **RB3 – High Risk (`2,685` loans, 26.9%):** **1.30%** default rate (`35` defaults)
- **RB4 – Critical Risk (`1,712` loans, 17.1%):** **2.39%** default rate (`41` defaults)
- **Risk Lift:** Moving from `RB1` (`0.36%`) to `RB4` (`2.39%`) produces a **6.6x increase in default rate**. Together, **RB3 and RB4** capture **76 of 111 defaults (68.5%)** while representing **43.97% of originated loans**.

![Risk Band Performance & Concentration](figures/02_risk_band_performance.png)

---

### Insight 3: Purpose-Level Risk Diverges Sharply Between Housing/Medical and Card Consolidation
- **Highest-Risk Purposes:** `house` (**3.97%**, `6/151`), `moving` (**2.90%**, `2/69`), and `medical` (**2.47%**, `4/162`) show more than double the portfolio average default rate (`1.11%`).
- **Lowest-Risk Major Category:** `credit_card` (`2,249` loans) posts a **0.67%** default rate (`15` defaults), outperforming `debt_consolidation` (`5,144` loans, **1.03%** default rate, `53` defaults).

---

### Insight 4: Income Band Relationship is Non-Linear (Low & Affluent Tiers Both Warrant Scrutiny)
- **Low Income (`<$40K`, `1,723` loans):** Highest default rate at **1.51%** (`26` defaults) due to tighter debt-service cushion.
- **Lower-Middle (`$40K–$65K`, `3,010` loans):** Lowest default rate at **0.80%** (`24` defaults).
- **Upper-Middle (`$65K–$100K`, `2,933` loans):** **1.16%** (`34` defaults).
- **High (`$100K–$150K`, `1,523` loans):** **0.98%** (`15` defaults).
- **Affluent (`$150K+`, `811` loans):** **1.48%** (`12` defaults), showing that high gross income alone does not eliminate default when combined with larger loan tickets and higher-risk grades.

![Default Rate by Income Band and Loan Purpose](figures/03_default_by_income_and_purpose.png)

![Grade x Income Band Default Rate Heatmap](figures/04_grade_income_heatmap.png)

![DTI and LTI Distribution by Default Status](figures/05_dti_lti_risk_distribution.png)

---

## 2. Power BI Dashboard Visuals (`Loan_Risk_Dashboard.pbix`)

![Power BI Executive Overview](figures/pbi_01_executive_overview.png)

![Power BI Risk Matrix & Trends](figures/pbi_02_risk_matrix_and_trends.png)

![Power BI Loan Detail](figures/pbi_03_loan_detail.jpg)

---

## 3. Strategic Recommendations

1. **Apply Enhanced Manual Underwriting on `RB4 - Critical Risk` (`1,712` loans):** Require verified income and stricter DTI caps (`<= 35%`) for `RB4` applications, especially in Grades `D–G`.
2. **Tighten Pricing & Purpose Screening on `house`, `moving`, and `medical` Loans:** Conduct secondary affordability checks where high-risk purposes intersect with `Low (<$40K)` income or `LTI > 40%`.
3. **Fix Joint-Application Ingestion Upstream:** Enforce joint-income capture validation in origination pipelines so primary `$0` income records never distort downstream DTI or LTI risk models.
