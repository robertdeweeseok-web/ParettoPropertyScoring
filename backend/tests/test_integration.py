"""
Integration tests for the Property Scoring Tool.

End-to-end tests covering the full scoring pipeline.
"""

from datetime import date, timedelta

import pandas as pd
import pytest

from app.core.scoring_engine import score, get_summary_stats


class TestFullScoringPipeline:
    """Integration tests for complete scoring workflow."""

    def test_mixed_lead_types_scoring(self):
        """Test scoring with a mix of all lead types."""
        today = date.today()
        df = pd.DataFrame({
            "owner_name": [
                "Foreclosure Owner",
                "Preforeclosure Owner",
                "Equity Owner",
            ],
            "address": [
                "100 SW 10th",      # SW OKC = territory 1
                "200 Main St",      # OKC default NW = territory 3
                "300 Oak Ave",      # Moore = territory 2
            ],
            "city": [
                "Oklahoma City",
                "Oklahoma City",
                "Moore",
            ],
            "auction_date": [
                today + timedelta(days=10),  # Foreclosure
                None,
                None,
            ],
            "preforeclosure_date": [
                None,
                today - timedelta(days=5),   # Fresh preforeclosure
                None,
            ],
            "list_added_date": [None, None, None],
            "value_or_arv": [245000, 280000, 150000],  # 14, 10, 5 pts
            "ownership_years": [25, 15, 5],  # 20, 10, 0 pts
        })

        result = score(df, reference_date=today)

        # Verify lead types
        foreclosure_row = result[result["owner_name"] == "Foreclosure Owner"].iloc[0]
        preforeclosure_row = result[result["owner_name"] == "Preforeclosure Owner"].iloc[0]
        equity_row = result[result["owner_name"] == "Equity Owner"].iloc[0]

        assert foreclosure_row["Lead_Type"] == "AUCTION"
        assert preforeclosure_row["Lead_Type"] == "PREFORECLOSURE"
        assert equity_row["Lead_Type"] == "OTHER"

        # Verify urgency points
        assert foreclosure_row["Urgency_Pts"] == 70  # <=14 days
        assert preforeclosure_row["Urgency_Pts"] == 65  # <=14 days fresh
        assert equity_row["Urgency_Pts"] == 0

        # Verify territory and location points
        assert foreclosure_row["Territory_Priority"] == 1  # SW OKC
        assert foreclosure_row["Location_Pts"] == 10
        assert preforeclosure_row["Territory_Priority"] == 3  # NW OKC
        assert preforeclosure_row["Location_Pts"] == 8
        assert equity_row["Territory_Priority"] == 2  # Moore
        assert equity_row["Location_Pts"] == 9

        # Verify value and ownership points
        assert foreclosure_row["Value_Pts"] == 14
        assert foreclosure_row["Ownership_Pts"] == 20
        assert preforeclosure_row["Value_Pts"] == 10
        assert preforeclosure_row["Ownership_Pts"] == 10
        assert equity_row["Value_Pts"] == 5
        assert equity_row["Ownership_Pts"] == 0

    def test_knock_score_calculation(self):
        """Verify Knock_Score is sum of all components."""
        today = date.today()
        df = pd.DataFrame({
            "owner_name": ["Test Owner"],
            "address": ["100 SW 10th"],
            "city": ["Oklahoma City"],  # SW = territory 1 = 10 location pts
            "auction_date": [today + timedelta(days=7)],  # 70 urgency pts
            "preforeclosure_date": [None],
            "list_added_date": [None],
            "value_or_arv": [245000],  # 14 value pts, 0 penalty
            "ownership_years": [25],   # 20 ownership pts
        })

        result = score(df, reference_date=today)
        row = result.iloc[0]

        expected_score = (
            row["Urgency_Pts"] +      # 70
            row["Ownership_Pts"] +    # 20
            row["Location_Pts"] +     # 10
            row["Value_Pts"] +        # 14
            row["Penalty_Pts"]        # 0
        )

        assert row["Knock_Score"] == expected_score
        assert row["Knock_Score"] == 70 + 20 + 10 + 14 + 0
        assert row["Knock_Score"] == 114

    def test_penalty_reduces_score(self):
        """High value property penalty should reduce score."""
        today = date.today()
        df = pd.DataFrame({
            "owner_name": ["High Value Owner"],
            "address": ["100 SW 10th"],
            "city": ["Oklahoma City"],
            "auction_date": [today + timedelta(days=7)],
            "preforeclosure_date": [None],
            "list_added_date": [None],
            "value_or_arv": [400000],  # Above 350k = -25 penalty
            "ownership_years": [25],
        })

        result = score(df, reference_date=today)
        row = result.iloc[0]

        assert row["Value_Pts"] == 0  # Above 300k band
        assert row["Penalty_Pts"] == -25
        # 70 (urgency) + 20 (ownership) + 10 (location) + 0 (value) - 25 (penalty) = 75
        assert row["Knock_Score"] == 75


class TestSummaryStats:
    """Tests for summary statistics generation."""

    def test_summary_stats_total_rows(self):
        """Summary should include total row count."""
        df = pd.DataFrame({
            "owner_name": ["A", "B", "C"],
            "address": ["1 Main", "2 Main", "3 Main"],
            "city": ["Moore", "Moore", "Moore"],
            "auction_date": [None, None, None],
            "preforeclosure_date": [None, None, None],
            "list_added_date": [None, None, None],
            "value_or_arv": [None, None, None],
            "ownership_years": [None, None, None],
        })

        result = score(df)
        stats = get_summary_stats(result)

        assert stats["total_rows"] == 3

    def test_summary_stats_lead_type_counts(self):
        """Summary should count leads by type."""
        today = date.today()
        df = pd.DataFrame({
            "owner_name": ["A", "B", "C", "D"],
            "address": ["1 Main", "2 Main", "3 Main", "4 Main"],
            "city": ["Moore", "Moore", "Moore", "Moore"],
            "auction_date": [today, today, None, None],
            "preforeclosure_date": [None, None, today, None],
            "list_added_date": [None, None, None, None],
            "value_or_arv": [None, None, None, None],
            "ownership_years": [None, None, None, None],
        })

        result = score(df, reference_date=today)
        stats = get_summary_stats(result)

        assert stats["lead_type_counts"]["AUCTION"] == 2
        assert stats["lead_type_counts"]["PREFORECLOSURE"] == 1
        assert stats["lead_type_counts"]["OTHER"] == 1

    def test_summary_stats_score_statistics(self):
        """Summary should include min/median/max scores."""
        today = date.today()
        df = pd.DataFrame({
            "owner_name": ["A", "B", "C"],
            "address": ["1 SW St", "2 Main", "3 Main"],
            "city": ["Oklahoma City", "Moore", "Moore"],
            "auction_date": [
                today + timedelta(days=7),   # High score
                None,                         # Low score
                today + timedelta(days=100), # Medium score
            ],
            "preforeclosure_date": [None, None, None],
            "list_added_date": [None, None, None],
            "value_or_arv": [245000, None, None],
            "ownership_years": [25, None, None],
        })

        result = score(df, reference_date=today)
        stats = get_summary_stats(result)

        assert "min" in stats["score_stats"]
        assert "median" in stats["score_stats"]
        assert "max" in stats["score_stats"]
        assert stats["score_stats"]["min"] <= stats["score_stats"]["median"]
        assert stats["score_stats"]["median"] <= stats["score_stats"]["max"]

    def test_summary_stats_territory_counts(self):
        """Summary should include territory distribution."""
        df = pd.DataFrame({
            "owner_name": ["A", "B", "C", "D", "E"],
            "address": ["1 Main", "2 Main", "3 Main", "4 Main", "5 Main"],
            "city": ["Moore", "Moore", "Moore", "Edmond", "Norman"],
            "auction_date": [None, None, None, None, None],
            "preforeclosure_date": [None, None, None, None, None],
            "list_added_date": [None, None, None, None, None],
            "value_or_arv": [None, None, None, None, None],
            "ownership_years": [None, None, None, None, None],
        })

        result = score(df)
        stats = get_summary_stats(result)

        assert 2 in stats["territory_counts"]  # Moore
        assert stats["territory_counts"][2] == 3


class TestOutputColumns:
    """Tests to verify all required output columns are present."""

    def test_all_scoring_columns_present(self):
        """Result should have all required scoring columns."""
        df = pd.DataFrame({
            "owner_name": ["Test"],
            "address": ["123 Main"],
            "city": ["Moore"],
            "auction_date": [date.today()],
            "preforeclosure_date": [None],
            "list_added_date": [None],
            "value_or_arv": [200000],
            "ownership_years": [10],
        })

        result = score(df)

        required_columns = [
            "Territory_Priority",
            "Lead_Type",
            "Days_To_Auction",
            "Days_Since_Preforeclosure",
            "Urgency_Pts",
            "Ownership_Pts",
            "Location_Pts",
            "Value_Pts",
            "Penalty_Pts",
            "Knock_Score",
        ]

        for col in required_columns:
            assert col in result.columns, f"Missing column: {col}"

    def test_original_columns_preserved(self):
        """Original input columns should be preserved."""
        df = pd.DataFrame({
            "owner_name": ["Test"],
            "address": ["123 Main"],
            "city": ["Moore"],
            "auction_date": [date.today()],
            "preforeclosure_date": [None],
            "list_added_date": [None],
            "value_or_arv": [200000],
            "ownership_years": [10],
            "extra_column": ["Extra Data"],
        })

        result = score(df)

        assert "owner_name" in result.columns
        assert "address" in result.columns
        assert "city" in result.columns
        assert "extra_column" in result.columns
        assert result.iloc[0]["extra_column"] == "Extra Data"
