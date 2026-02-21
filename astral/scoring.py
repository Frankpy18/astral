"""
scoring.py — Event strength / probabilistic scoring engine.
Multi-layer "triple confirmation" scoring using transits, progressions,
solar returns, and directions with configurable weights.
"""

from typing import Any, Dict, List, Optional

from astral.config import (
    DEFAULT_SCORING_WEIGHTS, NATAL_POINT_IMPORTANCE,
    ASPECT_IMPORTANCE, PERSONAL_PLANETS, SLOW_PLANETS,
    ANGULAR_POINTS, MAJOR_ASPECTS, get_orb
)
from astral.transits import TransitEvent
from astral.aspects import find_aspect
from astral.utils import angular_distance, normalize360


def score_orb_closeness(orb: float, max_orb: float) -> float:
    """
    Score based on how close the aspect is to exactness.
    Returns 0.0 to 1.0 (exact = 1.0).
    """
    if max_orb <= 0:
        return 1.0
    closeness = max(0.0, 1.0 - (orb / max_orb))
    return closeness


def score_planet_importance(transit_planet: str, natal_point: str) -> float:
    """
    Score based on the importance of the planets involved.
    Personal planet transits to personal points score highest.
    """
    # Transit planet importance
    if transit_planet in SLOW_PLANETS:
        tp_score = 1.5  # Slow transits are more significant
    elif transit_planet in PERSONAL_PLANETS:
        tp_score = 1.0
    else:
        tp_score = 0.8

    # Natal point importance
    np_score = NATAL_POINT_IMPORTANCE.get(natal_point, 0.7)

    return (tp_score * np_score)


def score_transit_event(event: TransitEvent,
                        natal_chart: Dict[str, Any],
                        progressions: Optional[Dict[str, Any]] = None,
                        solar_return: Optional[Dict[str, Any]] = None,
                        directions: Optional[Dict[str, Any]] = None,
                        weights: Optional[Dict[str, float]] = None) -> Dict[str, Any]:
    """
    Score a transit event with multi-layer confirmation.

    Scoring layers:
      1. Transit base (orb closeness + planet importance + aspect importance)
      2. Progression confirmation (does a progressed planet also aspect the natal point?)
      3. Solar return confirmation (is the natal point active in the SR?
      4. Direction confirmation (is there a direction to the same point?)

    Args:
        event: TransitEvent to score
        natal_chart: Natal chart dict
        progressions: Optional progressed positions dict
        solar_return: Optional solar return chart dict
        directions: Optional directions dict
        weights: Scoring weights (default: 40/30/20/10)

    Returns:
        Dict with confidence_score (0-100), evidence_breakdown, and strength_label
    """
    if weights is None:
        weights = DEFAULT_SCORING_WEIGHTS

    # --- Layer 1: Transit base score ---
    max_orb = get_orb(event.transit_planet, event.aspect_name)
    orb_score = score_orb_closeness(event.orb, max_orb)
    importance_score = score_planet_importance(event.transit_planet, event.natal_point)
    aspect_score = ASPECT_IMPORTANCE.get(event.aspect_name, 0.5)

    # Applying bonus (applying aspects are more potent)
    applying_bonus = 1.2 if event.applying else 1.0

    transit_score = min(1.0, orb_score * importance_score * aspect_score * applying_bonus)

    # --- Layer 2: Progression confirmation ---
    prog_score = 0.0
    prog_evidence = "No data"
    if progressions and "positions" in progressions:
        for p_name, p_pos in progressions["positions"].items():
            natal_lon = natal_chart["natal_points"].get(event.natal_point)
            if natal_lon is not None:
                dist = angular_distance(p_pos["lon"], natal_lon)
                for asp_name, asp_angle in MAJOR_ASPECTS.items():
                    if abs(dist - asp_angle) < 2.0:  # 2° orb for progressions
                        prog_score = max(prog_score, 0.7 + 0.3 * (1 - abs(dist - asp_angle) / 2.0))
                        prog_evidence = f"Prog {p_name} {asp_name} natal {event.natal_point} (orb {abs(dist-asp_angle):.2f}°)"
                        break

    # --- Layer 3: Solar return confirmation ---
    sr_score = 0.0
    sr_evidence = "No data"
    if solar_return and "positions" in solar_return:
        natal_lon = natal_chart["natal_points"].get(event.natal_point)
        if natal_lon is not None:
            for sr_name, sr_pos in solar_return["positions"].items():
                dist = angular_distance(sr_pos["lon"], natal_lon)
                for asp_name, asp_angle in MAJOR_ASPECTS.items():
                    if abs(dist - asp_angle) < 3.0:  # 3° orb for SR
                        sr_score = max(sr_score, 0.6 + 0.4 * (1 - abs(dist - asp_angle) / 3.0))
                        sr_evidence = f"SR {sr_name} {asp_name} natal {event.natal_point}"
                        break

    # --- Layer 4: Direction confirmation ---
    dir_score = 0.0
    dir_evidence = "No data"
    if directions and "positions" in directions:
        natal_lon = natal_chart["natal_points"].get(event.natal_point)
        if natal_lon is not None:
            for d_name, d_pos in directions["positions"].items():
                d_lon = d_pos["lon"] if isinstance(d_pos, dict) else d_pos
                dist = angular_distance(d_lon, natal_lon)
                for asp_name, asp_angle in MAJOR_ASPECTS.items():
                    if abs(dist - asp_angle) < 1.5:  # 1.5° orb for directions
                        dir_score = max(dir_score, 0.5 + 0.5 * (1 - abs(dist - asp_angle) / 1.5))
                        dir_evidence = f"Dir {d_name} {asp_name} natal {event.natal_point}"
                        break

    # --- Weighted final score ---
    raw_score = (
        weights["transit"] * transit_score +
        weights["progression"] * prog_score +
        weights["solar_return"] * sr_score +
        weights["direction"] * dir_score
    )

    # Scale to 0-100
    confidence = min(100.0, raw_score * 100.0 / max(sum(weights.values()), 0.01))

    # Strength label
    if confidence >= 80:
        strength = "MUY FUERTE"
    elif confidence >= 60:
        strength = "FUERTE"
    elif confidence >= 40:
        strength = "MODERADO"
    elif confidence >= 20:
        strength = "DÉBIL"
    else:
        strength = "MUY DÉBIL"

    return {
        "confidence_score": round(confidence, 2),
        "strength_label": strength,
        "evidence_breakdown": {
            "transit": {
                "score": round(transit_score * 100, 2),
                "orb_closeness": round(orb_score, 4),
                "planet_importance": round(importance_score, 4),
                "aspect_importance": round(aspect_score, 4),
                "applying": event.applying,
            },
            "progression": {
                "score": round(prog_score * 100, 2),
                "evidence": prog_evidence,
            },
            "solar_return": {
                "score": round(sr_score * 100, 2),
                "evidence": sr_evidence,
            },
            "direction": {
                "score": round(dir_score * 100, 2),
                "evidence": dir_evidence,
            },
        },
    }


def score_all_events(events: List[TransitEvent],
                     natal_chart: Dict[str, Any],
                     progressions: Optional[Dict[str, Any]] = None,
                     solar_return: Optional[Dict[str, Any]] = None,
                     directions: Optional[Dict[str, Any]] = None,
                     weights: Optional[Dict[str, float]] = None) -> List[Dict[str, Any]]:
    """
    Score all transit events and return them with scores attached.

    Returns:
        List of dicts, each with the event data + scoring info, sorted by confidence.
    """
    scored = []
    for event in events:
        score_info = score_transit_event(
            event, natal_chart, progressions, solar_return, directions, weights
        )
        scored.append({
            "date": event.date,
            "exact_time": event.exact_time,
            "transit_planet": event.transit_planet,
            "natal_point": event.natal_point,
            "aspect_name": event.aspect_name,
            "aspect_angle": event.aspect_angle,
            "orb": event.orb,
            "applying": event.applying,
            "confidence_score": score_info["confidence_score"],
            "strength_label": score_info["strength_label"],
            "evidence_breakdown": score_info["evidence_breakdown"],
        })

    # Sort by confidence (highest first)
    scored.sort(key=lambda x: x["confidence_score"], reverse=True)
    return scored
