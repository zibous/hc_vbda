// utils.js – Shared DOM Helpers
// ===============================

import { fmt } from './state.js';

/**
 * Rendert Card-Summary Items in ein Element.
 * items: Array von [value, label] oder [heading] (single-element = heading)
 */
export function renderSummary(elementId, items) {
  const el = document.getElementById(elementId);
  if (!el) return;

  el.innerHTML = items.map(it => {
    if (it.length === 1) {
      return `<div class="cs-heading">${it[0]}</div>`;
    }
    return `<div class="cs-item"><div class="cs-val">${it[0]}</div><div class="cs-lbl">${it[1]}</div></div>`;
  }).join('');
}

/**
 * Berechnet Prozent-Differenz und gibt HTML-Snippet zurück.
 */
export function pctDiff(curr, prev, prevLabel) {
  if (!prev) return '';
  const diff = ((curr - prev) / prev * 100).toFixed(1);
  const cls = diff > 0 ? 'up' : 'down';
  const arrow = diff > 0 ? '▲' : '▼';
  return `<div class="diff ${cls}">${arrow} ${Math.abs(diff)}% ggü. ${prevLabel}</div>`;
}

/**
 * Formatiert einen Differenz-Wert mit Farbe.
 */
export function diffFmt(v, lbl) {
  const cls = v > 0.01 ? 'up' : (v < -0.01 ? 'down' : '');
  const prefix = v > 0 ? '+' : '';
  return [`<span class="${cls}">${prefix}${fmt(v, 2)}</span>`, lbl];
}
