"""
Tests for value band scoring and penalty logic.
"""

import pytest

from app.core.scoring_engine import (
    calculate_penalty_points,
    calculate_value_points,
    calculate_ownership_points,
)


class TestValueBandScoring:
    """Tests for value band point assignment."""

    def test_245k_gives_14_points(self):
        """$245,000 (sweet spot 230-260k) => 14 points."""
        assert calculate_value_points(245000) == 14

    def test_230k_gives_14_points(self):
        """$230,000 (lower bound of sweet spot) => 14 points."""
        assert calculate_value_points(230000) == 14

    def test_260k_gives_14_points(self):
        """$260,000 (upper bound of sweet spot) => 14 points."""
        assert calculate_value_points(260000) == 14

    def test_215k_gives_10_points(self):
        """$215,000 (200-229,999 band) => 10 points."""
        assert calculate_value_points(215000) == 10

    def test_200k_gives_10_points(self):
        """$200,000 (lower bound of second band) => 10 points."""
        assert calculate_value_points(200000) == 10

    def test_229999_gives_10_points(self):
        """$229,999 (upper bound of second band) => 10 points."""
        assert calculate_value_points(229999) == 10

    def test_280k_gives_10_points(self):
        """$280,000 (260,001-300,000 band) => 10 points."""
        assert calculate_value_points(280000) == 10

    def test_260001_gives_10_points(self):
        """$260,001 (lower bound of third band) => 10 points."""
        assert calculate_value_points(260001) == 10

    def test_300k_gives_10_points(self):
        """$300,000 (upper bound of third band) => 10 points."""
        assert calculate_value_points(300000) == 10

    def test_150k_gives_5_points(self):
        """$150,000 (25-199,999 band) => 5 points."""
        assert calculate_value_points(150000) == 5

    def test_25k_gives_5_points(self):
        """$25,000 (lower bound of fourth band) => 5 points."""
        assert calculate_value_points(25000) == 5

    def test_199999_gives_5_points(self):
        """$199,999 (upper bound of fourth band) => 5 points."""
        assert calculate_value_points(199999) == 5

    def test_below_25k_gives_0_points(self):
        """Below $25,000 => 0 points."""
        assert calculate_value_points(24999) == 0
        assert calculate_value_points(10000) == 0

    def test_above_300k_gives_0_points(self):
        """Above $300,000 => 0 points."""
        assert calculate_value_points(300001) == 0
        assert calculate_value_points(400000) == 0

    def test_none_value_gives_0_points(self):
        """None value => 0 points."""
        assert calculate_value_points(None) == 0


class TestPenaltyScoring:
    """Tests for high-value property penalty."""

    def test_400k_gives_negative_25_penalty(self):
        """$400,000 (>350k) => -25 penalty."""
        assert calculate_penalty_points(400000) == -25

    def test_360k_gives_negative_25_penalty(self):
        """$360,000 (>350k) => -25 penalty."""
        assert calculate_penalty_points(360000) == -25

    def test_350001_gives_negative_25_penalty(self):
        """$350,001 (just over threshold) => -25 penalty."""
        assert calculate_penalty_points(350001) == -25

    def test_350k_gives_no_penalty(self):
        """$350,000 (exactly at threshold) => 0 penalty."""
        assert calculate_penalty_points(350000) == 0

    def test_349999_gives_no_penalty(self):
        """$349,999 (just under threshold) => 0 penalty."""
        assert calculate_penalty_points(349999) == 0

    def test_245k_gives_no_penalty(self):
        """$245,000 (well under threshold) => 0 penalty."""
        assert calculate_penalty_points(245000) == 0

    def test_none_value_gives_no_penalty(self):
        """None value => 0 penalty."""
        assert calculate_penalty_points(None) == 0


class TestCombinedValueAndPenalty:
    """Tests for combined value points and penalty calculation."""

    def test_400k_net_negative_25(self):
        """$400,000 => 0 value points + (-25) penalty = -25 net."""
        value = 400000
        value_pts = calculate_value_points(value)
        penalty_pts = calculate_penalty_points(value)
        assert value_pts == 0
        assert penalty_pts == -25
        assert value_pts + penalty_pts == -25

    def test_360k_net_negative_25(self):
        """$360,000 => 0 value points + (-25) penalty = -25 net."""
        value = 360000
        value_pts = calculate_value_points(value)
        penalty_pts = calculate_penalty_points(value)
        assert value_pts == 0
        assert penalty_pts == -25
        assert value_pts + penalty_pts == -25

    def test_245k_net_14(self):
        """$245,000 => 14 value points + 0 penalty = 14 net."""
        value = 245000
        value_pts = calculate_value_points(value)
        penalty_pts = calculate_penalty_points(value)
        assert value_pts == 14
        assert penalty_pts == 0
        assert value_pts + penalty_pts == 14


class TestOwnershipScoring:
    """Tests for ownership duration scoring."""

    def test_25_years_gives_20_points(self):
        """25 years ownership => 20 points."""
        assert calculate_ownership_points(25) == 20

    def test_20_years_gives_20_points(self):
        """20 years ownership (boundary) => 20 points."""
        assert calculate_ownership_points(20) == 20

    def test_15_years_gives_10_points(self):
        """15 years ownership => 10 points."""
        assert calculate_ownership_points(15) == 10

    def test_10_years_gives_10_points(self):
        """10 years ownership (boundary) => 10 points."""
        assert calculate_ownership_points(10) == 10

    def test_5_years_gives_0_points(self):
        """5 years ownership => 0 points."""
        assert calculate_ownership_points(5) == 0

    def test_0_years_gives_0_points(self):
        """0 years ownership => 0 points."""
        assert calculate_ownership_points(0) == 0

    def test_none_ownership_gives_0_points(self):
        """None ownership => 0 points."""
        assert calculate_ownership_points(None) == 0

    def test_19_years_gives_10_points(self):
        """19 years (just under 20) => 10 points."""
        assert calculate_ownership_points(19) == 10

    def test_9_years_gives_0_points(self):
        """9 years (just under 10) => 0 points."""
        assert calculate_ownership_points(9) == 0


class TestBoundaryValues:
    """Additional boundary value tests."""

    def test_value_at_exact_boundaries(self):
        """Test exact boundary values for value bands."""
        # Band 1: 230-260k
        assert calculate_value_points(229999) == 10  # Just below
        assert calculate_value_points(230000) == 14  # At lower bound
        assert calculate_value_points(260000) == 14  # At upper bound
        assert calculate_value_points(260001) == 10  # Just above

        # Band 2: 200-229,999
        assert calculate_value_points(199999) == 5   # Just below
        assert calculate_value_points(200000) == 10  # At lower bound

        # Band 3: 260,001-300,000
        assert calculate_value_points(300000) == 10  # At upper bound
        assert calculate_value_points(300001) == 0   # Just above

        # Band 4: 25-199,999
        assert calculate_value_points(24999) == 0    # Just below
        assert calculate_value_points(25000) == 5    # At lower bound
