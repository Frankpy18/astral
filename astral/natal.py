"""
natal.py — Birth chart builder with easy input.
Handles local time + timezone → UTC conversion automatically.
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional

from astral.config import (
    PLANETS, TRANSIT_PLANETS, ANGULAR_POINTS,
    DEFAULT_HOUSE_SYSTEM, MAJOR_ASPECTS
)
from astral.ephemeris import datetime_to_jd, local_to_utc, get_ephemeris_info
from astral.positions import all_planet_positions
from astral.houses import calculate_houses, planet_in_house, format_cusps
from astral.aspects import natal_aspects, calculate_midpoints, calculate_arabic_parts
from astral.utils import normalize360, deg_to_sign, dms_str, format_position


@dataclass
class BirthData:
    """
    Complete birth information with metadata.

    Easy input: provide local date, time, timezone name, and coordinates.
    The system auto-converts to UTC.

    Attributes:
        date_str: Date in ISO format, e.g. "2000-07-12"
        time_str: Time in 24h format, e.g. "14:30" or "14:30:00"
        timezone: IANA timezone name, e.g. "America/Lima"
        latitude: Geographic latitude (decimal degrees, south is negative)
        longitude: Geographic longitude (decimal degrees, west is negative)
        time_confidence: Source/accuracy of birth time: "exact", "approximate",
                        "rectified", "unknown ±X minutes"
        person_id: Unique identifier for the person (optional)
        language: Preferred language (default: "es")
        house_system: Preferred house system (default: "Placidus")
    """
    date_str: str
    time_str: str
    timezone: str
    latitude: float
    longitude: float
    time_confidence: str = "exact"
    person_id: str = ""
    language: str = "es"
    house_system: str = DEFAULT_HOUSE_SYSTEM


def build_natal_chart(birth_data: BirthData,
                      house_system: Optional[str] = None,
                      include_minor_aspects: bool = False) -> Dict[str, Any]:
    """
    Generate a complete natal chart from birth data.

    Args:
        birth_data: BirthData instance with all birth information
        house_system: Override house system (None = use birth_data preference)
        include_minor_aspects: Include minor aspects in aspect list

    Returns:
        Dict with complete natal chart data:
          - birth_data: Original birth data
          - datetime_utc: UTC datetime
          - jd: Julian Day
          - lat, lon: Coordinates
          - positions: All planet positions
          - houses: House data (cusps, angles)
          - houses_formatted: Formatted cusp data
          - planet_houses: Planet → house mapping
          - aspects: List of natal aspects
          - midpoints: All planetary midpoints
          - arabic_parts: Arabic parts (Fortune, Spirit)
          - angular_points: Asc/MC/Dsc/IC as natal points
          - natal_points: All natal points for transit analysis
          - ephemeris_info: Ephemeris metadata for traceability
    """
    # 1. Convert local time to UTC
    dt_utc = local_to_utc(birth_data.date_str, birth_data.time_str,
                          birth_data.timezone)
    jd = datetime_to_jd(dt_utc)

    # 2. Calculate planetary positions
    positions = all_planet_positions(jd)

    # 3. Calculate houses
    system = house_system or birth_data.house_system
    house_data = calculate_houses(jd, birth_data.latitude,
                                  birth_data.longitude, system)

    # 4. Format cusps
    houses_formatted = format_cusps(house_data["cusps"])

    # 5. Determine planet houses
    planet_houses = {}
    for name, pos in positions.items():
        planet_houses[name] = planet_in_house(
            pos["lon"], house_data["cusps"], system
        )

    # 6. Calculate natal aspects
    from astral.config import ALL_ASPECTS
    aspect_config = ALL_ASPECTS if include_minor_aspects else MAJOR_ASPECTS
    aspects = natal_aspects(positions, aspect_config)

    # 7. Calculate midpoints
    midpoints = calculate_midpoints(positions)

    # 8. Calculate Arabic parts
    arabic_parts = calculate_arabic_parts(positions, house_data["asc"])

    # 9. Build angular points dict
    angular = {
        "Asc": house_data["asc"],
        "MC": house_data["mc"],
        "Dsc": house_data["dsc"],
        "IC": house_data["ic"],
    }

    # 10. Build complete natal points dict (for transit analysis)
    natal_points = {}
    for name, pos in positions.items():
        natal_points[name] = pos["lon"]
    natal_points.update(angular)
    # Add cusp points
    for house_num, deg in house_data["cusps"].items():
        natal_points[f"Cusp_{house_num}"] = deg
    # Add Arabic parts
    natal_points.update(arabic_parts)

    # 11. Ephemeris info
    ephe_info = get_ephemeris_info()

    return {
        "birth_data": birth_data,
        "datetime_utc": dt_utc,
        "jd": jd,
        "lat": birth_data.latitude,
        "lon": birth_data.longitude,
        "positions": positions,
        "houses": house_data,
        "houses_formatted": houses_formatted,
        "planet_houses": planet_houses,
        "aspects": aspects,
        "midpoints": midpoints,
        "arabic_parts": arabic_parts,
        "angular_points": angular,
        "natal_points": natal_points,
        "ephemeris_info": ephe_info,
    }


def print_natal_chart(chart: Dict[str, Any]):
    """
    Print a formatted summary of the natal chart.
    """
    bd = chart["birth_data"]
    dt = chart["datetime_utc"]

    print("=" * 70)
    print(f"  CARTA NATAL — {bd.person_id or 'Sin nombre'}")
    print("=" * 70)
    print(f"  Fecha local:  {bd.date_str} {bd.time_str} ({bd.timezone})")
    print(f"  Fecha UTC:    {dt.strftime('%Y-%m-%d %H:%M:%S')} UTC")
    print(f"  Coordenadas:  {bd.latitude:.6f}, {bd.longitude:.6f}")
    print(f"  JD:           {chart['jd']:.6f}")
    print(f"  Confianza:    {bd.time_confidence}")
    print(f"  Sistema casa: {chart['houses']['system_name']}")
    print("-" * 70)

    # Planet positions
    print("\n  POSICIONES PLANETARIAS:")
    print(f"  {'Planeta':<12} {'Longitud':>10} {'Signo':<14} {'Grado':>10} {'Casa':>5} {'Vel.':>8}")
    print("  " + "-" * 60)

    for name, pos in chart["positions"].items():
        sign, deg = deg_to_sign(pos["lon"])
        house = chart["planet_houses"].get(name, "?")
        speed = pos.get("lon_speed", 0.0)
        retro = "R" if speed < 0 else ""
        print(f"  {name:<12} {pos['lon']:>10.4f} {sign:<14} {deg:>8.4f}° {house:>5} {speed:>7.3f}{retro}")

    # Angles
    print("\n  ÁNGULOS:")
    for name, deg in chart["angular_points"].items():
        sign, d = deg_to_sign(deg)
        print(f"  {name:<6} {format_position(deg):<20} ({deg:.4f}°)")

    # House cusps
    print(f"\n  CÚSPIDES ({chart['houses']['system_name']}):")
    for h, info in chart["houses_formatted"].items():
        print(f"  Casa {h:>2}: {format_position(info['degree']):<20} ({info['degree']:.2f}°)")

    # Aspects
    if chart["aspects"]:
        print("\n  ASPECTOS NATALES:")
        print(f"  {'Planeta 1':<12} {'Aspecto':<15} {'Planeta 2':<12} {'Orbe':>8}")
        print("  " + "-" * 50)
        for asp in chart["aspects"]:
            print(f"  {asp['planet1']:<12} {asp['symbol']} {asp['aspect_name']:<13} "
                  f"{asp['planet2']:<12} {asp['orb']:>7.4f}°")

    # Arabic Parts
    print("\n  PARTES ÁRABES:")
    for name, deg in chart["arabic_parts"].items():
        print(f"  {name:<20} {format_position(deg):<20} ({deg:.4f}°)")

    print("\n" + "=" * 70)
