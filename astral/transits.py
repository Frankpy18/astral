"""
transits.py — Day-by-day transit scanner with root-finding for exact aspect times.
Scans transit planets against natal points (planets, cusps, midpoints, Arabic parts).
"""

from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional, Tuple

from astral.config import (
    PLANETS, TRANSIT_PLANETS, MAJOR_ASPECTS, ALL_ASPECTS,
    DEFAULT_ORBS, get_orb, get_planet_speed_type
)
from astral.ephemeris import datetime_to_jd, jd_to_datetime
from astral.positions import get_planet_longitude, all_planet_positions
from astral.utils import angular_distance, normalize360


@dataclass
class TransitEvent:
    """Represents a single transit event."""
    date: str                    # ISO date string
    exact_time: Optional[str]    # ISO datetime string of exact aspect
    transit_planet: str          # Name of transiting planet
    natal_point: str             # Name of natal point being aspected
    natal_lon: float             # Longitude of natal point
    transit_lon: float           # Longitude of transit planet at detection
    aspect_name: str             # e.g. "conjunction", "square"
    aspect_angle: float          # Exact angle (0, 60, 90, etc.)
    orb: float                   # Orb in degrees
    applying: bool               # True if aspect is applying (getting tighter)
    confidence_score: float = 0.0  # Filled in by scoring engine


def _angular_diff_from_aspect(lon1: float, lon2: float, aspect_angle: float) -> float:
    """
    Compute signed difference: angular_distance(lon1, lon2) - aspect_angle.
    Used for root-finding: zero indicates exact aspect.
    """
    return angular_distance(lon1, lon2) - aspect_angle


def find_exact_aspect_time(jd_start: float, jd_end: float,
                           transit_planet: str, natal_lon: float,
                           aspect_angle: float,
                           tolerance: float = 0.001,
                           max_iterations: int = 50) -> Optional[float]:
    """
    Use bisection method to find the exact JD when the transit planet
    forms a precise aspect with a natal point.

    Args:
        jd_start: Start of search interval (JD)
        jd_end: End of search interval (JD)
        transit_planet: Name of transiting planet
        natal_lon: Natal point longitude
        aspect_angle: Target aspect angle (e.g. 0, 90, 120)
        tolerance: Convergence tolerance in degrees
        max_iterations: Maximum bisection iterations

    Returns:
        JD of exact aspect, or None if not found
    """
    try:
        lon_start = get_planet_longitude(jd_start, transit_planet)
        lon_end = get_planet_longitude(jd_end, transit_planet)
    except Exception:
        return None

    f_start = _angular_diff_from_aspect(lon_start, natal_lon, aspect_angle)
    f_end = _angular_diff_from_aspect(lon_end, natal_lon, aspect_angle)

    # If they have the same sign, the root may not be in this interval
    # But for aspects, the function isn't strictly monotonic,
    # so we try anyway with reduced intervals
    if f_start * f_end > 0:
        # Try midpoint approach
        jd_mid = (jd_start + jd_end) / 2.0
        lon_mid = get_planet_longitude(jd_mid, transit_planet)
        f_mid = _angular_diff_from_aspect(lon_mid, natal_lon, aspect_angle)

        if f_start * f_mid <= 0:
            jd_end = jd_mid
            f_end = f_mid
        elif f_mid * f_end <= 0:
            jd_start = jd_mid
            f_start = f_mid
        else:
            return None

    # Bisection
    for _ in range(max_iterations):
        jd_mid = (jd_start + jd_end) / 2.0
        lon_mid = get_planet_longitude(jd_mid, transit_planet)
        f_mid = _angular_diff_from_aspect(lon_mid, natal_lon, aspect_angle)

        if abs(f_mid) < tolerance:
            return jd_mid

        if f_start * f_mid <= 0:
            jd_end = jd_mid
            f_end = f_mid
        else:
            jd_start = jd_mid
            f_start = f_mid

    # Return best estimate
    return (jd_start + jd_end) / 2.0


def scan_transits_for_day(jd_day: float,
                          natal_chart: Dict[str, Any],
                          transit_planets: Optional[List[str]] = None,
                          aspects: Optional[Dict[str, float]] = None,
                          orb_config: Optional[Dict] = None,
                          find_exact: bool = True) -> List[TransitEvent]:
    """
    Scan all transit planets against all natal points for one day.

    Args:
        jd_day: Julian Day of the day start (noon UT typically)
        natal_chart: Natal chart dict from build_natal_chart
        transit_planets: List of transiting planet names
        aspects: Dict of aspect_name -> angle
        orb_config: Custom orb configuration
        find_exact: Whether to find exact aspect times via bisection

    Returns:
        List of TransitEvent objects
    """
    if transit_planets is None:
        transit_planets = TRANSIT_PLANETS
    if aspects is None:
        aspects = MAJOR_ASPECTS

    natal_points = natal_chart["natal_points"]
    events = []

    # Get transit positions at the start of the day
    for tp_name in transit_planets:
        pid = PLANETS.get(tp_name)
        if pid is None:
            continue

        try:
            transit_lon = get_planet_longitude(jd_day, tp_name)
        except Exception:
            continue

        # Check speed for applying/separating
        try:
            transit_lon_next = get_planet_longitude(jd_day + 0.5, tp_name)
        except Exception:
            transit_lon_next = transit_lon

        for np_name, np_lon in natal_points.items():
            # Skip self-aspects for same planet
            if tp_name == np_name:
                continue

            dist = angular_distance(transit_lon, np_lon)

            for asp_name, asp_angle in aspects.items():
                max_orb = get_orb(tp_name, asp_name, orb_config)
                orb_diff = abs(dist - asp_angle)

                if orb_diff <= max_orb:
                    # Determine applying/separating
                    dist_next = angular_distance(transit_lon_next, np_lon)
                    orb_next = abs(dist_next - asp_angle)
                    applying = orb_next < orb_diff

                    # Find exact time
                    exact_time_str = None
                    if find_exact and orb_diff < max_orb * 0.8:
                        # Only try exact finding for reasonably close aspects
                        exact_jd = find_exact_aspect_time(
                            jd_day - 0.5, jd_day + 0.5,
                            tp_name, np_lon, asp_angle
                        )
                        if exact_jd is not None:
                            exact_dt = jd_to_datetime(exact_jd)
                            exact_time_str = exact_dt.strftime("%Y-%m-%dT%H:%M:%S")

                    # Create event
                    date_dt = jd_to_datetime(jd_day)
                    event = TransitEvent(
                        date=date_dt.strftime("%Y-%m-%d"),
                        exact_time=exact_time_str,
                        transit_planet=tp_name,
                        natal_point=np_name,
                        natal_lon=np_lon,
                        transit_lon=transit_lon,
                        aspect_name=asp_name,
                        aspect_angle=asp_angle,
                        orb=round(orb_diff, 4),
                        applying=applying,
                    )
                    events.append(event)

    return events


def scan_transits_for_year(year: int,
                           natal_chart: Dict[str, Any],
                           transit_planets: Optional[List[str]] = None,
                           aspects: Optional[Dict[str, float]] = None,
                           orb_config: Optional[Dict] = None,
                           step: str = "daily",
                           find_exact: bool = True,
                           progress_callback=None) -> List[TransitEvent]:
    """
    Scan all transits for an entire year, day by day.

    Args:
        year: Target year
        natal_chart: Natal chart dict
        transit_planets: Planet list
        aspects: Aspect configuration
        orb_config: Orb configuration
        step: "daily" or "hourly"
        find_exact: Whether to find exact times
        progress_callback: Optional callback(day_num, total_days) for progress

    Returns:
        List of all TransitEvent objects for the year, sorted by date
    """
    from datetime import date

    start = date(year, 1, 1)
    end = date(year, 12, 31)
    total_days = (end - start).days + 1

    all_events = []
    current = start

    step_size = 1.0 if step == "daily" else (1.0 / 24.0)

    day_num = 0
    while current <= end:
        dt = datetime(current.year, current.month, current.day,
                      12, 0, 0, tzinfo=timezone.utc)  # Noon UT
        jd = datetime_to_jd(dt)

        if step == "hourly":
            # Scan 24 times per day
            for hour in range(24):
                jd_hour = jd - 0.5 + hour / 24.0
                events = scan_transits_for_day(
                    jd_hour, natal_chart, transit_planets,
                    aspects, orb_config, find_exact
                )
                all_events.extend(events)
        else:
            events = scan_transits_for_day(
                jd, natal_chart, transit_planets,
                aspects, orb_config, find_exact
            )
            all_events.extend(events)

        day_num += 1
        if progress_callback:
            progress_callback(day_num, total_days)

        current += timedelta(days=1)

    # Sort by date, then by transit planet
    all_events.sort(key=lambda e: (e.date, e.transit_planet, e.natal_point))

    # Deduplicate: remove events that appear on consecutive days
    # (keep the one with smallest orb)
    deduped = _deduplicate_events(all_events)

    return deduped


def _deduplicate_events(events: List[TransitEvent]) -> List[TransitEvent]:
    """
    Remove duplicate transit events that span multiple days.
    For each (transit_planet, natal_point, aspect) combination,
    keep only the day with the tightest orb within each "run" of consecutive days.
    """
    if not events:
        return events

    # Group by (transit_planet, natal_point, aspect_name)
    groups: Dict[Tuple[str, str, str], List[TransitEvent]] = {}
    for e in events:
        key = (e.transit_planet, e.natal_point, e.aspect_name)
        if key not in groups:
            groups[key] = []
        groups[key].append(e)

    result = []
    for key, group in groups.items():
        # Sort by date
        group.sort(key=lambda e: e.date)

        # Find runs of consecutive days
        runs = []
        current_run = [group[0]]

        for i in range(1, len(group)):
            prev_date = datetime.fromisoformat(group[i - 1].date)
            curr_date = datetime.fromisoformat(group[i].date)
            delta = (curr_date - prev_date).days

            if delta <= 2:  # Within 2 days = same transit pass
                current_run.append(group[i])
            else:
                runs.append(current_run)
                current_run = [group[i]]

        runs.append(current_run)

        # From each run, keep the event with the smallest orb
        for run in runs:
            best = min(run, key=lambda e: e.orb)
            result.append(best)

    # Sort final result by date
    result.sort(key=lambda e: (e.date, e.transit_planet, e.natal_point))
    return result
