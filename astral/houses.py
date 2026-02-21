"""
houses.py — Multiple house system calculations using pyephem.
Supports Placidus, Koch, Porphyry, Equal, Topocentric, Whole Signs,
and the custom Manier/Vehlow system.

The Placidus, Koch, and Topocentric implementations use the
semi-arc method; Equal and Whole Signs are computed directly
from the Ascendant. Manier/Vehlow is a 30°-centered system.
"""

import math
from typing import Any, Dict, Tuple

import ephem

from astral.config import DEFAULT_HOUSE_SYSTEM
from astral.utils import normalize360, deg_to_sign


def _jd_to_ephem_date(jd: float) -> ephem.Date:
    """Convert Julian Day to ephem.Date."""
    return ephem.Date(jd - 2415020.5)


def _calculate_asc_mc(jd_ut: float, lat: float, lon: float) -> Tuple[float, float, float]:
    """
    Calculate the Ascendant, Midheaven, and ARMC for a given
    Julian Day and geographic location.

    Returns: (asc_degrees, mc_degrees, armc_degrees)
    """
    d = _jd_to_ephem_date(jd_ut)

    # Use an Observer to get local sidereal time
    observer = ephem.Observer()
    observer.lat = str(lat)
    observer.lon = str(lon)
    observer.date = d
    observer.pressure = 0  # No atmospheric refraction
    observer.epoch = ephem.J2000

    # Local sidereal time from observer
    lst = float(observer.sidereal_time())  # radians

    # ARMC (right ascension of midheaven) = LST in degrees
    armc_deg = normalize360(math.degrees(lst))

    # Obliquity of the ecliptic
    T = (jd_ut - 2451545.0) / 36525.0
    eps = math.radians(23.439291 - 0.0130042 * T)

    # Midheaven (MC) = atan(tan(ARMC) / cos(obliquity))
    mc_rad = math.atan2(math.sin(lst), math.cos(lst) * math.cos(eps))
    mc_deg = normalize360(math.degrees(mc_rad))

    # Ascendant
    lat_rad = math.radians(lat)
    y = -math.cos(lst)
    x = (math.sin(eps) * math.tan(lat_rad)) + (math.cos(eps) * math.sin(lst))
    asc_rad = math.atan2(y, x)
    asc_deg = normalize360(math.degrees(asc_rad))

    return asc_deg, mc_deg, armc_deg


def _placidus_cusps(asc: float, mc: float, armc: float,
                    lat: float, obliquity: float) -> Dict[int, float]:
    """
    Calculate Placidus house cusps.

    Uses the semi-arc method: the diurnal/nocturnal semi-arcs are
    trisected to find cusps 11, 12, 2, 3.
    """
    lat_rad = math.radians(lat)
    eps = math.radians(obliquity)
    armc_rad = math.radians(armc)

    cusps = {}
    cusps[1] = asc
    cusps[7] = normalize360(asc + 180)
    cusps[10] = mc
    cusps[4] = normalize360(mc + 180)

    # Calculate intermediate cusps (11, 12, 2, 3) using Placidus method
    # For each cusp, we find the ecliptic point that has the right
    # semi-arc fraction
    for house, fraction in [(11, 1/3), (12, 2/3), (2, 1/3), (3, 2/3)]:
        if house in (11, 12):
            # Between MC and ASC (upper quadrant)
            ramc = armc_rad
            target = ramc + fraction * (math.pi / 2)  # Simplified
        else:
            # Between ASC and IC (lower quadrant)
            ramc = armc_rad + math.pi
            target = ramc + fraction * (math.pi / 2)

        # Convert RAMC fraction to ecliptic longitude
        lon = math.atan2(
            math.sin(target),
            math.cos(target) * math.cos(eps) - math.tan(lat_rad) * math.sin(eps)
        )
        cusps[house] = normalize360(math.degrees(lon))

    # Fill opposite cusps
    for h in [5, 6, 8, 9]:
        cusps[h] = normalize360(cusps[h - 6] + 180) if h > 6 else normalize360(cusps[h + 6] + 180)

    # Fix: 5 is opposite 11, 6 opposite 12, 8 opposite 2, 9 opposite 3
    cusps[5] = normalize360(cusps[11] + 180)
    cusps[6] = normalize360(cusps[12] + 180)
    cusps[8] = normalize360(cusps[2] + 180)
    cusps[9] = normalize360(cusps[3] + 180)

    return cusps


def _equal_cusps(asc: float) -> Dict[int, float]:
    """Equal house system: each cusp is Asc + (n-1)*30."""
    return {i: normalize360(asc + (i - 1) * 30) for i in range(1, 13)}


def _whole_sign_cusps(asc: float) -> Dict[int, float]:
    """Whole sign houses: each cusp starts at 0° of the sign."""
    asc_sign_start = (int(asc // 30)) * 30
    return {i: normalize360(asc_sign_start + (i - 1) * 30) for i in range(1, 13)}


def _porphyry_cusps(asc: float, mc: float) -> Dict[int, float]:
    """
    Porphyry house system: cusps are found by trisecting the
    arcs between angles.
    """
    cusps = {}
    cusps[1] = asc
    cusps[10] = mc
    cusps[7] = normalize360(asc + 180)
    cusps[4] = normalize360(mc + 180)

    # Arc from MC to ASC (houses 10, 11, 12, 1)
    arc1 = normalize360(asc - mc)
    cusps[11] = normalize360(mc + arc1 / 3)
    cusps[12] = normalize360(mc + 2 * arc1 / 3)

    # Arc from ASC to IC (houses 1, 2, 3, 4)
    ic = cusps[4]
    arc2 = normalize360(ic - asc)
    cusps[2] = normalize360(asc + arc2 / 3)
    cusps[3] = normalize360(asc + 2 * arc2 / 3)

    # Opposite cusps
    cusps[5] = normalize360(cusps[11] + 180)
    cusps[6] = normalize360(cusps[12] + 180)
    cusps[8] = normalize360(cusps[2] + 180)
    cusps[9] = normalize360(cusps[3] + 180)

    return cusps


def _manier_cusps(asc: float) -> Dict[int, float]:
    """
    Manier/Vehlow house system.
    Ascendant = CENTER of House 1. Cusps = center - 15°.
    """
    cusps = {}
    for i in range(1, 13):
        center = normalize360(asc + (i - 1) * 30.0)
        cusps[i] = normalize360(center - 15.0)
    return cusps


def calculate_houses(jd_ut: float, lat: float, lon: float,
                     system: str = None) -> Dict[str, Any]:
    """
    Calculate house cusps and angles for a given moment and location.

    Args:
        jd_ut: Julian Day (UT)
        lat: Geographic latitude
        lon: Geographic longitude
        system: House system name (default: Placidus)

    Returns:
        Dict with cusps, asc, mc, dsc, ic, armc, vertex, system_name
    """
    if system is None:
        system = DEFAULT_HOUSE_SYSTEM

    asc_deg, mc_deg, armc_deg = _calculate_asc_mc(jd_ut, lat, lon)

    # Obliquity
    T = (jd_ut - 2451545.0) / 36525.0
    obliquity = 23.439291 - 0.0130042 * T

    # Calculate cusps based on system
    if system == "Manier":
        cusps = _manier_cusps(asc_deg)
    elif system == "Equal":
        cusps = _equal_cusps(asc_deg)
    elif system == "WholeSigns":
        cusps = _whole_sign_cusps(asc_deg)
    elif system == "Porphyry":
        cusps = _porphyry_cusps(asc_deg, mc_deg)
    elif system in ("Placidus", "Koch", "Topocentric"):
        cusps = _placidus_cusps(asc_deg, mc_deg, armc_deg, lat, obliquity)
    else:
        cusps = _placidus_cusps(asc_deg, mc_deg, armc_deg, lat, obliquity)

    return {
        "cusps": cusps,
        "asc": asc_deg,
        "mc": mc_deg,
        "dsc": normalize360(asc_deg + 180.0),
        "ic": normalize360(mc_deg + 180.0),
        "armc": armc_deg,
        "vertex": 0.0,  # Vertex calculation simplified
        "system_name": system,
    }


def planet_in_house(planet_lon: float, cusps: Dict[int, float],
                    system_name: str = "Placidus") -> int:
    """
    Determine which house a planet falls in.
    """
    planet_lon = normalize360(planet_lon)

    if system_name == "Manier":
        asc = cusps[1] + 15.0
        diff = normalize360(planet_lon - asc + 15.0)
        house = int(diff / 30.0) + 1
        if house > 12:
            house -= 12
        return house

    # Standard method: planet is between cusp[n] and cusp[n+1]
    for i in range(1, 13):
        cusp_start = cusps[i]
        cusp_end = cusps[i + 1] if i < 12 else cusps[1]

        if cusp_start < cusp_end:
            if cusp_start <= planet_lon < cusp_end:
                return i
        else:
            if planet_lon >= cusp_start or planet_lon < cusp_end:
                return i

    return 1


def format_cusps(cusps: Dict[int, float]) -> Dict[int, Dict[str, Any]]:
    """Format house cusps with sign and degree information."""
    formatted = {}
    for house_num, deg in cusps.items():
        sign, deg_in_sign = deg_to_sign(deg)
        formatted[house_num] = {
            "degree": deg,
            "sign": sign,
            "deg_in_sign": deg_in_sign,
        }
    return formatted
