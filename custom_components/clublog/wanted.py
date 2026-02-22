"""Wanted list computation for ClubLog HA Bridge.

Computes "still needed" DXCC/band pairs from the user's DXCC matrix.
Output format is compatible with pskr-ha-bridge's parse_wanted_list().
"""

from __future__ import annotations

# Confirmation thresholds
THRESHOLD_ANY = "any"
THRESHOLD_UNCONFIRMED = "unconfirmed"
THRESHOLD_UNVERIFIED = "unverified"


def compute_wanted_list(
    matrix: dict[str, dict[str, int]],
    dxcc_universe: set[str],
    bands: list[str],
    threshold: str = THRESHOLD_ANY,
) -> set[tuple[str, str]]:
    """Compute DXCC/band pairs still needed.

    Args:
        matrix: DXCC matrix from ClubLog API.
            ``{dxcc_id: {band: status}}`` where status is
            1=confirmed, 2=worked, 3=verified.
        dxcc_universe: Set of DXCC ADIF IDs to check against
            (typically from most_wanted values).
        bands: List of band strings to track (e.g. ``["20m", "40m"]``).
        threshold: What counts as "worked enough":
            - ``"any"`` — needed if not present in matrix at all
            - ``"unconfirmed"`` — needed if not confirmed (status != 1 and != 3)
            - ``"unverified"`` — needed if not verified via LoTW (status != 3)

    Returns:
        Set of ``(dxcc_id, band)`` tuples representing needed slots.
    """
    if not dxcc_universe or not bands:
        return set()

    needed: set[tuple[str, str]] = set()
    bands_lower = [b.lower() for b in bands]

    for dxcc_id in dxcc_universe:
        entity_bands = matrix.get(dxcc_id, {})

        for band in bands_lower:
            status = entity_bands.get(band)

            if threshold == THRESHOLD_ANY:
                # Needed if no status at all for this DXCC/band
                if status is None:
                    needed.add((dxcc_id, band))

            elif threshold == THRESHOLD_UNCONFIRMED:
                # Needed if not confirmed (status 1) or verified (status 3)
                if status not in (1, 3):
                    needed.add((dxcc_id, band))

            elif threshold == THRESHOLD_UNVERIFIED and status != 3:
                # Needed if not verified via LoTW (status 3)
                needed.add((dxcc_id, band))

    return needed


def format_wanted_list(wanted: set[tuple[str, str]]) -> str:
    """Format wanted set to comma-separated string for display/storage.

    Compatible with pskr-ha-bridge's ``parse_wanted_list()`` parser.

    Args:
        wanted: Set of ``(dxcc_code, band)`` tuples.

    Returns:
        Comma-separated string like ``"150:40m,339:15m,339:20m"`` (sorted).
    """
    return ",".join(f"{dxcc}:{band}" for dxcc, band in sorted(wanted))
