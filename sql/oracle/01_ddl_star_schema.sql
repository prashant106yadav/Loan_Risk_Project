-- =============================================================================
-- File: 01_ddl_star_schema.sql
-- Project: Loan Default Analysis and Risk Dashboard (Project No. 6)
-- Target RDBMS: Oracle Database 19c / 21c / 23ai
-- Purpose: Create normalized Star Schema (5 Dimension tables + 1 Fact table)
--          with primary keys, foreign keys, check constraints, and indexes.
-- =============================================================================

-- Clean re-run drop block (safe for dev/staging environments)
BEGIN
    FOR t IN (
        SELECT table_name FROM user_tables
        WHERE table_name IN (
            'FACT_LOANS', 'DIM_BORROWER', 'DIM_LOAN_PRODUCT',
            'DIM_RISK_BAND', 'DIM_LOAN_STATUS', 'DIM_DATE'
        )
    ) LOOP
        EXECUTE IMMEDIATE 'DROP TABLE ' || t.table_name || ' CASCADE CONSTRAINTS PURGE';
    END LOOP;
END;
/

-- -----------------------------------------------------------------------------
-- 1. DIM_RISK_BAND
-- -----------------------------------------------------------------------------
CREATE TABLE dim_risk_band (
    risk_band_id    NUMBER(4)       NOT NULL,
    risk_band_code  VARCHAR2(10)    NOT NULL,
    risk_band_name  VARCHAR2(30)    NOT NULL,
    min_score       NUMBER(5,2)     NOT NULL,
    max_score       NUMBER(5,2)     NOT NULL,
    typical_grades  VARCHAR2(20)    NOT NULL,
    policy_action   VARCHAR2(100)   NOT NULL,
    CONSTRAINT pk_dim_risk_band PRIMARY KEY (risk_band_id),
    CONSTRAINT uq_risk_band_code UNIQUE (risk_band_code),
    CONSTRAINT ck_risk_score_bounds CHECK (min_score >= 0 AND max_score <= 100 AND min_score < max_score)
);

-- -----------------------------------------------------------------------------
-- 2. DIM_LOAN_STATUS
-- -----------------------------------------------------------------------------
CREATE TABLE dim_loan_status (
    status_id           NUMBER(4)       NOT NULL,
    loan_status_clean   VARCHAR2(40)    NOT NULL,
    status_category     VARCHAR2(50)    NOT NULL,
    is_default          NUMBER(1)       NOT NULL,
    is_strict_default   NUMBER(1)       NOT NULL,
    is_at_risk          NUMBER(1)       NOT NULL,
    CONSTRAINT pk_dim_loan_status PRIMARY KEY (status_id),
    CONSTRAINT uq_loan_status_clean UNIQUE (loan_status_clean),
    CONSTRAINT ck_status_flags CHECK (
        is_default IN (0, 1)
        AND is_strict_default IN (0, 1)
        AND is_at_risk IN (0, 1)
    )
);

-- -----------------------------------------------------------------------------
-- 3. DIM_LOAN_PRODUCT
-- -----------------------------------------------------------------------------
CREATE TABLE dim_loan_product (
    product_id              NUMBER(8)       NOT NULL,
    grade                   CHAR(1)         NOT NULL,
    sub_grade               VARCHAR2(3)     NOT NULL,
    term                    NUMBER(3)       NOT NULL,
    loan_purpose_clean      VARCHAR2(40)    NOT NULL,
    initial_listing_status  VARCHAR2(10)    NOT NULL,
    disbursement_method     VARCHAR2(20)    NOT NULL,
    CONSTRAINT pk_dim_loan_product PRIMARY KEY (product_id),
    CONSTRAINT ck_product_grade CHECK (grade IN ('A','B','C','D','E','F','G')),
    CONSTRAINT ck_product_term CHECK (term IN (36, 60))
);

-- -----------------------------------------------------------------------------
-- 4. DIM_DATE
-- -----------------------------------------------------------------------------
CREATE TABLE dim_date (
    date_key        NUMBER(6)       NOT NULL,
    issue_month     VARCHAR2(15)    NOT NULL,
    issue_year      NUMBER(4)       NOT NULL,
    month_num       NUMBER(2)       NOT NULL,
    quarter         VARCHAR2(10)    NOT NULL,
    CONSTRAINT pk_dim_date PRIMARY KEY (date_key),
    CONSTRAINT uq_issue_month UNIQUE (issue_month)
);

-- -----------------------------------------------------------------------------
-- 5. DIM_BORROWER
-- -----------------------------------------------------------------------------
CREATE TABLE dim_borrower (
    borrower_id             NUMBER(10)      NOT NULL,
    state                   CHAR(2)         NOT NULL,
    homeownership           VARCHAR2(15)    NOT NULL,
    emp_length_clean        NUMBER(3)       NOT NULL,
    emp_title_clean         VARCHAR2(150)   NOT NULL,
    annual_income           NUMBER(12,2)    NOT NULL,
    effective_income        NUMBER(12,2)    NOT NULL,
    income_band             VARCHAR2(30)    NOT NULL,
    income_source           VARCHAR2(30)    NOT NULL,
    verified_income         VARCHAR2(25)    NOT NULL,
    application_type        VARCHAR2(15)    NOT NULL,
    delinq_2y               NUMBER(4)       DEFAULT 0 NOT NULL,
    inquiries_last_12m      NUMBER(4)       DEFAULT 0 NOT NULL,
    public_record_bankrupt  NUMBER(4)       DEFAULT 0 NOT NULL,
    total_credit_lines      NUMBER(4)       DEFAULT 0 NOT NULL,
    open_credit_lines       NUMBER(4)       DEFAULT 0 NOT NULL,
    CONSTRAINT pk_dim_borrower PRIMARY KEY (borrower_id),
    CONSTRAINT ck_effective_income_pos CHECK (effective_income > 0)
);

-- -----------------------------------------------------------------------------
-- 6. FACT_LOANS (Grain: 1 Loan Account)
-- -----------------------------------------------------------------------------
CREATE TABLE fact_loans (
    loan_id                   VARCHAR2(20)    NOT NULL,
    borrower_id               NUMBER(10)      NOT NULL,
    product_id                NUMBER(8)       NOT NULL,
    risk_band_id              NUMBER(4)       NOT NULL,
    status_id                 NUMBER(4)       NOT NULL,
    date_key                  NUMBER(6)       NOT NULL,
    loan_amount               NUMBER(12,2)    NOT NULL,
    interest_rate             NUMBER(6,2)     NOT NULL,
    installment               NUMBER(10,2)    NOT NULL,
    effective_dti             NUMBER(8,2)     NOT NULL,
    loan_to_income_ratio      NUMBER(8,4)     NOT NULL,
    payment_to_income_ratio   NUMBER(8,4)     NOT NULL,
    risk_score                NUMBER(5,2)     NOT NULL,
    balance                   NUMBER(12,2)    NOT NULL,
    paid_total                NUMBER(12,2)    NOT NULL,
    paid_principal            NUMBER(12,2)    NOT NULL,
    paid_interest             NUMBER(12,2)    NOT NULL,
    paid_late_fees            NUMBER(10,2)    NOT NULL,
    exposure_at_default       NUMBER(12,2)    NOT NULL,
    is_default                NUMBER(1)       NOT NULL,
    is_strict_default         NUMBER(1)       NOT NULL,
    is_at_risk                NUMBER(1)       NOT NULL,
    income_anomaly_flag       NUMBER(1)       NOT NULL,
    dti_imputed_flag          NUMBER(1)       NOT NULL,
    dti_outlier_flag          NUMBER(1)       NOT NULL,
    extreme_loan_amount_flag  NUMBER(1)       NOT NULL,
    status_anomaly_flag       NUMBER(1)       NOT NULL,
    CONSTRAINT pk_fact_loans PRIMARY KEY (loan_id),
    CONSTRAINT fk_fact_borrower  FOREIGN KEY (borrower_id)  REFERENCES dim_borrower (borrower_id),
    CONSTRAINT fk_fact_product   FOREIGN KEY (product_id)   REFERENCES dim_loan_product (product_id),
    CONSTRAINT fk_fact_risk_band FOREIGN KEY (risk_band_id) REFERENCES dim_risk_band (risk_band_id),
    CONSTRAINT fk_fact_status    FOREIGN KEY (status_id)    REFERENCES dim_loan_status (status_id),
    CONSTRAINT fk_fact_date      FOREIGN KEY (date_key)     REFERENCES dim_date (date_key),
    CONSTRAINT ck_fact_loan_amt  CHECK (loan_amount > 0 AND loan_amount <= 40000),
    CONSTRAINT ck_fact_risk_score CHECK (risk_score BETWEEN 0 AND 100),
    CONSTRAINT ck_fact_flags     CHECK (is_default IN (0,1) AND is_strict_default IN (0,1) AND is_at_risk IN (0,1))
);

-- Analytical B-Tree Indexes for Power BI & Risk Queries
CREATE INDEX idx_fact_product   ON fact_loans (product_id);
CREATE INDEX idx_fact_risk_band ON fact_loans (risk_band_id);
CREATE INDEX idx_fact_status    ON fact_loans (status_id);
CREATE INDEX idx_fact_date      ON fact_loans (date_key);
CREATE INDEX idx_borrower_inc   ON dim_borrower (income_band, state);
CREATE INDEX idx_product_grade  ON dim_loan_product (grade, loan_purpose_clean);
