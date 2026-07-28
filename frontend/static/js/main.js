// main.js – App Entry Point (ESM)
// ==================================

import { fetchDashboardData, fetchRange } from './api.js';
import { drillDown } from './drill-view.js';
import { renderMonthView } from './month-view.js';
import { MONTHS, state } from './state.js';
import { initTheme } from './theme.js';
import { renderYearView } from './year-view.js';

// ─── Init ───────────────────────────────────────────────

document.addEventListener('DOMContentLoaded', async () => {
  initTheme();
  initControls();
  initTabs();
  initDrill();

  // Dashboard-Daten laden BEVOR Tabs gerendert werden
  await loadDashboardData();

  // Footer Datum/Uhrzeit
  const ft = document.getElementById('footerTime');
  if (ft) ft.textContent = new Date().toLocaleString('de-DE', { day: '2-digit', month: '2-digit', year: 'numeric', hour: '2-digit', minute: '2-digit' });

  const savedTab = localStorage.getItem('vd-tab');
  if (savedTab === 'jahr') {
    showTab('jahr');
  } else {
    loadRange();
  }
});

// ─── Dashboard Data (Single API Call) ───────────────────

async function loadDashboardData() {
  try {
    state.dashboardData = await fetchDashboardData();
  } catch (err) {
    console.error('Dashboard data load failed:', err);
  }
}

// ─── Range Controls ─────────────────────────────────────

function initControls() {
  const now = new Date();
  const curY = now.getFullYear();

  // Jahre befüllen
  ['fromYear', 'toYear'].forEach(id => {
    const sel = document.getElementById(id);
    if (sel) {
      for (let y = 2013; y <= curY; y++) {
        const o = document.createElement('option');
        o.value = y;
        o.textContent = y;
        sel.appendChild(o);
      }
    }
  });

  // Monate befüllen
  ['fromMonth', 'toMonth'].forEach(id => {
    const sel = document.getElementById(id);
    if (sel) {
      for (let m = 1; m <= 12; m++) {
        const o = document.createElement('option');
        o.value = String(m).padStart(2, '0');
        o.textContent = MONTHS[m - 1];
        sel.appendChild(o);
      }
    }
  });

  // Gespeicherte Werte wiederherstellen
  const savedFY = localStorage.getItem('vd-fromYear');
  const savedFM = localStorage.getItem('vd-fromMonth');
  const savedTY = localStorage.getItem('vd-toYear');
  const savedTM = localStorage.getItem('vd-toMonth');
  const savedPrev = localStorage.getItem('vd-showPrev');

  const fYEl = document.getElementById('fromYear');
  const fMEl = document.getElementById('fromMonth');
  const tYEl = document.getElementById('toYear');
  const tMEl = document.getElementById('toMonth');
  const sPEl = document.getElementById('showPrev');

  if (fYEl) fYEl.value = savedFY || curY;
  if (fMEl) fMEl.value = savedFM || '01';
  if (tYEl) tYEl.value = savedTY || curY;
  if (tMEl) tMEl.value = savedTM || String(now.getMonth() + 1).padStart(2, '0');
  if (sPEl) sPEl.checked = savedPrev === '1';

  // Event Listeners absolut null-pointer-sicher binden
  ['fromYear', 'fromMonth', 'toYear', 'toMonth'].forEach(id => {
    const el = document.getElementById(id);
    if (el) el.addEventListener('change', loadRange);
  });
  if (sPEl) sPEl.addEventListener('change', loadRange);
}

// ─── Tab Navigation ─────────────────────────────────────

function initTabs() {
  document.querySelectorAll('.tab-btn').forEach(btn => {
    btn.addEventListener('click', () => showTab(btn.dataset.tab));
  });
}

function showTab(tab) {
  state.currentTab = tab;

  const tM = document.getElementById('tab-monat');
  const tJ = document.getElementById('tab-jahr');
  const tD = document.getElementById('tab-drill');
  const rC = document.getElementById('rangeControls');

  if (tM) tM.style.display = tab === 'monat' ? '' : 'none';
  if (tJ) tJ.style.display = tab === 'jahr' ? '' : 'none';
  if (tD) tD.style.display = 'none';
  if (rC) rC.style.display = tab === 'monat' ? '' : 'none';

  document.querySelectorAll('.tab-btn').forEach(btn => {
    btn.classList.toggle('active', btn.dataset.tab === tab);
  });

  localStorage.setItem('vd-tab', tab);

  if (tab === 'jahr') {
    if (state.dashboardData) {
      renderYearView();
    } else {
      loadDashboardData().then(() => renderYearView());
    }
  }
  if (tab === 'monat') loadRange();
}

// ─── Drill-Down ─────────────────────────────────────────

function initDrill() {
  const stats = document.getElementById('stats');
  if (stats) {
    stats.addEventListener('click', (e) => {
      const stat = e.target.closest('.stat[data-drill]');
      if (stat) drillDown(stat.dataset.drill);
    });
  }

  const dB = document.getElementById('drillBack');
  if (dB) dB.addEventListener('click', () => showTab('monat'));
}

// ─── Load Range Data ────────────────────────────────────

async function loadRange() {
  const range = getRange();
  if (!range) return;

  if (range.to < range.from) {
    const fY = document.getElementById('fromYear');
    const fM = document.getElementById('fromMonth');
    const tY = document.getElementById('toYear');
    const tM = document.getElementById('toMonth');
    if (tY && fY) tY.value = fY.value;
    if (tM && fM) tM.value = fM.value;
  }

  const r = getRange();
  if (!r) return;

  const fYVal = document.getElementById('fromYear')?.value || '';
  const fMVal = document.getElementById('fromMonth')?.value || '';
  const tYVal = document.getElementById('toYear')?.value || '';
  const tMVal = document.getElementById('toMonth')?.value || '';
  const sPCheck = document.getElementById('showPrev')?.checked ? '1' : '0';

  localStorage.setItem('vd-fromYear', fYVal);
  localStorage.setItem('vd-fromMonth', fMVal);
  localStorage.setItem('vd-toYear', tYVal);
  localStorage.setItem('vd-toMonth', tMVal);
  localStorage.setItem('vd-showPrev', sPCheck);

  try {
    const [data, prevData] = await Promise.all([
      fetchRange(r.from, r.to),
      showPrev() ? fetchPrevRange(r.from, r.to) : Promise.resolve(null),
    ]);

    if (!data?.months?.length) {
      console.warn('No data returned for range', r);
      return;
    }

    state.rangeCache = data;
    state.prevRangeCache = prevData;
    renderMonthView(data, prevData);
    updateHeaderTimestamp();
  } catch (err) {
    console.error('Range load failed:', err);
  }
}

function getRange() {
  const fy = document.getElementById('fromYear')?.value;
  const fm = document.getElementById('fromMonth')?.value;
  const ty = document.getElementById('toYear')?.value;
  const tm = document.getElementById('toMonth')?.value;
  if (!fy || !fm || !ty || !tm) return null;
  return { from: `${fy}-${fm}`, to: `${ty}-${tm}` };
}

function showPrev() {
  return document.getElementById('showPrev')?.checked || false;
}

async function fetchPrevRange(from, to) {
  const fy = parseInt(from.slice(0, 4)) - 1;
  const ty = parseInt(to.slice(0, 4)) - 1;
  return fetchRange(`${fy}${from.slice(4)}`, `${ty}${to.slice(4)}`);
}

// ─── Header Timestamp ───────────────────────────────────

function updateHeaderTimestamp() {
  const el = document.getElementById('header-update');
  if (!el) return;
  const now = new Date();
  const dateStr = now.toLocaleDateString('sv-SE');
  const timeStr = now.toLocaleTimeString('de-DE', { hour: '2-digit', minute: '2-digit' });
  el.textContent = `${dateStr} um ${timeStr} Uhr`;
}

// ─── App Info ───────────────────────────────────────────
console.info(
  '%c ⚡ Verbrauchsdaten Dashboard %c ESM v2.3.0 ',
  'color:#fff;background:#e94560;padding:4px 8px;border-radius:4px 0 0 4px;font-size:11px',
  'color:#1a1a2e;background:#a8dadc;padding:4px 8px;border-radius:0 4px 4px 0;font-size:11px'
);
