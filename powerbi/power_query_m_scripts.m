// =============================================================================
// File: power_query_m_scripts.m
// Project: Loan Default Analysis and Risk Dashboard
// Purpose: Power Query M import queries for Star-Schema CSV warehouse tables.
//          Update the `BasePath` parameter to your local repo warehouse folder.
// =============================================================================

// Parameter: BasePath (Update to your local path)
// Example: "C:\Users\AAYUSH SHARMA\Desktop\Loan_Risk_Project\data\processed\warehouse\"

// 1. fact_loans
let
    Source = Csv.Document(File.Contents(BasePath & "fact_loans.csv"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    Typed = Table.TransformColumnTypes(Promoted, {
        {"loan_id", type text}, {"borrower_id", Int64.Type}, {"product_id", Int64.Type},
        {"risk_band_id", Int64.Type}, {"status_id", Int64.Type}, {"date_key", Int64.Type},
        {"loan_amount", type number}, {"interest_rate", type number}, {"installment", type number},
        {"effective_dti", type number}, {"loan_to_income_ratio", type number},
        {"payment_to_income_ratio", type number}, {"risk_score", type number},
        {"balance", type number}, {"paid_total", type number}, {"paid_principal", type number},
        {"paid_interest", type number}, {"paid_late_fees", type number},
        {"exposure_at_default", type number}, {"is_default", Int64.Type},
        {"is_strict_default", Int64.Type}, {"is_at_risk", Int64.Type},
        {"income_anomaly_flag", Int64.Type}, {"dti_imputed_flag", Int64.Type},
        {"dti_outlier_flag", Int64.Type}, {"extreme_loan_amount_flag", Int64.Type},
        {"status_anomaly_flag", Int64.Type}
    })
in
    Typed

// 2. dim_borrower
let
    Source = Csv.Document(File.Contents(BasePath & "dim_borrower.csv"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    Typed = Table.TransformColumnTypes(Promoted, {
        {"borrower_id", Int64.Type}, {"state", type text}, {"homeownership", type text},
        {"emp_length_clean", Int64.Type}, {"emp_title_clean", type text},
        {"annual_income", type number}, {"effective_income", type number},
        {"income_band", type text}, {"income_source", type text},
        {"verified_income", type text}, {"application_type", type text},
        {"delinq_2y", Int64.Type}, {"inquiries_last_12m", Int64.Type},
        {"public_record_bankrupt", Int64.Type}, {"total_credit_lines", Int64.Type},
        {"open_credit_lines", Int64.Type}
    })
in
    Typed

// 3. dim_loan_product
let
    Source = Csv.Document(File.Contents(BasePath & "dim_loan_product.csv"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    Typed = Table.TransformColumnTypes(Promoted, {
        {"product_id", Int64.Type}, {"grade", type text}, {"sub_grade", type text},
        {"term", Int64.Type}, {"loan_purpose_clean", type text},
        {"initial_listing_status", type text}, {"disbursement_method", type text}
    })
in
    Typed

// 4. dim_risk_band
let
    Source = Csv.Document(File.Contents(BasePath & "dim_risk_band.csv"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    Typed = Table.TransformColumnTypes(Promoted, {
        {"risk_band_id", Int64.Type}, {"risk_band_code", type text}, {"risk_band_name", type text},
        {"min_score", type number}, {"max_score", type number},
        {"typical_grades", type text}, {"policy_action", type text}
    })
in
    Typed

// 5. dim_loan_status
let
    Source = Csv.Document(File.Contents(BasePath & "dim_loan_status.csv"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    Typed = Table.TransformColumnTypes(Promoted, {
        {"status_id", Int64.Type}, {"loan_status_clean", type text}, {"status_category", type text},
        {"is_default", Int64.Type}, {"is_strict_default", Int64.Type}, {"is_at_risk", Int64.Type}
    })
in
    Typed

// 6. dim_date
let
    Source = Csv.Document(File.Contents(BasePath & "dim_date.csv"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    Typed = Table.TransformColumnTypes(Promoted, {
        {"date_key", Int64.Type}, {"issue_month", type text}, {"issue_year", Int64.Type},
        {"month_num", Int64.Type}, {"quarter", type text}
    })
in
    Typed
