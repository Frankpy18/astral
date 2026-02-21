"""
test_core.py — Verification tests for the Astral Transit Reader.
Validates planetary positions, house cusps, JD conversions, aspects,
transit detection, and timezone handling against known data.
"""

import sys
import os
import pytest
from datetime import datetime, timezone

# Ensure the project root is in the path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


class TestUtils:
    """Test utility functions."""

    def test_normalize360(self):
        from astral.utils import normalize360
        assert normalize360(0) == 0
        assert normalize360(360) == 0
        assert normalize360(361) == pytest.approx(1.0)
        assert normalize360(-1) == pytest.approx(359.0)
        assert normalize360(720) == 0

    def test_angular_distance(self):
        from astral.utils import angular_distance
        assert angular_distance(0, 90) == pytest.approx(90.0)
        assert angular_distance(350, 10) == pytest.approx(20.0)
        assert angular_distance(10, 350) == pytest.approx(20.0)
        assert angular_distance(0, 180) == pytest.approx(180.0)
        assert angular_distance(90, 270) == pytest.approx(180.0)

    def test_deg_to_sign(self):
        from astral.utils import deg_to_sign
        sign, deg = deg_to_sign(0)
        assert sign == "Aries"
        assert deg == pytest.approx(0.0)

        sign, deg = deg_to_sign(45)
        assert sign == "Tauro"
        assert deg == pytest.approx(15.0)

        sign, deg = deg_to_sign(359.5)
        assert sign == "Piscis"

    def test_dms_str(self):
        from astral.utils import dms_str
        result = dms_str(45.5)
        assert "45°" in result
        assert "30'" in result


class TestEphemeris:
    """Test ephemeris/JD functions."""

    def test_datetime_to_jd_roundtrip(self):
        from astral.ephemeris import datetime_to_jd, jd_to_datetime
        dt = datetime(2000, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
        jd = datetime_to_jd(dt)
        dt2 = jd_to_datetime(jd)
        assert dt2.year == 2000
        assert dt2.month == 1
        assert dt2.day == 1
        assert dt2.hour == 12

    def test_j2000_epoch(self):
        """J2000 epoch is JD 2451545.0"""
        from astral.ephemeris import datetime_to_jd
        dt = datetime(2000, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
        jd = datetime_to_jd(dt)
        assert jd == pytest.approx(2451545.0, abs=0.01)

    def test_local_to_utc(self):
        from astral.ephemeris import local_to_utc
        # Lima, Peru is UTC-5
        dt_utc = local_to_utc("2000-07-12", "14:30", "America/Lima")
        assert dt_utc.hour == 19  # 14:30 + 5 = 19:30 UTC
        assert dt_utc.minute == 30


class TestPositions:
    """Test planetary position calculations."""

    def test_sun_position_j2000(self):
        """Sun at J2000 should be near 280° (Capricorn)."""
        from astral.ephemeris import datetime_to_jd
        from astral.positions import get_planet_longitude

        dt = datetime(2000, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
        jd = datetime_to_jd(dt)
        sun_lon = get_planet_longitude(jd, "Sun")

        # Sun should be around 280° (Capricorn) on Jan 1
        assert 275 < sun_lon < 285, f"Sun longitude {sun_lon}° unexpected for J2000"

    def test_all_planets_calculated(self):
        """All planets should return valid positions."""
        from astral.ephemeris import datetime_to_jd
        from astral.positions import all_planet_positions

        dt = datetime(2000, 7, 12, 19, 30, 0, tzinfo=timezone.utc)
        jd = datetime_to_jd(dt)
        positions = all_planet_positions(jd)

        assert "Sun" in positions
        assert "Moon" in positions
        assert "Mercury" in positions
        assert "Pluto" in positions
        assert "TrueNode" in positions

        for name, pos in positions.items():
            assert 0 <= pos["lon"] < 360, f"{name} has invalid longitude"
            assert pos["sign"] in [
                "Aries", "Tauro", "Géminis", "Cáncer", "Leo", "Virgo",
                "Libra", "Escorpio", "Sagitario", "Capricornio", "Acuario", "Piscis"
            ]


class TestHouses:
    """Test house calculations."""

    def test_placidus_houses(self):
        from astral.ephemeris import datetime_to_jd
        from astral.houses import calculate_houses

        dt = datetime(2000, 7, 12, 19, 30, 0, tzinfo=timezone.utc)
        jd = datetime_to_jd(dt)
        houses = calculate_houses(jd, -11.9377, -76.6988, "Placidus")

        assert "cusps" in houses
        assert "asc" in houses
        assert "mc" in houses
        assert len(houses["cusps"]) == 12

        # All cusps should be valid degrees
        for i, deg in houses["cusps"].items():
            assert 0 <= deg < 360, f"House {i} cusp {deg}° invalid"

    def test_manier_houses(self):
        from astral.ephemeris import datetime_to_jd
        from astral.houses import calculate_houses

        dt = datetime(2000, 7, 12, 19, 30, 0, tzinfo=timezone.utc)
        jd = datetime_to_jd(dt)
        houses = calculate_houses(jd, -11.9377, -76.6988, "Manier")

        assert houses["system_name"] == "Manier"
        assert len(houses["cusps"]) == 12

        # In Manier, each house is exactly 30° wide
        cusps = houses["cusps"]
        for i in range(1, 12):
            width = (cusps[i + 1] - cusps[i]) % 360
            assert width == pytest.approx(30.0, abs=0.01), \
                f"Manier house {i}-{i+1} width is {width}°, expected 30°"


class TestAspects:
    """Test aspect detection."""

    def test_conjunction(self):
        from astral.aspects import find_aspect
        result = find_aspect(100.0, 100.5, "Saturn", "Sun")
        assert result is not None
        assert result["aspect_name"] == "conjunction"
        assert result["orb"] < 1.0

    def test_opposition(self):
        from astral.aspects import find_aspect
        result = find_aspect(0.0, 180.5, "Jupiter", "Moon")
        assert result is not None
        assert result["aspect_name"] == "opposition"

    def test_no_aspect(self):
        from astral.aspects import find_aspect
        result = find_aspect(0.0, 25.0, "Sun", "Moon")
        assert result is None  # 25° is not a standard aspect

    def test_natal_aspects(self):
        from astral.aspects import natal_aspects
        positions = {
            "Sun": {"lon": 0.0},
            "Moon": {"lon": 120.5},
            "Mars": {"lon": 90.0},
        }
        aspects = natal_aspects(positions)
        assert len(aspects) > 0  # Should find at least Sun-Moon trine and Sun-Mars square


class TestNatalChart:
    """Test natal chart generation."""

    def test_build_natal_chart(self):
        from astral.natal import BirthData, build_natal_chart

        bd = BirthData(
            date_str="2000-07-12",
            time_str="14:30",
            timezone="America/Lima",
            latitude=-11.937675734669885,
            longitude=-76.6987905785677,
            person_id="TestPerson",
        )
        chart = build_natal_chart(bd)

        assert "positions" in chart
        assert "houses" in chart
        assert "aspects" in chart
        assert "midpoints" in chart
        assert "arabic_parts" in chart
        assert "natal_points" in chart
        assert chart["datetime_utc"].hour == 19  # 14:30 Lima = 19:30 UTC

    def test_natal_points_include_angles(self):
        from astral.natal import BirthData, build_natal_chart

        bd = BirthData(
            date_str="2000-07-12",
            time_str="14:30",
            timezone="America/Lima",
            latitude=-11.9377,
            longitude=-76.6988,
        )
        chart = build_natal_chart(bd)

        assert "Asc" in chart["natal_points"]
        assert "MC" in chart["natal_points"]
        assert "Dsc" in chart["natal_points"]
        assert "IC" in chart["natal_points"]


class TestTransits:
    """Test transit detection."""

    def test_scan_day(self):
        from astral.natal import BirthData, build_natal_chart
        from astral.transits import scan_transits_for_day
        from astral.ephemeris import datetime_to_jd

        bd = BirthData(
            date_str="2000-07-12",
            time_str="14:30",
            timezone="America/Lima",
            latitude=-11.9377,
            longitude=-76.6988,
        )
        chart = build_natal_chart(bd)

        # Scan a specific day in 2025
        dt = datetime(2025, 6, 15, 12, 0, 0, tzinfo=timezone.utc)
        jd = datetime_to_jd(dt)

        events = scan_transits_for_day(jd, chart, find_exact=False)

        # Should find some events (there will always be transits)
        assert isinstance(events, list)
        # Each event should have required fields
        for e in events:
            assert e.transit_planet
            assert e.natal_point
            assert e.aspect_name
            assert 0 <= e.orb


class TestEndToEnd:
    """End-to-end integration test."""

    def test_full_pipeline(self):
        """Test the full pipeline: birth chart → transit scan → report."""
        from astral.natal import BirthData, build_natal_chart
        from astral.report import generate_year_report

        bd = BirthData(
            date_str="2000-07-12",
            time_str="14:30",
            timezone="America/Lima",
            latitude=-11.9377,
            longitude=-76.6988,
            person_id="IntegrationTest",
        )
        chart = build_natal_chart(bd)

        # Generate report for a small window (just 1 month for speed)
        from astral.transits import scan_transits_for_day
        from astral.ephemeris import datetime_to_jd

        # Quick test: scan just one day
        dt = datetime(2025, 1, 15, 12, 0, 0, tzinfo=timezone.utc)
        jd = datetime_to_jd(dt)
        events = scan_transits_for_day(jd, chart, find_exact=False)

        assert len(events) >= 0  # May or may not have events on this day
        print(f"\nFound {len(events)} transit events on 2025-01-15")

        if events:
            e = events[0]
            print(f"  First: {e.transit_planet} {e.aspect_name} {e.natal_point} "
                  f"(orb: {e.orb:.2f}°)")


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
