"""
Astral Transit Reader — A powerful astrological transit analysis system.

This package provides:
- Natal chart calculation with multiple house systems
- Day-by-day transit scanning for any year
- Secondary progressions, solar arc, and solar returns
- Event scoring with multi-layer confirmation
- Comprehensive year transit reports
"""

from astral.natal import BirthData, build_natal_chart
from astral.transits import scan_transits_for_year, scan_transits_for_day
from astral.report import generate_year_report
from astral.ephemeris import local_to_utc, get_ephemeris_info
from astral.report_v2 import generate_intelligent_report, export_full_report
from astral.scoring_v2 import score_transits
from astral.knowledge import lookup_interpretation
from astral.extraction import get_asc_ruler, find_eclipses

__version__ = "2.0.0"
__all__ = [
    "BirthData",
    "build_natal_chart",
    "scan_transits_for_year",
    "scan_transits_for_day",
    "generate_year_report",
    "generate_intelligent_report",
    "export_full_report",
    "score_transits",
    "lookup_interpretation",
    "get_asc_ruler",
    "find_eclipses",
    "local_to_utc",
    "get_ephemeris_info",
]
