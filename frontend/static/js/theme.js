// theme.js – Theme & Background Color Management
// =================================================

import { state } from './state.js';

export function initTheme() {
  applyTheme();
  setupBgPicker();
}

export function applyTheme() {
  document.documentElement.classList.remove('light-early');
  document.documentElement.setAttribute('data-theme', state.darkMode ? 'dark' : 'light');
  document.body.classList.toggle('light', !state.darkMode);
  document.getElementById('themeBtn').textContent = state.darkMode ? '🌙' : '☀️';
  localStorage.setItem('vd-theme', state.darkMode ? 'dark' : 'light');
  applyBgColor();
}

export function toggleTheme() {
  state.darkMode = !state.darkMode;
  applyTheme();
}

/** Gibt aktuelle Theme-Farben für Chart.js zurück */
export function chartColors() {
  return {
    text: state.darkMode ? '#eee' : '#1a1a2e',
    axis: state.darkMode ? '#aaa' : '#555',
    grid: state.darkMode ? '#333' : '#ddd',
    trend: state.darkMode ? '#fff' : '#333',
  };
}

// --- Background Color ---

function hexToRgb(hex) {
  return [parseInt(hex.slice(1, 3), 16), parseInt(hex.slice(3, 5), 16), parseInt(hex.slice(5, 7), 16)];
}

function applyBgVars(hex) {
  const [r, g, b] = hexToRgb(hex);
  const luminance = (r * 299 + g * 587 + b * 114) / 1000;
  const light = luminance > 128;
  const f = light ? -1 : 1;
  // Bei sehr dunklen Hintergründen stärker aufhellen für besseren Kontrast
  const boost = luminance < 30 ? 1.5 : 1;
  const adj = (v, a) => Math.max(0, Math.min(255, v + Math.round(a * f * boost)));
  const rgb2 = (a) => `rgb(${adj(r, a)},${adj(g, a)},${adj(b, a)})`;
  const d = document.documentElement.style;
  d.setProperty('--bg', hex);
  // d.setProperty('--bg2', rgb2(22));
  // d.setProperty('--bg3', rgb2(40));
  d.setProperty('--border', rgb2(55));
}

function applyBgColor() {
  const saved = localStorage.getItem('vd-bg');
  const picker = document.getElementById('bgPicker');
  if (saved) {
    applyBgVars(saved);
    if (picker) picker.value = saved;
  } else {
    const d = document.documentElement.style;
    d.removeProperty('--bg');
    d.removeProperty('--bg2');
    d.removeProperty('--bg3');
    d.removeProperty('--border');
    if (picker) picker.value = state.darkMode ? '#1a1a2e' : '#f0f2f5';
  }
}

function setupBgPicker() {
  const picker = document.getElementById('bgPicker');
  const btn = document.getElementById('bgPickerBtn');
  const reset = document.getElementById('bgReset');

  btn?.addEventListener('click', () => picker?.click());

  picker?.addEventListener('input', (e) => {
    localStorage.setItem('vd-bg', e.target.value);
    applyBgVars(e.target.value);
  });

  reset?.addEventListener('click', () => {
    localStorage.removeItem('vd-bg');
    const d = document.documentElement.style;
    d.removeProperty('--bg');
    d.removeProperty('--bg2');
    d.removeProperty('--bg3');
    d.removeProperty('--border');
    if (picker) picker.value = state.darkMode ? '#1a1a2e' : '#f0f2f5';
  });
}
