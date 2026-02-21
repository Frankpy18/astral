"""
returns.py — Solar return calculation.
Finds the exact time when the Sun returns to its natal position
and builds the return chart at a specified location.
"""

from datetime import datetime, timezone
from typing import Any, Dict, Optional

from astral.config import PLANETS
from astral.ephemeris import datetime_to_jd, jd_to_datetime
from astral.positions import get_planet_longitude, all_planet_positions
from astral.houses import calculate_houses
from astral.utils import normalize360, angular_distance


def find_solar_return_jd(natal_sun_lon: float, year: int,
                         tolerance: float = 0.0001,
                         max_iterations: int = 100) -> float:
    """
    Find the exact Julian Day when the Sun returns to its natal longitude
    in a given year.

    Uses bisection method for precision.
    """
    # Start search from beginning of the year
    jd_start = datetime_to_jd(datetime(year, 1, 1, 0, 0, 0, tzinfo=timezone.utc))
    jd_end = datetime_to_jd(datetime(year, 12, 31, 23, 59, 59, tzinfo=timezone.utc))

    # First, find approximate JD by scanning day by day
    best_jd = jd_start
    best_diff = 999.0

    current_jd = jd_start
    while current_jd <= jd_end:
        sun_lon = get_planet_longitude(current_jd, "Sun")
        diff = angular_distance(sun_lon, natal_sun_lon)

        if diff < best_diff:
            best_diff = diff
            best_jd = current_jd

        if diff < 1.0:
            break

        current_jd += 1.0  # Step by 1 day

    # Now refine with bisection in a ±2 day window
    search_start = best_jd - 2.0
    search_end = best_jd + 2.0

    for _ in range(max_iterations):
        jd_mid = (search_start + search_end) / 2.0
        sun_lon = get_planet_longitude(jd_mid, "Sun")
        diff = sun_lon - natal_sun_lon

        # Handle wrap-around
        if diff > 180:
            diff -= 360
        elif diff < -180:
            diff += 360

        if abs(diff) < tolerance:
            return jd_mid

        if diff > 0:
            search_end = jd_mid
        else:
            search_start = jd_mid

    return (search_start + search_end) / 2.0


def solar_return(natal_chart: Dict[str, Any],
                 year: int,
                 location: Optional[Dict[str, float]] = None) -> Dict[str, Any]:
    """
    Calculate the solar return chart for a given year.

    Args:
        natal_chart: Natal chart dict
        year: Year of the solar return
        location: Optional dict with 'lat' and 'lon' for the return location.
                  If None, uses birth location.

    Returns:
        Dict with solar return chart data
    """
    natal_sun_lon = natal_chart["positions"]["Sun"]["lon"]

    # Find exact return time
    sr_jd = find_solar_return_jd(natal_sun_lon, year)
    sr_dt = jd_to_datetime(sr_jd)

    # Use specified location or birth location
    lat = location.get("lat", natal_chart["lat"]) if location else natal_chart["lat"]
    lon = location.get("lon", natal_chart["lon"]) if location else natal_chart["lon"]

    # Calculate positions and houses at the return moment
    sr_positions = all_planet_positions(sr_jd)
    sr_houses = calculate_houses(sr_jd, lat, lon,
                                  natal_chart["houses"]["system_name"])

    return {
        "type": "solar_return",
        "year": year,
        "datetime_utc": sr_dt,
        "jd": sr_jd,
        "lat": lat,
        "lon": lon,
        "positions": sr_positions,
        "houses": sr_houses,
        "natal_sun_lon": natal_sun_lon,
        "return_sun_lon": sr_positions["Sun"]["lon"],
    }
