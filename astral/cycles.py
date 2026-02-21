"""
cycles.py — Rapid cycles: lunations (new/full moons) and eclipses.
"""

from datetime import datetime, timezone
from typing import Any, Dict, List

from astral.ephemeris import datetime_to_jd, jd_to_datetime
from astral.positions import get_planet_longitude
from astral.utils import angular_distance, normalize360, deg_to_sign


def find_lunations_for_year(year: int) -> List[Dict[str, Any]]:
    """
    Find all new moons and full moons in a given year.

    Method: Scans day by day, detecting when the Sun-Moon angular distance
    crosses 0° (new moon) or 180° (full moon).

    Returns:
        List of dicts with type ("new_moon" or "full_moon"), date, and positions
    """
    lunations = []

    jd_start = datetime_to_jd(datetime(year, 1, 1, 0, 0, 0, tzinfo=timezone.utc))
    jd_end = datetime_to_jd(datetime(year, 12, 31, 23, 59, 59, tzinfo=timezone.utc))

    step = 0.5  # Half-day steps for moon detection
    prev_jd = jd_start
    prev_sun = get_planet_longitude(prev_jd, "Sun")
    prev_moon = get_planet_longitude(prev_jd, "Moon")
    prev_dist = normalize360(prev_moon - prev_sun)

    current_jd = prev_jd + step

    while current_jd <= jd_end:
        curr_sun = get_planet_longitude(current_jd, "Sun")
        curr_moon = get_planet_longitude(current_jd, "Moon")
        curr_dist = normalize360(curr_moon - curr_sun)

        # Detect new moon: distance crosses 0° (wraps from ~350+ to ~0+)
        if prev_dist > 300 and curr_dist < 60:
            # Refine to find exact new moon
            exact_jd = _refine_lunation(prev_jd, current_jd, 0.0)
            if exact_jd:
                dt = jd_to_datetime(exact_jd)
                sun_lon = get_planet_longitude(exact_jd, "Sun")
                sign, deg = deg_to_sign(sun_lon)
                lunations.append({
                    "type": "new_moon",
                    "date": dt.strftime("%Y-%m-%d"),
                    "time": dt.strftime("%H:%M:%S"),
                    "jd": exact_jd,
                    "longitude": sun_lon,
                    "sign": sign,
                    "degree": deg,
                })

        # Detect full moon: distance crosses 180°
        if (prev_dist < 180 and curr_dist >= 180) or \
           (prev_dist > 180 and curr_dist < 180 and abs(prev_dist - curr_dist) < 30):
            # Simple approach: check if it crosses 180
            if prev_dist < 180 and curr_dist >= 180:
                exact_jd = _refine_lunation(prev_jd, current_jd, 180.0)
                if exact_jd:
                    dt = jd_to_datetime(exact_jd)
                    moon_lon = get_planet_longitude(exact_jd, "Moon")
                    sign, deg = deg_to_sign(moon_lon)
                    lunations.append({
                        "type": "full_moon",
                        "date": dt.strftime("%Y-%m-%d"),
                        "time": dt.strftime("%H:%M:%S"),
                        "jd": exact_jd,
                        "longitude": moon_lon,
                        "sign": sign,
                        "degree": deg,
                    })

        prev_jd = current_jd
        prev_sun = curr_sun
        prev_moon = curr_moon
        prev_dist = curr_dist
        current_jd += step

    return lunations


def _refine_lunation(jd_start: float, jd_end: float,
                     target_dist: float,
                     tolerance: float = 0.001,
                     max_iter: int = 50) -> float:
    """Refine a lunation time using bisection."""
    for _ in range(max_iter):
        jd_mid = (jd_start + jd_end) / 2.0
        sun_lon = get_planet_longitude(jd_mid, "Sun")
        moon_lon = get_planet_longitude(jd_mid, "Moon")
        dist = normalize360(moon_lon - sun_lon)

        if target_dist == 0.0:
            # For new moon, we want dist close to 0 (or 360)
            err = dist if dist < 180 else 360 - dist
        else:
            err = dist - target_dist

        if abs(err) < tolerance:
            return jd_mid

        # Determine which half to search
        if target_dist == 0.0:
            if dist > 180:
                jd_start = jd_mid  # Moon hasn't caught up yet
            else:
                jd_end = jd_mid
        else:
            if dist < target_dist:
                jd_start = jd_mid
            else:
                jd_end = jd_mid

    return (jd_start + jd_end) / 2.0


def find_eclipses_for_year(year: int) -> List[Dict[str, Any]]:
    """
    Find potential eclipses in a year by checking new/full moons
    that occur near the lunar nodes.

    An eclipse can occur when a new/full moon happens within ~18° of a
    lunar node (the eclipse limit).
    """
    lunations = find_lunations_for_year(year)
    eclipses = []

    ECLIPSE_LIMIT = 18.0  # degrees from node

    for lun in lunations:
        jd = lun["jd"]
        node_lon = get_planet_longitude(jd, "TrueNode")
        lun_lon = lun["longitude"]

        # Check distance from north node
        dist_node = angular_distance(lun_lon, node_lon)
        # Check distance from south node (180° opposite)
        dist_south = angular_distance(lun_lon, normalize360(node_lon + 180.0))

        near_node = min(dist_node, dist_south)

        if near_node <= ECLIPSE_LIMIT:
            eclipse_type = "solar" if lun["type"] == "new_moon" else "lunar"
            eclipses.append({
                **lun,
                "eclipse_type": eclipse_type,
                "distance_from_node": round(near_node, 2),
            })

    return eclipses
