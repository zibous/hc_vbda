// month-view.js – Monatsansicht Rendering
// ==========================================

import { TYPES, fmt, mlbl, calcKalt } from './state.js';
import { makeChart, makeDoughnut, destroyChart } from './charts.js';
import { renderSummary, diffFmt } from './utils.js';
import { renderEnergyFlow } from './energy-flow.js';

// ─── Haupt-Render ───────────────────────────────────────

export function renderMonthView(data, prevData) {
  const months = data.months;
  const s = data.summary;
  const labels = months.map(mlbl);
  s.Kaltwasser = Math.max(0, (s.Wasser || 0) - (s.Warmwasser || 0));

  const prevMap = {};
  if (prevData?.months) prevData.months.forEach(m => { prevMap[m.monat] = m; });
  const hasPrev = Object.keys(prevMap).length > 0;
  const ps = prevData?.summary || {};
  const prevLabel = hasPrev ? (prevData.months[0]?.jahr || 'Vorperiode') : '';
  const prevM = months.map(m => prevMap[m.monat] || {});
  const n = months.length || 1;
  const pn = hasPrev ? (prevData.months?.length || 1) : 1;
  const curLabel = months[0]?.jahr || new Date().getFullYear();

  // Context-Objekt für alle Sub-Renderer
  const ctx = { months, s, ps, labels, prevM, hasPrev, prevLabel, n, pn, curLabel };

  renderStats(ctx);
  renderEnergyFlow(s);
  renderCharts(ctx);
  renderKostenExtra(ctx, prevData);
  renderTable(months);

  document.getElementById('refreshInfo').textContent =
    'Aktualisiert: ' + new Date().toLocaleTimeString('de-DE');
}

// ─── Stats KPI Tiles ────────────────────────────────────

function renderStats({ s, ps, hasPrev, prevLabel }) {
  document.getElementById('stats').innerHTML = TYPES.map(tp => {
    const v = tp.calc ? s.Kaltwasser : (s[tp.key] || 0);
    const pv = tp.key === 'Kaltwasser'
      ? Math.max(0, (ps.Wasser || 0) - (ps.Warmwasser || 0))
      : (ps[tp.key] || 0);
    let diff = '';
    if (hasPrev && pv) {
      const pct = ((v - pv) / pv * 100).toFixed(1);
      const cls = pct > 0 ? 'up' : 'down';
      diff = `<div class="diff ${cls}">${pct > 0 ? '▲' : '▼'} ${Math.abs(pct)}% ggü. ${prevLabel}</div>`;
    }
    return `<div class="stat" data-drill="${tp.key}">
      <div class="val">${fmt(v, tp.dec)}</div>
      <div class="lbl">${tp.label} (${tp.unit})</div>${diff}
    </div>`;
  }).join('');
}

// ─── Alle Charts ────────────────────────────────────────

function renderCharts(ctx) {
  const { labels, months, prevM, hasPrev, prevLabel, s, ps, n, pn, curLabel } = ctx;

  // Strom
  const dsS = [
    { label: 'Tagstrom', data: months.map(m => m.Tagstrom || 0), backgroundColor: '#e94560', stack: 'cur' },
    { label: 'Nachtstrom', data: months.map(m => m.Nachtstrom || 0), backgroundColor: '#0f3460', stack: 'cur' },
  ];
  if (hasPrev) {
    dsS.push({ label: `Tagstrom ${prevLabel}`, data: prevM.map(m => m.Tagstrom || 0), backgroundColor: '#e9456055', stack: 'prev' });
    dsS.push({ label: `Nachtstrom ${prevLabel}`, data: prevM.map(m => m.Nachtstrom || 0), backgroundColor: '#0f346055', stack: 'prev' });
  }
  makeChart('chartStrom', labels, dsS, { stacked: true });
  summaryCompare('sumStrom', (s.Tagstrom || 0) + (s.Nachtstrom || 0), hasPrev ? (ps.Tagstrom || 0) + (ps.Nachtstrom || 0) : 0,
    'kWh', 0, curLabel, prevLabel, hasPrev, n, pn,
    [[fmt(s.Tagstrom || 0), 'Tagstrom'], [fmt(s.Nachtstrom || 0), 'Nachtstrom']],
    hasPrev ? [[fmt(ps.Tagstrom || 0), 'Tagstrom'], [fmt(ps.Nachtstrom || 0), 'Nachtstrom']] : []);

  // PV (stacked: Eigenverbrauch + Einspeisung = PV gesamt)
  const dsP = [
    { label: 'Eigenverbrauch', data: months.map(m => Math.max(0, (m.Photovoltaik || 0) - (m.Einspeisung || 0))), backgroundColor: '#f4d03f', stack: 'cur' },
    { label: 'Einspeisung', data: months.map(m => m.Einspeisung || 0), backgroundColor: '#2ecc71', stack: 'cur' },
  ];
  if (hasPrev) {
    dsP.push({ label: `Eigenverbr. ${prevLabel}`, data: prevM.map(m => Math.max(0, (m.Photovoltaik || 0) - (m.Einspeisung || 0))), backgroundColor: '#f4d03f55', stack: 'prev' });
    dsP.push({ label: `Einspeisung ${prevLabel}`, data: prevM.map(m => m.Einspeisung || 0), backgroundColor: '#2ecc7155', stack: 'prev' });
  }
  makeChart('chartPV', labels, dsP, { stacked: true });
  const pvCurr = s.Photovoltaik || 0, pvPrev = ps.Photovoltaik || 0;
  summaryCompare('sumPV', pvCurr, hasPrev ? pvPrev : 0, 'kWh', 0, curLabel, prevLabel, hasPrev, n, pn,
    [[fmt(s.Einspeisung || 0), 'Einspeisung'], [fmt(pvCurr - (s.Einspeisung || 0)), 'Eigenverbr.']],
    hasPrev ? [[fmt(ps.Einspeisung || 0), 'Einspeisung'], [fmt(pvPrev - (ps.Einspeisung || 0)), 'Eigenverbr.']] : []);

  // Gas
  const dsG = [{ label: 'Gas', data: months.map(m => m.Gas || 0), backgroundColor: '#e67e22' }];
  if (hasPrev) dsG.push({ label: `Gas ${prevLabel}`, data: prevM.map(m => m.Gas || 0), backgroundColor: '#e67e2255' });
  makeChart('chartGas', labels, dsG, { unit: 'm³' });
  summaryCompare('sumGas', s.Gas || 0, hasPrev ? (ps.Gas || 0) : 0, 'm³', 1, curLabel, prevLabel, hasPrev, n, pn);

  // Wasser
  const dsW = [
    { label: 'Warmwasser', data: months.map(m => m.Warmwasser || 0), backgroundColor: '#e74c3c', stack: 'cur' },
    { label: 'Kaltwasser', data: months.map(m => calcKalt(m)), backgroundColor: '#2980b9', stack: 'cur' },
  ];
  if (hasPrev) {
    dsW.push({ label: `Warmwasser ${prevLabel}`, data: prevM.map(m => m.Warmwasser || 0), backgroundColor: '#e74c3c55', stack: 'prev' });
    dsW.push({ label: `Kaltwasser ${prevLabel}`, data: prevM.map(m => calcKalt(m)), backgroundColor: '#2980b955', stack: 'prev' });
  }
  makeChart('chartWasser', labels, dsW, { stacked: true, unit: 'm³' });
  summaryCompare('sumWasser', s.Wasser || 0, hasPrev ? (ps.Wasser || 0) : 0, 'm³', 1, curLabel, prevLabel, hasPrev, n, pn,
    [[fmt(s.Warmwasser || 0, 1), 'Warmwasser'], [fmt(s.Kaltwasser || 0, 1), 'Kaltwasser']],
    hasPrev ? [[fmt(ps.Warmwasser || 0, 1), 'Warmwasser'], [fmt(Math.max(0, (ps.Wasser || 0) - (ps.Warmwasser || 0)), 1), 'Kaltwasser']] : []);

  // Kosten
  const dsK = [
    { label: '+ Strom €', data: months.map(m => m.kosten_strom || 0), backgroundColor: '#e94560', stack: 'kosten' },
    { label: '+ Gas €', data: months.map(m => m.kosten_gas || 0), backgroundColor: '#e67e22', stack: 'kosten' },
    { label: '+ Wasser €', data: months.map(m => m.kosten_wasser || 0), backgroundColor: '#3498db', stack: 'kosten' },
    { label: '- Vergütung €', data: months.map(m => -(m.kosten_einspeisung || 0)), backgroundColor: '#2ecc71', stack: 'kosten' },
    { label: 'Netto €', data: months.map(m => m.kosten_gesamt || 0), type: 'line', borderColor: '#f59e0b', backgroundColor: 'transparent', borderWidth: 2, pointRadius: 3, pointBackgroundColor: '#f59e0b', tension: 0.3, order: 0 },
  ];
  if (hasPrev) {
    dsK.push({ label: 'Netto Vorperiode €', data: prevM.map(m => m.kosten_gesamt || 0), type: 'line', borderColor: '#f59e0b55', backgroundColor: 'transparent', borderWidth: 2, borderDash: [4, 4], pointRadius: 0, tension: 0.3, order: 0 });
  }
  makeChart('chartKosten', labels, dsK, { stacked: true, unit: '' });

  // Kosten Summary
  const avgK = n > 0 ? (s.kosten_gesamt || 0) / n : 0;
  const kostenItems = [
    [`⚡ ${curLabel}`],
    [fmt(s.kosten_strom || 0, 2), 'Strom'], [fmt(s.kosten_gas || 0, 2), 'Gas'],
    [fmt(s.kosten_wasser || 0, 2), 'Wasser'], [fmt(s.kosten_einspeisung || 0, 2), 'Vergütung'],
    [`<b>${fmt(s.kosten_gesamt || 0, 2)}</b>`, 'Netto €'],
    [fmt(avgK, 2), 'Ø/Monat'], [fmt(avgK * 12, 0), '↗ Jahr'],
  ];
  if (hasPrev && ps.kosten_gesamt != null) {
    const prevNetto = ps.kosten_gesamt || 0;
    const diffK = (s.kosten_gesamt || 0) - prevNetto;
    const pctK = prevNetto ? ((diffK / prevNetto) * 100).toFixed(1) : null;
    const cls = diffK > 0 ? 'up' : 'down';
    kostenItems.push([`⚡ ${prevLabel}`], [`<b>${fmt(prevNetto, 2)}</b>`, 'Netto €']);
    kostenItems.push(['Δ Vergleich'], [fmt(diffK, 2), 'Differenz €']);
    if (pctK) kostenItems.push([`<span class="${cls}">${diffK > 0 ? '+' : ''}${pctK}%</span>`, '']);
  }
  renderSummary('sumKosten', kostenItems);
}

// ─── Generische Vergleichs-Summary ─────────────────────

function summaryCompare(id, curr, prev, unit, dec, curLabel, prevLabel, hasPrev, n, pn, extraCurr = [], extraPrev = []) {
  const items = [
    [`⚡ ${curLabel}`],
    [fmt(curr, dec), `Gesamt ${unit}`],
    ...extraCurr,
    [fmt(curr / n, dec), 'Ø Monat'],
  ];
  if (hasPrev && prev) {
    items.push([`⚡ ${prevLabel}`], [fmt(prev, dec), `Gesamt ${unit}`], ...extraPrev, [fmt(prev / pn, dec), 'Ø Monat']);
    const d = curr - prev;
    const p = ((d / prev) * 100).toFixed(1);
    const cls = d > 0 ? 'up' : 'down';
    items.push(['Δ Vergleich'], [fmt(d, dec), 'Differenz']);
    items.push([`<span class="${cls}">${d > 0 ? '+' : ''}${p}%</span>`, `ggü. ${prevLabel}`]);
  }
  renderSummary(id, items);
}

// ─── Kosten Donut / Diff ────────────────────────────────

function renderKostenExtra(ctx, prevData) {
  const { s, ps, months, prevM, labels, hasPrev, n } = ctx;
  const diffCard = document.getElementById('cardKostenDiff');
  const donutCard = document.getElementById('cardKostenDonut');

  if (hasPrev && prevData?.months && prevM.length) {
    diffCard.style.display = '';
    donutCard.style.display = 'none';

    const diffData = months.map((m, i) => {
      const prev = prevM[i]?.kosten_gesamt || 0;
      return prev ? Math.round((prev - (m.kosten_gesamt || 0)) * 100) / 100 : 0;
    });
    const diffColors = diffData.map(v => v >= 0 ? '#2ecc71' : '#e94560');
    let cum = 0;
    const cumDiff = diffData.map(v => { cum += v; return Math.round(cum * 100) / 100; });

    makeChart('chartKostenDiff', labels, [
      { label: 'Ersparnis/Monat €', data: diffData, backgroundColor: diffColors },
      { label: 'Kumuliert €', data: cumDiff, type: 'line', borderColor: '#f59e0b', backgroundColor: 'transparent', borderWidth: 2, pointRadius: 3, pointBackgroundColor: '#f59e0b', tension: 0.3, order: 0 },
    ], { unit: '' });

    const totalDiff = cumDiff[cumDiff.length - 1] || 0;
    const cls = totalDiff >= 0 ? 'down' : 'up';
    renderSummary('sumKostenDiff', [
      ['Δ Netto gesamt'],
      [`<span class="${cls}" style="font-size:1.2em">${totalDiff >= 0 ? '↑ ' : '↓ '}${fmt(Math.abs(totalDiff), 2)} €</span>`, totalDiff >= 0 ? 'Gespart' : 'Mehrkosten'],
      [fmt(totalDiff / n, 2), 'Ø pro Monat €'],
      ['Δ Aufschlüsselung'],
      diffFmt((s.kosten_strom || 0) - (ps.kosten_strom || 0), 'Strom'),
      diffFmt((s.kosten_gas || 0) - (ps.kosten_gas || 0), 'Gas'),
      diffFmt((s.kosten_wasser || 0) - (ps.kosten_wasser || 0), 'Wasser'),
      diffFmt(-((s.kosten_einspeisung || 0) - (ps.kosten_einspeisung || 0)), 'Vergütung'),
    ]);
  } else {
    diffCard.style.display = 'none';
    donutCard.style.display = '';
    destroyChart('chartKostenDiff');
  }

  // Donut
  const totalStrom = s.kosten_strom || 0;
  const totalGas = s.kosten_gas || 0;
  const totalWasser = s.kosten_wasser || 0;
  const totalBrutto = totalStrom + totalGas + totalWasser;

  makeDoughnut('chartKostenDonut', ['Strom €', 'Gas €', 'Wasser €'],
    [totalStrom, totalGas, totalWasser], ['#e94560', '#e67e22', '#3498db']);

  const items = [];
  if (totalBrutto > 0) {
    items.push([fmt(totalStrom / totalBrutto * 100, 1) + '%', 'Strom']);
    items.push([fmt(totalGas / totalBrutto * 100, 1) + '%', 'Gas']);
    items.push([fmt(totalWasser / totalBrutto * 100, 1) + '%', 'Wasser']);
  }
  renderSummary('sumKostenAnteile', items);
}

// ─── Datentabelle ───────────────────────────────────────

// const eigenverbrauch = Math.max(0, pvErzeugung - einspeisung);
// const gesamtverbrauch = strombezug + eigenverbrauch;
// const autarkieProzent = gesamtverbrauch > 0 ? (eigenverbrauch / gesamtverbrauch) * 100 : 0;


function renderTable(months) {
  let h = '<table class="data-table"><thead><tr><th>Monat</th>';
  TYPES.forEach(tp => { h += `<th class="num">${tp.label} ${tp.unit}</th>`; });
  h += '<th class="num">Kosten €</th><th class="num">Vergütung €</th><th class="num">Netto €</th></tr></thead><tbody>';

  const sums = {};
  TYPES.forEach(tp => { sums[tp.key] = 0; });
  let sumKS = 0, sumKE = 0, sumKG = 0;

  months.forEach(m => {
    h += `<tr><td>${mlbl(m)}</td>`;
    TYPES.forEach(tp => {
      const v = tp.calc ? calcKalt(m) : (m[tp.key] || 0);
      sums[tp.key] += v;
      h += `<td class="num">${fmt(v, tp.dec)}</td>`;
    });
    const ks = (m.kosten_strom || 0) + (m.kosten_gas || 0) + (m.kosten_wasser || 0);
    const ke = m.kosten_einspeisung || 0;
    const kg = m.kosten_gesamt || 0;
    sumKS += ks; sumKE += ke; sumKG += kg;
    h += `<td class="num">${fmt(ks, 2)}</td><td class="num" style="color:#2ecc71">${fmt(ke, 2)}</td><td class="num">${fmt(kg, 2)}</td></tr>`;
  });

  h += '<tfoot><tr><td>Gesamt</td>';
  TYPES.forEach(tp => { h += `<td class="num">${fmt(sums[tp.key], tp.dec)}</td>`; });
  h += `<td class="num">${fmt(sumKS, 2)}</td><td class="num" style="color:#2ecc71">${fmt(sumKE, 2)}</td><td class="num">${fmt(sumKG, 2)}</td></tr></tfoot></table>`;

  document.getElementById('monthTable').innerHTML = h;
}
