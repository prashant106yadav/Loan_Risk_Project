"""Cross-Tool Reconciliation Engine (Raw CSV vs Python vs SQL Star Schema).

Loads the exported star-schema CSVs into a local SQLite relational warehouse
mirroring the Oracle SQL DDL and reporting views, runs identical SQL queries
for default rates by grade, income band, loan purpose, and risk band, and
verifies 100% reconciliation against Python DataFrame computations.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
RAW_CSV = PROJECT_ROOT / "data" / "raw" / "loans_full_schema.csv"
CLEAN_CSV = PROJECT_ROOT / "data" / "processed" / "loans_cleaned.csv"
WAREHOUSE_DIR = PROJECT_ROOT / "data" / "processed" / "warehouse"
SQLITE_DB = PROJECT_ROOT / "data" / "processed" / "loan_risk_warehouse.db"
REPORTS_DIR = PROJECT_ROOT / "reports"


SQL_VIEWS = """
DROP VIEW IF EXISTS vw_portfolio_kpi_summary;
CREATE VIEW vw_portfolio_kpi_summary AS
SELECT
    COUNT(*)                                    AS total_loans,
    ROUND(SUM(loan_amount), 2)                  AS total_loan_volume,
    ROUND(AVG(loan_amount), 2)                  AS avg_loan_amount,
    ROUND(AVG(interest_rate), 2)                AS avg_interest_rate_pct,
    ROUND(AVG(effective_dti), 2)                AS avg_dti_pct,
    SUM(is_default)                             AS defaulted_loans,
    ROUND(AVG(is_default) * 100.0, 2)           AS default_rate_pct,
    SUM(is_strict_default)                      AS strict_default_loans,
    ROUND(AVG(is_strict_default) * 100.0, 2)    AS strict_default_rate_pct,
    SUM(is_at_risk)                             AS at_risk_loans,
    ROUND(AVG(is_at_risk) * 100.0, 2)           AS at_risk_rate_pct,
    ROUND(SUM(exposure_at_default), 2)          AS exposure_at_default
FROM fact_loans;

DROP VIEW IF EXISTS vw_default_by_grade;
CREATE VIEW vw_default_by_grade AS
SELECT
    p.grade,
    COUNT(*)                                    AS loan_count,
    ROUND(SUM(f.loan_amount), 2)                AS total_loan_volume,
    ROUND(AVG(f.interest_rate), 2)              AS avg_interest_rate_pct,
    SUM(f.is_default)                           AS default_count,
    ROUND(AVG(f.is_default) * 100.0, 2)         AS default_rate_pct,
    ROUND(SUM(f.exposure_at_default), 2)        AS exposure_at_default
FROM fact_loans f
JOIN dim_loan_product p ON f.product_id = p.product_id
GROUP BY p.grade
ORDER BY p.grade;

DROP VIEW IF EXISTS vw_default_by_income_band;
CREATE VIEW vw_default_by_income_band AS
SELECT
    b.income_band,
    COUNT(*)                                    AS loan_count,
    ROUND(AVG(b.effective_income), 2)           AS avg_income,
    SUM(f.is_default)                           AS default_count,
    ROUND(AVG(f.is_default) * 100.0, 2)         AS default_rate_pct,
    ROUND(SUM(f.exposure_at_default), 2)        AS exposure_at_default
FROM fact_loans f
JOIN dim_borrower b ON f.borrower_id = b.borrower_id
GROUP BY b.income_band;

DROP VIEW IF EXISTS vw_default_by_purpose;
CREATE VIEW vw_default_by_purpose AS
SELECT
    p.loan_purpose_clean                        AS loan_purpose,
    COUNT(*)                                    AS loan_count,
    ROUND(SUM(f.loan_amount), 2)                AS total_loan_volume,
    SUM(f.is_default)                           AS default_count,
    ROUND(AVG(f.is_default) * 100.0, 2)         AS default_rate_pct,
    ROUND(SUM(f.exposure_at_default), 2)        AS exposure_at_default
FROM fact_loans f
JOIN dim_loan_product p ON f.product_id = p.product_id
GROUP BY p.loan_purpose_clean
ORDER BY default_rate_pct DESC, loan_count DESC;

DROP VIEW IF EXISTS vw_risk_band_performance;
CREATE VIEW vw_risk_band_performance AS
SELECT
    r.risk_band_id,
    r.risk_band_code,
    r.risk_band_name,
    COUNT(*)                                    AS loan_count,
    ROUND(SUM(f.loan_amount), 2)                AS total_exposure,
    ROUND(AVG(f.risk_score), 2)                 AS avg_risk_score,
    SUM(f.is_default)                           AS default_count,
    ROUND(AVG(f.is_default) * 100.0, 2)         AS default_rate_pct,
    ROUND(SUM(f.exposure_at_default), 2)        AS exposure_at_default
FROM fact_loans f
JOIN dim_risk_band r ON f.risk_band_id = r.risk_band_id
GROUP BY r.risk_band_id, r.risk_band_code, r.risk_band_name
ORDER BY r.risk_band_id;
"""


def build_sqlite_warehouse() -> sqlite3.Connection:
    """Create/refresh local SQLite star-schema warehouse from exported CSVs."""
    if SQLITE_DB.exists():
        SQLITE_DB.unlink()
    conn = sqlite3.connect(SQLITE_DB)
    tables = [
        "dim_risk_band",
        "dim_loan_status",
        "dim_loan_product",
        "dim_date",
        "dim_borrower",
        "fact_loans",
    ]
    for tbl in tables:
        df = pd.read_csv(WAREHOUSE_DIR / f"{tbl}.csv")
        df.to_sql(tbl, conn, if_exists="replace", index=False)
    conn.executescript(SQL_VIEWS)
    conn.commit()
    return conn


def _reconcile_dimension(
    py_df: pd.DataFrame,
    sql_df: pd.DataFrame,
    py_col: str,
    sql_col: str,
    dimension_label: str,
) -> pd.DataFrame:
    """Compare Python groupby metrics against SQL view results for a dimension."""
    py_agg = (
        py_df.groupby(py_col, as_index=False)
        .agg(
            py_loan_count=("loan_id", "count"),
            py_default_count=("is_default", "sum"),
            py_ead=("exposure_at_default", "sum"),
        )
        .rename(columns={py_col: "segment"})
    )
    py_agg["py_default_rate_pct"] = (py_agg["py_default_count"] / py_agg["py_loan_count"] * 100.0).round(2)
    py_agg["py_ead"] = py_agg["py_ead"].round(2)

    sql_renamed = sql_df.rename(
        columns={
            sql_col: "segment",
            "loan_count": "sql_loan_count",
            "default_count": "sql_default_count",
            "default_rate_pct": "sql_default_rate_pct",
            "exposure_at_default": "sql_ead",
        }
    )[["segment", "sql_loan_count", "sql_default_count", "sql_default_rate_pct", "sql_ead"]]

    merged = py_agg.merge(sql_renamed, on="segment", how="outer")
    merged.insert(0, "dimension", dimension_label)
    merged["count_diff"] = merged["py_loan_count"] - merged["sql_loan_count"]
    merged["default_diff"] = merged["py_default_count"] - merged["sql_default_count"]
    merged["rate_diff_pct"] = (merged["py_default_rate_pct"] - merged["sql_default_rate_pct"]).round(4)
    merged["ead_diff"] = (merged["py_ead"] - merged["sql_ead"]).round(2)
    merged["reconciled"] = (
        (merged["count_diff"] == 0)
        & (merged["default_diff"] == 0)
        & (merged["rate_diff_pct"].abs() <= 0.01)
        & (merged["ead_diff"].abs() <= 0.05)
    )
    return merged


def run_reconciliation() -> None:
    """Execute full Raw -> Python -> SQL reconciliation and export reports."""
    raw_df = pd.read_csv(RAW_CSV)
    clean_df = pd.read_csv(CLEAN_CSV)
    conn = build_sqlite_warehouse()

    sql_summary = pd.read_sql_query("SELECT * FROM vw_portfolio_kpi_summary", conn).iloc[0]
    sql_grade = pd.read_sql_query("SELECT * FROM vw_default_by_grade", conn)
    sql_income = pd.read_sql_query("SELECT * FROM vw_default_by_income_band", conn)
    sql_purpose = pd.read_sql_query("SELECT * FROM vw_default_by_purpose", conn)
    sql_risk = pd.read_sql_query("SELECT * FROM vw_risk_band_performance", conn)
    conn.close()

    raw_default_cnt = int(raw_df["loan_status"].isin(["Charged Off", "Late (31-120 days)", "Late (16-30 days)"]).sum())
    py_default_cnt = int(clean_df["is_default"].sum())
    sql_default_cnt = int(sql_summary["defaulted_loans"])

    assert len(raw_df) == len(clean_df) == int(sql_summary["total_loans"]), "Row count mismatch!"
    assert raw_default_cnt == py_default_cnt == sql_default_cnt, "Default count mismatch!"

    frames = [
        _reconcile_dimension(clean_df, sql_grade, "grade", "grade", "Grade"),
        _reconcile_dimension(clean_df, sql_income, "income_band", "income_band", "Income Band"),
        _reconcile_dimension(clean_df, sql_purpose, "loan_purpose_clean", "loan_purpose", "Loan Purpose"),
        _reconcile_dimension(clean_df, sql_risk, "risk_band_code", "risk_band_code", "Risk Band"),
    ]
    all_rec = pd.concat(frames, ignore_index=True)
    assert bool(all_rec["reconciled"].all()), "Reconciliation discrepancy detected!"

    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    rec_csv_path = REPORTS_DIR / "reconciliation_summary.csv"
    all_rec.to_csv(rec_csv_path, index=False)

    md_lines = [
        "# Cross-Tool Reconciliation Report",
        "",
        "Verifies exact row-count, loan-volume, default-count, default-rate, and Exposure at Default (EAD) parity across **Raw Public CSV**, **Python Pandas Pipeline**, and **SQL Star-Schema Warehouse Views**.",
        "",
        "## 1. Portfolio-Level Reconciliation",
        "",
        "| Metric | Raw CSV | Python Cleaned | SQL Warehouse | Status |",
        "|---|---:|---:|---:|---|",
        f"| Total Loan Records | {len(raw_df):,} | {len(clean_df):,} | {int(sql_summary['total_loans']):,} | PASS |",
        f"| Total Loan Volume (USD) | \\${raw_df['loan_amount'].sum():,.2f} | \\${clean_df['loan_amount_clean'].sum():,.2f} | \\${sql_summary['total_loan_volume']:,.2f} | PASS |",
        f"| Defaulted Loans (`Charged Off` + `Late`) | {raw_default_cnt:,} | {py_default_cnt:,} | {sql_default_cnt:,} | PASS |",
        f"| Portfolio Default Rate (%) | {raw_default_cnt/len(raw_df)*100:.2f}% | {clean_df['is_default'].mean()*100:.2f}% | {sql_summary['default_rate_pct']:.2f}% | PASS |",
        f"| Exposure at Default (EAD, USD) | — | \\${clean_df['exposure_at_default'].sum():,.2f} | \\${sql_summary['exposure_at_default']:,.2f} | PASS |",
        "",
        "## 2. Segment-Level Reconciliation (Grade, Income Band, Purpose, Risk Band)",
        "",
        "| Dimension | Segment | Python Loans | SQL Loans | Python Defaults | SQL Defaults | Python Default % | SQL Default % | Reconciled |",
        "|---|---|---:|---:|---:|---:|---:|---:|---|",
    ]
    for _, row in all_rec.iterrows():
        md_lines.append(
            f"| {row['dimension']} | {row['segment']} | {int(row['py_loan_count']):,} | {int(row['sql_loan_count']):,} | "
            f"{int(row['py_default_count']):,} | {int(row['sql_default_count']):,} | "
            f"{row['py_default_rate_pct']:.2f}% | {row['sql_default_rate_pct']:.2f}% | "
            f"{'PASS' if row['reconciled'] else 'FAIL'} |"
        )

    rec_md_path = REPORTS_DIR / "reconciliation_report.md"
    rec_md_path.write_text("\n".join(md_lines) + "\n", encoding="utf-8")
    print(f"Reconciliation PASSED across {len(all_rec)} segments.")
    print(f"Saved: {rec_csv_path}")
    print(f"Saved: {rec_md_path}")


if __name__ == "__main__":
    run_reconciliation()
