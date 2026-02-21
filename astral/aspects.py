"""
aspects.py — Aspect detection engine with adaptive orbs.
Computes aspects between any two ecliptic longitudes, and finds
all aspects in a natal chart.
"""

from typing import Any, Dict, List, Optional, Tuple

from astral.config import (
    ALL_ASPECTS, MAJOR_ASPECTS, MINOR_ASPECTS,
    DEFAULT_ORBS, get_orb, get_planet_speed_type,
    ASPECT_SYMBOLS
)
from astral.utils import angular_distance, normalize360


def find_aspect(lon1: float, lon2: float,
                planet1_name: str = "Sun",
                planet2_name: str = "Sun",
                aspects: Optional[Dict[str, float]] = None,
                orb_config: Optional[Dict] = None) -> Optional[Dict[str, Any]]:
    """
    Check if two longitudes form a recognized aspect.

    Args:
        lon1: First longitude (degrees)
        lon2: Second longitude (degrees)
        planet1_name: Name of transiting/first planet (for orb calculation)
        planet2_name: Name of natal/second planet (informational)
        aspects: Dict of aspect_name -> exact_angle (default: ALL_ASPECTS)
        orb_config: Custom orb configuration

    Returns:
        Dict with aspect info if found, None otherwise.
        {aspect_name, exact_angle, actual_distance, orb, applying, symbol}
    """
    if aspects is None:
        aspects = MAJOR_ASPECTS

    dist = angular_distance(lon1, lon2)

    for aspect_name, exact_angle in aspects.items():
        max_orb = get_orb(planet1_name, aspect_name, orb_config)
        orb_diff = abs(dist - exact_angle)

        if orb_diff <= max_orb:
            return {
                "aspect_name": aspect_name,
                "exact_angle": exact_angle,
                "actual_distance": dist,
                "orb": round(orb_diff, 4),
                "symbol": ASPECT_SYMBOLS.get(aspect_name, "?"),
            }

    return None


def find_aspect_with_angle(lon1: float, lon2: float,
                           target_angle: float,
                           max_orb: float = 1.0) -> Optional[Dict[str, Any]]:
    """
    Check if two longitudes are within orb of a specific angle.
    Used internally by the transit scanner for exact aspect finding.
    """
    dist = angular_distance(lon1, lon2)
    orb_diff = abs(dist - target_angle)

    if orb_diff <= max_orb:
        return {
            "actual_distance": dist,
            "orb": round(orb_diff, 4),
        }
    return None


def natal_aspects(positions: Dict[str, Dict[str, Any]],
                  aspects: Optional[Dict[str, float]] = None,
                  orb_config: Optional[Dict] = None) -> List[Dict[str, Any]]:
    """
    Find all aspects between planets in a natal chart.

    Args:
        positions: Dict of planet_name -> {lon, ...}
        aspects: Which aspects to check (default: MAJOR_ASPECTS)
        orb_config: Custom orb configuration

    Returns:
        List of aspect dicts with planet1, planet2, aspect info
    """
    if aspects is None:
        aspects = MAJOR_ASPECTS

    planet_names = list(positions.keys())
    found_aspects = []

    for i in range(len(planet_names)):
        for j in range(i + 1, len(planet_names)):
            p1 = planet_names[i]
            p2 = planet_names[j]
            lon1 = positions[p1]["lon"]
            lon2 = positions[p2]["lon"]

            result = find_aspect(lon1, lon2, p1, p2, aspects, orb_config)
            if result is not None:
                found_aspects.append({
                    "planet1": p1,
                    "planet2": p2,
                    **result
                })

    # Sort by orb (tightest first)
    found_aspects.sort(key=lambda x: x["orb"])
    return found_aspects


def calculate_midpoints(positions: Dict[str, Dict[str, Any]]) -> Dict[str, float]:
    """
    Calculate midpoints between all planet pairs.

    Returns:
        Dict of "Planet1/Planet2" -> midpoint_longitude
    """
    planet_names = list(positions.keys())
    midpoints = {}

    for i in range(len(planet_names)):
        for j in range(i + 1, len(planet_names)):
            p1 = planet_names[i]
            p2 = planet_names[j]
            lon1 = positions[p1]["lon"]
            lon2 = positions[p2]["lon"]

            # Calculate the shorter-arc midpoint
            diff = normalize360(lon2) - normalize360(lon1)
            if diff < 0:
                diff += 360.0
            if diff > 180.0:
                midpoint = normalize360(lon1 + diff / 2.0 + 180.0)
            else:
                midpoint = normalize360(lon1 + diff / 2.0)

            midpoints[f"{p1}/{p2}"] = midpoint

    return midpoints


def calculate_arabic_parts(positions: Dict[str, Dict[str, Any]],
                           asc: float) -> Dict[str, float]:
    """
    Calculate Arabic Parts (Lots).

    Part of Fortune = Asc + Moon - Sun (day chart)
    Part of Spirit  = Asc + Sun - Moon (day chart)
    """
    sun_lon = positions.get("Sun", {}).get("lon", 0.0)
    moon_lon = positions.get("Moon", {}).get("lon", 0.0)

    part_of_fortune = normalize360(asc + moon_lon - sun_lon)
    part_of_spirit = normalize360(asc + sun_lon - moon_lon)

    return {
        "PartOfFortune": part_of_fortune,
        "PartOfSpirit": part_of_spirit,
    }
