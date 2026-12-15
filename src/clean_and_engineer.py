"""Loan Default Risk Data Cleaning, Feature Engineering & Star-Schema ETL Pipeline.

Reads the raw public Lending Club dataset (`data/raw/loans_full_schema.csv`),
applies domain-driven data quality checks (missing/zero income, missing/extreme
DTI, extreme loan amounts, inconsistent loan status codes), engineers credit-risk
features and risk bands, and exports both a cleaned analytical CSV and
normalized star-schema dimension/fact tables for Oracle SQL & Power BI.
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

# Canonical Lending Club status mapping & risk categorization
STATUS_ALIAS_MAP: dict[str, str] = {
    "current": "Current",
    "fully paid": "Fully Paid",
    "fullypaid": "Fully Paid",
    "paid": "Fully Paid",
    "in grace period": "In Grace Period",
    "grace period": "In Grace Period",
    "late (16-30 days)": "Late (16-30 days)",
    "late 16-30 days": "Late (16-30 days)",
    "late 16-30": "Late (16-30 days)",
    "late (31-120 days)": "Late (31-120 days)",
    "late 31-120 days": "Late (31-120 days)",
    "late 31-120": "Late (31-120 days)",
    "charged off": "Charged Off",
    "chargedoff": "Charged Off",
    "default": "Charged Off",
    "defaulted": "Charged Off",
}

CANONICAL_STATUSES: set[str] = {
    "Current",
    "Fully Paid",
    "In Grace Period",
    "Late (16-30 days)",
    "Late (31-120 days)",
    "Charged Off",
}

DEFAULT_STATUSES: set[str] = {
    "Charged Off",
    "Late (31-120 days)",
    "Late (16-30 days)",
}
STRICT_DEFAULT_STATUSES: set[str] = {"Charged Off", "Late (31-120 days)"}
AT_RISK_STATUSES: set[str] = DEFAULT_STATUSES | {"In Grace Period"}

STATUS_CATEGORY_MAP: dict[str, str] = {
    "Current": "Performing",
    "Fully Paid": "Settled",
    "In Grace Period": "Watchlist / Grace",
    "Late (16-30 days)": "Early Delinquency (Default)",
    "Late (31-120 days)": "Severe Delinquency (Default)",
    "Charged Off": "Charge-Off (Default)",
    "Unknown": "Unclassified",
}

GRADE_BASE_POINTS: dict[str, float] = {
    "A": 10.0,
    "B": 22.0,
    "C": 36.0,
    "D": 52.0,
    "E": 68.0,
    "F": 82.0,
    "G": 92.0,
}

RISK_BAND_DEFS: list[dict[str, Any]] = [
    {
        "risk_band_id": 1,
        "risk_band_code": "RB1",
        "risk_band_name": "Low Risk",
        "min_score": 0.0,
        "max_score": 29.99,
        "typical_grades": "A - B",
        "policy_action": "Standard Auto-Approve / Prime Pricing",
    },
    {
        "risk_band_id": 2,
        "risk_band_code": "RB2",
        "risk_band_name": "Moderate Risk",
        "min_score": 30.0,
        "max_score": 49.99,
        "typical_grades": "B - C",
        "policy_action": "Standard Underwriting / Income Check",
    },
    {
        "risk_band_id": 3,
        "risk_band_code": "RB3",
        "risk_band_name": "High Risk",
        "min_score": 50.0,
        "max_score": 69.99,
        "typical_grades": "D - E",
        "policy_action": "Manual Review / Tighter DTI Cap",
    },
    {
        "risk_band_id": 4,
        "risk_band_code": "RB4",
        "risk_band_name": "Critical Risk",
        "min_score": 70.0,
        "max_score": 100.0,
        "typical_grades": "E - G",
        "policy_action": "Senior Risk Sign-off / Collateral or Decline",
    },
]

INCOME_BAND_ORDER: list[str] = [
    "Low (<$40K)",
    "Lower-Middle ($40K-$65K)",
    "Upper-Middle ($65K-$100K)",
    "High ($100K-$150K)",
    "Affluent ($150K+)",
]

MONTH_MAP: dict[str, tuple[int, str, int, str]] = {
    "Jan-2018": (201801, "2018-Q1", 1, "January"),
    "Feb-2018": (201802, "2018-Q1", 2, "February"),
    "Mar-2018": (201803, "2018-Q1", 3, "March"),
}


def _normalize_status_token(raw: Any) -> str:
    """Normalize whitespace, underscores, and casing on a status string."""
    if pd.isna(raw):
        return ""
    text = str(raw).strip().lower()
    text = re.sub(r"[_/]+", " ", text)
    text = re.sub(r"\s+", " ", text)
    return text


def standardize_loan_status(df: pd.DataFrame) -> pd.DataFrame:
    """Standardize `loan_status` and derive binary default/delinquency flags."""
    out = df.copy()
    raw_series = out["loan_status"].astype("object")
    normalized = raw_series.map(_normalize_status_token)

    standardized = normalized.map(STATUS_ALIAS_MAP).fillna("Unknown")
    anomaly_flag = (~raw_series.isin(CANONICAL_STATUSES)).astype(int)

    out["raw_loan_status"] = raw_series.fillna("MISSING").astype(str)
    out["loan_status_clean"] = standardized
    out["status_category"] = standardized.map(STATUS_CATEGORY_MAP).fillna("Unclassified")
    out["status_anomaly_flag"] = anomaly_flag

    out["is_default"] = out["loan_status_clean"].isin(DEFAULT_STATUSES).astype(int)
    out["is_strict_default"] = out["loan_status_clean"].isin(STRICT_DEFAULT_STATUSES).astype(int)
    out["is_at_risk"] = out["loan_status_clean"].isin(AT_RISK_STATUSES).astype(int)
    return out


def assign_income_band(income: float) -> str:
    """Classify annual effective income into standardized banking tiers."""
    if income < 40_000:
        return "Low (<$40K)"
    if income < 65_000:
        return "Lower-Middle ($40K-$65K)"
    if income < 100_000:
        return "Upper-Middle ($65K-$100K)"
    if income < 150_000:
        return "High ($100K-$150K)"
    return "Affluent ($150K+)"


def clean_income_and_dti(df: pd.DataFrame) -> pd.DataFrame:
    """Clean missing/zero incomes and missing/extreme debt-to-income ratios."""
    out = df.copy()
    annual_inc = pd.to_numeric(out["annual_income"], errors="coerce")
    joint_inc = pd.to_numeric(out.get("annual_income_joint"), errors="coerce")
    app_type = out["application_type"].astype(str).str.strip().str.lower()

    grade_median_inc = annual_inc.where(annual_inc > 10).groupby(out["grade"]).transform("median")
    global_median_inc = float(annual_inc[annual_inc > 10].median()) if (annual_inc > 10).any() else 65_000.0
    grade_median_inc = grade_median_inc.fillna(global_median_inc)

    # Primary anomaly: NaN, <= 0, or near-zero ($1) joint primary income
    is_invalid_primary = annual_inc.isna() | (annual_inc <= 10.0)
    use_joint = is_invalid_primary & (app_type == "joint") & joint_inc.notna() & (joint_inc > 10.0)
    need_impute = is_invalid_primary & ~use_joint

    effective_inc = annual_inc.copy()
    effective_inc = effective_inc.where(~use_joint, joint_inc)
    effective_inc = effective_inc.where(~need_impute, grade_median_inc)

    income_source = np.where(
        use_joint,
        "Joint Fallback",
        np.where(need_impute, "Grade Median Imputed", "Primary Reported"),
    )

    out["effective_income"] = effective_inc.round(2)
    out["income_source"] = income_source
    out["income_anomaly_flag"] = is_invalid_primary.astype(int)
    out["income_band"] = out["effective_income"].map(assign_income_band)

    # DTI cleaning
    dti_raw = pd.to_numeric(out["debt_to_income"], errors="coerce")
    dti_joint = pd.to_numeric(out.get("debt_to_income_joint"), errors="coerce")
    grade_median_dti = dti_raw.groupby(out["grade"]).transform("median")
    global_median_dti = float(dti_raw.median()) if dti_raw.notna().any() else 17.5
    grade_median_dti = grade_median_dti.fillna(global_median_dti)

    dti_missing = dti_raw.isna() | (dti_raw < 0)
    use_joint_dti = dti_missing & (app_type == "joint") & dti_joint.notna() & (dti_joint >= 0)
    impute_dti = dti_missing & ~use_joint_dti

    effective_dti = dti_raw.where(~use_joint_dti, dti_joint)
    effective_dti = effective_dti.where(~impute_dti, grade_median_dti)

    out["effective_dti"] = effective_dti.round(2)
    out["dti_imputed_flag"] = dti_missing.astype(int)
    out["dti_outlier_flag"] = (out["effective_dti"] > 50.0).astype(int)
    out["effective_dti_capped"] = out["effective_dti"].clip(lower=0.0, upper=100.0)

    # Employment length cleaning
    emp_len = pd.to_numeric(out["emp_length"], errors="coerce")
    out["emp_length_missing_flag"] = emp_len.isna().astype(int)
    out["emp_length_clean"] = emp_len.fillna(-1).astype(int)
    out["emp_title_clean"] = out["emp_title"].fillna("Not Provided").astype(str).str.strip()
    return out


def check_loan_amount_and_ratios(df: pd.DataFrame) -> pd.DataFrame:
    """Validate loan amounts, detect outliers, and compute affordability ratios."""
    out = df.copy()
    loan_amt = pd.to_numeric(out["loan_amount"], errors="coerce")
    valid_amt = loan_amt[(loan_amt > 0) & (loan_amt <= 40_000)]
    median_amt = float(valid_amt.median()) if len(valid_amt) else 14_500.0

    q1 = float(loan_amt.quantile(0.25))
    q3 = float(loan_amt.quantile(0.75))
    iqr = q3 - q1
    upper_iqr = q3 + 1.5 * iqr

    # Domain-invalid: missing, non-positive, or exceeding standard $40K Lending Club cap
    domain_invalid = loan_amt.isna() | (loan_amt <= 0) | (loan_amt > 40_000)
    iqr_outlier = (loan_amt > upper_iqr) | (loan_amt < max(0.0, q1 - 1.5 * iqr))

    loan_amt_clean = loan_amt.where(loan_amt.notna() & (loan_amt > 0), median_amt).clip(upper=40_000.0)

    out["loan_amount_clean"] = loan_amt_clean.round(2)
    out["extreme_loan_amount_flag"] = (domain_invalid | iqr_outlier).astype(int)
    out["invalid_loan_amount_flag"] = domain_invalid.astype(int)

    out["loan_to_income_ratio"] = (out["loan_amount_clean"] / out["effective_income"]).round(4)
    out["lti_outlier_flag"] = (out["loan_to_income_ratio"] > 0.60).astype(int)
    out["payment_to_income_ratio"] = (
        (pd.to_numeric(out["installment"], errors="coerce").fillna(0.0) * 12.0) / out["effective_income"]
    ).round(4)
    return out


def assign_risk_band(score: float) -> tuple[int, str, str]:
    """Map numeric risk score (0-100) to (id, code, name)."""
    for band in RISK_BAND_DEFS:
        if score <= band["max_score"]:
            return band["risk_band_id"], band["risk_band_code"], band["risk_band_name"]
    last = RISK_BAND_DEFS[-1]
    return last["risk_band_id"], last["risk_band_code"], last["risk_band_name"]


def compute_risk_score_and_band(df: pd.DataFrame) -> pd.DataFrame:
    """Compute composite credit risk score (0-100) and risk band classification."""
    out = df.copy()
    grade_pts = out["grade"].astype(str).str.strip().str.upper().map(GRADE_BASE_POINTS).fillna(50.0)
    rate_pts = np.minimum((pd.to_numeric(out["interest_rate"], errors="coerce").fillna(12.0) / 35.0) * 15.0, 15.0)
    dti_pts = np.minimum((out["effective_dti_capped"] / 50.0) * 12.0, 12.0)
    lti_pts = np.minimum((out["loan_to_income_ratio"] / 0.60) * 10.0, 10.0)

    delinq = pd.to_numeric(out.get("delinq_2y", 0), errors="coerce").fillna(0.0)
    inq = pd.to_numeric(out.get("inquiries_last_12m", 0), errors="coerce").fillna(0.0)
    bankrupt = pd.to_numeric(out.get("public_record_bankrupt", 0), errors="coerce").fillna(0.0)
    credit_hist_pts = np.minimum(delinq * 3.0 + inq * 1.0 + bankrupt * 5.0, 15.0)

    term_pts = np.where(pd.to_numeric(out["term"], errors="coerce").fillna(36) == 60, 4.0, 0.0)
    verif_pts = np.where(out["verified_income"].astype(str).str.strip() == "Not Verified", 3.0, 0.0)

    raw_score = grade_pts + rate_pts + dti_pts + lti_pts + credit_hist_pts + term_pts + verif_pts
    out["risk_score"] = np.clip(raw_score, 0.0, 100.0).round(2)

    mapped = out["risk_score"].map(assign_risk_band)
    out["risk_band_id"] = [m[0] for m in mapped]
    out["risk_band_code"] = [m[1] for m in mapped]
    out["risk_band_name"] = [m[2] for m in mapped]
    out["risk_band_label"] = out["risk_band_code"] + " - " + out["risk_band_name"]
    return out


def clean_and_engineer(df: pd.DataFrame) -> pd.DataFrame:
    """Run full cleaning and feature engineering pipeline on a loan DataFrame."""
    out = df.copy().reset_index(drop=True)
    if "loan_id" not in out.columns:
        out.insert(0, "loan_id", [f"LC{100001 + i}" for i in range(len(out))])

    out = standardize_loan_status(out)
    out = clean_income_and_dti(out)
    out = check_loan_amount_and_ratios(out)
    out = compute_risk_score_and_band(out)
    out["loan_purpose_clean"] = out["loan_purpose"].fillna("other").astype(str).str.strip().str.lower()
    out["exposure_at_default"] = np.where(out["is_default"] == 1, out["balance"].astype(float), 0.0).round(2)
    return out


def _parse_issue_date_row(issue_month: str) -> tuple[int, str, int, int, str]:
    """Convert issue_month like 'Jan-2018' into (date_key, issue_month, year, month_num, quarter)."""
    if issue_month in MONTH_MAP:
        date_key, quarter, month_num, month_name = MONTH_MAP[issue_month]
        year = int(issue_month.split("-")[1])
        return date_key, issue_month, year, month_num, quarter
    return 201800, str(issue_month), 2018, 0, "2018-Q1"


def export_star_schema(df: pd.DataFrame, warehouse_dir: Path) -> dict[str, int]:
    """Export normalized star-schema dimension and fact CSV files."""
    warehouse_dir.mkdir(parents=True, exist_ok=True)

    # 1. DIM_RISK_BAND
    dim_risk_band = pd.DataFrame(RISK_BAND_DEFS)
    dim_risk_band.to_csv(warehouse_dir / "dim_risk_band.csv", index=False)

    # 2. DIM_LOAN_STATUS
    status_rows = (
        df[["loan_status_clean", "status_category", "is_default", "is_strict_default", "is_at_risk"]]
        .drop_duplicates()
        .sort_values("loan_status_clean")
        .reset_index(drop=True)
    )
    status_rows.insert(0, "status_id", range(1, len(status_rows) + 1))
    status_rows.to_csv(warehouse_dir / "dim_loan_status.csv", index=False)
    status_lookup = dict(zip(status_rows["loan_status_clean"], status_rows["status_id"]))

    # 3. DIM_LOAN_PRODUCT
    product_cols = [
        "grade",
        "sub_grade",
        "term",
        "loan_purpose_clean",
        "initial_listing_status",
        "disbursement_method",
    ]
    dim_product = df[product_cols].drop_duplicates().sort_values(["grade", "sub_grade", "term", "loan_purpose_clean"]).reset_index(drop=True)
    dim_product.insert(0, "product_id", range(1, len(dim_product) + 1))
    dim_product.to_csv(warehouse_dir / "dim_loan_product.csv", index=False)

    # 4. DIM_DATE
    date_records = [_parse_issue_date_row(m) for m in sorted(df["issue_month"].dropna().unique())]
    dim_date = pd.DataFrame(date_records, columns=["date_key", "issue_month", "issue_year", "month_num", "quarter"])
    dim_date.to_csv(warehouse_dir / "dim_date.csv", index=False)
    date_lookup = dict(zip(dim_date["issue_month"], dim_date["date_key"]))

    # 5. DIM_BORROWER (1:1 borrower profile keyed by borrower_id)
    borrower_cols = [
        "state",
        "homeownership",
        "emp_length_clean",
        "emp_title_clean",
        "annual_income",
        "effective_income",
        "income_band",
        "income_source",
        "verified_income",
        "application_type",
        "delinq_2y",
        "inquiries_last_12m",
        "public_record_bankrupt",
        "total_credit_lines",
        "open_credit_lines",
    ]
    dim_borrower = df[borrower_cols].copy().reset_index(drop=True)
    dim_borrower.insert(0, "borrower_id", range(1, len(dim_borrower) + 1))
    dim_borrower.to_csv(warehouse_dir / "dim_borrower.csv", index=False)

    # Merge product_id for fact table
    fact_merged = df.merge(dim_product, on=product_cols, how="left")
    fact_loans = pd.DataFrame(
        {
            "loan_id": fact_merged["loan_id"],
            "borrower_id": range(1, len(fact_merged) + 1),
            "product_id": fact_merged["product_id"].astype(int),
            "risk_band_id": fact_merged["risk_band_id"].astype(int),
            "status_id": fact_merged["loan_status_clean"].map(status_lookup).astype(int),
            "date_key": fact_merged["issue_month"].map(date_lookup).astype(int),
            "loan_amount": fact_merged["loan_amount_clean"],
            "interest_rate": fact_merged["interest_rate"],
            "installment": fact_merged["installment"],
            "effective_dti": fact_merged["effective_dti"],
            "loan_to_income_ratio": fact_merged["loan_to_income_ratio"],
            "payment_to_income_ratio": fact_merged["payment_to_income_ratio"],
            "risk_score": fact_merged["risk_score"],
            "balance": fact_merged["balance"],
            "paid_total": fact_merged["paid_total"],
            "paid_principal": fact_merged["paid_principal"],
            "paid_interest": fact_merged["paid_interest"],
            "paid_late_fees": fact_merged["paid_late_fees"],
            "exposure_at_default": fact_merged["exposure_at_default"],
            "is_default": fact_merged["is_default"],
            "is_strict_default": fact_merged["is_strict_default"],
            "is_at_risk": fact_merged["is_at_risk"],
            "income_anomaly_flag": fact_merged["income_anomaly_flag"],
            "dti_imputed_flag": fact_merged["dti_imputed_flag"],
            "dti_outlier_flag": fact_merged["dti_outlier_flag"],
            "extreme_loan_amount_flag": fact_merged["extreme_loan_amount_flag"],
            "status_anomaly_flag": fact_merged["status_anomaly_flag"],
        }
    )
    fact_loans.to_csv(warehouse_dir / "fact_loans.csv", index=False)

    return {
        "dim_risk_band": len(dim_risk_band),
        "dim_loan_status": len(status_rows),
        "dim_loan_product": len(dim_product),
        "dim_date": len(dim_date),
        "dim_borrower": len(dim_borrower),
        "fact_loans": len(fact_loans),
    }


def compute_audit_metrics(raw_df: pd.DataFrame, clean_df: pd.DataFrame) -> dict[str, Any]:
    """Compute structured data quality and portfolio KPI audit metrics."""
    total_rows = int(len(clean_df))
    return {
        "raw_row_count": int(len(raw_df)),
        "clean_row_count": total_rows,
        "raw_column_count": int(raw_df.shape[1]),
        "clean_column_count": int(clean_df.shape[1]),
        "duplicate_rows_in_raw": int(raw_df.duplicated().sum()),
        "data_quality_flags": {
            "income_anomalies_fixed": int(clean_df["income_anomaly_flag"].sum()),
            "joint_income_fallbacks": int((clean_df["income_source"] == "Joint Fallback").sum()),
            "median_income_imputations": int((clean_df["income_source"] == "Grade Median Imputed").sum()),
            "dti_missing_imputed": int(clean_df["dti_imputed_flag"].sum()),
            "dti_extreme_gt_50": int(clean_df["dti_outlier_flag"].sum()),
            "emp_length_missing": int(clean_df["emp_length_missing_flag"].sum()),
            "extreme_loan_amount_iqr_or_domain": int(clean_df["extreme_loan_amount_flag"].sum()),
            "invalid_loan_amount_domain": int(clean_df["invalid_loan_amount_flag"].sum()),
            "lti_outlier_gt_60pct": int(clean_df["lti_outlier_flag"].sum()),
            "status_anomalies": int(clean_df["status_anomaly_flag"].sum()),
        },
        "portfolio_kpis": {
            "total_loans": total_rows,
            "total_loan_volume": round(float(clean_df["loan_amount_clean"].sum()), 2),
            "avg_loan_amount": round(float(clean_df["loan_amount_clean"].mean()), 2),
            "avg_interest_rate_pct": round(float(clean_df["interest_rate"].mean()), 2),
            "avg_effective_dti_pct": round(float(clean_df["effective_dti"].mean()), 2),
            "defaulted_loans_count": int(clean_df["is_default"].sum()),
            "default_rate_pct": round(float(clean_df["is_default"].mean() * 100.0), 2),
            "strict_default_count": int(clean_df["is_strict_default"].sum()),
            "strict_default_rate_pct": round(float(clean_df["is_strict_default"].mean() * 100.0), 2),
            "at_risk_incl_grace_count": int(clean_df["is_at_risk"].sum()),
            "at_risk_rate_pct": round(float(clean_df["is_at_risk"].mean() * 100.0), 2),
            "exposure_at_default_usd": round(float(clean_df["exposure_at_default"].sum()), 2),
        },
    }


def main() -> None:
    """CLI entrypoint for cleaning, feature engineering, and warehouse export."""
    parser = argparse.ArgumentParser(description="Clean loan data and build star-schema exports.")
    parser.add_argument("--input", default="data/raw/loans_full_schema.csv", help="Path to raw CSV")
    parser.add_argument("--output", default="data/processed/loans_cleaned.csv", help="Path to cleaned CSV")
    parser.add_argument("--warehouse-dir", default="data/processed/warehouse", help="Star-schema CSV folder")
    parser.add_argument("--audit-json", default="reports/audit_metrics.json", help="Audit JSON output path")
    args = parser.parse_args()

    raw_path = Path(args.input)
    out_path = Path(args.output)
    warehouse_dir = Path(args.warehouse_dir)
    audit_path = Path(args.audit_json)

    raw_df = pd.read_csv(raw_path)
    clean_df = clean_and_engineer(raw_df)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    clean_df.to_csv(out_path, index=False)

    table_counts = export_star_schema(clean_df, warehouse_dir)
    metrics = compute_audit_metrics(raw_df, clean_df)
    metrics["warehouse_table_row_counts"] = table_counts

    audit_path.parent.mkdir(parents=True, exist_ok=True)
    audit_path.write_text(json.dumps(metrics, indent=2), encoding="utf-8")

    print(f"Processed {len(clean_df)} loans -> {out_path}")
    print("Warehouse table counts:", table_counts)
    print("Audit metrics:", json.dumps(metrics, indent=2))


if __name__ == "__main__":
    main()
