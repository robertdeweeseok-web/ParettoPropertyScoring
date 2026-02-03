"""
Tests for territory assignment logic.

Tests OKC direction parsing (NE/SW/default NW) and city mapping.
"""

import pytest

from app.core.territory import (
    assign_territory,
    get_location_points,
    has_standalone_s,
)


class TestStandaloneS:
    """Tests for standalone 'S' token detection."""

    def test_standalone_s_at_start(self):
        """'S' at start of address should match."""
        assert has_standalone_s("S Main Street") is True

    def test_standalone_s_in_middle(self):
        """'S' in middle of address should match."""
        assert has_standalone_s("123 S Main Street") is True

    def test_s_with_period_should_not_match(self):
        """'S.' should not match."""
        assert has_standalone_s("123 S. Main Street") is False

    def test_sw_should_not_match_standalone(self):
        """SW should not match as standalone S."""
        assert has_standalone_s("123 SW Main Street") is False

    def test_se_should_not_match_standalone(self):
        """SE should not match as standalone S."""
        assert has_standalone_s("123 SE Main Street") is False

    def test_south_should_not_match(self):
        """'South' should not match as standalone S."""
        assert has_standalone_s("123 South Main Street") is False

    def test_case_insensitive(self):
        """Should match regardless of case."""
        assert has_standalone_s("123 s Main Street") is True

    def test_no_s_at_all(self):
        """Address without S should not match."""
        assert has_standalone_s("123 Main Street NW") is False


class TestOKCTerritory:
    """Tests for Oklahoma City territory assignment."""

    def test_okc_ne_address_returns_16(self):
        """OKC + 'NE' in address => 16 (deprioritized)."""
        assert assign_territory("Oklahoma City", "123 NE 45th Street") == 16

    def test_okc_sw_address_returns_1(self):
        """OKC + 'SW' in address => 1 (top priority)."""
        assert assign_territory("Oklahoma City", "456 SW 59th Street") == 1

    def test_okc_standalone_s_returns_1(self):
        """OKC + standalone 'S' token => 1 (treated as SW area)."""
        assert assign_territory("Oklahoma City", "789 S May Avenue") == 1

    def test_okc_no_direction_returns_3(self):
        """OKC + no direction => 3 (default NW)."""
        assert assign_territory("Oklahoma City", "100 Main Street") == 3

    def test_okc_se_defaults_to_nw(self):
        """OKC + 'SE' in address => 3 (defaults to NW per spec)."""
        assert assign_territory("Oklahoma City", "200 SE 29th Street") == 3

    def test_okc_nw_explicit_returns_3(self):
        """OKC + explicit 'NW' => 3."""
        assert assign_territory("Oklahoma City", "300 NW 10th Street") == 3

    def test_okc_n_only_returns_3(self):
        """OKC + 'N' only (not NE/NW) => 3 (default NW)."""
        assert assign_territory("Oklahoma City", "400 N Western Avenue") == 3

    def test_okc_case_insensitive(self):
        """City name matching should be case insensitive."""
        assert assign_territory("OKLAHOMA CITY", "123 NE 45th Street") == 16
        assert assign_territory("oklahoma city", "456 SW 59th Street") == 1


class TestCityMapping:
    """Tests for city-to-territory mapping."""

    def test_moore_returns_2(self):
        assert assign_territory("Moore", "Any Address") == 2

    def test_midwest_city_returns_4(self):
        assert assign_territory("Midwest City", "Any Address") == 4

    def test_del_city_returns_5(self):
        assert assign_territory("Del City", "Any Address") == 5

    def test_newalla_returns_6(self):
        assert assign_territory("Newalla", "Any Address") == 6

    def test_choctaw_returns_7(self):
        assert assign_territory("Choctaw", "Any Address") == 7

    def test_edmond_returns_8(self):
        assert assign_territory("Edmond", "Any Address") == 8

    def test_mustang_returns_9(self):
        assert assign_territory("Mustang", "Any Address") == 9

    def test_norman_returns_10(self):
        assert assign_territory("Norman", "Any Address") == 10

    def test_el_reno_returns_11(self):
        assert assign_territory("El Reno", "Any Address") == 11

    def test_noble_returns_12(self):
        assert assign_territory("Noble", "Any Address") == 12

    def test_shawnee_returns_13(self):
        assert assign_territory("Shawnee", "Any Address") == 13

    def test_spencer_returns_14(self):
        assert assign_territory("Spencer", "Any Address") == 14

    def test_unknown_city_returns_16(self):
        """Unknown cities should return 16."""
        assert assign_territory("Tulsa", "Any Address") == 16
        assert assign_territory("Dallas", "Any Address") == 16
        assert assign_territory("Unknown City", "Any Address") == 16

    def test_city_case_insensitive(self):
        """City matching should be case insensitive."""
        assert assign_territory("MOORE", "Any Address") == 2
        assert assign_territory("moore", "Any Address") == 2
        assert assign_territory("Moore", "Any Address") == 2


class TestLocationPoints:
    """Tests for territory priority to location points mapping."""

    def test_priority_1_gives_10_points(self):
        assert get_location_points(1) == 10

    def test_priority_2_gives_9_points(self):
        assert get_location_points(2) == 9

    def test_priority_3_gives_8_points(self):
        assert get_location_points(3) == 8

    def test_priority_4_gives_7_points(self):
        assert get_location_points(4) == 7

    def test_priority_5_gives_6_points(self):
        assert get_location_points(5) == 6

    def test_priorities_6_to_10_give_5_points(self):
        for priority in range(6, 11):
            assert get_location_points(priority) == 5

    def test_priorities_11_12_give_4_points(self):
        assert get_location_points(11) == 4
        assert get_location_points(12) == 4

    def test_priority_13_gives_3_points(self):
        assert get_location_points(13) == 3

    def test_priority_14_gives_2_points(self):
        assert get_location_points(14) == 2

    def test_priority_16_gives_0_points(self):
        assert get_location_points(16) == 0


class TestEdgeCases:
    """Tests for edge cases and error handling."""

    def test_empty_city(self):
        """Empty city should return default priority."""
        assert assign_territory("", "123 Main St") == 16

    def test_none_city(self):
        """None city should be handled gracefully."""
        assert assign_territory(None, "123 Main St") == 16

    def test_empty_address(self):
        """Empty address should still work for city lookup."""
        assert assign_territory("Moore", "") == 2

    def test_none_address(self):
        """None address should be handled gracefully."""
        assert assign_territory("Moore", None) == 2

    def test_whitespace_city(self):
        """Whitespace in city name should be handled."""
        assert assign_territory("  Moore  ", "Any Address") == 2
