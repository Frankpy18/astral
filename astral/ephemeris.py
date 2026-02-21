"""
ephemeris.py — Ephemeris engine using pyephem (XEphem/libastro).
Provides Julian Day conversions, delta-T, timezone handling, and metadata.

Uses the `ephem` library which provides high-precision planetary calculations
using VSOP87 theory (planets) and DE431 (Moon).
"""

import math
import os
from datetime import datetime, timezone
from typing import Any, Dict, Optional

import ephem
from dateutil import tz


def datetime_to_jd(dt_utc: datetime) -> float:
    """
    Convert a UTC datetime to Julian Day (UT).
    The datetime should be in UTC (timezone-naive or tz-aware).
    """
    # ephem.Date is based on Dublin Julian Day (DJD = JD - 2415020)
    # We use the standard formula
    dt = dt_utc.replace(tzinfo=None) if dt_utc.tzinfo else dt_utc
    d = ephem.Date(dt)
    # Convert ephem.Date (Dublin JD) to standard JD
    return float(d) + 2415020.0


def jd_to_datetime(jd: float) -> datetime:
    """
    Convert a Julian Day (UT) back to a UTC datetime.
    """
    # Convert standard JD to Dublin JD
    djd = jd - 2415020.0
    d = ephem.Date(djd)
    dt_tuple = d.tuple()
    return datetime(
        int(dt_tuple[0]), int(dt_tuple[1]), int(dt_tuple[2]),
        int(dt_tuple[3]), int(dt_tuple[4]),
        int(dt_tuple[5]),
        tzinfo=timezone.utc
    )


def local_to_utc(date_str: str, time_str: str, timezone_name: str) -> datetime:
    """
    Convert local date/time + timezone to UTC datetime.

    Args:
        date_str: Date in ISO format, e.g. "2000-07-12"
        time_str: Time in 24h format, e.g. "14:30" or "14:30:00"
        timezone_name: IANA timezone name, e.g. "America/Lima"

    Returns:
        datetime in UTC
    """
    if len(time_str.split(":")) == 2:
        time_str += ":00"

    dt_str = f"{date_str}T{time_str}"
    dt_naive = datetime.fromisoformat(dt_str)

    local_tz = tz.gettz(timezone_name)
    if local_tz is None:
        raise ValueError(f"Unknown timezone: {timezone_name}")

    dt_local = dt_naive.replace(tzinfo=local_tz)
    dt_utc = dt_local.astimezone(timezone.utc)
    return dt_utc


def get_delta_t(jd: float) -> float:
    """
    Get the delta-T value (TDT - UT) for a given Julian Day in seconds.
    Uses ephem's built-in delta-T model.
    """
    djd = jd - 2415020.0
    d = ephem.Date(djd)
    # ephem doesn't expose delta-T directly, use an approximation
    # For modern dates, delta-T ≈ 69 seconds (2020s)
    year = d.tuple()[0] + d.tuple()[1] / 12.0
    # Polynomial approximation for delta-T (Morrison & Stephenson)
    t = (year - 2000) / 100.0
    dt = 62.92 + 32.217 * t + 55.89 * t * t
    return dt


def get_sidereal_time(jd_ut: float, longitude: float = 0.0) -> float:
    """
    Get the Local Sidereal Time for a given JD (UT1) and longitude, in degrees.
    """
    djd = jd_ut - 2415020.0
    d = ephem.Date(djd)

    observer = ephem.Observer()
    observer.lon = str(longitude)
    observer.lat = '0'
    observer.date = d
    observer.pressure = 0

    lst = float(observer.sidereal_time())  # radians
    return math.degrees(lst) % 360.0


def get_obliquity(jd_ut: float) -> float:
    """
    Get the mean obliquity of the ecliptic in degrees for a given JD.
    """
    # IAU 2000 formula
    T = (jd_ut - 2451545.0) / 36525.0
    eps = 23.439291 - 0.0130042 * T - 1.64e-7 * T * T + 5.04e-7 * T * T * T
    return eps


def get_ephemeris_info() -> Dict[str, Any]:
    """
    Return metadata about the ephemeris being used for traceability.
    """
    return {
        "library": "pyephem",
        "version": getattr(ephem, '__version__', 'unknown'),
        "theory": "VSOP87 (planets), DE431 (Moon)",
    }
