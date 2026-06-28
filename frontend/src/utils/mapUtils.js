/**
 * mapUtils.js
 * Leaflet marker helpers and map configuration.
 */

import L from 'leaflet'

export const LONDON_CENTER = [51.509, -0.118]
export const DEFAULT_ZOOM  = 10

/**
 * Returns a CircleMarker options object for a given cluster.
 */
export function clusterMarkerOptions(cluster, highlight = false) {
  const confirmed = cluster.confirmed_data_centre_records || 0
  const likely    = cluster.likely_data_centre_records    || 0
  const power     = cluster.supporting_power_or_cooling    || 0
  const telecoms  = cluster.telecoms_or_fibre_records      || 0

  let color, fillColor, radius

  if (confirmed > 0) {
    color     = '#1d4ed8'
    fillColor = '#3b82f6'
    radius    = Math.min(6 + confirmed * 1.2, 20)
  } else if (likely > 0) {
    color     = '#0369a1'
    fillColor = '#38bdf8'
    radius    = Math.min(5 + likely, 15)
  } else if (power > 0) {
    color     = '#b45309'
    fillColor = '#fbbf24'
    radius    = 7
  } else if (telecoms > 0) {
    color     = '#6d28d9'
    fillColor = '#a78bfa'
    radius    = 7
  } else {
    color     = '#475569'
    fillColor = '#94a3b8'
    radius    = 5
  }

  return {
    radius:      highlight ? radius + 3 : radius,
    color,
    fillColor,
    weight:      highlight ? 3 : 1.5,
    opacity:     1,
    fillOpacity: highlight ? 0.95 : 0.75,
  }
}

/**
 * Builds the popup HTML for a cluster.
 */
export function clusterPopupHtml(cluster) {
  const conf   = cluster.cluster_confidence || '—'
  const dc     = cluster.confirmed_data_centre_records || 0
  const likely = cluster.likely_data_centre_records    || 0
  const power  = cluster.supporting_power_or_cooling   || 0
  const total  = cluster.record_count                  || 0
  const date   = cluster.latest_decision_date           || '—'
  const active = cluster.active_or_recent_signal ? '✓ Active / recent' : 'Older records'

  return `
    <div style="font-family: system-ui, sans-serif; min-width: 200px;">
      <strong style="font-size:13px;">${cluster.cluster_name || cluster.cluster_id}</strong><br/>
      <span style="color:#64748b; font-size:11px;">${cluster.borough || ''}</span>
      <hr style="margin:6px 0; border-color:#e2e8f0;"/>
      <table style="font-size:12px; border-collapse:collapse; width:100%;">
        <tr><td style="color:#64748b;padding:1px 4px 1px 0">Planning cluster</td><td>${cluster.cluster_id}</td></tr>
        <tr><td style="color:#64748b;padding:1px 4px 1px 0">Confidence</td><td>${conf}</td></tr>
        <tr><td style="color:#64748b;padding:1px 4px 1px 0">Planning records</td><td>${total}</td></tr>
        <tr><td style="color:#64748b;padding:1px 4px 1px 0">Confirmed DC records</td><td>${dc}</td></tr>
        <tr><td style="color:#64748b;padding:1px 4px 1px 0">Likely DC records</td><td>${likely}</td></tr>
        <tr><td style="color:#64748b;padding:1px 4px 1px 0">Power/cooling records</td><td>${power}</td></tr>
        <tr><td style="color:#64748b;padding:1px 4px 1px 0">Latest decision</td><td>${date}</td></tr>
        <tr><td style="color:#64748b;padding:1px 4px 1px 0">Activity</td><td>${active}</td></tr>
      </table>
      <div style="margin-top:6px; font-size:10px; color:#94a3b8; font-style:italic;">
        Based on public PLD planning records — not confirmed operational status
      </div>
    </div>
  `
}

/**
 * Creates a candidate site marker icon (star-shaped DivIcon).
 */
export function candidateIcon(label, score) {
  const hue = score >= 80 ? '#16a34a' : score >= 60 ? '#d97706' : '#dc2626'
  return L.divIcon({
    className: '',
    html: `<div style="
      background:${hue};
      color:white;
      border:2px solid white;
      border-radius:50%;
      width:28px; height:28px;
      display:flex; align-items:center; justify-content:center;
      font-size:10px; font-weight:700;
      box-shadow:0 2px 6px rgba(0,0,0,0.4);
      ">${score}</div>`,
    iconSize: [28, 28],
    iconAnchor: [14, 14],
  })
}
