// main.js – App Entry Point (ESM)
// ==================================

import { state, MONTHS } from './state.js';
import { initTheme, toggleTheme } from './theme.js';
import { fetchDashboardData, fetchRange } from './api.js';
import { renderMonthView } from './month-view.js';
import { renderYearView } from './year-view.js';
import { drillDown } from './drill-view.js';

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
    for (let y = 2013; y <= curY; y++) {
      const o = document.createElement('option');
      o.value = y;
      o.textContent = y;
      sel.appendChild(o);
    }
  });

  // Monate befüllen
  ['fromMonth', 'toMonth'].forEach(id => {
    const sel = document.getElementById(id);
    for (let m = 1; m <= 12; m++) {
      const o = document.createElement('option');
      o.value = String(m).padStart(2, '0');
      o.textContent = MONTHS[m - 1];
      sel.appendChild(o);
    }
  });

  // Gespeicherte Werte wiederherstellen
  const savedFY = localStorage.getItem('vd-fromYear');
  const savedFM = localStorage.getItem('vd-fromMonth');
  const savedTY = localStorage.getItem('vd-toYear');
  const savedTM = localStorage.getItem('vd-toMonth');
  const savedPrev = localStorage.getItem('vd-showPrev');

  document.getElementById('fromYear').value = savedFY || curY;
  document.getElementById('fromMonth').value = savedFM || '01';
  document.getElementById('toYear').value = savedTY || curY;
  document.getElementById('toMonth').value = savedTM || String(now.getMonth() + 1).padStart(2, '0');
  document.getElementById('showPrev').checked = savedPrev === '1';

  // Event Listeners
  ['fromYear', 'fromMonth', 'toYear', 'toMonth'].forEach(id => {
    document.getElementById(id).addEventListener('change', loadRange);
  });
  document.getElementById('showPrev').addEventListener('change', loadRange);

  // Theme Toggle
  document.getElementById('themeBtn').addEventListener('click', () => {
    toggleTheme();
    if (state.rangeCache) renderMonthView(state.rangeCache, state.prevRangeCache);
  });
}

// ─── Tab Navigation ─────────────────────────────────────

function initTabs() {
  document.querySelectorAll('.tab-btn').forEach(btn => {
    btn.addEventListener('click', () => showTab(btn.dataset.tab));
  });
}

function showTab(tab) {
  state.currentTab = tab;
  document.getElementById('tab-monat').style.display = tab === 'monat' ? '' : 'none';
  document.getElementById('tab-jahr').style.display = tab === 'jahr' ? '' : 'none';
  document.getElementById('tab-drill').style.display = 'none';
  document.getElementById('rangeControls').style.display = tab === 'monat' ? '' : 'none';

  document.querySelectorAll('.tab-btn').forEach(btn => {
    btn.classList.toggle('active', btn.dataset.tab === tab);
  });

  localStorage.setItem('vd-tab', tab);

  if (tab === 'jahr') {
    if (state.dashboardData) {
      renderYearView();
    } else {
      // Falls Daten noch nicht da, warten und dann rendern
      loadDashboardData().then(() => renderYearView());
    }
  }
  if (tab === 'monat') loadRange();
}

// ─── Drill-Down ─────────────────────────────────────────

function initDrill() {
  // Delegate click auf Stats
  document.getElementById('stats').addEventListener('click', (e) => {
    const stat = e.target.closest('.stat[data-drill]');
    if (stat) drillDown(stat.dataset.drill);
  });

  // Zurück-Button
  document.getElementById('drillBack').addEventListener('click', () => showTab('monat'));
}

// ─── Load Range Data ────────────────────────────────────

async function loadRange() {
  const range = getRange();
  if (!range) return;

  // Korrektur: "Bis" darf nicht vor "Von" liegen
  if (range.to < range.from) {
    document.getElementById('toYear').value = document.getElementById('fromYear').value;
    document.getElementById('toMonth').value = document.getElementById('fromMonth').value;
  }

  const r = getRange();
  if (!r) return;

  // Einstellungen speichern
  localStorage.setItem('vd-fromYear', document.getElementById('fromYear').value);
  localStorage.setItem('vd-fromMonth', document.getElementById('fromMonth').value);
  localStorage.setItem('vd-toYear', document.getElementById('toYear').value);
  localStorage.setItem('vd-toMonth', document.getElementById('toMonth').value);
  localStorage.setItem('vd-showPrev', document.getElementById('showPrev').checked ? '1' : '0');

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
  } catch (err) {
    console.error('Range load failed:', err);
  }
}

function getRange() {
  const fy = document.getElementById('fromYear').value;
  const fm = document.getElementById('fromMonth').value;
  const ty = document.getElementById('toYear').value;
  const tm = document.getElementById('toMonth').value;
  if (!fy || !fm || !ty || !tm) return null;
  return { from: `${fy}-${fm}`, to: `${ty}-${tm}` };
}

function showPrev() {
  return document.getElementById('showPrev').checked;
}

async function fetchPrevRange(from, to) {
  const fy = parseInt(from.slice(0, 4)) - 1;
  const ty = parseInt(to.slice(0, 4)) - 1;
  return fetchRange(`${fy}${from.slice(4)}`, `${ty}${to.slice(4)}`);
}

// ─── App Info ───────────────────────────────────────────

console.info(
  '%c ⚡ Verbrauchsdaten Dashboard %c ESM v2.3.0 ',
  'color:#fff;background:#e94560;padding:4px 8px;border-radius:4px 0 0 4px;font-size:11px',
  'color:#1a1a2e;background:#a8dadc;padding:4px 8px;border-radius:0 4px 4px 0;font-size:11px'
);
