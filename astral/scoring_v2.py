"""
scoring_v2.py — Enhanced transit scoring with the user's 5-factor formula.

Score = BASE_WEIGHT × NATAL_MULT × ASPECT_MULT × ORB_MULT × PHASE_MULT + BONUSES

Produces absolute scores (not 0-100%) so transits can be ranked by
genuine astrological significance.
"""

from typing import Any, Dict, List, Optional

from astral.config import SLOW_PLANETS


# =============================================================================
# Factor 1: Base Weight by Transit Planet
# =============================================================================
PLANET_BASE_WEIGHT = {
    "Pluto":     10,
    "Neptune":    9,
    "Uranus":     9,
    "Saturn":     8,
    "Jupiter":    6,
    "Mars":       3,
    "Sun":        2,
    "Venus":      2,
    "Mercury":    1,
    "Moon":       1,
    "TrueNode":   4,
    "MeanNode":   3,
    "Lilith":     2,
}

# =============================================================================
# Factor 2: Natal Point Multiplier
# =============================================================================
NATAL_POINT_MULT = {
    # Angular points (highest)
    "Asc":       3.0,
    "MC":        3.0,
    "Dsc":       2.8,
    "IC":        2.8,
    # Luminaries
    "Sun":       2.5,
    "Moon":      2.5,
    # ASC ruler handled dynamically (+2.0)
    # Nodes
    "TrueNode":  1.8,
    "MeanNode":  1.5,
    # Personal planets
    "Venus":     1.5,
    "Mars":      1.5,
    "Mercury":   1.3,
    # Outer planets
    "Jupiter":   1.2,
    "Saturn":    1.2,
    "Uranus":    1.0,
    "Neptune":   1.0,
    "Pluto":     1.0,
    # Special points
    "Lilith":    0.8,
    "PartOfFortune": 0.7,
    "Vertex":    1.5,
}

# =============================================================================
# Factor 3: Aspect Multiplier
# =============================================================================
ASPECT_MULT = {
    "conjunction":    2.0,
    "opposition":     1.7,
    "square":         1.5,
    "trine":          1.0,
    "sextile":        0.8,
    "quincunx":       0.6,
    "semisquare":     0.5,
    "sesquiquadrate": 0.5,
    "semisextile":    0.4,
    "quintile":       0.4,
}

# =============================================================================
# Factor 4: Orb Multiplier
# =============================================================================
def orb_multiplier(orb: float) -> float:
    """
    Calculate the orb multiplier.
    Tighter orbs = much higher score.

    0.0 - 0.5° → ×2.0
    0.5 - 1.0° → ×1.6
    1.0 - 2.0° → ×1.2
    2.0 - 3.0° → ×0.8
    > 3.0°     → ×0.4
    """
    if orb <= 0.5:
        return 2.0
    elif orb <= 1.0:
        return 1.6
    elif orb <= 2.0:
        return 1.2
    elif orb <= 3.0:
        return 0.8
    else:
        return 0.4


# =============================================================================
# Factor 5: Phase Multiplier + Bonuses
# =============================================================================
BONUS_STATIONARY = 15
BONUS_ECLIPSE = 12
BONUS_TRIPLE_TRANSIT = 8
MULT_APPLYING = 1.3
MULT_SEPARATING = 1.0
MULT_TRIPLE_TRANSIT = 1.5


def score_single_transit(event: Dict[str, Any],
                          asc_ruler: str = "",
                          ) -> Dict[str, Any]:
    """
    Score a single transit event using the 5-factor formula.

    Args:
        event: Enhanced transit event dict (from extraction.build_enhanced_transit)
        asc_ruler: Name of the ASC ruler planet

    Returns:
        Dict with score, breakdown, and strength label
    """
    tp = event.get("transit_planet", "")
    np_ = event.get("natal_point", "")
    aspect = event.get("aspect_name", "")
    orb = event.get("orb", 5.0)
    applying = event.get("applying", False)

    # --- Factor 1: Base weight ---
    base = PLANET_BASE_WEIGHT.get(tp, 1)

    # --- Factor 2: Natal point multiplier ---
    natal_mult = NATAL_POINT_MULT.get(np_, 1.0)
    # Bonus if touching ASC ruler
    if np_ == asc_ruler and asc_ruler:
        natal_mult = max(natal_mult, 2.0)

    # --- Factor 3: Aspect multiplier ---
    asp_mult = ASPECT_MULT.get(aspect, 0.5)

    # --- Factor 4: Orb multiplier ---
    orb_mult = orb_multiplier(orb)

    # --- Factor 5: Phase multiplier ---
    phase_mult = MULT_APPLYING if applying else MULT_SEPARATING

    # --- Core score ---
    core_score = base * natal_mult * asp_mult * orb_mult * phase_mult

    # --- Bonuses ---
    bonuses = 0
    bonus_details = []

    if event.get("is_stationary", False):
        bonuses += BONUS_STATIONARY
        bonus_details.append(f"Estación: +{BONUS_STATIONARY}")

    if event.get("eclipse_activation"):
        bonuses += BONUS_ECLIPSE
        bonus_details.append(f"Eclipse: +{BONUS_ECLIPSE}")

    if event.get("is_triple_transit", False):
        core_score *= MULT_TRIPLE_TRANSIT
        bonuses += BONUS_TRIPLE_TRANSIT
        bonus_details.append(f"Triple tránsito: ×{MULT_TRIPLE_TRANSIT} +{BONUS_TRIPLE_TRANSIT}")

    if event.get("touches_asc_ruler", False) and tp != asc_ruler:
        # Bonus when a transit aspects the natal ASC ruler planet
        bonuses += 5
        bonus_details.append("Toca regente ASC: +5")

    final_score = round(core_score + bonuses, 2)

    # --- Strength label ---
    if final_score >= 80:
        strength = "EXCEPCIONAL"
    elif final_score >= 50:
        strength = "MUY FUERTE"
    elif final_score >= 30:
        strength = "FUERTE"
    elif final_score >= 15:
        strength = "MODERADO"
    elif final_score >= 8:
        strength = "LEVE"
    else:
        strength = "MUY LEVE"

    return {
        "score": final_score,
        "strength_label": strength,
        "breakdown": {
            "base_weight": base,
            "natal_mult": natal_mult,
            "aspect_mult": asp_mult,
            "orb_mult": orb_mult,
            "phase_mult": phase_mult,
            "core_score": round(core_score, 2),
            "bonuses": bonuses,
            "bonus_details": bonus_details,
        },
    }


def score_transits(events: List[Dict[str, Any]],
                    natal_chart: Dict[str, Any],
                    eclipses: Optional[List[Dict]] = None,
                    ) -> List[Dict[str, Any]]:
    """
    Score all transit events using the v2 5-factor formula.
    Returns events sorted by score (highest first).

    This is the main entry point for the scoring v2 system.

    Args:
        events: List of transit event dicts (from scan_transits_for_year)
        natal_chart: Natal chart dict
        eclipses: Optional list of eclipses

    Returns:
        List of scored event dicts, sorted by score descending
    """
    from astral.extraction import (
        get_asc_ruler, detect_triple_transits,
        build_enhanced_transit
    )

    # Get ASC ruler
    asc_data = get_asc_ruler(natal_chart)
    asc_ruler = asc_data.get("ruler_planet", "")

    # Detect triple transits
    triple_transits = detect_triple_transits(events)

    # Enhance and score each event
    scored = []
    for event in events:
        # Build enhanced event
        enhanced = build_enhanced_transit(
            event, natal_chart, eclipses, triple_transits
        )

        # Score it
        score_data = score_single_transit(enhanced, asc_ruler)

        # Merge
        enhanced["score"] = score_data["score"]
        enhanced["strength_label"] = score_data["strength_label"]
        enhanced["score_breakdown"] = score_data["breakdown"]

        scored.append(enhanced)

    # Sort by score descending
    scored.sort(key=lambda x: x.get("score", 0), reverse=True)

    return scored
