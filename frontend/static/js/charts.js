// charts.js – Chart.js Wrapper (Apple Health Style)
// ===================================================
import { chartColors } from './theme.js';

const charts = {};

/**
 * Erzeugt einen vertikalen Gradient (Apple Health Style).
 * Oben kräftig, unten leicht transparent.
 */
function createGradient(ctx, chartArea, color) {
  if (!chartArea) return color;
  const gradient = ctx.createLinearGradient(0, chartArea.top, 0, chartArea.bottom);
  gradient.addColorStop(0, color);
  // Unten: gleiche Farbe mit 55% Opacity
  const r = parseInt(color.slice(1, 3), 16);
  const g = parseInt(color.slice(3, 5), 16);
  const b = parseInt(color.slice(5, 7), 16);
  gradient.addColorStop(1, `rgba(${r},${g},${b},0.55)`);
  return gradient;
}

/**
 * Prüft ob ein Farbwert ein Hex-Wert ist (für Gradient-Erzeugung).
 */
function isHexColor(c) {
  return typeof c === 'string' && /^#[0-9a-fA-F]{6}$/.test(c);
}

export function destroyChart(id) {
  if (charts[id]) {
    charts[id].destroy();
    delete charts[id];
  }
}

/**
 * Erstellt einen Bar-Chart im Apple Health Style:
 * - Abgerundete Balken (borderRadius)
 * - Saubere Proportionen
 * - Minimale Grid-Lines
 * - Flexible Einheiten via opts.unit (Fallback: 'kWh') oder ds.unit
 */
export function makeChart(id, labels, datasets, opts = {}) {
  destroyChart(id);
  const canvas = document.getElementById(id);
  if (!canvas) return null;

  const c = chartColors();
  const n = labels.length;
  const defaultUnit = opts.unit !== undefined ? opts.unit : 'kWh';

  // Apple Health: breite Balken bei wenigen Datenpunkten
  const catPct = n <= 4 ? 0.6 : n <= 8 ? 0.75 : 0.85;
  const barPct = n <= 4 ? 0.85 : 0.9;
  const maxThick = n <= 4 ? 80 : n <= 8 ? 60 : 50;

  datasets.forEach((ds) => {
    if (ds.type !== 'line') {
      ds.categoryPercentage = ds.categoryPercentage || catPct;
      ds.barPercentage = ds.barPercentage || barPct;
      ds.maxBarThickness = ds.maxBarThickness || maxThick;

      // Apple Health Style: nur oben abgerundet, nur beim obersten Segment im Stack
      if (opts.stacked) {
        // Bei stacked: nur das letzte Bar-Dataset im gleichen Stack bekommt Rundung
        const stack = ds.stack || '_default';
        const sameStack = datasets.filter(d => d.type !== 'line' && (d.stack || '_default') === stack);
        const isTop = sameStack[sameStack.length - 1] === ds;
        ds.borderRadius = isTop ? { topLeft: 8, topRight: 8, bottomLeft: 0, bottomRight: 0 } : 0;
        ds.borderSkipped = 'bottom';
      } else {
        ds.borderRadius = ds.borderRadius ?? { topLeft: 8, topRight: 8, bottomLeft: 0, bottomRight: 0 };
        ds.borderSkipped = 'bottom';
      }
    }
  });

  charts[id] = new Chart(canvas, {
    type: 'bar',
    data: { labels, datasets },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      animation: { duration: 600, easing: 'easeOutQuart' },
      interaction: {
        mode: 'index',
        intersect: false,
      },
      plugins: {
        legend: {
          labels: {
            color: c.text,
            usePointStyle: true,
            pointStyle: 'circle',
            boxWidth: 8,
            padding: 12,
            font: { size: 11 },
          },
        },
        tooltip: {
          backgroundColor: 'rgba(0,0,0,.85)',
          titleFont: { size: 12 },
          bodyFont: { size: 11 },
          cornerRadius: 8,
          padding: 10,
          callbacks: {
            label(ctx) {
              const val = ctx.parsed.y ?? 0;
              const unit = ctx.dataset.unit ?? defaultUnit;
              const suffix = unit ? ` ${unit}` : '';
              return `${ctx.dataset.label}: ${val.toLocaleString('de-DE')}${suffix}`;
            },
          },
        },
      },
      scales: {
        x: {
          stacked: !!opts.stacked,
          ticks: { color: c.axis, font: { size: 10 } },
          grid: { display: false },
        },
        y: {
          stacked: !!opts.stacked,
          ticks: { color: c.axis, font: { size: 10 } },
          grid: { color: c.grid, lineWidth: 0.5 },
        },
      },
    },
    plugins: [{
      // Plugin: Gradient nach erstem Render anwenden
      afterLayout(chart) {
        const { ctx, chartArea } = chart;
        if (!chartArea) return;
        chart.data.datasets.forEach(ds => {
          if (ds.type === 'line') return;
          // Original-Farbe beim ersten Mal speichern
          if (!ds._originalColor && isHexColor(ds.backgroundColor)) {
            ds._originalColor = ds.backgroundColor;
          }
          if (ds._originalColor) {
            ds.backgroundColor = createGradient(ctx, chartArea, ds._originalColor);
          }
        });
      },
    }],
  });

  return charts[id];
}

/**
 * Erstellt einen Doughnut-Chart.
 */
export function makeDoughnut(id, labels, data, colors, opts = {}) {
  destroyChart(id);
  const canvas = document.getElementById(id);
  if (!canvas) return null;

  const c = chartColors();
  const unit = opts.unit ?? '';

  charts[id] = new Chart(canvas, {
    type: 'doughnut',
    data: {
      labels,
      datasets: [{
        data,
        backgroundColor: colors,
        borderColor: c.grid,
        borderWidth: 1,
        borderRadius: 6,
        spacing: 2,
      }],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      cutout: '55%',
      plugins: {
        legend: {
          position: 'bottom',
          labels: {
            color: c.text,
            usePointStyle: true,
            pointStyle: 'circle',
            boxWidth: 8,
            padding: 12,
            font: { size: 11 },
          },
        },
        tooltip: {
          backgroundColor: 'rgba(0,0,0,.8)',
          cornerRadius: 8,
          callbacks: {
            label(ctx) {
              const v = ctx.raw || 0;
              const total = ctx.dataset.data.reduce((a, b) => a + b, 0);
              const pct = total > 0 ? (v / total * 100).toFixed(1) : 0;
              const suffix = unit ? ` ${unit}` : '';
              return `${ctx.label}: ${v.toLocaleString('de-DE', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}${suffix} (${pct}%)`;
            },
          },
        },
      },
    },
  });

  return charts[id];
}

/**
 * Erstellt einen Line-Chart (für Preisentwicklung etc.)
 */
export function makeLineChart(id, labels, datasets, opts = {}) {
  destroyChart(id);
  const canvas = document.getElementById(id);
  if (!canvas) return null;

  const c = chartColors();

  charts[id] = new Chart(canvas, {
    type: 'line',
    data: { labels, datasets },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      interaction: { mode: 'index', intersect: false },
      plugins: {
        legend: {
          labels: {
            color: c.text,
            usePointStyle: true,
            pointStyle: 'circle',
            boxWidth: 8,
            padding: 12,
            font: { size: 11 },
          },
        },
        tooltip: {
          backgroundColor: 'rgba(0,0,0,.8)',
          cornerRadius: 8,
          callbacks: {
            label(ctx) {
              const val = ctx.parsed.y ?? 0;
              const unit = ctx.dataset.unit ?? opts.unit ?? '';
              const suffix = unit ? ` ${unit}` : '';
              return `${ctx.dataset.label}: ${val.toLocaleString('de-DE')}${suffix}`;
            },
          },
        },
      },
      scales: {
        x: {
          grid: { display: false },
          ticks: { color: c.axis, font: { size: 10 } },
        },
        y: {
          position: 'left',
          title: opts.yTitle ? { display: true, text: opts.yTitle, color: c.axis } : undefined,
          grid: { color: c.grid, lineWidth: 0.5 },
          ticks: { color: c.axis, font: { size: 10 } },
        },
        ...(opts.y1Title ? {
          y1: {
            position: 'right',
            title: { display: true, text: opts.y1Title, color: c.axis },
            grid: { display: false },
            ticks: { color: c.axis, font: { size: 10 } },
          },
        } : {}),
      },
    },
  });

  return charts[id];
}

export function getChart(id) {
  return charts[id] || null;
}
