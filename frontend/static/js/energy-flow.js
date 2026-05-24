// energy-flow.js – Energiefluss & Netzbilanz (HA-Style)
// =======================================================

import { state, fmt } from './state.js';

/**
 * Rendert das Energiefluss-Diagramm und die Netzbilanz.
 */
export function renderEnergyFlow(s) {
  const bezug = s.Strombezug || 0;
  const einsp = s.Einspeisung || 0;
  const pv = s.Photovoltaik || 0;
  const netto = bezug - einsp;
  const nettoAbs = Math.abs(netto);
  const total = bezug + einsp;
  const bezugRatio = total > 0 ? bezug / total : 0.5;
  const einspRatio = total > 0 ? einsp / total : 0.5;

  // Bilanz-Label
  const bilanzLabel = netto > 0 ? 'Netto vom Netz bezogen' : 'Netto ins Netz eingespeist';
  const bilanzColor = netto > 0 ? '#3498db' : '#9b59b6';
  const bilanzSign = netto > 0 ? '+' : '-';

  const bgStroke = state.darkMode ? '#2c2c2e' : '#e0e0e0';

  document.getElementById('energyFlow').innerHTML = `
    <div class="ef-card"><h3>Energieverteilung</h3>
      <div class="ef-diagram">
        <div class="ef-node">
          <div class="ef-icon">⚡</div>
          <div class="ef-val" style="color:#9b59b6">← ${fmt(einsp, 1)}</div>
          <div class="ef-val" style="color:#3498db">→ ${fmt(bezug, 1)}</div>
        </div>
        <div class="ef-mid">
          <div class="ef-mid-row"><span>Einspeisung</span><span>Bezug</span></div>
          <div class="ef-line"></div>
        </div>
        <div class="ef-node home-node">
          <div class="ef-icon">🏠</div>
          <div class="ef-val">${fmt(netto, 1)}</div>
        </div>
      </div>
      <div class="ef-labels"><span>Netz</span><span>Home</span></div>
    </div>
    <div class="ef-card"><h3>Netzenergiebilanz</h3>
      <div class="bilanz-wrap">
        <div class="bilanz-calc">
          <span style="color:#3498db">${fmt(bezug, 2)} kWh</span>
          <span style="color:var(--text2)"> − </span>
          <span style="color:#9b59b6">${fmt(einsp, 2)} kWh</span>
          <span style="color:var(--text2)"> = </span>
          <span style="color:${bilanzColor};font-weight:700">${bilanzSign}${fmt(nettoAbs, 2)} kWh</span>
        </div>
        <div class="bilanz-bar">
          <div class="bilanz-segment bilanz-einsp" style="width:${einspRatio * 100}%">
            <span class="bilanz-seg-label">${einspRatio > 0.15 ? fmt(einsp, 0) : ''}</span>
          </div>
          <div class="bilanz-divider"></div>
          <div class="bilanz-segment bilanz-bezug" style="width:${bezugRatio * 100}%">
            <span class="bilanz-seg-label">${bezugRatio > 0.15 ? fmt(bezug, 0) : ''}</span>
          </div>
        </div>
        <div class="bilanz-labels">
          <span style="color:#9b59b6">← Einspeisung</span>
          <span style="color:#3498db">Bezug →</span>
        </div>
        <div class="bilanz-result">
          <span class="bilanz-result-val" style="color:${bilanzColor}">${fmt(nettoAbs, 1)} kWh</span>
          <span class="bilanz-result-lbl">${bilanzLabel}</span>
        </div>
      </div>
    </div>`;
}
