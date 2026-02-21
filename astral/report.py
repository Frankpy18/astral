"""
report.py — Year transit report generator.
Produces day-by-day transit reports in CSV, JSON, or formatted text.
"""

import csv
import json
import os
from datetime import datetime
from io import StringIO
from typing import Any, Dict, List, Optional

from astral.transits import scan_transits_for_year, TransitEvent
from astral.scoring import score_all_events, score_transit_event
from astral.config import ASPECT_SYMBOLS


def generate_year_report(natal_chart: Dict[str, Any],
                         year: int,
                         output_format: str = "csv",
                         output_path: Optional[str] = None,
                         include_scoring: bool = True,
                         progressions: Optional[Dict[str, Any]] = None,
                         solar_return: Optional[Dict[str, Any]] = None,
                         directions: Optional[Dict[str, Any]] = None,
                         transit_planets: Optional[List[str]] = None,
                         aspects: Optional[Dict[str, float]] = None,
                         orb_config: Optional[Dict] = None,
                         progress_callback=None) -> Dict[str, Any]:
    """
    Generate a complete day-by-day transit report for a year.

    Args:
        natal_chart: Natal chart dict
        year: Target year
        output_format: "csv", "json", or "text"
        output_path: File path to save output (None = return as string)
        include_scoring: Whether to score events
        progressions: Optional progressed positions for scoring
        solar_return: Optional solar return chart for scoring
        directions: Optional directions for scoring
        transit_planets: Override transit planet list
        aspects: Override aspect configuration
        orb_config: Override orb configuration
        progress_callback: Optional callback(day, total) for progress

    Returns:
        Dict with report_data (list of events), summary, and output_content
    """
    # 1. Scan transits for the year
    events = scan_transits_for_year(
        year, natal_chart,
        transit_planets=transit_planets,
        aspects=aspects,
        orb_config=orb_config,
        progress_callback=progress_callback
    )

    # 2. Score events if requested
    scored_events = []
    if include_scoring:
        scored_events = score_all_events(
            events, natal_chart, progressions, solar_return, directions
        )
    else:
        for event in events:
            scored_events.append({
                "date": event.date,
                "exact_time": event.exact_time,
                "transit_planet": event.transit_planet,
                "natal_point": event.natal_point,
                "aspect_name": event.aspect_name,
                "aspect_angle": event.aspect_angle,
                "orb": event.orb,
                "applying": event.applying,
                "confidence_score": 0.0,
                "strength_label": "N/A",
            })

    # Sort by date for the report
    scored_events.sort(key=lambda x: (x["date"], -x.get("confidence_score", 0)))

    # 3. Generate summary statistics
    summary = _generate_summary(scored_events, year)

    # 4. Format output
    if output_format == "csv":
        output_content = _format_csv(scored_events)
    elif output_format == "json":
        output_content = _format_json(scored_events, summary)
    else:
        output_content = _format_text(scored_events, summary, natal_chart, year)

    # 5. Save to file if path given
    if output_path:
        os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(output_content)

    return {
        "report_data": scored_events,
        "summary": summary,
        "output_content": output_content,
        "total_events": len(scored_events),
        "year": year,
    }


def _generate_summary(events: List[Dict[str, Any]], year: int) -> Dict[str, Any]:
    """Generate summary statistics for the year."""
    if not events:
        return {"total_events": 0, "year": year}

    # Count by planet
    by_transit_planet = {}
    by_natal_point = {}
    by_aspect = {}
    by_month = {}
    strongest_events = []

    for e in events:
        tp = e["transit_planet"]
        np_ = e["natal_point"]
        asp = e["aspect_name"]
        month = e["date"][:7]  # YYYY-MM

        by_transit_planet[tp] = by_transit_planet.get(tp, 0) + 1
        by_natal_point[np_] = by_natal_point.get(np_, 0) + 1
        by_aspect[asp] = by_aspect.get(asp, 0) + 1
        by_month[month] = by_month.get(month, 0) + 1

    # Top 10 strongest events
    if events[0].get("confidence_score", 0) > 0:
        sorted_by_score = sorted(events, key=lambda x: x.get("confidence_score", 0),
                                  reverse=True)
        strongest_events = sorted_by_score[:10]

    return {
        "year": year,
        "total_events": len(events),
        "by_transit_planet": dict(sorted(by_transit_planet.items(),
                                         key=lambda x: x[1], reverse=True)),
        "by_natal_point": dict(sorted(by_natal_point.items(),
                                       key=lambda x: x[1], reverse=True)[:15]),
        "by_aspect": by_aspect,
        "by_month": dict(sorted(by_month.items())),
        "strongest_events": strongest_events,
    }


def _format_csv(events: List[Dict[str, Any]]) -> str:
    """Format events as CSV."""
    output = StringIO()
    writer = csv.writer(output)

    # Header
    writer.writerow([
        "Fecha", "Hora Exacta", "Planeta Tránsito", "Punto Natal",
        "Aspecto", "Ángulo", "Orbe", "Aplicativo", "Confianza", "Fuerza"
    ])

    for e in events:
        writer.writerow([
            e["date"],
            e.get("exact_time", ""),
            e["transit_planet"],
            e["natal_point"],
            e["aspect_name"],
            e.get("aspect_angle", ""),
            f"{e['orb']:.4f}",
            "Sí" if e.get("applying") else "No",
            f"{e.get('confidence_score', 0):.1f}",
            e.get("strength_label", "N/A"),
        ])

    return output.getvalue()


def _format_json(events: List[Dict[str, Any]],
                 summary: Dict[str, Any]) -> str:
    """Format events as JSON."""
    # Remove non-serializable items from evidence_breakdown
    clean_events = []
    for e in events:
        clean = {k: v for k, v in e.items() if k != "evidence_breakdown"}
        clean_events.append(clean)

    data = {
        "summary": summary,
        "events": clean_events,
    }
    return json.dumps(data, indent=2, ensure_ascii=False, default=str)


def _format_text(events: List[Dict[str, Any]],
                 summary: Dict[str, Any],
                 natal_chart: Dict[str, Any],
                 year: int) -> str:
    """Format events as readable text."""
    lines = []
    bd = natal_chart.get("birth_data")

    lines.append("=" * 80)
    lines.append(f"  REPORTE DE TRÁNSITOS — AÑO {year}")
    if bd:
        lines.append(f"  Persona: {bd.person_id or 'Sin nombre'}")
        lines.append(f"  Nacimiento: {bd.date_str} {bd.time_str} ({bd.timezone})")
    lines.append("=" * 80)

    # Summary
    lines.append(f"\n  Total de eventos: {summary['total_events']}")

    if summary.get("by_transit_planet"):
        lines.append("\n  Eventos por planeta transitante:")
        for planet, count in summary["by_transit_planet"].items():
            lines.append(f"    {planet:<12} {count:>5} eventos")

    if summary.get("by_month"):
        lines.append("\n  Eventos por mes:")
        for month, count in summary["by_month"].items():
            lines.append(f"    {month}  {count:>5} eventos")

    # Strongest events
    if summary.get("strongest_events"):
        lines.append("\n  ═══ TOP 10 EVENTOS MÁS FUERTES ═══")
        for i, e in enumerate(summary["strongest_events"], 1):
            symbol = ASPECT_SYMBOLS.get(e["aspect_name"], "?")
            lines.append(
                f"  {i:>2}. [{e.get('confidence_score', 0):>5.1f}%] {e['date']} "
                f"{e['transit_planet']} {symbol} {e['natal_point']} "
                f"(orbe: {e['orb']:.2f}° {'apl.' if e.get('applying') else 'sep.'})"
            )

    # Day-by-day listing
    lines.append("\n" + "=" * 80)
    lines.append("  LISTADO DÍA A DÍA")
    lines.append("=" * 80)

    current_date = ""
    for e in events:
        if e["date"] != current_date:
            current_date = e["date"]
            lines.append(f"\n  ── {current_date} ──")

        symbol = ASPECT_SYMBOLS.get(e["aspect_name"], "?")
        score_str = f" [{e.get('confidence_score', 0):>5.1f}%]" if e.get("confidence_score", 0) > 0 else ""
        apply_str = "→" if e.get("applying") else "←"
        time_str = f" @ {e['exact_time'][11:]}" if e.get("exact_time") else ""

        lines.append(
            f"    {apply_str} {e['transit_planet']:<10} {symbol} {e['aspect_name']:<14} "
            f"{e['natal_point']:<14} orbe:{e['orb']:>6.2f}°{time_str}{score_str}"
        )

    lines.append("\n" + "=" * 80)
    lines.append(f"  Fin del reporte — {len(events)} eventos registrados")
    lines.append("=" * 80)

    return "\n".join(lines)
