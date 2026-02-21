"""
extraction.py — Enhanced data extraction for intelligent reports.
Fills the gaps identified in the audit: stationary detection, ASC ruler,
vertex, eclipses, triple-transit tracking, and transit house placement.
"""

import math
from datetime import datetime, timezone, timedelta
from typing import Any, Dict, List, Optional, Tuple

import ephem

from astral.config import PLANETS, SLOW_PLANETS
from astral.positions import planet_position, get_planet_longitude
from astral.houses import planet_in_house
from astral.ephemeris import datetime_to_jd, jd_to_datetime
from astral.knowledge import SIGN_RULERS
from astral.utils import normalize360, angular_distance


# =============================================================================
# Ascendant Ruler
# =============================================================================
def get_asc_ruler(natal_chart: Dict[str, Any]) -> Dict[str, Any]:
    """
    Determine the ruler of the Ascendant sign.

    Returns:
        Dict with ruler_planet, asc_sign, ruler_position (lon, sign, house)
    """
    houses = natal_chart.get("houses", {})
    asc_deg = houses.get("asc", 0.0)
    positions = natal_chart.get("positions", {})

    # Determine ASC sign
    sign_index = int(asc_deg // 30)
    from astral.config import ZODIAC
    asc_sign = ZODIAC[sign_index]

    ruler_planet = SIGN_RULERS.get(asc_sign, "Sun")
    ruler_pos = positions.get(ruler_planet, {})

    # Find which house the ruler is in
    cusps = houses.get("cusps", {})
    ruler_house = 1
    if ruler_pos and cusps:
        ruler_house = planet_in_house(
            ruler_pos.get("lon", 0.0), cusps,
            houses.get("system_name", "Placidus")
        )

    return {
        "ruler_planet": ruler_planet,
        "asc_sign": asc_sign,
        "ruler_lon": ruler_pos.get("lon", 0.0),
        "ruler_sign": ruler_pos.get("sign", ""),
        "ruler_house": ruler_house,
    }


# =============================================================================
# Stationary Detection
# =============================================================================
def is_stationary(jd: float, planet_name: str,
                  threshold: float = 0.04) -> bool:
    """
    Detect if a planet is stationary (near-zero speed).

    A planet is stationary when its daily motion drops below the threshold.
    For outer planets this indicates a station direct or station retrograde.

    Args:
        jd: Julian Day
        planet_name: Planet name
        threshold: Speed threshold in degrees/day (default 0.04°/day)

    Returns:
        True if the planet's speed is below the threshold
    """
    if planet_name in ("Sun", "Moon"):
        return False  # Luminaries are never stationary

    pos = planet_position(jd, planet_name)
    speed = abs(pos.get("lon_speed", 1.0))
    return speed < threshold


def is_retrograde(speed: float) -> bool:
    """Check if a planet is retrograde based on its speed."""
    return speed < 0


def get_motion_status(speed: float, planet_name: str,
                      stationary_threshold: float = 0.04) -> str:
    """
    Get a human-readable motion status.

    Returns: 'direct', 'retrograde', 'stationary_direct', or 'stationary_retrograde'
    """
    if planet_name in ("Sun", "Moon"):
        return "direct"

    if abs(speed) < stationary_threshold:
        return "stationary_retrograde" if speed < 0 else "stationary_direct"
    return "retrograde" if speed < 0 else "direct"


# =============================================================================
# Transit House Placement
# =============================================================================
def transit_house(transit_lon: float, natal_chart: Dict[str, Any]) -> int:
    """
    Determine which natal house a transiting planet is currently in.

    Args:
        transit_lon: Ecliptic longitude of the transiting planet
        natal_chart: Natal chart dict

    Returns:
        House number (1-12)
    """
    houses = natal_chart.get("houses", {})
    cusps = houses.get("cusps", {})
    system = houses.get("system_name", "Placidus")

    if not cusps:
        return 1

    return planet_in_house(transit_lon, cusps, system)


# =============================================================================
# Triple Transit Detection
# =============================================================================
def detect_triple_transits(events: List[Dict[str, Any]],
                           window_days: int = 180) -> List[Dict[str, Any]]:
    """
    Detect triple transits (Direct-Retrograde-Direct pattern).

    A triple transit occurs when a slow planet aspects a natal point,
    retrogrades back over it, then passes direct over it again.

    Args:
        events: Scored transit events from a year scan
        window_days: Maximum days between first and last pass

    Returns:
        List of dicts with keys: transit_planet, natal_point, aspect_name,
        passes (list of dates), is_triple
    """
    from collections import defaultdict

    # Group events by (transit_planet, natal_point, aspect_name)
    groups = defaultdict(list)
    for event in events:
        tp = event.get("transit_planet", "")
        np_ = event.get("natal_point", "")
        asp = event.get("aspect_name", "")

        # Only slow planets can form triple transits
        if tp not in SLOW_PLANETS:
            continue

        key = (tp, np_, asp)
        groups[key].append(event)

    triples = []
    for key, group_events in groups.items():
        # Sort by date
        sorted_events = sorted(group_events, key=lambda x: x.get("date", ""))

        if len(sorted_events) >= 2:
            # Check if they span a reasonable window
            first_date = sorted_events[0].get("date", "")
            last_date = sorted_events[-1].get("date", "")

            try:
                d1 = datetime.strptime(first_date, "%Y-%m-%d")
                d2 = datetime.strptime(last_date, "%Y-%m-%d")
                span = (d2 - d1).days
            except (ValueError, TypeError):
                span = 0

            if 30 <= span <= window_days:
                triples.append({
                    "transit_planet": key[0],
                    "natal_point": key[1],
                    "aspect_name": key[2],
                    "passes": [e.get("date") for e in sorted_events],
                    "pass_count": len(sorted_events),
                    "is_triple": len(sorted_events) >= 3,
                    "span_days": span,
                })

    return triples


# =============================================================================
# Vertex Calculation
# =============================================================================
def calculate_vertex(jd_ut: float, lat: float, lon: float) -> float:
    """
    Calculate the Vertex point.

    The Vertex is the Ascendant calculated for the colatitude
    (90° - latitude). It represents fated encounters and
    relationships beyond personal control.

    Args:
        jd_ut: Julian Day (UT)
        lat: Geographic latitude
        lon: Geographic longitude

    Returns:
        Ecliptic longitude of the Vertex in degrees
    """
    # Colatitude
    colat = 90.0 - lat

    # Calculate the Ascendant at colatitude
    d = ephem.Date(jd_ut - 2415020.0)

    observer = ephem.Observer()
    observer.lat = str(colat)
    observer.lon = str(lon)
    observer.date = d
    observer.pressure = 0
    observer.epoch = ephem.J2000

    lst = float(observer.sidereal_time())  # radians

    # Obliquity
    T = (jd_ut - 2451545.0) / 36525.0
    eps = math.radians(23.439291 - 0.0130042 * T)

    # Ascendant formula at colatitude
    lat_rad = math.radians(colat)
    y = -math.cos(lst)
    x = (math.sin(eps) * math.tan(lat_rad)) + (math.cos(eps) * math.sin(lst))
    asc_rad = math.atan2(y, x)
    vertex_deg = normalize360(math.degrees(asc_rad))

    return vertex_deg


# =============================================================================
# Sun/Moon Midpoint
# =============================================================================
def sun_moon_midpoint(natal_chart: Dict[str, Any]) -> float:
    """
    Calculate the Sun/Moon midpoint from the natal chart.

    This is one of the most sensitive points in the chart.

    Returns:
        Ecliptic longitude of the Sun/Moon midpoint
    """
    positions = natal_chart.get("positions", {})
    sun_lon = positions.get("Sun", {}).get("lon", 0.0)
    moon_lon = positions.get("Moon", {}).get("lon", 0.0)

    # Shorter arc midpoint
    diff = normalize360(moon_lon) - normalize360(sun_lon)
    if diff < 0:
        diff += 360.0
    if diff > 180.0:
        midpoint = normalize360(sun_lon + diff / 2.0 + 180.0)
    else:
        midpoint = normalize360(sun_lon + diff / 2.0)

    return midpoint


# =============================================================================
# Eclipse Detection (using New/Full Moon + Node proximity)
# =============================================================================
def find_eclipses(year: int, node_orb: float = 18.0) -> List[Dict[str, Any]]:
    """
    Find solar and lunar eclipses in a given year.

    Eclipses occur when a New Moon (solar) or Full Moon (lunar) happens
    near the lunar node axis. We scan all lunations and check proximity.

    Args:
        year: Year to search
        node_orb: Maximum orb from node axis for eclipse (default 18 deg)

    Returns:
        List of dicts with type, date, longitude, node_distance
    """
    eclipses = []

    # Scan each month for New Moons (solar eclipses) and Full Moons (lunar)
    d = ephem.Date(f"{year}/1/1")
    end = ephem.Date(f"{year + 1}/1/1")

    # --- Solar eclipses: New Moons near nodes ---
    current = d
    while current < end:
        try:
            nm = ephem.next_new_moon(current)
            if nm >= end:
                break

            # Get Sun position at new moon
            sun = ephem.Sun()
            sun.compute(nm, epoch=ephem.J2000)
            ecl_sun = ephem.Ecliptic(sun, epoch=ephem.J2000)
            sun_lon = normalize360(math.degrees(float(ecl_sun.lon)))

            # Get node position
            jd_nm = float(nm) + 2415020.0
            from astral.positions import planet_position
            node_pos = planet_position(jd_nm, "TrueNode")
            node_lon = node_pos["lon"]

            # Check proximity to node axis (node or anti-node)
            dist_to_node = angular_distance(sun_lon, node_lon)
            dist_to_antinode = angular_distance(sun_lon, normalize360(node_lon + 180))
            min_dist = min(dist_to_node, dist_to_antinode)

            if min_dist <= node_orb:
                dt_tuple = ephem.Date(nm).tuple()
                date_str = f"{int(dt_tuple[0]):04d}-{int(dt_tuple[1]):02d}-{int(dt_tuple[2]):02d}"

                eclipses.append({
                    "type": "solar",
                    "date": date_str,
                    "jd": jd_nm,
                    "longitude": sun_lon,
                    "node_distance": round(min_dist, 2),
                })

            current = nm + 1  # Skip ahead past this new moon
        except Exception:
            current += 30
            continue

    # --- Lunar eclipses: Full Moons near nodes ---
    current = d
    while current < end:
        try:
            fm = ephem.next_full_moon(current)
            if fm >= end:
                break

            # Get Moon position at full moon
            moon = ephem.Moon()
            moon.compute(fm, epoch=ephem.J2000)
            ecl_moon = ephem.Ecliptic(moon, epoch=ephem.J2000)
            moon_lon = normalize360(math.degrees(float(ecl_moon.lon)))

            # Get node position
            jd_fm = float(fm) + 2415020.0
            node_pos = planet_position(jd_fm, "TrueNode")
            node_lon = node_pos["lon"]

            # Check proximity to node axis
            dist_to_node = angular_distance(moon_lon, node_lon)
            dist_to_antinode = angular_distance(moon_lon, normalize360(node_lon + 180))
            min_dist = min(dist_to_node, dist_to_antinode)

            if min_dist <= node_orb:
                dt_tuple = ephem.Date(fm).tuple()
                date_str = f"{int(dt_tuple[0]):04d}-{int(dt_tuple[1]):02d}-{int(dt_tuple[2]):02d}"

                eclipses.append({
                    "type": "lunar",
                    "date": date_str,
                    "jd": jd_fm,
                    "longitude": moon_lon,
                    "node_distance": round(min_dist, 2),
                })

            current = fm + 1
        except Exception:
            current += 30
            continue

    # Sort by date
    eclipses.sort(key=lambda x: x.get("jd", 0))
    return eclipses


def check_eclipse_activation(eclipses: List[Dict[str, Any]],
                              natal_points: Dict[str, float],
                              orb: float = 3.0) -> List[Dict[str, Any]]:
    """
    Check which eclipses activate natal points.

    Args:
        eclipses: List of eclipse dicts from find_eclipses()
        natal_points: Dict of point_name -> longitude
        orb: Maximum orb in degrees for activation

    Returns:
        List of activation dicts with eclipse info and natal point touched
    """
    activations = []

    for eclipse in eclipses:
        ecl_lon = eclipse.get("longitude", 0.0)

        for point_name, point_lon in natal_points.items():
            dist = angular_distance(ecl_lon, point_lon)

            # Check conjunction or opposition
            if dist <= orb:
                activations.append({
                    "eclipse": eclipse,
                    "natal_point": point_name,
                    "natal_lon": point_lon,
                    "aspect": "conjunction",
                    "orb": round(dist, 2),
                })
            elif abs(dist - 180.0) <= orb:
                activations.append({
                    "eclipse": eclipse,
                    "natal_point": point_name,
                    "natal_lon": point_lon,
                    "aspect": "opposition",
                    "orb": round(abs(dist - 180.0), 2),
                })

    return activations


# =============================================================================
# Enhanced Transit Builder
# =============================================================================
def build_enhanced_transit(event: Dict[str, Any],
                           natal_chart: Dict[str, Any],
                           eclipses: Optional[List[Dict]] = None,
                           triple_transits: Optional[List[Dict]] = None
                           ) -> Dict[str, Any]:
    """
    Enrich a scored transit event with all additional data fields:
    - Motion status (direct/retrograde/stationary)
    - House the transit planet is passing through
    - Whether it's part of a triple transit
    - Eclipse activation status
    - ASC ruler relevance

    Args:
        event: A scored transit event dict
        natal_chart: Natal chart dict
        eclipses: Optional list of eclipses for the year
        triple_transits: Optional list of detected triple transits

    Returns:
        Enhanced event dict with additional fields
    """
    enhanced = dict(event)

    # --- Transit planet position at event time ---
    # Use the date to estimate JD
    date_str = event.get("date", "")
    try:
        dt = datetime.strptime(date_str, "%Y-%m-%d").replace(tzinfo=timezone.utc)
        jd = datetime_to_jd(dt)
    except (ValueError, TypeError):
        jd = None

    tp_name = event.get("transit_planet", "")

    if jd and tp_name:
        pos = planet_position(jd, tp_name)

        # Motion status — reuse speed from pos to avoid redundant calculation
        speed = pos.get("lon_speed", 1.0)
        enhanced["motion"] = get_motion_status(speed, tp_name)
        enhanced["is_retrograde"] = is_retrograde(speed)
        # Use speed directly instead of calling is_stationary() which
        # would call planet_position() a second time
        enhanced["is_stationary"] = (
            tp_name not in ("Sun", "Moon") and abs(speed) < 0.04
        )
        enhanced["speed"] = round(speed, 4)

        # Transit house
        enhanced["transit_house"] = transit_house(pos["lon"], natal_chart)
    else:
        enhanced["motion"] = "unknown"
        enhanced["is_retrograde"] = False
        enhanced["is_stationary"] = False
        enhanced["speed"] = 0.0
        enhanced["transit_house"] = 0

    # --- Triple transit check ---
    enhanced["is_triple_transit"] = False
    enhanced["triple_info"] = None
    if triple_transits:
        np_ = event.get("natal_point", "")
        asp = event.get("aspect_name", "")
        for tt in triple_transits:
            if (tt["transit_planet"] == tp_name and
                tt["natal_point"] == np_ and
                tt["aspect_name"] == asp):
                enhanced["is_triple_transit"] = True
                enhanced["triple_info"] = tt
                break

    # --- Eclipse activation ---
    enhanced["eclipse_activation"] = None
    if eclipses and jd:
        natal_points = natal_chart.get("natal_points", {})
        np_name = event.get("natal_point", "")
        np_lon = natal_points.get(np_name)
        if np_lon is not None:
            for ecl in eclipses:
                ecl_lon = ecl.get("longitude", 0.0)
                dist = angular_distance(ecl_lon, np_lon)
                if dist <= 3.0 or abs(dist - 180.0) <= 3.0:
                    enhanced["eclipse_activation"] = ecl
                    break

    # --- ASC ruler relevance ---
    asc_data = get_asc_ruler(natal_chart)
    enhanced["touches_asc_ruler"] = (
        event.get("natal_point", "") == asc_data.get("ruler_planet", "")
    )

    return enhanced
