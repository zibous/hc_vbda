// api.js – Einziger API-Aufruf: /api/dashboarddata
// ==================================================

const BASE = '';

/**
 * Lädt alle Dashboard-Daten mit einem einzigen API-Call.
 * Enthält: latest, comparison, trend, longterm, costs
 */
export async function fetchDashboardData() {
  const res = await fetch(`${BASE}api/dashboarddata`);
  if (!res.ok) throw new Error(`API error: ${res.status}`);
  return res.json();
}

/**
 * Lädt Monatsdaten für einen Zeitraum.
 */
export async function fetchRange(from, to) {
  const res = await fetch(`${BASE}api/range?from=${from}&to=${to}`);
  if (!res.ok) throw new Error(`API error: ${res.status}`);
  return res.json();
}

/**
 * Lädt monatlich aggregierte Tageswerte (Collector) für ein Jahr.
 */
export async function fetchMonthlyReadings(year) {
  const res = await fetch(`${BASE}api/collector/monthly?year=${year}`);
  if (!res.ok) throw new Error(`API error: ${res.status}`);
  return res.json();
}
