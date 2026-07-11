CREATE TABLE verbrauch (
                id INTEGER PRIMARY KEY,
                timestamp TEXT,
                jahr INTEGER,
                monat INTEGER,
                Tagstrom REAL, Nachtstrom REAL, Photovoltaik REAL,
                Strombezug REAL, Einspeisung REAL, Gas REAL,
                Wasser REAL, Warmwasser REAL,
                UNIQUE(jahr, monat)
            );
CREATE TABLE sqlite_sequence(name,seq);
CREATE TABLE meter_readings (
    date TEXT PRIMARY KEY,
    -- Strom (echte Displaywerte vom P1 Meter)
    ht_total REAL,
    nt_total REAL,
    einsp_total REAL,
    -- Strom Tagesverbrauch (aus hc_hwp1 daily_summary)
    bezug_day REAL DEFAULT 0,
    einsp_day REAL DEFAULT 0,
    -- PV (hc_pico DB)
    pv_total REAL,
    -- Gas/Wasser/Warmwasser (echte Displaywerte von ESPHome)
    gas_total REAL,
    wasser_total REAL,
    warmwasser_total REAL,
    -- Meta
    collected_at TEXT,
    source TEXT DEFAULT 'sensor'
);
