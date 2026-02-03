"""
Tests for urgency scoring logic.

Tests auction tier scoring (including past dates) and
preforeclosure freshness tiers (including fallback to list_added_date).
"""

from datetime import date, timedelta

import pandas as pd
import pytest

from app.core.scoring_engine import (
    calculate_days_since_preforeclosure,
    calculate_days_to_auction,
    calculate_urgency_points,
    classify_lead_type,
)


class TestLeadTypeClassification:
    """Tests for lead type classification."""

    def test_foreclosure_when_auction_date_exists(self):
        """Should classify as AUCTION when auction_date exists."""
        row = pd.Series({
            "auction_date": date.today(),
            "preforeclosure_date": None
        })
        assert classify_lead_type(row) == "AUCTION"

    def test_foreclosure_takes_priority_over_preforeclosure(self):
        """AUCTION should take priority when both dates exist."""
        row = pd.Series({
            "auction_date": date.today(),
            "preforeclosure_date": date.today() - timedelta(days=30)
        })
        assert classify_lead_type(row) == "AUCTION"

    def test_preforeclosure_when_only_preforeclosure_date(self):
        """Should classify as PREFORECLOSURE when only preforeclosure_date exists."""
        row = pd.Series({
            "auction_date": None,
            "preforeclosure_date": date.today()
        })
        assert classify_lead_type(row) == "PREFORECLOSURE"

    def test_equity_when_no_dates(self):
        """Should classify as OTHER when no relevant dates exist."""
        row = pd.Series({
            "auction_date": None,
            "preforeclosure_date": None
        })
        assert classify_lead_type(row) == "OTHER"


class TestDaysToAuction:
    """Tests for days to auction calculation."""

    def test_auction_in_future(self):
        """Should return positive days for future auction."""
        today = date.today()
        auction = today + timedelta(days=10)
        assert calculate_days_to_auction(auction, today) == 10

    def test_auction_in_past(self):
        """Should return negative days for past auction."""
        today = date.today()
        auction = today - timedelta(days=5)
        assert calculate_days_to_auction(auction, today) == -5

    def test_auction_today(self):
        """Should return 0 for auction today."""
        today = date.today()
        assert calculate_days_to_auction(today, today) == 0

    def test_none_auction_date(self):
        """Should return None for no auction date."""
        assert calculate_days_to_auction(None) is None


class TestDaysSincePreforeclosure:
    """Tests for days since preforeclosure calculation."""

    def test_preforeclosure_date_used_first(self):
        """Should use preforeclosure_date when available."""
        today = date.today()
        preforeclosure = today - timedelta(days=10)
        list_added = today - timedelta(days=5)
        result = calculate_days_since_preforeclosure(preforeclosure, list_added, today)
        assert result == 10

    def test_fallback_to_list_added_date(self):
        """Should fall back to list_added_date when no preforeclosure_date."""
        today = date.today()
        list_added = today - timedelta(days=7)
        result = calculate_days_since_preforeclosure(None, list_added, today)
        assert result == 7

    def test_none_when_no_dates(self):
        """Should return None when no dates available."""
        result = calculate_days_since_preforeclosure(None, None)
        assert result is None


class TestForeclosureUrgencyPoints:
    """Tests for AUCTION urgency point tiers."""

    def test_auction_7_days_gives_70_points(self):
        """Auction within 14 days => 70 points."""
        assert calculate_urgency_points("AUCTION", 7, None) == 70

    def test_auction_14_days_gives_70_points(self):
        """Auction exactly at 14 days => 70 points."""
        assert calculate_urgency_points("AUCTION", 14, None) == 70

    def test_auction_20_days_gives_55_points(self):
        """Auction 15-30 days => 55 points."""
        assert calculate_urgency_points("AUCTION", 20, None) == 55

    def test_auction_30_days_gives_55_points(self):
        """Auction exactly at 30 days => 55 points."""
        assert calculate_urgency_points("AUCTION", 30, None) == 55

    def test_auction_45_days_gives_40_points(self):
        """Auction 31-60 days => 40 points."""
        assert calculate_urgency_points("AUCTION", 45, None) == 40

    def test_auction_60_days_gives_40_points(self):
        """Auction exactly at 60 days => 40 points."""
        assert calculate_urgency_points("AUCTION", 60, None) == 40

    def test_auction_90_days_gives_25_points(self):
        """Auction 61-120 days => 25 points."""
        assert calculate_urgency_points("AUCTION", 90, None) == 25

    def test_auction_120_days_gives_25_points(self):
        """Auction exactly at 120 days => 25 points."""
        assert calculate_urgency_points("AUCTION", 120, None) == 25

    def test_auction_150_days_gives_10_points(self):
        """Auction >120 days => 10 points."""
        assert calculate_urgency_points("AUCTION", 150, None) == 10

    def test_past_auction_gives_15_points(self):
        """Past auction date (redemption) => 15 points."""
        assert calculate_urgency_points("AUCTION", -5, None) == 15
        assert calculate_urgency_points("AUCTION", -30, None) == 15

    def test_foreclosure_no_days_gives_0_points(self):
        """Foreclosure with no days_to_auction => 0 points."""
        assert calculate_urgency_points("AUCTION", None, None) == 0


class TestPreforeclosureUrgencyPoints:
    """Tests for PREFORECLOSURE urgency point tiers."""

    def test_preforeclosure_10_days_gives_65_points(self):
        """Preforeclosure <=14 days old => 65 points (freshest)."""
        assert calculate_urgency_points("PREFORECLOSURE", None, 10) == 65

    def test_preforeclosure_14_days_gives_65_points(self):
        """Preforeclosure exactly 14 days old => 65 points."""
        assert calculate_urgency_points("PREFORECLOSURE", None, 14) == 65

    def test_preforeclosure_20_days_gives_45_points(self):
        """Preforeclosure 15-30 days old => 45 points."""
        assert calculate_urgency_points("PREFORECLOSURE", None, 20) == 45

    def test_preforeclosure_30_days_gives_45_points(self):
        """Preforeclosure exactly 30 days old => 45 points."""
        assert calculate_urgency_points("PREFORECLOSURE", None, 30) == 45

    def test_preforeclosure_45_days_gives_30_points(self):
        """Preforeclosure 31-60 days old => 30 points."""
        assert calculate_urgency_points("PREFORECLOSURE", None, 45) == 30

    def test_preforeclosure_60_days_gives_30_points(self):
        """Preforeclosure exactly 60 days old => 30 points."""
        assert calculate_urgency_points("PREFORECLOSURE", None, 60) == 30

    def test_preforeclosure_90_days_gives_10_points(self):
        """Preforeclosure >60 days old => 10 points."""
        assert calculate_urgency_points("PREFORECLOSURE", None, 90) == 10

    def test_preforeclosure_no_date_gives_10_points(self):
        """Preforeclosure with no date available => 10 points."""
        assert calculate_urgency_points("PREFORECLOSURE", None, None) == 10


class TestEquityUrgencyPoints:
    """Tests for OTHER urgency points."""

    def test_equity_gives_0_points(self):
        """OTHER leads always get 0 urgency points."""
        assert calculate_urgency_points("OTHER", None, None) == 0
        assert calculate_urgency_points("OTHER", 10, None) == 0
        assert calculate_urgency_points("OTHER", None, 10) == 0


class TestUrgencyEdgeCases:
    """Tests for edge cases in urgency scoring."""

    def test_boundary_at_0_days_auction(self):
        """Auction today (0 days) => 70 points."""
        assert calculate_urgency_points("AUCTION", 0, None) == 70

    def test_boundary_at_15_days_auction(self):
        """Auction at 15 days => 55 points (second tier)."""
        assert calculate_urgency_points("AUCTION", 15, None) == 55

    def test_boundary_at_31_days_auction(self):
        """Auction at 31 days => 40 points (third tier)."""
        assert calculate_urgency_points("AUCTION", 31, None) == 40

    def test_boundary_at_61_days_auction(self):
        """Auction at 61 days => 25 points (fourth tier)."""
        assert calculate_urgency_points("AUCTION", 61, None) == 25

    def test_boundary_at_121_days_auction(self):
        """Auction at 121 days => 10 points (fifth tier)."""
        assert calculate_urgency_points("AUCTION", 121, None) == 10

    def test_preforeclosure_boundary_at_0_days(self):
        """Preforeclosure 0 days old => 65 points."""
        assert calculate_urgency_points("PREFORECLOSURE", None, 0) == 65

    def test_preforeclosure_boundary_at_15_days(self):
        """Preforeclosure 15 days old => 45 points (second tier)."""
        assert calculate_urgency_points("PREFORECLOSURE", None, 15) == 45

    def test_preforeclosure_boundary_at_31_days(self):
        """Preforeclosure 31 days old => 30 points (third tier)."""
        assert calculate_urgency_points("PREFORECLOSURE", None, 31) == 30

    def test_preforeclosure_boundary_at_61_days(self):
        """Preforeclosure 61 days old => 10 points (fourth tier)."""
        assert calculate_urgency_points("PREFORECLOSURE", None, 61) == 10
