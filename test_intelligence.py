"""Quick integration test for the new intelligent report system."""
import sys
sys.path.insert(0, ".")

from astral import BirthData, build_natal_chart, generate_intelligent_report
from astral.knowledge import lookup_interpretation
from astral.extraction import get_asc_ruler, find_eclipses, calculate_vertex, sun_moon_midpoint

# 1. Build natal chart
print("=" * 60)
print("TEST 1: Build natal chart")
bd = BirthData(
    date_str="2000-07-12",
    time_str="14:30",
    latitude=-12.0464,
    longitude=-77.0428,
    timezone="America/Lima",
    person_id="Test Subject"
)
chart = build_natal_chart(bd)
print(f"  ✓ Natal chart built: {len(chart['positions'])} planets")

# 2. ASC ruler
print("\nTEST 2: ASC Ruler")
asc_data = get_asc_ruler(chart)
print(f"  ✓ ASC sign: {asc_data['asc_sign']}")
print(f"  ✓ Ruler: {asc_data['ruler_planet']} in House {asc_data['ruler_house']}")

# 3. Sun/Moon midpoint
print("\nTEST 3: Sun/Moon Midpoint")
mp = sun_moon_midpoint(chart)
print(f"  ✓ Sun/Moon midpoint: {mp:.2f}°")

# 4. Vertex
print("\nTEST 4: Vertex")
vertex = calculate_vertex(chart["jd"], chart["lat"], chart["lon"])
print(f"  ✓ Vertex: {vertex:.2f}°")

# 5. Knowledge lookup
print("\nTEST 5: Knowledge Base Lookup")
interp = lookup_interpretation("Jupiter", "Sun", "conjunction")
print(f"  ✓ Title: {interp['titulo']}")
print(f"  ✓ Areas: {interp['areas'][:3]}")

interp2 = lookup_interpretation("Pluto", "Sun", "conjunction")
print(f"  ✓ Pluto title: {interp2['titulo']}")

interp3 = lookup_interpretation("Saturn", "Moon", "conjunction")
print(f"  ✓ Saturn title: {interp3['titulo']}")

# 6. Eclipse detection
print("\nTEST 6: Eclipse Detection")
eclipses = find_eclipses(2026)
print(f"  ✓ Found {len(eclipses)} eclipses in 2026")
for ecl in eclipses[:3]:
    print(f"    - {ecl['type']}: {ecl['date'][:11]} at {ecl['longitude']:.1f}°")

# 7. Full intelligent report (5-day sample for speed)
print("\nTEST 7: Generate Intelligent Report (Type A+B)")
print("  Scanning transits...")
result = generate_intelligent_report(
    natal_chart=chart,
    year=2026,
    report_type="AB",
    top_n=5,
    start_date="2026-03-01",
    end_date="2026-03-31",
    min_score=8.0,
)

print(f"  ✓ Total events scored: {result['total_events']}")
print(f"  ✓ Eclipses found: {len(result['eclipses'])}")

# Show top 5 scored events
scored = result["scored_events"][:5]
print(f"\n  TOP 5 TRANSITS:")
for i, e in enumerate(scored, 1):
    print(f"    {i}. [{e['score']:.1f}pts {e['strength_label']}] "
          f"{e['transit_planet']} {e['aspect_name']} {e['natal_point']} "
          f"(orb {e['orb']:.2f}°, {e['motion']})")

# Print Type A report snippet
type_a = result.get("report_type_a", "")
if type_a:
    lines = type_a.split("\n")
    print(f"\n  TYPE A REPORT ({len(lines)} lines)")
    for line in lines[:20]:
        print(f"    {line}")
    if len(lines) > 20:
        print(f"    ... ({len(lines) - 20} more lines)")

# Print Type B report snippet
type_b = result.get("report_type_b", "")
if type_b:
    lines = type_b.split("\n")
    print(f"\n  TYPE B REPORT ({len(lines)} lines)")
    for line in lines[:15]:
        print(f"    {line}")
    if len(lines) > 15:
        print(f"    ... ({len(lines) - 15} more lines)")

print("\n" + "=" * 60)
print("ALL TESTS PASSED ✓")
