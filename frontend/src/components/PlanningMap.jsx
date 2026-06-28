import React, { useState, useMemo } from 'react'
import { MapContainer, TileLayer, CircleMarker, Popup, useMap } from 'react-leaflet'
import { LONDON_CENTER, DEFAULT_ZOOM, clusterMarkerOptions, clusterPopupHtml, candidateIcon } from '../utils/mapUtils.js'
import { fmtFloat } from '../utils/formatters.js'

// Candidate marker needs to use L directly, but react-leaflet Marker needs icon from leaflet
import { Marker } from 'react-leaflet'
import L from 'leaflet'

const CATEGORY_COLORS = {
  confirmed_data_centre:       '#3b82f6',
  likely_data_centre:          '#38bdf8',
  supporting_power_or_cooling: '#fbbf24',
  telecoms_or_fibre:           '#a78bfa',
  generic_industrial:          '#94a3b8',
}

function clusterCategory(cluster) {
  if (cluster.confirmed_data_centre_records > 0) return 'confirmed_data_centre'
  if (cluster.likely_data_centre_records > 0)    return 'likely_data_centre'
  if (cluster.supporting_power_or_cooling > 0)   return 'supporting_power_or_cooling'
  if (cluster.telecoms_or_fibre_records > 0)     return 'telecoms_or_fibre'
  return 'generic_industrial'
}

export default function PlanningMap({ clusters, scores, proximity, mode }) {
  const [filters, setFilters] = useState({
    confirmed_data_centre:       true,
    likely_data_centre:          true,
    supporting_power_or_cooling: true,
    telecoms_or_fibre:           true,
    generic_industrial:          true,
    high_confidence_only:        false,
    active_recent_only:          false,
  })

  const toggle = (key) =>
    setFilters((f) => ({ ...f, [key]: !f[key] }))

  const filtered = useMemo(() => {
    return clusters.filter((c) => {
      if (!c.has_valid_coordinates) return false
      const cat = clusterCategory(c)
      if (!filters[cat]) return false
      if (filters.high_confidence_only && c.cluster_confidence !== 'High') return false
      if (filters.active_recent_only && !c.active_or_recent_signal) return false
      return true
    })
  }, [clusters, filters])

  // Build candidate site markers from scores (anonymised only)
  const candidateMarkers = useMemo(() => {
    if (!scores || !proximity) return []
    // Get unique candidate IDs and their closest cluster coords
    const candidates = {}
    scores.forEach((s) => {
      candidates[s.anonymised_candidate_id] = {
        id:    s.anonymised_candidate_id,
        score: s.planning_intelligence_score,
        label: s.score_label,
        region: s.broad_region,
      }
    })

    // Try to infer candidate lat/lon from nearest cluster in proximity data
    const result = []
    Object.values(candidates).forEach((cand) => {
      const nearby = proximity
        .filter((p) => p.candidate_label === cand.id)
        .sort((a, b) => (a.distance_km || 99) - (b.distance_km || 99))
      if (nearby.length > 0) {
        const nearestCluster = clusters.find((c) => c.cluster_id === nearby[0].cluster_id)
        if (nearestCluster?.centroid_lat && nearestCluster?.centroid_lon) {
          // offset slightly so marker doesn't land on cluster
          const jitter = 0.008
          result.push({
            ...cand,
            lat: nearestCluster.centroid_lat + jitter,
            lon: nearestCluster.centroid_lon + jitter,
          })
        }
      }
    })
    return result
  }, [scores, proximity, clusters])

  return (
    <div>
      {/* Filter controls */}
      <div className="map-controls">
        <strong style={{ fontSize: 12, color: 'var(--text-muted)', marginRight: 4 }}>Show:</strong>
        {[
          ['confirmed_data_centre',       'Confirmed DC'],
          ['likely_data_centre',          'Likely DC'],
          ['supporting_power_or_cooling', 'Power / cooling'],
          ['telecoms_or_fibre',           'Telecoms / fibre'],
          ['generic_industrial',          'Industrial'],
          ['high_confidence_only',        'High confidence only'],
          ['active_recent_only',          'Active / recent only'],
        ].map(([key, label]) => (
          <label key={key}>
            <input
              type="checkbox"
              checked={filters[key]}
              onChange={() => toggle(key)}
            />
            {label}
          </label>
        ))}
      </div>

      {/* Map */}
      <div className="map-wrapper">
        <MapContainer
          center={LONDON_CENTER}
          zoom={DEFAULT_ZOOM}
          style={{ height: 520 }}
          scrollWheelZoom
        >
          <TileLayer
            attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
            url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
          />

          {filtered.map((cluster) => {
            const opts = clusterMarkerOptions(cluster)
            return (
              <CircleMarker
                key={cluster.cluster_id}
                center={[cluster.centroid_lat, cluster.centroid_lon]}
                radius={opts.radius}
                pathOptions={{
                  color:       opts.color,
                  fillColor:   opts.fillColor,
                  weight:      opts.weight,
                  opacity:     opts.opacity,
                  fillOpacity: opts.fillOpacity,
                }}
              >
                <Popup>
                  <div
                    dangerouslySetInnerHTML={{ __html: clusterPopupHtml(cluster) }}
                  />
                </Popup>
              </CircleMarker>
            )
          })}

          {candidateMarkers.map((cand) => {
            const icon = candidateIcon(cand.id, cand.score)
            return (
              <Marker
                key={cand.id}
                position={[cand.lat, cand.lon]}
                icon={icon}
              >
                <Popup>
                  <div style={{ fontFamily: 'system-ui, sans-serif', minWidth: 180 }}>
                    <strong style={{ fontSize: 13 }}>{cand.id}</strong><br />
                    {cand.region && <span style={{ fontSize: 11, color: '#64748b' }}>{cand.region}</span>}
                    <hr style={{ margin: '6px 0', borderColor: '#e2e8f0' }} />
                    <div style={{ fontSize: 12 }}>
                      <div><strong>Planning intelligence score:</strong> {cand.score}</div>
                      <div><strong>Label:</strong> {cand.label}</div>
                    </div>
                    <div style={{ marginTop: 6, fontSize: 10, color: '#94a3b8', fontStyle: 'italic' }}>
                      Approximate location — derived from nearest planning cluster.
                      {mode === 'sanitised' && ' Exact coordinates not shown in sanitised mode.'}
                    </div>
                  </div>
                </Popup>
              </Marker>
            )
          })}
        </MapContainer>
      </div>

      {/* Legend */}
      <div className="map-legend">
        {Object.entries(CATEGORY_COLORS).map(([cat, color]) => (
          <div className="legend-item" key={cat}>
            <span className="legend-dot" style={{ background: color }} />
            {cat.replace(/_/g, ' ')}
          </div>
        ))}
        <div className="legend-item">
          <span className="legend-dot" style={{ background: '#16a34a', borderRadius: '50%' }} />
          Candidate site (score)
        </div>
        <div style={{ fontSize: 11, color: 'var(--text-muted)', fontStyle: 'italic', marginLeft: 'auto', alignSelf: 'center' }}>
          {filtered.length} clusters shown · {candidateMarkers.length} candidate sites
        </div>
      </div>
    </div>
  )
}
