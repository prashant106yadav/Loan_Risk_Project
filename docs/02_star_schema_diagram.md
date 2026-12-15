# Star-Schema Dimensional Model & Data Dictionary

## 1. Architecture Overview

The analytical warehouse follows a **Star Schema** design optimized for **Oracle Database** (`sql/oracle/01_ddl_star_schema.sql`) and **Power BI** (`powerbi/`).
- **Fact Table Grain:** `FACT_LOANS` stores **one row per originated loan account** (`10,000` rows, keyed by `loan_id`).
- **Dimension Tables:** Five conformed dimensions (`DIM_BORROWER`, `DIM_LOAN_PRODUCT`, `DIM_RISK_BAND`, `DIM_LOAN_STATUS`, `DIM_DATE`) support clean single-direction (`1 -> *`) filtering in Power BI and high-performance SQL joins.

---

## 2. Star-Schema ER Diagram

```mermaid
erDiagram
    DIM_BORROWER ||--o{ FACT_LOANS : "borrower_id"
    DIM_LOAN_PRODUCT ||--o{ FACT_LOANS : "product_id"
    DIM_RISK_BAND ||--o{ FACT_LOANS : "risk_band_id"
    DIM_LOAN_STATUS ||--o{ FACT_LOANS : "status_id"
    DIM_DATE ||--o{ FACT_LOANS : "date_key"

    FACT_LOANS {
        varchar loan_id PK
        number borrower_id FK
        number product_id FK
        number risk_band_id FK
        number status_id FK
        number date_key FK
        number loan_amount
        number interest_rate
        number effective_dti
        number loan_to_income_ratio
        number risk_score
        number balance
        number paid_total
        number exposure_at_default
        number is_default
        number is_strict_default
        number is_at_risk
    }

    DIM_BORROWER {
        number borrower_id PK
        char state
        varchar homeownership
        number emp_length_clean
        number annual_income
        number effective_income
        varchar income_band
        varchar income_source
        varchar verified_income
        varchar application_type
    }

    DIM_LOAN_PRODUCT {
        number product_id PK
        char grade
        varchar sub_grade
        number term
        varchar loan_purpose_clean
        varchar initial_listing_status
        varchar disbursement_method
    }

    DIM_RISK_BAND {
        number risk_band_id PK
        varchar risk_band_code
        varchar risk_band_name
        number min_score
        number max_score
        varchar typical_grades
        varchar policy_action
    }

    DIM_LOAN_STATUS {
        number status_id PK
        varchar loan_status_clean
        varchar status_category
        number is_default
        number is_strict_default
        number is_at_risk
    }

    DIM_DATE {
        number date_key PK
        varchar issue_month
        number issue_year
        number month_num
        varchar quarter
    }
```

---

## 3. Table Row Counts & Key Summary

| Table | Role | Row Count | Primary Key | Notes |
|---|---|---:|---|---|
| `FACT_LOANS` | Fact | 10,000 | `loan_id` | Monetary measures, ratios, risk score, and data-quality flags |
| `DIM_BORROWER` | Dimension | 10,000 | `borrower_id` | State, homeownership, effective income, income band, credit history |
| `DIM_LOAN_PRODUCT` | Dimension | 768 | `product_id` | Unique combinations of grade, sub-grade, term, purpose, listing & disbursement |
| `DIM_RISK_BAND` | Dimension | 4 | `risk_band_id` | `RB1` (Low), `RB2` (Moderate), `RB3` (High), `RB4` (Critical) |
| `DIM_LOAN_STATUS` | Dimension | 6 | `status_id` | Standardized Lending Club status values & default flags |
| `DIM_DATE` | Dimension | 3 | `date_key` | `201801` (`Jan-2018`), `201802` (`Feb-2018`), `201803` (`Mar-2018`) |
