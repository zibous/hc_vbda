// year-view.js – Jahresvergleich Rendering
// ==========================================

import { state, fmt } from './state.js';
import { chartColors } from './theme.js';
import { makeChart, makeLineChart } from './charts.js';
import { renderSummary } from './utils.js';
import { fetchMonthlyReadings } from './api.js';

export function renderYearView() {
  const data = state.dashboardData;
  if (!data) return;

  const { comparison, longterm: lt, costs } = data;
  const labels = comparison.map(d => d.jahr);
  const c = chartColors();

  // ─── Helper: Longterm Trend-Linie als Dataset ─────────
  const ltLine = (key) => ({
    label: `Trend (${lt[key]?.direction || ''})`,
    data: lt[key]?.trend_line || [],
    borderColor: c.trend, backgroundColor: 'transparent',
    type: 'line', borderDash: [4, 4], pointRadius: 0, order: 0, borderWidth: 2,
  });

  // ─── Verbrauchs-Charts (alle gleich aufgebaut) ────────
  const chartDefs = [
    { id: 'chartYearStrom', sumId: 'sumYearStrom', label: 'Strom', color: '#e94560', key: 'Strom', ltKey: 'Strom', unit: 'kWh', dec: 0 },
    { id: 'chartYearPV', sumId: 'sumYearPV', label: 'PV', color: '#f4d03f', key: 'PV', ltKey: 'PV', unit: 'kWh', dec: 0 },
    { id: 'chartYearGas', sumId: 'sumYearGas', label: 'Gas', color: '#e67e22', key: 'Gas', ltKey: 'Gas', unit: 'm³', dec: 1 },
  ];

  chartDefs.forEach(({ id, sumId, label, color, key, ltKey, unit, dec }) => {
    const vals = comparison.map(d => d[key] || 0);
    makeChart(id, labels, [{ label, data: vals, backgroundColor: color }, ltLine(ltKey)], { unit });
    yearSummary(sumId, vals, labels, comparison, unit, dec);
  });

  // Wasser (stacked: Warm + Kalt)
  const wasserVals = comparison.map(d => d.Wasser || 0);
  makeChart('chartYearWasser', labels, [
    { label: 'Warmwasser', data: comparison.map(d => d.Warmwasser || 0), backgroundColor: '#e74c3c', stack: 'w' },
    { label: 'Kaltwasser', data: comparison.map(d => Math.max(0, (d.Wasser || 0) - (d.Warmwasser || 0))), backgroundColor: '#2980b9', stack: 'w' },
    ltLine('Wasser'),
  ], { stacked: true, unit: 'm³' });
  yearSummary('sumYearWasser', wasserVals, labels, comparison, 'm³', 1);

  // ─── Kosten ───────────────────────────────────────────
  const kostenNetto = comparison.map(d => d.kosten_netto || 0);
  makeChart('chartYearKosten', labels, [
    { label: '+ Kosten €', data: comparison.map(d => (d.kosten_strom || 0) + (d.kosten_gas || 0) + (d.kosten_wasser || 0)), backgroundColor: '#e9456099', stack: 'k' },
    { label: '- Vergütung €', data: comparison.map(d => -(d.kosten_einspeisung || 0)), backgroundColor: '#2ecc7199', stack: 'k' },
    { label: 'Netto €', data: kostenNetto, type: 'line', borderColor: '#f59e0b', backgroundColor: 'transparent', borderWidth: 2, pointRadius: 3, pointBackgroundColor: '#f59e0b', tension: 0.3, order: 0 },
    { label: 'Trend', data: calcTrendLine(kostenNetto), type: 'line', borderColor: c.trend, backgroundColor: 'transparent', borderDash: [4, 4], borderWidth: 2, pointRadius: 0, order: 0 },
  ], { stacked: true, unit: '' });
  yearSummary('sumYearKosten', kostenNetto, labels, comparison, '€', 0);

  // ─── Stückkosten (Line) ───────────────────────────────
  const unit = (field, divisor) => comparison.map(d => {
    const v = d[divisor] || 0;
    return v > 0 ? Math.round((d[field] || 0) / v * 10000) / 10000 : null;
  });
  const unitStrom = unit('kosten_strom', 'Strom');
  const unitGas = comparison.map(d => d.Gas > 0 ? Math.round((d.kosten_gas || 0) / d.Gas * 100) / 100 : null);
  const unitWasser = comparison.map(d => d.Wasser > 0 ? Math.round((d.kosten_wasser || 0) / d.Wasser * 100) / 100 : null);

  makeLineChart('chartUnitCosts', labels, [
    { label: 'Strom €/kWh', data: unitStrom, borderColor: '#e94560', backgroundColor: 'transparent', borderWidth: 2, pointRadius: 3, tension: 0.3, yAxisID: 'y' },
    { label: 'Gas €/m³', data: unitGas, borderColor: '#e67e22', backgroundColor: 'transparent', borderWidth: 2, pointRadius: 3, tension: 0.3, yAxisID: 'y' },
    { label: 'Wasser €/m³', data: unitWasser, borderColor: '#3498db', backgroundColor: 'transparent', borderWidth: 2, pointRadius: 3, tension: 0.3, yAxisID: 'y1' },
  ], { yTitle: '€/kWh · €/m³ (Gas)', y1Title: '€/m³ (Wasser)' });

  const last = (arr) => arr.filter(v => v !== null).pop() || 0;
  renderSummary('sumUnitCosts', [
    [fmt(last(unitStrom) * 100, 1) + ' ct', 'Strom aktuell'],
    [fmt(last(unitGas), 2) + ' €', 'Gas aktuell'],
    [fmt(last(unitWasser), 2) + ' €', 'Wasser aktuell'],
  ]);

  // ─── Preisentwicklung ─────────────────────────────────
  if (costs?.years?.length) {
    const pLabels = costs.years.map(String);
    const priceDefs = [
      { key: 'se', label: 'Strom €/kWh', color: '#e94560', axis: 'y' },
      { key: 'ep', label: 'Einspeisung €/kWh', color: '#2ecc71', axis: 'y' },
      { key: 'gas', label: 'Gas €/m³', color: '#e67e22', axis: 'y' },
      { key: 'wasser', label: 'Wasser €/m³', color: '#3498db', axis: 'y1' },
    ];
    const ds = priceDefs
      .filter(p => costs[p.key])
      .map(p => ({ label: p.label, data: costs[p.key], borderColor: p.color, backgroundColor: 'transparent', borderWidth: 2, pointRadius: 3, tension: 0.3, yAxisID: p.axis }));
    makeLineChart('chartPrices', pLabels, ds, { yTitle: '€/kWh · €/m³ (Gas)', y1Title: '€/m³ (Wasser)' });
  }

  // ─── Zählerstand-Tabelle ──────────────────────────────
  initReadingsTable(comparison);
}

// ─── Zählerstand-Tabelle (Year Readings) ────────────────

function initReadingsTable(comparison) {
  const select = document.getElementById('yearReadingsSelect');
  const tableEl = document.getElementById('yearReadingsTable');
  const csvLink = document.getElementById('csvDownloadLink');
  if (!select || !tableEl) return;

  // Jahre aus comparison füllen
  const years = comparison.map(d => d.jahr).sort((a, b) => b - a);
  const curYear = new Date().getFullYear();

  select.innerHTML = years.map(y =>
    `<option value="${y}" ${y === curYear ? 'selected' : ''}>${y}</option>`
  ).join('');

  const load = () => {
    const yr = parseInt(select.value);
    loadReadingsTable(yr, tableEl);
    if (csvLink) csvLink.href = `api/collector/export.csv?year=${yr}`;
  };
  select.addEventListener('change', load);
  load();
}

async function loadReadingsTable(year, tableEl) {
  try {
    const data = await fetchMonthlyReadings(year);
    if (!data || !data.length) {
      tableEl.innerHTML = '<p style="color:var(--text-muted);font-size:.85rem">Keine Tageswerte für dieses Jahr (Collector noch nicht aktiv?)</p>';
      return;
    }
    renderReadingsTable(data, tableEl);
  } catch (err) {
    tableEl.innerHTML = `<p style="color:var(--text-muted);font-size:.85rem">Fehler: ${err.message}</p>`;
  }
}

function renderReadingsTable(months, tableEl) {
  const MONTHS_DE = ['Jan', 'Feb', 'Mär', 'Apr', 'Mai', 'Jun', 'Jul', 'Aug', 'Sep', 'Okt', 'Nov', 'Dez'];

  // Aktueller Monat oben
  months = [...months].reverse();

  let h = `<table class="data-table"><thead><tr>
    <th>Monat</th>
    <th class="num">HT-Zähler</th><th class="num">Einsp-Zähler</th><th class="num">PV-Zähler</th>
    <th class="num">Wasser</th><th class="num">Gas</th><th class="num">WW</th>
    <th class="num" style="border-left:2px solid var(--border)">Bezug</th>
    <th class="num">Einsp.</th><th class="num">PV</th>
    <th class="num">Gas</th><th class="num">Wasser</th><th class="num">WW</th>
  </tr>
  <tr style="font-size:.65rem;color:var(--text-muted)">
    <th></th>
    <th>kWh</th><th>kWh</th><th>kWh</th><th>m³</th><th>m³</th><th>m³</th>
    <th style="border-left:2px solid var(--border)">kWh</th><th>kWh</th><th>kWh</th><th>m³</th><th>m³</th><th>m³</th>
  </tr></thead><tbody>`;

  const sums = { Strombezug: 0, Einspeisung: 0, Photovoltaik: 0, Gas: 0, Wasser: 0, Warmwasser: 0 };

  months.forEach(m => {
    const monatIdx = parseInt(m.monat.slice(5, 7)) - 1;
    const label = MONTHS_DE[monatIdx] || m.monat;
    const v = (val, dec = 1) => val != null ? fmt(val, dec) : '–';
    h += `<tr>
      <td>${label}</td>
      <td class="num" style="color:var(--text-muted)">${v(m.ht_stand)}</td>
      <td class="num" style="color:var(--text-muted)">${v(m.einsp_stand)}</td>
      <td class="num" style="color:var(--text-muted)">${v(m.pv_stand)}</td>
      <td class="num" style="color:var(--text-muted)">${v(m.wasser_stand, 2)}</td>
      <td class="num" style="color:var(--text-muted)">${v(m.gas_stand)}</td>
      <td class="num" style="color:var(--text-muted)">${v(m.warmwasser_stand, 2)}</td>
      <td class="num" style="border-left:2px solid var(--border);font-weight:600">${v(m.Strombezug)}</td>
      <td class="num" style="font-weight:600">${v(m.Einspeisung)}</td>
      <td class="num" style="font-weight:600">${v(m.Photovoltaik)}</td>
      <td class="num" style="font-weight:600">${v(m.Gas, 2)}</td>
      <td class="num" style="font-weight:600">${v(m.Wasser, 2)}</td>
      <td class="num" style="font-weight:600">${v(m.Warmwasser, 2)}</td>
    </tr>`;
    sums.Strombezug += m.Strombezug || 0;
    sums.Einspeisung += m.Einspeisung || 0;
    sums.Photovoltaik += m.Photovoltaik || 0;
    sums.Gas += m.Gas || 0;
    sums.Wasser += m.Wasser || 0;
    sums.Warmwasser += m.Warmwasser || 0;
  });

  h += `</tbody><tfoot><tr>
    <td><b>Gesamt</b></td>
    <td colspan="6"></td>
    <td class="num" style="border-left:2px solid var(--border)"><b>${fmt(sums.Strombezug, 1)}</b></td>
    <td class="num"><b>${fmt(sums.Einspeisung, 1)}</b></td>
    <td class="num"><b>${fmt(sums.Photovoltaik, 1)}</b></td>
    <td class="num"><b>${fmt(sums.Gas, 2)}</b></td>
    <td class="num"><b>${fmt(sums.Wasser, 2)}</b></td>
    <td class="num"><b>${fmt(sums.Warmwasser, 2)}</b></td>
  </tr></tfoot></table>`;

  tableEl.innerHTML = h;
}

// ─── Helpers ────────────────────────────────────────────

function calcTrendLine(values) {
  const n = values.length;
  if (n < 2) return [];
  let sx = 0, sy = 0, sxy = 0, sx2 = 0;
  for (let i = 0; i < n; i++) { sx += i; sy += values[i]; sxy += i * values[i]; sx2 += i * i; }
  const dd = n * sx2 - sx * sx;
  if (!dd) return [];
  const sl = (n * sxy - sx * sy) / dd;
  const ic = (sy - sl * sx) / n;
  return Array.from({ length: n }, (_, i) => Math.round((sl * i + ic) * 100) / 100);
}

function yearSummary(id, vals, labels, comparison, unit, dec) {
  const positiveVals = vals.filter(v => v > 0);
  if (!positiveVals.length) { renderSummary(id, []); return; }

  const avg = positiveVals.reduce((a, b) => a + b, 0) / positiveVals.length;
  const last = vals[vals.length - 1] || 0;
  const prev = vals.length > 1 ? vals[vals.length - 2] : 0;
  const lastMonate = comparison[comparison.length - 1]?.monate || 12;

  const items = [
    [fmt(avg, dec), `Ø Jahr ${unit}`],
    [fmt(Math.max(...vals), dec), 'Höchstes'],
    [fmt(Math.min(...positiveVals), dec), 'Niedrigstes'],
    [fmt(last, dec), `${labels[labels.length - 1]} (${lastMonate} Mon.)`],
  ];

  if (prev > 0) {
    if (lastMonate < 12) {
      const projected = last / lastMonate * 12;
      const pct = ((projected - prev) / prev * 100).toFixed(1);
      items.push([fmt(projected, dec), `↗ Hochrechnung ${unit}`]);
      items.push([`<span class="${pct > 0 ? 'up' : 'down'}">${pct > 0 ? '+' : ''}${pct}%</span>`, `Prognose ggü. ${labels[labels.length - 2]}`]);
    } else {
      const pct = ((last - prev) / prev * 100).toFixed(1);
      items.push([`<span class="${pct > 0 ? 'up' : 'down'}">${pct > 0 ? '+' : ''}${pct}%</span>`, `ggü. ${labels[labels.length - 2]}`]);
    }
  }

  renderSummary(id, items);
}
