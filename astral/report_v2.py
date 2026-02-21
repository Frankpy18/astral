"""
report_v2.py — Intelligent astrological report generator.

Type A: Active Transits Report — top N transits with full interpretations.
Type B: Temporal Forecast — chronological timeline of significant events.

Uses knowledge.py for interpretations, scoring_v2.py for ranking,
and extraction.py for enhanced data.
"""

from datetime import datetime, timezone, timedelta
from typing import Any, Dict, List, Optional

from astral.knowledge import (
    lookup_interpretation, get_general_principle,
    get_aspect_quality, GENERAL_PRINCIPLES,
    THEMATIC_CATEGORIES,
)
from astral.extraction import (
    get_asc_ruler, sun_moon_midpoint, find_eclipses,
    check_eclipse_activation, get_motion_status,
)
from astral.scoring_v2 import score_transits
from astral.config import ASPECT_SYMBOLS, SLOW_PLANETS


# =============================================================================
# TYPE A: ACTIVE TRANSITS REPORT
# =============================================================================
def generate_active_transit_report(
    scored_events: List[Dict[str, Any]],
    natal_chart: Dict[str, Any],
    top_n: int = 10,
    eclipses: Optional[List[Dict]] = None,
) -> str:
    """
    Generate a rich Type A report: detailed interpretation of top N transits.

    Args:
        scored_events: Already-scored events from score_transits()
        natal_chart: Natal chart dict
        top_n: Number of top transits to detail
        eclipses: Optional eclipses for eclipse context

    Returns:
        Formatted report string
    """
    lines = []
    asc_data = get_asc_ruler(natal_chart)
    bd = natal_chart.get("birth_data")

    # Header
    lines.append("═" * 80)
    lines.append("  INFORME DE TRÁNSITOS ACTIVOS — TIPO A")
    if bd:
        lines.append(f"  Persona: {getattr(bd, 'person_id', 'N/A')}")
    lines.append(f"  Regente del Ascendente: {asc_data['ruler_planet']} "
                 f"({asc_data['asc_sign']}) en Casa {asc_data['ruler_house']}")
    lines.append("═" * 80)

    # Top N transits
    top_events = scored_events[:top_n]

    if not top_events:
        lines.append("\n  No se encontraron tránsitos significativos.")
        return "\n".join(lines)

    for i, event in enumerate(top_events, 1):
        lines.append("")
        lines.append(f"  ┌─── TRÁNSITO #{i} ──────────────────────────────────")
        _format_transit_detail(lines, event, natal_chart)
        lines.append(f"  └{'─' * 55}")

    # Thematic synthesis
    lines.append("")
    lines.append("═" * 80)
    lines.append("  SÍNTESIS INTEGRADORA")
    lines.append("═" * 80)
    _generate_synthesis(lines, top_events)

    # Eclipse section
    if eclipses:
        natal_points = natal_chart.get("natal_points", {})
        activations = check_eclipse_activation(eclipses, natal_points)
        if activations:
            lines.append("")
            lines.append("  ═══ ECLIPSES QUE ACTIVAN PUNTOS NATALES ═══")
            for act in activations:
                ecl = act["eclipse"]
                lines.append(
                    f"  ☽ Eclipse {ecl['type']} — {ecl['date'][:11]} "
                    f"a {ecl['longitude']:.1f}° → {act['aspect']} "
                    f"{act['natal_point']} (orbe {act['orb']}°)"
                )

    lines.append("")
    lines.append("═" * 80)
    lines.append("  Fin del Informe Tipo A")
    lines.append("═" * 80)

    return "\n".join(lines)


def _format_transit_detail(lines: List[str], event: Dict[str, Any],
                            natal_chart: Dict[str, Any]):
    """Format a single transit with its full interpretation."""
    tp = event.get("transit_planet", "")
    np_ = event.get("natal_point", "")
    aspect = event.get("aspect_name", "")
    symbol = ASPECT_SYMBOLS.get(aspect, "?")
    score = event.get("score", 0)
    strength = event.get("strength_label", "")
    orb = event.get("orb", 0)
    applying = event.get("applying", False)
    motion = event.get("motion", "unknown")
    house = event.get("transit_house", 0)
    date = event.get("date", "")

    # Header line
    lines.append(f"  │ {tp} {symbol} {aspect} {np_}")
    lines.append(f"  │ Fecha: {date}  |  Score: {score:.1f} ({strength})")
    lines.append(f"  │ Orbe: {orb:.2f}°  |  {'Aplicativo →' if applying else 'Separativo ←'}"
                 f"  |  Movimiento: {motion}")
    if house:
        lines.append(f"  │ Casa transitada: {house}")

    # Bonuses
    bonus_details = event.get("score_breakdown", {}).get("bonus_details", [])
    if bonus_details:
        lines.append(f"  │ ⭐ Bonificaciones: {', '.join(bonus_details)}")

    # Knowledge base interpretation
    interp = lookup_interpretation(tp, np_, aspect, house)
    if interp:
        lines.append(f"  │")
        lines.append(f"  │ 📖 {interp['titulo']}")
        lines.append(f"  │")

        # Significado (wrap long text)
        sig = interp.get("significado", "")
        _wrap_text(lines, sig, prefix="  │   ", width=70)

        # Areas
        areas = interp.get("areas", [])
        if areas:
            lines.append(f"  │")
            lines.append(f"  │ 🎯 Áreas afectadas: {', '.join(areas)}")

        # Duración
        dur = interp.get("duracion", "")
        if dur:
            lines.append(f"  │ ⏱  Duración: {dur}")

        # Peligros
        peligros = interp.get("peligros", [])
        if peligros:
            lines.append(f"  │ ⚠️  Peligros: {', '.join(peligros)}")

        # Consejo
        consejo = interp.get("consejo", "")
        if consejo:
            lines.append(f"  │")
            lines.append(f"  │ 💡 Consejo:")
            _wrap_text(lines, consejo, prefix="  │     ", width=65)

        # House interpretation if available
        house_interp = interp.get("house_interpretation")
        if house_interp:
            lines.append(f"  │")
            lines.append(f"  │ 🏠 {house_interp['titulo']}:")
            _wrap_text(lines, house_interp["significado"],
                       prefix="  │     ", width=65)
    else:
        # Generic interpretation based on aspect quality
        quality = get_aspect_quality(aspect)
        if quality:
            lines.append(f"  │")
            lines.append(f"  │ 📖 {aspect.capitalize()}: {quality}")

    # Phase info
    phase_info = get_general_principle("applying" if applying else "separating")
    if phase_info:
        lines.append(f"  │")
        _wrap_text(lines, f"📌 {phase_info}", prefix="  │   ", width=65)


def _wrap_text(lines: List[str], text: str, prefix: str = "  │   ",
               width: int = 70):
    """Wrap text to fit within a given width."""
    words = text.split()
    current_line = prefix
    for word in words:
        if len(current_line) + len(word) + 1 > width + len(prefix):
            lines.append(current_line)
            current_line = prefix + word
        else:
            if current_line == prefix:
                current_line += word
            else:
                current_line += " " + word
    if current_line.strip():
        lines.append(current_line)

# =============================================================================
# THEMATIC SYNTHESIS
# =============================================================================
def _generate_synthesis(lines: List[str], top_events: List[Dict[str, Any]]):
    """
    Generate a thematic synthesis by grouping transits by life area.
    """
    from collections import defaultdict

    # Collect areas from all top events
    area_events = defaultdict(list)
    for event in top_events:
        tp = event.get("transit_planet", "")
        np_ = event.get("natal_point", "")
        aspect = event.get("aspect_name", "")
        interp = lookup_interpretation(tp, np_, aspect)
        if interp:
            for area in interp.get("areas", []):
                area_events[area].append(event)

    if not area_events:
        lines.append("\n  No hay suficientes datos para una sintesis tematica.")
        return

    # Sort by number of activations (most active areas first)
    sorted_areas = sorted(area_events.items(), key=lambda x: len(x[1]), reverse=True)

    for area, events in sorted_areas[:6]:  # Top 6 areas
        event_descs = []
        for e in events:
            tp = e.get("transit_planet", "")
            asp = e.get("aspect_name", "")
            np_ = e.get("natal_point", "")
            symbol = ASPECT_SYMBOLS.get(asp, "?")
            event_descs.append(f"{tp} {symbol} {np_}")

        lines.append(f"\n  >> {area.upper()} ({len(events)} activaciones)")
        lines.append(f"     Transitos: {', '.join(event_descs)}")

        # Check for tension vs harmony
        tense_aspects = {"square", "opposition", "semisquare", "sesquiquadrate"}
        tense_count = sum(1 for e in events if e.get("aspect_name") in tense_aspects)
        harmonic_count = len(events) - tense_count

        if tense_count > harmonic_count:
            lines.append(f"     Tendencia: TENSION predominante - periodo de crisis y crecimiento")
        elif harmonic_count > tense_count:
            lines.append(f"     Tendencia: ARMONIA predominante - flujo favorable")
        else:
            lines.append(f"     Tendencia: MIXTA - equilibrio entre desafios y oportunidades")



def generate_temporal_forecast(
    scored_events: List[Dict[str, Any]],
    natal_chart: Dict[str, Any],
    start_date: str = "",
    end_date: str = "",
    min_score: float = 10.0,
    eclipses: Optional[List[Dict]] = None,
) -> str:
    """
    Generate a Type B report: chronological timeline of significant events.

    Args:
        scored_events: Already-scored events from score_transits()
        natal_chart: Natal chart dict
        start_date: Start of forecast period (YYYY-MM-DD)
        end_date: End of forecast period (YYYY-MM-DD)
        min_score: Minimum score to include
        eclipses: Optional eclipses for the period

    Returns:
        Formatted forecast string
    """
    lines = []
    bd = natal_chart.get("birth_data")

    # Header
    lines.append("═" * 80)
    lines.append("  PRONÓSTICO TEMPORAL — TIPO B")
    if bd:
        lines.append(f"  Persona: {getattr(bd, 'person_id', 'N/A')}")
    lines.append(f"  Período: {start_date or 'inicio'} → {end_date or 'fin'}")
    lines.append(f"  Score mínimo: {min_score}")
    lines.append("═" * 80)

    # Filter events by date range and score
    filtered = []
    for event in scored_events:
        date = event.get("date", "")
        score = event.get("score", 0)

        if score < min_score:
            continue

        if start_date and date < start_date:
            continue
        if end_date and date > end_date:
            continue

        filtered.append(event)

    # Sort by date
    filtered.sort(key=lambda x: (x.get("date", ""), -x.get("score", 0)))

    if not filtered:
        lines.append("\n  No se encontraron eventos significativos en el período.")
        return "\n".join(lines)

    # Group by month
    current_month = ""
    for event in filtered:
        date = event.get("date", "")
        month = date[:7]

        if month != current_month:
            current_month = month
            lines.append("")
            lines.append(f"  ═══ {_month_name(month)} ═══")

        _format_forecast_event(lines, event)

    # Fast planet triggers section
    lines.append("")
    lines.append("═" * 80)
    lines.append("  DETONADORES — PLANETAS RÁPIDOS")
    lines.append("═" * 80)
    _format_triggers(lines, scored_events, start_date, end_date)

    # Eclipse timeline
    if eclipses:
        lines.append("")
        lines.append("═" * 80)
        lines.append("  ECLIPSES EN EL PERÍODO")
        lines.append("═" * 80)
        natal_points = natal_chart.get("natal_points", {})
        for ecl in eclipses:
            ecl_date = ecl.get("date", "")[:11]
            lines.append(f"\n  {'☀' if ecl['type'] == 'solar' else '☽'} "
                         f"Eclipse {ecl['type']} — {ecl_date} "
                         f"a {ecl['longitude']:.1f}°")

            # Check activations
            activations = check_eclipse_activation([ecl], natal_points)
            if activations:
                for act in activations:
                    lines.append(
                        f"    → Activa {act['natal_point']} natal "
                        f"({act['aspect']}, orbe {act['orb']}°)"
                    )
            else:
                lines.append("    → Sin activación directa de puntos natales")

    lines.append("")
    lines.append("═" * 80)
    lines.append(f"  Fin del Pronóstico — {len(filtered)} eventos registrados")
    lines.append("═" * 80)

    return "\n".join(lines)


def _format_forecast_event(lines: List[str], event: Dict[str, Any]):
    """Format a single event for the timeline."""
    tp = event.get("transit_planet", "")
    np_ = event.get("natal_point", "")
    aspect = event.get("aspect_name", "")
    symbol = ASPECT_SYMBOLS.get(aspect, "?")
    score = event.get("score", 0)
    strength = event.get("strength_label", "")
    orb = event.get("orb", 0)
    date = event.get("date", "")
    motion = event.get("motion", "")
    exact = event.get("exact_time", "")

    # Star indicator based on strength
    stars = "⭐⭐⭐" if score >= 50 else ("⭐⭐" if score >= 30 else "⭐")

    time_str = f" @ {exact[11:]}" if exact else ""
    motion_icon = "℞" if "retro" in motion else ("◉" if "stationary" in motion else "")

    lines.append(
        f"  {date} │ {stars} {tp} {symbol} {np_} "
        f"│ {score:.0f}pts ({strength}) │ orbe {orb:.2f}° "
        f"{motion_icon}{time_str}"
    )

    # Brief interpretation
    interp = lookup_interpretation(tp, np_, aspect)
    if interp:
        areas = interp.get("areas", [])[:3]
        if areas:
            lines.append(f"           │ → {', '.join(areas)}")


def _format_triggers(lines: List[str], events: List[Dict[str, Any]],
                      start_date: str, end_date: str):
    """
    Find fast planet transits that coincide with slow planet transits.
    These act as 'triggers' or 'detonators' for the slow transit events.
    """
    fast_planets = {"Sun", "Moon", "Mercury", "Venus", "Mars"}

    # Find active slow transits in the period
    slow_transits = []
    for e in events:
        if e.get("transit_planet", "") in SLOW_PLANETS:
            date = e.get("date", "")
            if start_date and date < start_date:
                continue
            if end_date and date > end_date:
                continue
            slow_transits.append(e)

    if not slow_transits:
        lines.append("\n  No hay tránsitos lentos activos como referencia.")
        return

    # Find fast transits touching the same natal points
    trigger_count = 0
    seen = set()
    for slow in slow_transits[:5]:  # Top 5 slow transits
        np_ = slow.get("natal_point", "")
        for fast in events:
            fp = fast.get("transit_planet", "")
            if fp not in fast_planets:
                continue
            if fast.get("natal_point", "") != np_:
                continue

            date = fast.get("date", "")
            if start_date and date < start_date:
                continue
            if end_date and date > end_date:
                continue

            key = (fp, np_, date)
            if key in seen:
                continue
            seen.add(key)

            asp = fast.get("aspect_name", "")
            symbol = ASPECT_SYMBOLS.get(asp, "?")
            lines.append(
                f"  {date} │ 🔥 {fp} {symbol} {np_} "
                f"detona {slow['transit_planet']} {slow['aspect_name']}"
            )
            trigger_count += 1

            if trigger_count >= 15:
                break
        if trigger_count >= 15:
            break

    if trigger_count == 0:
        lines.append("\n  No se detectaron detonadores en el período.")


def _month_name(month_str: str) -> str:
    """Convert YYYY-MM to a readable month name."""
    months = {
        "01": "ENERO", "02": "FEBRERO", "03": "MARZO",
        "04": "ABRIL", "05": "MAYO", "06": "JUNIO",
        "07": "JULIO", "08": "AGOSTO", "09": "SEPTIEMBRE",
        "10": "OCTUBRE", "11": "NOVIEMBRE", "12": "DICIEMBRE",
    }
    parts = month_str.split("-")
    if len(parts) >= 2:
        return f"{months.get(parts[1], parts[1])} {parts[0]}"
    return month_str


# =============================================================================
# CONVENIENCE: FULL PIPELINE
# =============================================================================
def generate_intelligent_report(
    natal_chart: Dict[str, Any],
    year: int,
    report_type: str = "A",
    top_n: int = 10,
    start_date: str = "",
    end_date: str = "",
    min_score: float = 10.0,
    transit_planets: Optional[List[str]] = None,
    progress_callback=None,
) -> Dict[str, Any]:
    """
    Full pipeline: scan → score → report.

    Args:
        natal_chart: Natal chart dict
        year: Target year
        report_type: "A" (active transits), "B" (temporal forecast), or "AB" (both)
        top_n: Number of top transits for Type A
        start_date: Start date for Type B filter
        end_date: End date for Type B filter
        min_score: Minimum score for Type B
        transit_planets: Override transit planet list
        progress_callback: Optional callback(day, total)

    Returns:
        Dict with report text(s), scored events, eclipses, and summary
    """
    from astral.transits import scan_transits_for_year

    # 1. Scan transits for the year
    events_raw = scan_transits_for_year(
        year, natal_chart,
        transit_planets=transit_planets,
        progress_callback=progress_callback,
    )

    # Convert TransitEvent objects to dicts
    events_dicts = []
    for e in events_raw:
        events_dicts.append({
            "date": e.date,
            "exact_time": e.exact_time,
            "transit_planet": e.transit_planet,
            "natal_point": e.natal_point,
            "aspect_name": e.aspect_name,
            "aspect_angle": e.aspect_angle,
            "orb": e.orb,
            "applying": e.applying,
        })

    # 2. Find eclipses
    eclipses = find_eclipses(year)

    # 3. Score with v2
    scored = score_transits(events_dicts, natal_chart, eclipses)

    # 4. Generate report(s)
    result = {
        "scored_events": scored,
        "eclipses": eclipses,
        "total_events": len(scored),
        "year": year,
    }

    if "A" in report_type.upper():
        result["report_type_a"] = generate_active_transit_report(
            scored, natal_chart, top_n, eclipses
        )

    if "B" in report_type.upper():
        result["report_type_b"] = generate_temporal_forecast(
            scored, natal_chart, start_date, end_date, min_score, eclipses
        )

    return result


# =============================================================================
# FULL REPORT EXPORT TO TEXT FILE
# =============================================================================
def export_full_report(
    natal_chart: Dict[str, Any],
    year: int,
    output_path: str = "",
    top_n: int = 10,
    forecast_min_score: float = 8.0,
    transit_planets: Optional[List[str]] = None,
    progress_callback=None,
) -> str:
    """
    Generate the COMPLETE astrological analysis and export as a
    formatted text file. Includes every piece of data the system produces.

    Sections:
      I.    Carta Natal (posiciones, ángulos, cúspides, aspectos, partes)
      II.   Datos Complementarios (regente ASC, vértice, punto medio Sol/Luna)
      III.  Eclipses + activaciones natales
      IV.   Resumen Estadístico Mensual
      V.    Listado COMPLETO de tránsitos (día a día, agrupados por mes)
      VI.   Top N tránsitos con interpretaciones (Tipo A)
      VII.  Pronóstico temporal del año completo (Tipo B)
      VIII. Tránsitos triples (D-R-D)
      IX.   Top 20 ranking

    Args:
        natal_chart: Complete natal chart dict
        year: Year to analyze
        output_path: File path (default: reporte_completo_{person}_{year}.txt)
        top_n: Number of transits to detail in Type A
        forecast_min_score: Minimum score for Type B inclusion
        transit_planets: Override transit planet list
        progress_callback: Optional callback(day, total)

    Returns:
        The full report as a string (also saved to file)
    """
    from astral.transits import scan_transits_for_year
    from astral.extraction import (
        get_asc_ruler, calculate_vertex, sun_moon_midpoint,
        find_eclipses, check_eclipse_activation, detect_triple_transits
    )
    from astral.utils import deg_to_sign, format_position
    from astral.config import ASPECT_SYMBOLS
    from datetime import datetime as _dt
    from collections import Counter, defaultdict

    lines = []

    def w(text=""):
        lines.append(text)

    def section(num, title):
        w("=" * 80)
        w(f"  SECCIÓN {num} — {title}")
        w("=" * 80)

    bd = natal_chart.get("birth_data")
    person = getattr(bd, "person_id", "N/A") if bd else "N/A"

    MONTH_NAMES = {
        1: "ENERO", 2: "FEBRERO", 3: "MARZO", 4: "ABRIL",
        5: "MAYO", 6: "JUNIO", 7: "JULIO", 8: "AGOSTO",
        9: "SEPTIEMBRE", 10: "OCTUBRE", 11: "NOVIEMBRE", 12: "DICIEMBRE"
    }

    # ─────────────────────────────────────────────────────
    # HEADER
    # ─────────────────────────────────────────────────────
    w("╔" + "═" * 78 + "╗")
    w("║" + "INFORME ASTROLÓGICO COMPLETO".center(78) + "║")
    w("║" + f"Persona: {person}".center(78) + "║")
    w("║" + f"Año de análisis: {year}".center(78) + "║")
    w("║" + f"Generado: {_dt.now().strftime('%Y-%m-%d %H:%M')}".center(78) + "║")
    w("║" + "Motor: Astral Transit Reader v2.0 (pyephem)".center(78) + "║")
    w("╚" + "═" * 78 + "╝")
    w()

    # ─────────────────────────────────────────────────────
    # I. NATAL CHART
    # ─────────────────────────────────────────────────────
    section("I", "CARTA NATAL")
    if bd:
        w(f"  Fecha local:    {bd.date_str} {bd.time_str} ({bd.timezone})")
        dt_utc = natal_chart.get("datetime_utc")
        if dt_utc:
            w(f"  Fecha UTC:      {dt_utc.strftime('%Y-%m-%d %H:%M:%S')} UTC")
        w(f"  Coordenadas:    {bd.latitude:.6f}, {bd.longitude:.6f}")
        w(f"  Julian Day:     {natal_chart.get('jd', 0):.6f}")
        w(f"  Confianza:      {bd.time_confidence}")
        w(f"  Sistema casas:  {natal_chart.get('houses', {}).get('system_name', 'N/A')}")
    w()

    # Positions
    w("  POSICIONES PLANETARIAS:")
    w(f"  {'Planeta':<12} {'Longitud':>10} {'Signo':<14} {'Grado':>10} {'Casa':>5} {'Vel.':>8}")
    w("  " + "-" * 62)
    for name, pos in natal_chart.get("positions", {}).items():
        sign, deg = deg_to_sign(pos["lon"])
        house = natal_chart.get("planet_houses", {}).get(name, "?")
        speed = pos.get("lon_speed", 0.0)
        retro = "R" if speed < 0 else ""
        w(f"  {name:<12} {pos['lon']:>10.4f} {sign:<14} {deg:>8.4f}° {house:>5} {speed:>7.3f}{retro}")
    w()

    # Angles
    w("  ÁNGULOS:")
    for name, deg in natal_chart.get("angular_points", {}).items():
        w(f"  {name:<6} {format_position(deg):<20} ({deg:.4f}°)")
    w()

    # Cusps
    system_name = natal_chart.get("houses", {}).get("system_name", "")
    w(f"  CÚSPIDES ({system_name}):")
    for h, info in natal_chart.get("houses_formatted", {}).items():
        w(f"  Casa {h:>2}: {format_position(info['degree']):<20} ({info['degree']:.2f}°)")
    w()

    # Aspects
    aspects = natal_chart.get("aspects", [])
    if aspects:
        w("  ASPECTOS NATALES:")
        w(f"  {'Planeta 1':<12} {'Aspecto':<15} {'Planeta 2':<12} {'Orbe':>8}")
        w("  " + "-" * 50)
        for asp in aspects:
            w(f"  {asp['planet1']:<12} {asp['symbol']} {asp['aspect_name']:<13} "
              f"{asp['planet2']:<12} {asp['orb']:>7.4f}°")
    w()

    # Midpoints
    midpoints = natal_chart.get("midpoints", {})
    if midpoints:
        w("  PUNTOS MEDIOS:")
        count = 0
        for key, val in midpoints.items():
            w(f"  {key:<25} {format_position(val):<20} ({val:.4f}°)")
            count += 1
            if count >= 20:
                w(f"  ... y {len(midpoints) - 20} más")
                break
    w()

    # Arabic Parts
    arabic = natal_chart.get("arabic_parts", {})
    if arabic:
        w("  PARTES ÁRABES:")
        for name, deg in arabic.items():
            w(f"  {name:<20} {format_position(deg):<20} ({deg:.4f}°)")
    w()

    # ─────────────────────────────────────────────────────
    # II. COMPLEMENTARY DATA
    # ─────────────────────────────────────────────────────
    section("II", "DATOS COMPLEMENTARIOS")

    asc_data = get_asc_ruler(natal_chart)
    w(f"  Regente del Ascendente: {asc_data['ruler_planet']} "
      f"({asc_data['asc_sign']}) en Casa {asc_data['ruler_house']}")

    vertex = calculate_vertex(
        natal_chart.get("jd", 0),
        natal_chart.get("lat", 0),
        natal_chart.get("lon", 0),
    )
    w(f"  Vértice: {format_position(vertex)} ({vertex:.4f}°)")

    sm_mp = sun_moon_midpoint(natal_chart)
    w(f"  Punto medio Sol/Luna: {format_position(sm_mp)} ({sm_mp:.4f}°)")
    w()

    # ─────────────────────────────────────────────────────
    # III. ECLIPSES
    # ─────────────────────────────────────────────────────
    section("III", f"ECLIPSES DE {year}")

    eclipses = find_eclipses(year)
    natal_points_dict = natal_chart.get("natal_points", {})
    all_activations = check_eclipse_activation(eclipses, natal_points_dict, orb=3.0)

    w(f"  Eclipses encontrados: {len(eclipses)}")
    w(f"  Activaciones natales: {len(all_activations)}")
    w()

    for ecl in eclipses:
        icon = "SOL" if ecl["type"] == "solar" else "LUN"
        w(f"  [{icon}] Eclipse {ecl['type'].capitalize()} — {ecl['date']}")
        w(f"        Longitud: {ecl['longitude']:.2f}° | Distancia al nodo: {ecl['node_distance']}°")
        ecl_acts = [a for a in all_activations if a["eclipse"]["date"] == ecl["date"]]
        if ecl_acts:
            for act in ecl_acts:
                w(f"        -> Activa {act['natal_point']} natal "
                  f"({act['aspect']}, orbe {act['orb']}°)")
        else:
            w("        -> Sin activación directa de puntos natales")
        w()

    # ─────────────────────────────────────────────────────
    # SCAN + SCORE (core engine)
    # ─────────────────────────────────────────────────────
    events_raw = scan_transits_for_year(
        year, natal_chart,
        transit_planets=transit_planets,
        progress_callback=progress_callback,
    )

    events_dicts = []
    for e in events_raw:
        events_dicts.append({
            "date": e.date,
            "exact_time": e.exact_time,
            "transit_planet": e.transit_planet,
            "natal_point": e.natal_point,
            "aspect_name": e.aspect_name,
            "aspect_angle": e.aspect_angle,
            "orb": e.orb,
            "applying": e.applying,
        })

    scored = score_transits(events_dicts, natal_chart, eclipses)

    # ─────────────────────────────────────────────────────
    # IV. MONTHLY STATISTICS
    # ─────────────────────────────────────────────────────
    section("IV", f"RESUMEN ESTADÍSTICO — {year}")

    # Group by month
    events_by_month = defaultdict(list)
    for e in scored:
        try:
            m = int(e["date"].split("-")[1])
            events_by_month[m].append(e)
        except (ValueError, IndexError):
            pass

    # Aspect counter, planet counter
    aspect_counter = Counter(e.get("aspect_name", "") for e in scored)
    planet_counter = Counter(e.get("transit_planet", "") for e in scored)

    w(f"  Total de eventos: {len(scored)}")
    w()
    w("  EVENTOS POR MES:")
    for m in range(1, 13):
        evts = events_by_month.get(m, [])
        count = len(evts)
        bar = "█" * (count // 5) + "░" * max(0, 30 - count // 5)
        avg_score = sum(e.get("score", 0) for e in evts) / max(1, count)
        w(f"  {MONTH_NAMES[m]:<12} {count:4d} eventos  {bar}  (score promedio: {avg_score:.1f})")
    w()

    w("  ASPECTOS MÁS FRECUENTES:")
    for asp_name, count in aspect_counter.most_common(10):
        symbol = ASPECT_SYMBOLS.get(asp_name, "?")
        w(f"  {symbol} {asp_name:<15} {count:4d}")
    w()

    w("  PLANETAS DE TRÁNSITO MÁS ACTIVOS:")
    for planet, count in planet_counter.most_common(11):
        w(f"  {planet:<12} {count:4d} eventos")
    w()

    # ─────────────────────────────────────────────────────
    # V. COMPLETE TRANSIT LISTING (day by day, month by month)
    # ─────────────────────────────────────────────────────
    section("V", f"LISTADO COMPLETO DE TRÁNSITOS — {year}")
    w(f"  Total: {len(scored)} eventos")
    w()

    for m in range(1, 13):
        month_events = events_by_month.get(m, [])
        if not month_events:
            continue

        w(f"  ═══ {MONTH_NAMES[m]} {year} ({len(month_events)} eventos) ═══")
        w()

        # Sort by date within month
        month_events_sorted = sorted(month_events, key=lambda x: x.get("date", ""))

        current_date = ""
        for e in month_events_sorted:
            date = e.get("date", "")
            tp = e.get("transit_planet", "")
            np_ = e.get("natal_point", "")
            asp = e.get("aspect_name", "")
            orb = e.get("orb", 0)
            score = e.get("score", 0)
            label = e.get("strength_label", "")
            motion = e.get("motion", "")
            applying = "Apl" if e.get("applying", False) else "Sep"
            symbol = ASPECT_SYMBOLS.get(asp, "?")
            exact_time = e.get("exact_time", "")
            time_str = f" {exact_time}" if exact_time else ""

            # Date header for each new day
            if date != current_date:
                if current_date:
                    w()  # blank line between days
                w(f"  ── {date} ──")
                current_date = date

            bonus = e.get("score_breakdown", {}).get("bonus_details", [])
            bonus_str = f"  [{', '.join(bonus)}]" if bonus else ""

            w(f"    {tp:>10} {symbol} {np_:<12} "
              f"orbe {orb:.2f}° {applying} | "
              f"{score:.1f}pts ({label}) {motion}{time_str}{bonus_str}")

        w()

    # ─────────────────────────────────────────────────────
    # VI. TYPE A — TOP N WITH INTERPRETATIONS
    # ─────────────────────────────────────────────────────
    section("VI", f"TOP {top_n} TRÁNSITOS CON INTERPRETACIONES (TIPO A)")
    type_a = generate_active_transit_report(scored, natal_chart, top_n, eclipses)
    w(type_a)
    w()

    # ─────────────────────────────────────────────────────
    # VII. TYPE B — FULL YEAR FORECAST
    # ─────────────────────────────────────────────────────
    section("VII", f"PRONÓSTICO TEMPORAL DEL AÑO {year} (TIPO B)")
    type_b = generate_temporal_forecast(
        scored, natal_chart,
        start_date=f"{year}-01-01",
        end_date=f"{year}-12-31",
        min_score=forecast_min_score,
        eclipses=eclipses,
    )
    w(type_b)
    w()

    # ─────────────────────────────────────────────────────
    # VIII. TRIPLE TRANSITS
    # ─────────────────────────────────────────────────────
    triples = detect_triple_transits(
        [e for e in scored if "transit_planet" in e]
    )

    section("VIII", "TRÁNSITOS TRIPLES (D-R-D)")
    w(f"  Detectados: {len(triples)}")
    w()

    for tt in triples:
        symbol = ASPECT_SYMBOLS.get(tt["aspect_name"], "?")
        w(f"  {tt['transit_planet']} {symbol} {tt['natal_point']}")
        w(f"    Pasadas: {tt['pass_count']} | Span: {tt['span_days']} días")
        w(f"    Fechas: {', '.join(tt['passes'])}")
        w()

    # ─────────────────────────────────────────────────────
    # IX. TOP 20 RANKING
    # ─────────────────────────────────────────────────────
    section("IX", f"TOP 20 EVENTOS MÁS SIGNIFICATIVOS DE {year}")
    w()

    for rank, e in enumerate(scored[:20], 1):
        symbol = ASPECT_SYMBOLS.get(e.get("aspect_name", ""), "?")
        motion = e.get("motion", "")
        bonus = e.get("score_breakdown", {}).get("bonus_details", [])
        bonus_str = f"  [{', '.join(bonus)}]" if bonus else ""

        w(f"  #{rank:2d}  {e['date']}  "
          f"{e['transit_planet']:>10} {symbol} {e['natal_point']:<12} "
          f"orbe {e['orb']:.2f}° | {e['score']:.1f}pts {e['strength_label']}"
          f"  ({motion}){bonus_str}")
    w()

    # ─────────────────────────────────────────────────────
    # FOOTER
    # ─────────────────────────────────────────────────────
    w("╔" + "═" * 78 + "╗")
    w("║" + "RESUMEN FINAL".center(78) + "║")
    w("╚" + "═" * 78 + "╝")
    w(f"  Total de eventos evaluados: {len(scored)}")
    w(f"  Eclipses: {len(eclipses)} | Tránsitos triples: {len(triples)}")
    w(f"  Regente ASC: {asc_data['ruler_planet']} ({asc_data['asc_sign']}) "
      f"en Casa {asc_data['ruler_house']}")
    w(f"  Vértice: {format_position(vertex)}")
    w(f"  Punto medio Sol/Luna: {format_position(sm_mp)}")
    w()
    w("=" * 80)
    w(f"  Generado por Astral Transit Reader v2.0")
    w(f"  {_dt.now().strftime('%Y-%m-%d %H:%M:%S')}")
    w("=" * 80)

    full_text = "\n".join(lines)

    # Save to file
    if not output_path:
        output_path = f"reporte_completo_{person}_{year}.txt"

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(full_text)

    return full_text


