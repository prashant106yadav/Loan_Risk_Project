"""Unit & data-quality tests for the Loan Default Risk ETL pipeline.

Explicitly validates the required test cases:
1. Missing, zero, and negative income handling (joint fallback + grade median).
2. Extreme and invalid loan amount detection & safe LTI ratio computation.
3. Inconsistent / malformed loan status code standardization.
4. Risk band assignment, star-schema integrity, and monotonicity on full data.
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from clean_and_engineer import (  # noqa: E402
    assign_income_band,
    assign_risk_band,
    clean_and_engineer,
)


def _sample_row(**overrides: object) -> dict[str, object]:
    """Build a valid synthetic loan record with optional overrides."""
    base: dict[str, object] = {
        "emp_title": "Analyst",
        "emp_length": 5.0,
        "state": "CA",
        "homeownership": "RENT",
        "annual_income": 80_000.0,
        "verified_income": "Verified",
        "debt_to_income": 18.0,
        "annual_income_joint": np.nan,
        "verification_income_joint": np.nan,
        "debt_to_income_joint": np.nan,
        "delinq_2y": 0,
        "inquiries_last_12m": 1,
        "public_record_bankrupt": 0,
        "total_credit_lines": 12,
        "open_credit_lines": 6,
        "loan_purpose": "debt_consolidation",
        "application_type": "individual",
        "loan_amount": 15_000.0,
        "term": 36,
        "interest_rate": 11.5,
        "installment": 495.0,
        "grade": "B",
        "sub_grade": "B3",
        "issue_month": "Jan-2018",
        "loan_status": "Current",
        "initial_listing_status": "w",
        "disbursement_method": "Cash",
        "balance": 14_200.0,
        "paid_total": 1_000.0,
        "paid_principal": 800.0,
        "paid_interest": 200.0,
        "paid_late_fees": 0.0,
    }
    base.update(overrides)
    return base


class TestLoanDataQualityCases(unittest.TestCase):
    """Test edge cases for missing income, extreme loan amounts, and messy statuses."""

    def test_missing_and_zero_income_handling(self) -> None:
        rows = [
            _sample_row(annual_income=80_000.0, grade="B"),
            _sample_row(annual_income=100_000.0, grade="B"),
            # Joint application with $0 primary income -> falls back to joint income
            _sample_row(
                annual_income=0.0,
                application_type="joint",
                annual_income_joint=120_000.0,
                debt_to_income=np.nan,
                debt_to_income_joint=14.5,
                grade="B",
            ),
            # Individual application with missing income -> imputed from grade B median (90,000)
            _sample_row(annual_income=np.nan, application_type="individual", grade="B"),
            # Individual application with negative income -> imputed from grade B median
            _sample_row(annual_income=-5_000.0, application_type="individual", grade="B"),
        ]
        cleaned = clean_and_engineer(pd.DataFrame(rows))

        self.assertEqual(cleaned.loc[2, "income_source"], "Joint Fallback")
        self.assertEqual(cleaned.loc[2, "effective_income"], 120_000.0)
        self.assertEqual(cleaned.loc[2, "effective_dti"], 14.5)
        self.assertEqual(cleaned.loc[2, "income_anomaly_flag"], 1)

        self.assertEqual(cleaned.loc[3, "income_source"], "Grade Median Imputed")
        self.assertEqual(cleaned.loc[3, "effective_income"], 90_000.0)
        self.assertEqual(cleaned.loc[3, "income_anomaly_flag"], 1)

        self.assertEqual(cleaned.loc[4, "income_source"], "Grade Median Imputed")
        self.assertTrue(np.isfinite(cleaned["loan_to_income_ratio"]).all())
        self.assertTrue((cleaned["effective_income"] > 0).all())

    def test_extreme_loan_amounts(self) -> None:
        rows = [
            _sample_row(loan_amount=10_000.0),
            _sample_row(loan_amount=12_000.0),
            _sample_row(loan_amount=15_000.0),
            _sample_row(loan_amount=-1_000.0),  # negative invalid
            _sample_row(loan_amount=500_000.0),  # extreme over $40K cap
        ]
        cleaned = clean_and_engineer(pd.DataFrame(rows))

        self.assertEqual(cleaned.loc[3, "invalid_loan_amount_flag"], 1)
        self.assertEqual(cleaned.loc[3, "extreme_loan_amount_flag"], 1)
        self.assertGreater(cleaned.loc[3, "loan_amount_clean"], 0.0)

        self.assertEqual(cleaned.loc[4, "invalid_loan_amount_flag"], 1)
        self.assertEqual(cleaned.loc[4, "extreme_loan_amount_flag"], 1)
        self.assertEqual(cleaned.loc[4, "loan_amount_clean"], 40_000.0)

    def test_inconsistent_status_codes(self) -> None:
        rows = [
            _sample_row(loan_status="  charged_off "),
            _sample_row(loan_status="DEFAULT"),
            _sample_row(loan_status="late 31-120"),
            _sample_row(loan_status="fully paid"),
            _sample_row(loan_status="Current"),
            _sample_row(loan_status="Mystery_Status"),
        ]
        cleaned = clean_and_engineer(pd.DataFrame(rows))

        self.assertEqual(cleaned.loc[0, "loan_status_clean"], "Charged Off")
        self.assertEqual(cleaned.loc[0, "is_default"], 1)
        self.assertEqual(cleaned.loc[0, "status_anomaly_flag"], 1)

        self.assertEqual(cleaned.loc[1, "loan_status_clean"], "Charged Off")
        self.assertEqual(cleaned.loc[1, "is_default"], 1)

        self.assertEqual(cleaned.loc[2, "loan_status_clean"], "Late (31-120 days)")
        self.assertEqual(cleaned.loc[2, "is_strict_default"], 1)

        self.assertEqual(cleaned.loc[3, "loan_status_clean"], "Fully Paid")
        self.assertEqual(cleaned.loc[3, "is_default"], 0)
        self.assertEqual(cleaned.loc[3, "status_anomaly_flag"], 1)

        self.assertEqual(cleaned.loc[4, "status_anomaly_flag"], 0)
        self.assertEqual(cleaned.loc[5, "loan_status_clean"], "Unknown")
        self.assertEqual(cleaned.loc[5, "status_anomaly_flag"], 1)

    def test_income_band_and_risk_band_boundaries(self) -> None:
        self.assertEqual(assign_income_band(25_000), "Low (<$40K)")
        self.assertEqual(assign_income_band(40_000), "Lower-Middle ($40K-$65K)")
        self.assertEqual(assign_income_band(65_000), "Upper-Middle ($65K-$100K)")
        self.assertEqual(assign_income_band(120_000), "High ($100K-$150K)")
        self.assertEqual(assign_income_band(150_000), "Affluent ($150K+)")

        self.assertEqual(assign_risk_band(15.0)[1], "RB1")
        self.assertEqual(assign_risk_band(35.0)[1], "RB2")
        self.assertEqual(assign_risk_band(55.0)[1], "RB3")
        self.assertEqual(assign_risk_band(85.0)[1], "RB4")

    def test_processed_dataset_reconciliation_and_integrity(self) -> None:
        processed_path = PROJECT_ROOT / "data" / "processed" / "loans_cleaned.csv"
        fact_path = PROJECT_ROOT / "data" / "processed" / "warehouse" / "fact_loans.csv"
        if not processed_path.exists() or not fact_path.exists():
            self.skipTest("Processed datasets not yet generated.")

        df = pd.read_csv(processed_path)
        fact = pd.read_csv(fact_path)

        self.assertEqual(len(df), 10_000)
        self.assertEqual(len(fact), 10_000)
        self.assertEqual(int(df["is_default"].sum()), int(fact["is_default"].sum()))
        self.assertAlmostEqual(float(df["loan_amount_clean"].sum()), float(fact["loan_amount"].sum()), places=2)
        self.assertFalse(fact[["loan_id", "borrower_id", "product_id", "risk_band_id", "status_id", "date_key"]].isna().any().any())

        # Verify default rate strictly increases from RB1 to RB4
        rb_rates = df.groupby("risk_band_code")["is_default"].mean().reindex(["RB1", "RB2", "RB3", "RB4"])
        self.assertTrue((rb_rates.diff().dropna() > 0).all(), f"Expected monotonic default rates, got {rb_rates.to_dict()}")


if __name__ == "__main__":
    unittest.main()
