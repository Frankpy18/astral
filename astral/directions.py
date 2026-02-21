"""
directions.py — Primary directions, proportional directions,
and Vehlow-style directions.
"""

from typing import Any, Dict, Optional

from astral.config import PLANETS
from astral.positions import all_planet_positions
from astral.ephemeris import datetime_to_jd
from astral.utils import normalize360


def primary_directions(natal_chart: Dict[str, Any],
                       target_year: int,
                       key: str = "Ptolemy") -> Dict[str, Any]:
    """
    Calculate primary directions for a target year.

    Primary directions use the diurnal motion of the celestial sphere.
    The "key" determines how many degrees of right ascension correspond
    to one year of life.

    Keys:
      - "Ptolemy": 1° of RA = 1 year (Ptolemaic key)
      - "Naibod": Mean solar motion = 0.9856° per year
      - "Cardan": 0.8° per year

    Args:
        natal_chart: Natal chart dict
        target_year: Year to calculate for
        key: Direction key name

    Returns:
        Dict with directed positions
    """
    keys = {
        "Ptolemy": 1.0,
        "Naibod": 0.9856,
        "Cardan": 0.8,
    }

    rate = keys.get(key, 1.0)  # degrees of RA per year

    birth_year = natal_chart["datetime_utc"].year
    age = target_year - birth_year
    arc = age * rate

    # Apply arc to all natal positions (simplified: in ecliptic longitude)
    directed_positions = {}
    for name, pos in natal_chart["positions"].items():
        directed_positions[name] = {
            "lon": normalize360(pos["lon"] + arc),
            "natal_lon": pos["lon"],
            "arc": arc,
        }

    directed_angles = {}
    for name, deg in natal_chart["angular_points"].items():
        directed_angles[name] = normalize360(deg + arc)

    return {
        "type": "primary_direction",
        "key": key,
        "rate": rate,
        "target_year": target_year,
        "age": age,
        "arc": arc,
        "positions": directed_positions,
        "angular_points": directed_angles,
    }


def proportional_directions(natal_chart: Dict[str, Any],
                            target_year: int) -> Dict[str, Any]:
    """
    Calculate proportional directions.

    Uses the actual solar arc for the first year of life as the base rate,
    then proportionally extends it.
    """
    natal_jd = natal_chart["jd"]

    # Get Sun position at birth and one day later
    from astral.positions import get_planet_longitude
    sun_birth = get_planet_longitude(natal_jd, "Sun")
    sun_day1 = get_planet_longitude(natal_jd + 1.0, "Sun")

    # Solar motion in first day = rate per year
    rate = normalize360(sun_day1 - sun_birth)
    if rate > 180:
        rate = rate - 360  # Handle retrograde (shouldn't happen for Sun)

    birth_year = natal_chart["datetime_utc"].year
    age = target_year - birth_year
    arc = age * rate

    directed_positions = {}
    for name, pos in natal_chart["positions"].items():
        directed_positions[name] = {
            "lon": normalize360(pos["lon"] + arc),
            "natal_lon": pos["lon"],
            "arc": arc,
        }

    return {
        "type": "proportional_direction",
        "target_year": target_year,
        "age": age,
        "rate": rate,
        "arc": arc,
        "positions": directed_positions,
    }
