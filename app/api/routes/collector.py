# -*- coding: utf-8 -*-
"""
Collector API Routes
=====================
Endpoints für Zählerstandsdaten und manuelles Collecting/Backfill.
"""

import sqlite3
from fastapi import APIRouter, Query
from fastapi.responses import JSONResponse

from app.core.config import DB_PATH
from app.services.collector import (
    collect_today,
    collect_date,
    run_month_closing,
    backfill_range,
    init_collector_db,
    import_displayvalues_csv,
)
from app.core.logging import setup_logger

log = setup_logger("collector-api")
router = APIRouter()


@router.get("/collector/readings")
async def api_meter_readings(
    year: int = Query(None, description="Jahr (optional)"),
    month: int = Query(None, description="Monat (optional)"),
    limit: int = Query(90, description="Max Anzahl Tage"),
):
    """Liefert die gespeicherten Zählerstände aus meter_readings."""
    init_collector_db()
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row

    if year and month:
        rows = conn.execute(
            "SELECT * FROM meter_readings WHERE date LIKE ? ORDER BY date",
            (f"{year:04d}-{month:02d}-%",)
        ).fetchall()
    elif year:
        rows = conn.execute(
            "SELECT * FROM meter_readings WHERE date LIKE ? ORDER BY date",
            (f"{year:04d}-%",)
        ).fetchall()
    else:
        rows = conn.execute(
            "SELECT * FROM meter_readings ORDER BY date DESC LIMIT ?",
            (limit,)
        ).fetchall()

    conn.close()
    return [dict(r) for r in rows]


@router.get("/collector/monthly")
async def api_monthly_readings(
    year: int = Query(None, description="Jahr (optional, sonst alle)"),
):
    """Liefert Monats-Zählerstände (Endwert pro Monat) für die Tabelle."""
    init_collector_db()
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row

    where = f"WHERE date LIKE '{year:04d}-%'" if year else ""

    # Pro Monat den letzten Zählerstand + den ersten (für Verbrauchsberechnung)
    rows = conn.execute(f"""
        SELECT
            substr(date, 1, 7) AS monat,
            COUNT(*) AS tage
        FROM meter_readings
        {where}
        GROUP BY substr(date, 1, 7)
        ORDER BY monat
    """).fetchall()

    result = []
    for row in rows:
        monat = row["monat"]

        # Zählerstand am Ende des Monats (letzter Tag)
        end = conn.execute("""
            SELECT * FROM meter_readings
            WHERE date LIKE ? || '%'
            ORDER BY date DESC LIMIT 1
        """, (monat,)).fetchone()

        # Zählerstand am Ende des Vormonats (= Startwert)
        # Berechne den Monat davor
        y, m = int(monat[:4]), int(monat[5:7])
        if m == 1:
            prev_monat = f"{y-1:04d}-12"
        else:
            prev_monat = f"{y:04d}-{m-1:02d}"

        start = conn.execute("""
            SELECT * FROM meter_readings
            WHERE date LIKE ? || '%'
            ORDER BY date DESC LIMIT 1
        """, (prev_monat,)).fetchone()

        entry = {
            "monat": monat,
            "tage": row["tage"],
            # Zählerstände (Displaywerte)
            "pv_stand": round(end["pv_total"], 1) if end and end["pv_total"] else None,
            "ht_stand": round(end["ht_total"], 1) if end and end["ht_total"] else None,
            "nt_stand": round(end["nt_total"], 1) if end and end["nt_total"] else None,
            "einsp_stand": round(end["einsp_total"], 1) if end and end["einsp_total"] else None,
            "wasser_stand": round(end["wasser_total"], 3) if end and end["wasser_total"] else None,
            "gas_stand": round(end["gas_total"], 1) if end and end["gas_total"] else None,
            "warmwasser_stand": round(end["warmwasser_total"], 3) if end and end["warmwasser_total"] else None,
        }

        # Verbrauch berechnen
        if start and end:
            # ALLES über Zählerstand-Differenz (wie month_closing)
            def safe_diff(field):
                end_v = end[field] if end and end[field] else None
                start_v = start[field] if start and start[field] else None
                if end_v is None or start_v is None:
                    return 0
                d = end_v - start_v
                if d >= 0:
                    return round(d, 3)
                # Kleine negative Differenz (Rundungsfehler) → ignorieren
                if abs(d) < 10:
                    return 0
                # Echter Zählerwechsel: neuer Zähler hat viel kleineren Stand
                # → der neue Stand IST der Verbrauch seit Einbau
                return round(end_v, 3)

            entry["Strombezug"] = safe_diff("ht_total") + safe_diff("nt_total")
            entry["Tagstrom"] = entry["Strombezug"]
            entry["Nachtstrom"] = 0
            entry["Einspeisung"] = safe_diff("einsp_total")
            entry["Photovoltaik"] = safe_diff("pv_total")
            entry["Gas"] = safe_diff("gas_total")
            entry["Wasser"] = safe_diff("wasser_total")
            entry["Warmwasser"] = safe_diff("warmwasser_total")

        result.append(entry)

    conn.close()
    return result


@router.post("/collector/run")
async def api_collector_run(
    date: str = Query(None, description="Datum YYYY-MM-DD (optional, sonst heute/gestern)"),
):
    """Manuelles Lesen der Zählerstände."""
    try:
        if date:
            collect_date(date)
            return {"status": "ok", "message": f"Backfill für {date}"}
        else:
            collect_today()
            return {"status": "ok", "message": "Sensor-Zählerstände gelesen + vorläufiger Abschluss"}
    except Exception as e:
        return JSONResponse(
            {"status": "error", "message": str(e)},
            status_code=500,
        )


@router.post("/collector/import-csv")
async def api_import_csv():
    """Importiert verbrauch_displayvalues.csv in meter_readings (einmalig)."""
    try:
        result = import_displayvalues_csv()
        return result
    except Exception as e:
        return JSONResponse(
            {"status": "error", "message": str(e)},
            status_code=500,
        )


@router.post("/collector/backfill")
async def api_backfill(
    from_date: str = Query(..., alias="from", description="Startdatum YYYY-MM-DD"),
    to_date: str = Query(..., alias="to", description="Enddatum YYYY-MM-DD"),
    close: bool = Query(True, description="Monatsabschlüsse automatisch durchführen"),
):
    """Liest Zählerstände für alle Tage im Zeitraum nach."""
    try:
        result = backfill_range(from_date, to_date, close_months=close)
        return {"status": "ok", **result}
    except Exception as e:
        return JSONResponse(
            {"status": "error", "message": str(e)},
            status_code=500,
        )


@router.post("/collector/close-month")
async def api_close_month(
    year: int = Query(..., description="Jahr"),
    month: int = Query(..., description="Monat"),
):
    """Manueller Monatsabschluss: Differenz Zählerstände → verbrauch-Tabelle."""
    try:
        run_month_closing(year, month)
        return {"status": "ok", "message": f"Monatsabschluss {year}-{month:02d} durchgeführt"}
    except Exception as e:
        return JSONResponse(
            {"status": "error", "message": str(e)},
            status_code=500,
        )


@router.get("/collector/export.csv")
async def api_export_csv(
    year: int = Query(None, description="Jahr (optional)"),
):
    """CSV-Download der Zählerstandsdaten."""
    from fastapi.responses import Response

    init_collector_db()
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row

    where = f"WHERE date LIKE '{year:04d}-%'" if year else ""
    rows = conn.execute(f"SELECT * FROM meter_readings {where} ORDER BY date").fetchall()
    conn.close()

    # CSV erstellen
    header = "Datum;PV_kWh;HT_kWh;NT_kWh;Einspeisung_kWh;Wasser_m3;Gas_m3;Warmwasser_m3\n"
    lines = []
    for r in rows:
        line = ";".join([
            r["date"],
            f"{r['pv_total'] or 0:.1f}",
            f"{r['ht_total'] or 0:.1f}",
            f"{r['nt_total'] or 0:.1f}",
            f"{r['einsp_total'] or 0:.1f}",
            f"{r['wasser_total'] or 0:.3f}",
            f"{r['gas_total'] or 0:.1f}",
            f"{r['warmwasser_total'] or 0:.3f}",
        ])
        lines.append(line)

    csv_content = header + "\n".join(lines)
    filename = f"zaehlerstaende-{year or 'alle'}.csv"

    return Response(
        content=csv_content,
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )
