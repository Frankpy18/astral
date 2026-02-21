"""
progressions.py — Secondary progressions (day-for-a-year),
solar arc directions, and tertiary progressions.
"""

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from astral.config import PLANETS, TRANSIT_PLANETS
from astral.ephemeris import datetime_to_jd, jd_to_datetime
from astral.positions import all_planet_positions, get_planet_longitude
from astral.houses import calculate_houses
from astral.utils import normalize360


def secondary_progressions(natal_chart: Dict[str, Any],
                           target_year: int) -> Dict[str, Any]:
    """
    Calculate secondary progressions for a target year.

    Method: Day-for-a-year. Each day after birth = one year of life.
    For a target year, the progressed date is:
      natal_date + (target_year - birth_year) days

    Args:
        natal_chart: Natal chart dict from build_natal_chart
        target_year: Year to calculate progressions for

    Returns:
        Dict with progressed positions, houses, and metadata
    """
    birth_dt = natal_chart["datetime_utc"]
    birth_year = birth_dt.year

    # Age in years at the start of target year
    age = target_year - birth_year

    # Progressed JD = natal JD + age days
    natal_jd = natal_chart["jd"]
    progressed_jd = natal_jd + age

    # Calculate progressed positions
    prog_positions = all_planet_positions(progressed_jd)

    # Calculate progressed houses (at birth location)
    prog_houses = calculate_houses(
        progressed_jd,
        natal_chart["lat"],
        natal_chart["lon"],
        natal_chart["houses"]["system_name"]
    )

    prog_dt = jd_to_datetime(progressed_jd)

    return {
        "type": "secondary",
        "target_year": target_year,
        "progressed_date": prog_dt.strftime("%Y-%m-%d %H:%M:%S"),
        "progressed_jd": progressed_jd,
        "positions": prog_positions,
        "houses": prog_houses,
        "age": age,
    }


def solar_arc_directions(natal_chart: Dict[str, Any],
                         target_year: int) -> Dict[str, Any]:
    """
    Calculate solar arc directions for a target year.

    Method: The arc = progressed Sun's longitude - natal Sun's longitude.
    All natal positions are advanced by this arc.

    Args:
        natal_chart: Natal chart dict
        target_year: Year to calculate for

    Returns:
        Dict with directed positions
    """
    # First get secondary progressed Sun
    sec_prog = secondary_progressions(natal_chart, target_year)
    prog_sun_lon = sec_prog["positions"]["Sun"]["lon"]
    natal_sun_lon = natal_chart["positions"]["Sun"]["lon"]

    # Solar arc
    arc = normalize360(prog_sun_lon - natal_sun_lon)

    # Apply arc to all natal positions
    directed_positions = {}
    for name, pos in natal_chart["positions"].items():
        directed_lon = normalize360(pos["lon"] + arc)
        directed_positions[name] = {
            **pos,
            "lon": directed_lon,
            "natal_lon": pos["lon"],
            "arc": arc,
        }

    # Directed angles
    directed_angles = {}
    for name, deg in natal_chart["angular_points"].items():
        directed_angles[name] = normalize360(deg + arc)

    return {
        "type": "solar_arc",
        "target_year": target_year,
        "arc": arc,
        "positions": directed_positions,
        "angular_points": directed_angles,
    }


def tertiary_progressions(natal_chart: Dict[str, Any],
                          target_year: int) -> Dict[str, Any]:
    """
    Calculate tertiary progressions for a target year.

    Method: One lunar month (27.321661 days) after birth = one year of life.

    Args:
        natal_chart: Natal chart dict
        target_year: Year to calculate for

    Returns:
        Dict with progressed positions
    """
    LUNAR_MONTH = 27.321661  # Sidereal lunar month in days

    birth_year = natal_chart["datetime_utc"].year
    age = target_year - birth_year

    natal_jd = natal_chart["jd"]
    progressed_jd = natal_jd + (age * LUNAR_MONTH / 365.25) * age

    # A simpler approach: each lunar month = 1 year
    progressed_jd = natal_jd + age * LUNAR_MONTH

    prog_positions = all_planet_positions(progressed_jd)

    return {
        "type": "tertiary",
        "target_year": target_year,
        "progressed_jd": progressed_jd,
        "positions": prog_positions,
        "age": age,
    }
