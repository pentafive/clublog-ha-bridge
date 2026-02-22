"""Tests for wanted list computation.

Tests compute_wanted_list() and format_wanted_list() without
requiring Home Assistant (runs on Python 3.10+).
"""

import pytest

# Import pure functions — no HA dependency
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "custom_components", "clublog"))
from wanted import (  # noqa: E402
    THRESHOLD_ANY,
    THRESHOLD_UNCONFIRMED,
    THRESHOLD_UNVERIFIED,
    compute_wanted_list,
    format_wanted_list,
)


@pytest.fixture
def small_universe():
    """Small DXCC universe for focused tests."""
    return {"1", "100", "200", "291", "500"}


@pytest.fixture
def default_bands():
    """Default tracked bands."""
    return ["20m", "40m", "80m"]


class TestComputeWantedListThresholdAny:
    """Tests for THRESHOLD_ANY: needed if not present in matrix."""

    def test_empty_matrix_all_needed(self, small_universe, default_bands):
        """Empty matrix means every DXCC/band combo is needed."""
        result = compute_wanted_list({}, small_universe, default_bands, THRESHOLD_ANY)
        assert len(result) == len(small_universe) * len(default_bands)

    def test_fully_worked_matrix(self, default_bands):
        """All DXCC/band combos present means nothing needed."""
        universe = {"1", "100"}
        matrix = {
            "1": {"20m": 2, "40m": 2, "80m": 2},
            "100": {"20m": 1, "40m": 1, "80m": 3},
        }
        result = compute_wanted_list(matrix, universe, default_bands, THRESHOLD_ANY)
        assert len(result) == 0

    def test_partial_matrix(self, default_bands):
        """Some bands worked, some not."""
        universe = {"1", "100"}
        matrix = {
            "1": {"20m": 2},  # only 20m worked → need 40m, 80m
            # 100 not in matrix → need all 3
        }
        result = compute_wanted_list(matrix, universe, default_bands, THRESHOLD_ANY)
        assert ("1", "40m") in result
        assert ("1", "80m") in result
        assert ("1", "20m") not in result  # already worked
        assert ("100", "20m") in result
        assert ("100", "40m") in result
        assert ("100", "80m") in result
        assert len(result) == 5

    def test_status_value_irrelevant(self, default_bands):
        """Any status (1, 2, or 3) counts as 'present' for threshold any."""
        universe = {"1"}
        matrix = {"1": {"20m": 1, "40m": 2, "80m": 3}}
        result = compute_wanted_list(matrix, universe, default_bands, THRESHOLD_ANY)
        assert len(result) == 0

    def test_with_sample_matrix(self, sample_matrix, small_universe, default_bands):
        """Test against the shared sample_matrix fixture."""
        result = compute_wanted_list(
            sample_matrix, small_universe, default_bands, THRESHOLD_ANY
        )
        # Entity "1" has 20m and 40m → needs 80m
        assert ("1", "80m") in result
        assert ("1", "20m") not in result
        assert ("1", "40m") not in result
        # Entity "500" not in matrix → needs all 3
        assert ("500", "20m") in result
        assert ("500", "40m") in result
        assert ("500", "80m") in result


class TestComputeWantedListThresholdUnconfirmed:
    """Tests for THRESHOLD_UNCONFIRMED: needed if not confirmed/verified."""

    def test_worked_only_still_needed(self, default_bands):
        """Status 2 (worked, not confirmed) counts as needed."""
        universe = {"1"}
        matrix = {"1": {"20m": 2, "40m": 1, "80m": 3}}
        result = compute_wanted_list(
            matrix, universe, default_bands, THRESHOLD_UNCONFIRMED
        )
        assert ("1", "20m") in result  # status 2 → needed
        assert ("1", "40m") not in result  # status 1 (confirmed) → not needed
        assert ("1", "80m") not in result  # status 3 (verified) → not needed

    def test_missing_band_also_needed(self, default_bands):
        """Band not in matrix is also needed (status is None)."""
        universe = {"1"}
        matrix = {"1": {"20m": 1}}  # 40m and 80m missing
        result = compute_wanted_list(
            matrix, universe, default_bands, THRESHOLD_UNCONFIRMED
        )
        assert ("1", "40m") in result
        assert ("1", "80m") in result
        assert ("1", "20m") not in result

    def test_empty_matrix_all_needed(self, small_universe, default_bands):
        """Empty matrix means everything is needed."""
        result = compute_wanted_list(
            {}, small_universe, default_bands, THRESHOLD_UNCONFIRMED
        )
        assert len(result) == len(small_universe) * len(default_bands)


class TestComputeWantedListThresholdUnverified:
    """Tests for THRESHOLD_UNVERIFIED: needed if not LoTW verified."""

    def test_confirmed_still_needed(self, default_bands):
        """Status 1 (confirmed) counts as needed — only 3 (verified) is sufficient."""
        universe = {"1"}
        matrix = {"1": {"20m": 1, "40m": 2, "80m": 3}}
        result = compute_wanted_list(
            matrix, universe, default_bands, THRESHOLD_UNVERIFIED
        )
        assert ("1", "20m") in result  # status 1 → needed (not verified)
        assert ("1", "40m") in result  # status 2 → needed
        assert ("1", "80m") not in result  # status 3 → verified, not needed

    def test_all_verified(self, default_bands):
        """All bands verified means nothing needed."""
        universe = {"1"}
        matrix = {"1": {"20m": 3, "40m": 3, "80m": 3}}
        result = compute_wanted_list(
            matrix, universe, default_bands, THRESHOLD_UNVERIFIED
        )
        assert len(result) == 0


class TestComputeWantedListEdgeCases:
    """Edge cases for compute_wanted_list."""

    def test_empty_universe(self, default_bands):
        """Empty universe produces empty result."""
        result = compute_wanted_list({"1": {"20m": 2}}, set(), default_bands)
        assert len(result) == 0

    def test_empty_bands(self, small_universe):
        """Empty bands list produces empty result."""
        result = compute_wanted_list({"1": {"20m": 2}}, small_universe, [])
        assert len(result) == 0

    def test_case_insensitive_bands(self):
        """Band names should be normalized to lowercase."""
        universe = {"1"}
        matrix = {"1": {"20m": 1}}
        result = compute_wanted_list(matrix, universe, ["20M", "40M"], THRESHOLD_ANY)
        assert ("1", "20m") not in result  # present in matrix
        assert ("1", "40m") in result  # not in matrix

    def test_matrix_dxcc_not_in_universe(self, default_bands):
        """DXCC in matrix but not in universe should be ignored."""
        universe = {"100"}
        matrix = {"1": {"20m": 1}, "100": {"20m": 2}}
        result = compute_wanted_list(matrix, universe, default_bands, THRESHOLD_ANY)
        # Only entity 100 is in universe
        assert all(dxcc == "100" for dxcc, _ in result)

    def test_single_band(self, small_universe):
        """Single band tracking."""
        result = compute_wanted_list({}, small_universe, ["20m"], THRESHOLD_ANY)
        assert len(result) == len(small_universe)
        assert all(band == "20m" for _, band in result)

    def test_unknown_status_values(self, default_bands):
        """Unknown status values (e.g. 0, 4, 99) should be handled gracefully."""
        universe = {"1"}
        # Status 99 is not a known value but shouldn't crash
        matrix = {"1": {"20m": 99}}
        result_any = compute_wanted_list(
            matrix, universe, default_bands, THRESHOLD_ANY
        )
        # For threshold "any", status 99 is still "present"
        assert ("1", "20m") not in result_any

        result_unconfirmed = compute_wanted_list(
            matrix, universe, default_bands, THRESHOLD_UNCONFIRMED
        )
        # Status 99 is not in (1, 3), so still needed
        assert ("1", "20m") in result_unconfirmed


class TestFormatWantedList:
    """Tests for format_wanted_list."""

    def test_empty_set(self):
        """Empty set produces empty string."""
        assert format_wanted_list(set()) == ""

    def test_single_pair(self):
        """Single pair formatted correctly."""
        result = format_wanted_list({("339", "20m")})
        assert result == "339:20m"

    def test_multiple_pairs_sorted(self):
        """Multiple pairs are sorted alphabetically."""
        wanted = {("339", "20m"), ("150", "40m"), ("339", "15m")}
        result = format_wanted_list(wanted)
        assert result == "150:40m,339:15m,339:20m"

    def test_round_trip_with_pskr_format(self):
        """Output should be parseable by pskr's parse_wanted_list.

        pskr splits by comma, then by colon, strips whitespace, lowercases band.
        """
        wanted = {("150", "40m"), ("339", "20m"), ("291", "80m")}
        formatted = format_wanted_list(wanted)

        # Simulate pskr's parse_wanted_list logic
        parsed = set()
        for item in formatted.split(","):
            parts = item.split(":", 1)
            dxcc = parts[0].strip()
            band = parts[1].strip().lower()
            parsed.add((dxcc, band))

        assert parsed == wanted

    def test_bands_always_lowercase(self):
        """Bands in output are lowercase (matching input from compute_wanted_list)."""
        wanted = {("100", "20m"), ("200", "40m")}
        result = format_wanted_list(wanted)
        for pair in result.split(","):
            _, band = pair.split(":")
            assert band == band.lower()


class TestIntegrationScenarios:
    """Integration-level tests combining compute + format."""

    def test_realistic_scenario(self, sample_matrix, sample_most_wanted):
        """Realistic scenario with sample data."""
        universe = set(sample_most_wanted.values())
        bands = ["20m", "40m", "80m", "15m", "10m"]
        wanted = compute_wanted_list(
            sample_matrix, universe, bands, THRESHOLD_ANY
        )
        formatted = format_wanted_list(wanted)

        # Should produce non-empty output
        assert len(wanted) > 0
        assert ":" in formatted
        assert "," in formatted

        # All output pairs should have valid format
        for pair in formatted.split(","):
            parts = pair.split(":")
            assert len(parts) == 2
            assert parts[0].strip()  # DXCC not empty
            assert parts[1].strip()  # band not empty

    def test_empty_result_formatted(self):
        """Fully-worked matrix produces empty formatted string."""
        universe = {"1"}
        matrix = {"1": {"20m": 2, "40m": 1}}
        wanted = compute_wanted_list(matrix, universe, ["20m", "40m"], THRESHOLD_ANY)
        assert format_wanted_list(wanted) == ""

    def test_unconfirmed_gives_more_than_any(self, sample_matrix):
        """Unconfirmed threshold should yield >= any threshold results."""
        universe = set(sample_matrix.keys())
        bands = ["20m", "40m", "80m"]
        any_result = compute_wanted_list(
            sample_matrix, universe, bands, THRESHOLD_ANY
        )
        unconfirmed_result = compute_wanted_list(
            sample_matrix, universe, bands, THRESHOLD_UNCONFIRMED
        )
        # Unconfirmed is stricter — everything in "any" is also in "unconfirmed"
        # plus slots that are worked (status 2) but not confirmed
        assert any_result <= unconfirmed_result

    def test_unverified_gives_most(self, sample_matrix):
        """Unverified threshold should yield >= unconfirmed >= any."""
        universe = set(sample_matrix.keys())
        bands = ["20m", "40m", "80m"]
        any_result = compute_wanted_list(
            sample_matrix, universe, bands, THRESHOLD_ANY
        )
        unconfirmed_result = compute_wanted_list(
            sample_matrix, universe, bands, THRESHOLD_UNCONFIRMED
        )
        unverified_result = compute_wanted_list(
            sample_matrix, universe, bands, THRESHOLD_UNVERIFIED
        )
        assert any_result <= unconfirmed_result <= unverified_result
