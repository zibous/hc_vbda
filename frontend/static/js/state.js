// state.js – Zentraler App-State
// ================================

export const MONTHS = ['Jan', 'Feb', 'Mär', 'Apr', 'Mai', 'Jun', 'Jul', 'Aug', 'Sep', 'Okt', 'Nov', 'Dez'];

export const TYPES = [
  { key: 'Strombezug', label: 'Strombezug', unit: 'kWh', color: '#e94560', dec: 0 },
  { key: 'Photovoltaik', label: 'PV-Erzeugung', unit: 'kWh', color: '#f4d03f', dec: 0 },
  { key: 'Einspeisung', label: 'Einspeisung', unit: 'kWh', color: '#2ecc71', dec: 0 },
  { key: 'Gas', label: 'Gas', unit: 'm³', color: '#e67e22', dec: 1 },
  { key: 'Wasser', label: 'Wasser ges.', unit: 'm³', color: '#3498db', dec: 1 },
  { key: 'Warmwasser', label: 'Warmwasser', unit: 'm³', color: '#e74c3c', dec: 1 },
  { key: 'Kaltwasser', label: 'Kaltwasser', unit: 'm³', color: '#2980b9', dec: 1, calc: true },
];

export const state = {
  darkMode: localStorage.getItem('vd-theme') !== 'light',
  rangeCache: null,
  prevRangeCache: null,
  dashboardData: null,
  currentTab: 'monat',
};

export function calcKalt(m) {
  return Math.max(0, (m.Wasser || 0) - (m.Warmwasser || 0));
}

export function fmt(v, d = 0) {
  return (v || 0).toLocaleString('de-DE', { minimumFractionDigits: d, maximumFractionDigits: d });
}

export function mlbl(m) {
  return MONTHS[(m.monat || 1) - 1] + ' ' + (m.jahr || '');
}
