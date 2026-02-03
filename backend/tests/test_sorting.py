"""
Tests for sorting order stability.

Tests primary sort by Territory_Priority (ascending) and
secondary sort by Knock_Score (descending).
"""

from datetime import date, timedelta

import pandas as pd
import pytest

from app.core.scoring_engine import score


class TestSortingOrder:
    """Tests for sort order correctness."""

    def test_primary_sort_by_territory_ascending(self):
        """Results should be sorted by Territory_Priority ascending."""
        df = pd.DataFrame({
            "owner_name": ["Owner A", "Owner B", "Owner C"],
            "address": ["123 Main", "456 Oak", "789 Elm"],
            "city": ["Spencer", "Moore", "Oklahoma City"],  # 14, 2, 3
            "auction_date": [None, None, None],
            "preforeclosure_date": [None, None, None],
            "list_added_date": [None, None, None],
            "value_or_arv": [None, None, None],
            "ownership_years": [None, None, None],
        })

        result = score(df)

        # Should be ordered: Moore (2), OKC (3), Spencer (14)
        assert result.iloc[0]["city"] == "Moore"
        assert result.iloc[0]["Territory_Priority"] == 2
        assert result.iloc[1]["city"] == "Oklahoma City"
        assert result.iloc[1]["Territory_Priority"] == 3
        assert result.iloc[2]["city"] == "Spencer"
        assert result.iloc[2]["Territory_Priority"] == 14

    def test_secondary_sort_by_knock_score_descending(self):
        """Within same territory, results sorted by Knock_Score descending."""
        today = date.today()
        df = pd.DataFrame({
            "owner_name": ["Owner A", "Owner B", "Owner C"],
            "address": ["123 Main", "456 Oak", "789 Elm"],
            "city": ["Moore", "Moore", "Moore"],  # All same territory (2)
            "auction_date": [
                today + timedelta(days=7),   # 70 urgency pts
                today + timedelta(days=30),  # 55 urgency pts
                None                          # 0 urgency pts
            ],
            "preforeclosure_date": [None, None, None],
            "list_added_date": [None, None, None],
            "value_or_arv": [None, None, None],
            "ownership_years": [None, None, None],
        })

        result = score(df, reference_date=today)

        # All Moore (territory 2), sorted by score descending
        assert result.iloc[0]["Knock_Score"] >= result.iloc[1]["Knock_Score"]
        assert result.iloc[1]["Knock_Score"] >= result.iloc[2]["Knock_Score"]
        # First should have auction in 7 days
        assert result.iloc[0]["Days_To_Auction"] == 7

    def test_stable_sort_maintains_original_order_for_ties(self):
        """Same scores should maintain original input order (stable sort)."""
        df = pd.DataFrame({
            "owner_name": ["Owner A", "Owner B", "Owner C"],
            "address": ["123 Main", "456 Oak", "789 Elm"],
            "city": ["Moore", "Moore", "Moore"],  # All same territory
            "auction_date": [None, None, None],
            "preforeclosure_date": [None, None, None],
            "list_added_date": [None, None, None],
            "value_or_arv": [None, None, None],
            "ownership_years": [None, None, None],
        })

        result = score(df)

        # All have same scores, should maintain A, B, C order
        assert result.iloc[0]["owner_name"] == "Owner A"
        assert result.iloc[1]["owner_name"] == "Owner B"
        assert result.iloc[2]["owner_name"] == "Owner C"

    def test_combined_sorting_territory_then_score(self):
        """Test full sorting with multiple territories and scores."""
        today = date.today()
        df = pd.DataFrame({
            "owner_name": ["A", "B", "C", "D", "E", "F"],
            "address": ["1 SW St", "2 Main", "3 Main", "4 SW St", "5 Main", "6 Main"],
            "city": [
                "Oklahoma City",  # SW = territory 1
                "Moore",          # territory 2
                "Moore",          # territory 2
                "Oklahoma City",  # SW = territory 1
                "Edmond",         # territory 8
                "Edmond",         # territory 8
            ],
            "auction_date": [
                today + timedelta(days=7),   # A: 70 pts
                today + timedelta(days=7),   # B: 70 pts
                today + timedelta(days=60),  # C: 40 pts
                today + timedelta(days=30),  # D: 55 pts
                None,                         # E: 0 pts
                today + timedelta(days=7),   # F: 70 pts
            ],
            "preforeclosure_date": [None] * 6,
            "list_added_date": [None] * 6,
            "value_or_arv": [None] * 6,
            "ownership_years": [None] * 6,
        })

        result = score(df, reference_date=today)

        # Expected order:
        # Territory 1 (OKC SW): A (70+10=80), D (55+10=65) - sorted by score desc
        # Territory 2 (Moore): B (70+9=79), C (40+9=49) - sorted by score desc
        # Territory 8 (Edmond): F (70+5=75), E (0+5=5) - sorted by score desc

        assert result.iloc[0]["owner_name"] == "A"
        assert result.iloc[0]["Territory_Priority"] == 1

        assert result.iloc[1]["owner_name"] == "D"
        assert result.iloc[1]["Territory_Priority"] == 1

        assert result.iloc[2]["owner_name"] == "B"
        assert result.iloc[2]["Territory_Priority"] == 2

        assert result.iloc[3]["owner_name"] == "C"
        assert result.iloc[3]["Territory_Priority"] == 2

        assert result.iloc[4]["owner_name"] == "F"
        assert result.iloc[4]["Territory_Priority"] == 8

        assert result.iloc[5]["owner_name"] == "E"
        assert result.iloc[5]["Territory_Priority"] == 8


class TestSortingWithRealScores:
    """Tests sorting with realistic scoring scenarios."""

    def test_preforeclosure_freshness_affects_sort_order(self):
        """Fresher preforeclosures should score higher."""
        today = date.today()
        df = pd.DataFrame({
            "owner_name": ["Fresh", "Stale"],
            "address": ["1 Main", "2 Main"],
            "city": ["Moore", "Moore"],
            "auction_date": [None, None],
            "preforeclosure_date": [
                today - timedelta(days=5),   # Fresh: 65 urgency pts
                today - timedelta(days=90),  # Stale: 10 urgency pts
            ],
            "list_added_date": [None, None],
            "value_or_arv": [None, None],
            "ownership_years": [None, None],
        })

        result = score(df, reference_date=today)

        # Fresh should come first (higher score)
        assert result.iloc[0]["owner_name"] == "Fresh"
        assert result.iloc[1]["owner_name"] == "Stale"

    def test_auction_urgency_affects_sort_order(self):
        """Closer auctions should score higher."""
        today = date.today()
        df = pd.DataFrame({
            "owner_name": ["Urgent", "NotUrgent"],
            "address": ["1 Main", "2 Main"],
            "city": ["Moore", "Moore"],
            "auction_date": [
                today + timedelta(days=5),   # Urgent: 70 pts
                today + timedelta(days=100), # Not urgent: 25 pts
            ],
            "preforeclosure_date": [None, None],
            "list_added_date": [None, None],
            "value_or_arv": [None, None],
            "ownership_years": [None, None],
        })

        result = score(df, reference_date=today)

        # Urgent should come first
        assert result.iloc[0]["owner_name"] == "Urgent"
        assert result.iloc[1]["owner_name"] == "NotUrgent"


class TestSortingEdgeCases:
    """Edge cases for sorting."""

    def test_empty_dataframe(self):
        """Should handle empty DataFrame."""
        df = pd.DataFrame({
            "owner_name": [],
            "address": [],
            "city": [],
            "auction_date": [],
            "preforeclosure_date": [],
            "list_added_date": [],
            "value_or_arv": [],
            "ownership_years": [],
        })

        result = score(df)
        assert len(result) == 0

    def test_single_row(self):
        """Should handle single row DataFrame."""
        df = pd.DataFrame({
            "owner_name": ["Owner A"],
            "address": ["123 Main"],
            "city": ["Moore"],
            "auction_date": [None],
            "preforeclosure_date": [None],
            "list_added_date": [None],
            "value_or_arv": [None],
            "ownership_years": [None],
        })

        result = score(df)
        assert len(result) == 1
        assert result.iloc[0]["owner_name"] == "Owner A"

    def test_all_same_territory_and_score(self):
        """All identical entries should maintain order."""
        df = pd.DataFrame({
            "owner_name": ["A", "B", "C", "D"],
            "address": ["1 Main", "2 Main", "3 Main", "4 Main"],
            "city": ["Moore", "Moore", "Moore", "Moore"],
            "auction_date": [None, None, None, None],
            "preforeclosure_date": [None, None, None, None],
            "list_added_date": [None, None, None, None],
            "value_or_arv": [None, None, None, None],
            "ownership_years": [None, None, None, None],
        })

        result = score(df)

        # Should maintain A, B, C, D order
        assert list(result["owner_name"]) == ["A", "B", "C", "D"]
