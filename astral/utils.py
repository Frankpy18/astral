"""
utils.py — Utility functions for angle normalization, formatting,
coordinate conversions, and astronomical calculations.
"""

import math
from typing import Tuple

from astral.config import ZODIAC


def normalize360(deg: float) -> float:
    """Normalize an angle to the range [0, 360)."""
    return deg % 360.0


def angular_distance(lon1: float, lon2: float) -> float:
    """
    Compute the minimum angular distance between two longitudes.
    Uses the formula for smallest distance modulo 360.
    Returns a value in [0, 180].
    """
    diff = abs(normalize360(lon1) - normalize360(lon2))
    if diff > 180.0:
        diff = 360.0 - diff
    return diff


def signed_angular_distance(lon1: float, lon2: float) -> float:
    """
    Compute the signed angular distance from lon1 to lon2.
    Positive = counterclockwise, range [-180, 180].
    """
    diff = normalize360(lon2) - normalize360(lon1)
    if diff > 180.0:
        diff -= 360.0
    elif diff < -180.0:
        diff += 360.0
    return diff


def deg_to_sign(deg: float) -> Tuple[str, float]:
    """
    Convert absolute ecliptic longitude (0-360) to zodiac sign and
    degree within that sign.
    Returns: (sign_name, degree_in_sign)
    """
    deg = normalize360(deg)
    sign_index = int(deg // 30)
    within = deg - sign_index * 30
    return (ZODIAC[sign_index], within)


def dms_str(deg: float) -> str:
    """Format a decimal degree value as DD°MM'SS\"."""
    negative = deg < 0
    deg = abs(deg)
    d = int(deg)
    m = int((deg - d) * 60)
    s = int(((deg - d) * 60 - m) * 60)
    sign = "-" if negative else ""
    return f"{sign}{d}°{m:02d}'{s:02d}\""


def format_position(lon: float) -> str:
    """Format a longitude as 'DD°MM' SignName'."""
    sign, deg_in_sign = deg_to_sign(lon)
    d = int(deg_in_sign)
    m = int((deg_in_sign - d) * 60)
    return f"{d}°{m:02d}' {sign}"


def deg_to_rad(deg: float) -> float:
    """Convert degrees to radians."""
    return math.radians(deg)


def rad_to_deg(rad: float) -> float:
    """Convert radians to degrees."""
    return math.degrees(rad)
