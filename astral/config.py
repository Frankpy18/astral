"""
config.py — Constants, planet definitions, aspect definitions, adaptive orbs,
house system settings, and scoring weights for the Astral Transit Reader.

NOTE: swisseph planet IDs are stored as plain integers so this module
can be imported without requiring the native C extension. The actual
swisseph library is only imported in modules that need to call it
(ephemeris.py, positions.py, houses.py).
"""

# =============================================================================
# Zodiac Signs
# =============================================================================
ZODIAC = [
    "Aries", "Tauro", "Géminis", "Cáncer", "Leo", "Virgo",
    "Libra", "Escorpio", "Sagitario", "Capricornio", "Acuario", "Piscis"
]

ZODIAC_SYMBOLS = [
    "♈", "♉", "♊", "♋", "♌", "♍",
    "♎", "♏", "♐", "♑", "♒", "♓"
]

# =============================================================================
# Planet Definitions (SwissEph integer IDs)
# =============================================================================
# These are the standard Swiss Ephemeris planet constants.
# See: https://www.astro.com/swisseph/swephprg.htm
PLANETS = {
    "Sun":       0,   # swe.SUN
    "Moon":      1,   # swe.MOON
    "Mercury":   2,   # swe.MERCURY
    "Venus":     3,   # swe.VENUS
    "Mars":      4,   # swe.MARS
    "Jupiter":   5,   # swe.JUPITER
    "Saturn":    6,   # swe.SATURN
    "Uranus":    7,   # swe.URANUS
    "Neptune":   8,   # swe.NEPTUNE
    "Pluto":     9,   # swe.PLUTO
    "TrueNode":  11,  # swe.TRUE_NODE
    "MeanNode":  10,  # swe.MEAN_NODE
    "Lilith":    12,  # swe.MEAN_APOG
}

# Planets used in transit calculations (transiting bodies)
TRANSIT_PLANETS = [
    "Sun", "Moon", "Mercury", "Venus", "Mars",
    "Jupiter", "Saturn", "Uranus", "Neptune", "Pluto", "TrueNode"
]

# Personal planets (receive higher weight in scoring)
PERSONAL_PLANETS = ["Sun", "Moon", "Mercury", "Venus", "Mars"]

# Slow-moving (outer) planets
SLOW_PLANETS = ["Jupiter", "Saturn", "Uranus", "Neptune", "Pluto"]

# Angular points (receive higher weight)
ANGULAR_POINTS = ["Asc", "MC", "Dsc", "IC"]

# =============================================================================
# Aspect Definitions
# =============================================================================
MAJOR_ASPECTS = {
    "conjunction":  0.0,
    "sextile":      60.0,
    "square":       90.0,
    "trine":        120.0,
    "opposition":   180.0,
}

MINOR_ASPECTS = {
    "semisextile":    30.0,
    "semisquare":     45.0,
    "quintile":       72.0,
    "sesquiquadrate": 135.0,
    "quincunx":       150.0,
}

ALL_ASPECTS = {**MAJOR_ASPECTS, **MINOR_ASPECTS}

# Aspect symbols for display
ASPECT_SYMBOLS = {
    "conjunction":    "☌",
    "sextile":        "⚹",
    "square":         "□",
    "trine":          "△",
    "opposition":     "☍",
    "semisextile":    "⚺",
    "semisquare":     "∠",
    "quintile":       "Q",
    "sesquiquadrate": "⚼",
    "quincunx":       "⚻",
}

# =============================================================================
# Adaptive Orbs Configuration
# =============================================================================
DEFAULT_ORBS = {
    # Fast planet transiting
    ("fast", "conjunction"):   1.5,
    ("fast", "sextile"):       1.0,
    ("fast", "square"):        1.5,
    ("fast", "trine"):         1.0,
    ("fast", "opposition"):    1.5,
    ("fast", "semisextile"):   0.5,
    ("fast", "semisquare"):    0.5,
    ("fast", "quintile"):      0.5,
    ("fast", "sesquiquadrate"):0.5,
    ("fast", "quincunx"):      0.5,
    # Slow planet transiting
    ("slow", "conjunction"):   3.0,
    ("slow", "sextile"):       2.0,
    ("slow", "square"):        3.0,
    ("slow", "trine"):         2.0,
    ("slow", "opposition"):    3.0,
    ("slow", "semisextile"):   1.0,
    ("slow", "semisquare"):    1.0,
    ("slow", "quintile"):      1.0,
    ("slow", "sesquiquadrate"):1.0,
    ("slow", "quincunx"):      1.0,
}

def get_planet_speed_type(planet_name: str) -> str:
    """Returns 'fast' or 'slow' based on the planet."""
    if planet_name in SLOW_PLANETS:
        return "slow"
    return "fast"

def get_orb(transit_planet: str, aspect_name: str, orb_config: dict = None) -> float:
    """Get the orb for a given transit planet and aspect."""
    config = orb_config or DEFAULT_ORBS
    speed_type = get_planet_speed_type(transit_planet)
    key = (speed_type, aspect_name)
    return config.get(key, 1.0)

# =============================================================================
# House System Codes
# =============================================================================
HOUSE_SYSTEMS = {
    "Placidus":     b'P',
    "Koch":         b'K',
    "Porphyry":     b'O',
    "Equal":        b'E',
    "Topocentric":  b'T',
    "WholeSigns":   b'W',
    "Manier":       b'M',  # Custom implementation (Vehlow)
}

DEFAULT_HOUSE_SYSTEM = "Placidus"

# =============================================================================
# Scoring Weights (for multi-layer confirmation)
# =============================================================================
DEFAULT_SCORING_WEIGHTS = {
    "transit":      0.40,
    "progression":  0.30,
    "solar_return": 0.20,
    "direction":    0.10,
}

# Importance multipliers for natal points
NATAL_POINT_IMPORTANCE = {
    "Sun":   1.5,
    "Moon":  1.4,
    "Asc":   1.5,
    "MC":    1.4,
    "Mercury": 1.1,
    "Venus": 1.1,
    "Mars":  1.2,
    "Jupiter": 1.0,
    "Saturn": 1.0,
    "Uranus": 0.9,
    "Neptune": 0.9,
    "Pluto": 0.9,
    "TrueNode": 0.8,
    "MeanNode": 0.7,
    "Lilith": 0.7,
    "Dsc":   1.2,
    "IC":    1.2,
}

# Aspect importance
ASPECT_IMPORTANCE = {
    "conjunction":    1.5,
    "opposition":     1.3,
    "square":         1.2,
    "trine":          1.0,
    "sextile":        0.8,
    "quincunx":       0.6,
    "semisquare":     0.5,
    "sesquiquadrate": 0.5,
    "semisextile":    0.4,
    "quintile":       0.4,
}

# =============================================================================
# SwissEph Flag Constants (integer values)
# =============================================================================
FLG_SWIEPH = 2       # Use Swiss Ephemeris
FLG_SPEED  = 256     # Include speed data
FLG_MOSEPH = 4       # Moshier ephemeris (fallback)

# Special body IDs
ECL_NUT = -1  # Ecliptic/nutation
