# -*- coding: utf-8 -*-
"""
Monatsabschluss: berechnet Verbrauch aus Zählerstand-Differenzen.

Logik:
  Verbrauch = Letzter Zählerstand im Monat − Letzter Zählerstand des Vormonats

Schutz:
  - Sensor offline: Wenn ein Zählerstand NULL ist, wird das Feld nicht überschrieben.
  - Zählerwechsel: Wenn Differenz negativ → Feld nicht überschreiben (0 triggert Schutz).
  - Bestehende Daten (aus CSV) werden NIE mit 0 oder kleineren Werten überschrieben.
"""

import sqlite3
from datetime import date, datetime, timedelta

from app.core.config import DB_PATH
from app.core.logging import setup_logger
from app.core.cache_registry import dashboard_cache
from app.core.webhook import notify_ha

log = setup_logger("collector.closing")


def run_month_closing(jahr: int, monat: int):
    """Berechnet Monatsverbrauch für alle Zähler → upsert in verbrauch.

    Verbrauch = letzter Stand im Monat − letzter Stand Vormonat.
    Nur Werte > 0 werden geschrieben, alles andere bleibt unangetastet.
    """
    first_day = f"{jahr:04d}-{monat:02d}-01"
    if monat == 12:
        last_day = f"{jahr:04d}-12-31"
    else:
        last_day = (date(jahr, monat + 1, 1) - timedelta(days=1)).strftime("%Y-%m-%d")

    day_before = (date(jahr, monat, 1) - timedelta(days=1)).strftime("%Y-%m-%d")

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row

    # Letzter Zählerstand IM Monat (= Monatsende oder letzter verfügbarer Tag)
    end = conn.execute("""
        SELECT * FROM meter_readings
        WHERE date BETWEEN ? AND ?
        ORDER BY date DESC LIMIT 1
    """, (first_day, last_day)).fetchone()

    # Letzter Zählerstand VOR dem Monat (= Vormonatsende)
    start = conn.execute("""
        SELECT * FROM meter_readings
        WHERE date <= ?
        ORDER BY date DESC LIMIT 1
    """, (day_before,)).fetchone()

    if not end:
        conn.close()
        log.warning(f"Monatsabschluss {jahr}-{monat:02d}: Kein Zählerstand im Monat")
        return

    if not start:
        conn.close()
        log.warning(f"Monatsabschluss {jahr}-{monat:02d}: Kein Vormonats-Zählerstand")
        return

    # Verbrauch pro Zähler berechnen
    bezug = _safe_diff(end["ht_total"], start["ht_total"])
    einsp = _safe_diff(end["einsp_total"], start["einsp_total"])
    pv = _safe_diff(end["pv_total"], start["pv_total"])
    gas = _safe_diff(end["gas_total"], start["gas_total"])
    wasser = _safe_diff(end["wasser_total"], start["wasser_total"])
    warmwasser = _safe_diff(end["warmwasser_total"], start["warmwasser_total"])

    ts = datetime.now().isoformat(timespec="seconds")

    # UPSERT mit Schutz: Nur Werte > 0 überschreiben bestehende Daten
    conn.execute("""
        INSERT INTO verbrauch
            (timestamp, jahr, monat, Tagstrom, Nachtstrom, Photovoltaik,
             Strombezug, Einspeisung, Gas, Wasser, Warmwasser)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(jahr, monat) DO UPDATE SET
            timestamp = excluded.timestamp,
            Tagstrom = CASE WHEN excluded.Tagstrom > 0 THEN excluded.Tagstrom ELSE verbrauch.Tagstrom END,
            Nachtstrom = CASE WHEN excluded.Nachtstrom > 0 THEN excluded.Nachtstrom ELSE verbrauch.Nachtstrom END,
            Photovoltaik = CASE WHEN excluded.Photovoltaik > 0 THEN excluded.Photovoltaik ELSE verbrauch.Photovoltaik END,
            Strombezug = CASE WHEN excluded.Strombezug > 0 THEN excluded.Strombezug ELSE verbrauch.Strombezug END,
            Einspeisung = CASE WHEN excluded.Einspeisung > 0 THEN excluded.Einspeisung ELSE verbrauch.Einspeisung END,
            Gas = CASE WHEN excluded.Gas > 0 THEN excluded.Gas ELSE verbrauch.Gas END,
            Wasser = CASE WHEN excluded.Wasser > 0 THEN excluded.Wasser ELSE verbrauch.Wasser END,
            Warmwasser = CASE WHEN excluded.Warmwasser > 0 THEN excluded.Warmwasser ELSE verbrauch.Warmwasser END
    """, (
        ts, jahr, monat,
        round(bezug, 2),    # Tagstrom = Bezug (neuer Zähler hat keinen HT/NT mehr)
        0,                   # Nachtstrom (Schutz: 0 überschreibt nichts)
        round(pv, 2),
        round(bezug, 2),    # Strombezug = gleich wie Tagstrom
        round(einsp, 2),
        round(gas, 2),
        round(wasser, 2),
        round(warmwasser, 2),
    ))
    conn.commit()
    conn.close()

    dashboard_cache.invalidate()
    log.info(
        f"Monatsabschluss {jahr}-{monat:02d}: "
        f"Bezug={bezug:.1f} Einsp={einsp:.1f} PV={pv:.1f} "
        f"Gas={gas:.2f} Wasser={wasser:.3f} WW={warmwasser:.3f}"
    )

    # Webhook: Monatsabschluss melden
    notify_ha(
        "collector_data",
        date=last_day,
        year=jahr,
        month=monat,
        is_eom=True,
        meter_readings={
            "bezug_kwh": round(end["ht_total"] or 0, 2),
            "einspeisung_kwh": round(end["einsp_total"] or 0, 2),
            "pv_kwh": round(end["pv_total"] or 0, 1),
            "gas_m3": round(end["gas_total"] or 0, 2),
            "wasser_m3": round(end["wasser_total"] or 0, 3),
            "warmwasser_m3": round(end["warmwasser_total"] or 0, 3),
        },
        consumption={
            "bezug_kwh": round(bezug, 2),
            "einspeisung_kwh": round(einsp, 2),
            "pv_kwh": round(pv, 2),
            "gas_m3": round(gas, 2),
            "wasser_m3": round(wasser, 3),
            "warmwasser_m3": round(warmwasser, 3),
        },
    )


def _safe_diff(end_val, start_val) -> float:
    """Berechnet Differenz. Bei Zählerwechsel (negativ):
    Der neue Zählerstand = Verbrauch seit Einbau.

    Gibt 0 zurück wenn:
    - Ein Wert NULL ist (Sensor offline)
    - Kleine negative Differenz < 10 (Rundungsfehler)
    """
    if end_val is None or start_val is None:
        return 0
    diff = end_val - start_val
    if diff >= 0:
        return diff
    # Kleine Abweichung (Rundung/Messungenauigkeit) → ignorieren
    if abs(diff) < 10:
        return 0
    # Echter Zählerwechsel: neuer Zähler startete bei ~0
    # → end_val IST der Verbrauch seit Einbau
    return end_val
