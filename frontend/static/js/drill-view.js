// drill-view.js – Drill-Down Detail-Ansicht
// ============================================

import { state, TYPES, fmt, mlbl, calcKalt } from './state.js';
import { makeChart } from './charts.js';

/**
 * Zeigt die Drill-Down Ansicht für einen bestimmten Verbrauchstyp.
 */
export function drillDown(key) {
  if (!state.rangeCache) return;

  const tp = TYPES.find(t => t.key === key);
  if (!tp) return;

  // Tabs umschalten
  document.getElementById('tab-monat').style.display = 'none';
  document.getElementById('tab-jahr').style.display = 'none';
  document.getElementById('tab-drill').style.display = '';
  document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
  document.getElementById('rangeControls').style.display = 'none';

  const months = state.rangeCache.months;
  const labels = months.map(mlbl);
  const vals = months.map(m => tp.calc ? calcKalt(m) : (m[key] || 0));

  // Vorperiode
  let prevVals = [];
  if (state.prevRangeCache?.months) {
    const pm = {};
    state.prevRangeCache.months.forEach(m => { pm[m.monat] = m; });
    prevVals = months.map(m => {
      const p = pm[m.monat] || {};
      return tp.calc ? calcKalt(p) : (p[key] || 0);
    });
  }

  const total = vals.reduce((a, b) => a + b, 0);
  const prevTotal = prevVals.reduce((a, b) => a + b, 0);
  const avg = vals.filter(v => v > 0);
  const avgVal = avg.length ? avg.reduce((a, b) => a + b, 0) / avg.length : 0;

  // Header
  document.getElementById('drillTitle').textContent = tp.label;
  document.getElementById('drillChartTitle').textContent = `${tp.label} (${tp.unit})`;

  // Stats
  const diffPct = prevTotal ? ((total - prevTotal) / prevTotal * 100).toFixed(1) : null;
  const diffCls = diffPct > 0 ? 'up' : 'down';
  let statsHtml = `
    <div class="stat"><div class="val">${fmt(total, tp.dec)}</div><div class="lbl">Gesamt ${tp.unit}</div>
      ${diffPct !== null ? `<div class="diff ${diffCls}">${diffPct > 0 ? '▲' : '▼'} ${Math.abs(diffPct)}%</div>` : ''}
    </div>
    <div class="stat"><div class="val">${fmt(avgVal, tp.dec)}</div><div class="lbl">Ø Monat</div></div>
    <div class="stat"><div class="val">${fmt(Math.max(...vals), tp.dec)}</div><div class="lbl">Höchster</div></div>`;
  if (prevTotal) {
    statsHtml += `<div class="stat"><div class="val">${fmt(prevTotal, tp.dec)}</div><div class="lbl">Vorperiode</div></div>`;
  }
  document.getElementById('drillStats').innerHTML = statsHtml;

  // Detail Chart
  const ds = [{ label: 'Aktuell', data: vals, backgroundColor: tp.color }];
  if (prevVals.length) ds.push({ label: 'Vorperiode', data: prevVals, backgroundColor: tp.color + '55' });
  makeChart('chartDrill', labels, ds, { unit: tp.unit });

  // Jahresvergleich Chart
  renderDrillYear(key, tp);

  // Detail Table
  let th = `<table class="data-table"><thead><tr><th>Monat</th><th class="num">Aktuell</th>`;
  if (prevVals.length) th += '<th class="num">Vorperiode</th><th class="num">Diff</th><th class="num">%</th>';
  th += '</tr></thead><tbody>';

  months.forEach((m, i) => {
    const v = vals[i];
    const pv = prevVals[i] || 0;
    const d = v - pv;
    const p = pv ? ((d / pv) * 100).toFixed(1) : '--';
    const cls = d > 0 ? 'up' : 'down';
    th += `<tr><td>${mlbl(m)}</td><td class="num">${fmt(v, tp.dec)}</td>`;
    if (prevVals.length) {
      th += `<td class="num">${fmt(pv, tp.dec)}</td><td class="num ${cls}">${fmt(d, tp.dec)}</td>`;
      th += `<td class="num ${cls}">${p !== '--' ? (d > 0 ? '+' : '') + p + '%' : '--'}</td>`;
    }
    th += '</tr>';
  });
  th += '</tbody></table>';
  document.getElementById('drillTable').innerHTML = th;
}

function renderDrillYear(key, tp) {
  const data = state.dashboardData;
  if (!data?.comparison) return;

  const comparison = data.comparison;
  const labels = comparison.map(d => d.jahr);
  const field = key === 'Strombezug' ? 'Strom' : key === 'Photovoltaik' ? 'PV' : key;
  const vals = comparison.map(d => {
    return key === 'Kaltwasser' ? Math.max(0, (d.Wasser || 0) - (d.Warmwasser || 0)) : (d[field] || 0);
  });

  makeChart('chartDrillYear', labels, [{ label: tp.label, data: vals, backgroundColor: tp.color }], { unit: tp.unit });
}
