"""
derived.py — Derived events: midpoints, antiscia, declination aspects,
and parallactic aspects.
"""

from typing import Any, Dict, List

from astral.config import PLANETS
from astral.positions import planet_position
from astral.utils import normalize360, angular_distance


def calculate_antiscia(positions: Dict[str, Dict[str, Any]]) -> Dict[str, float]:
    """
    Calculate antiscia for all planets.
    Antiscion: mirror across the Cancer/Capricorn solstitial axis.
    antiscion = normalize360(180 - lon)
    """
    antiscia = {}
    for name, pos in positions.items():
        antiscia[name] = normalize360(180.0 - pos["lon"])
    return antiscia


def calculate_contra_antiscia(positions: Dict[str, Dict[str, Any]]) -> Dict[str, float]:
    """
    Calculate contra-antiscia for all planets.
    Contra-antiscion is opposite the antiscion (180° away).
    """
    antiscia = calculate_antiscia(positions)
    contra = {}
    for name, lon in antiscia.items():
        contra[name] = normalize360(lon + 180.0)
    return contra


def declination_aspects(jd_ut: float,
                        planet_list: Dict[str, int] = None,
                        tolerance: float = 1.0) -> List[Dict[str, Any]]:
    """
    Find declination aspects (parallels and contra-parallels) between planets.

    Parallel: same declination (within tolerance)
    Contra-parallel: opposite declinations (within tolerance)
    """
    if planet_list is None:
        planet_list = PLANETS

    positions = {}
    for name in planet_list.keys():
        pos = planet_position(jd_ut, name)
        positions[name] = pos

    aspects = []
    names = list(positions.keys())

    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            p1 = names[i]
            p2 = names[j]
            dec1 = positions[p1]["lat"]
            dec2 = positions[p2]["lat"]

            # Parallel: same declination
            if abs(dec1 - dec2) <= tolerance:
                aspects.append({
                    "planet1": p1,
                    "planet2": p2,
                    "type": "parallel",
                    "dec1": round(dec1, 4),
                    "dec2": round(dec2, 4),
                    "diff": round(abs(dec1 - dec2), 4),
                })

            # Contra-parallel: opposite declinations
            if abs(dec1 + dec2) <= tolerance:
                aspects.append({
                    "planet1": p1,
                    "planet2": p2,
                    "type": "contra-parallel",
                    "dec1": round(dec1, 4),
                    "dec2": round(dec2, 4),
                    "diff": round(abs(dec1 + dec2), 4),
                })

    return aspects
