import React from 'react'
import { fmtNum } from '../utils/formatters.js'

const CARDS = [
  {
    key:   'total_validated_records',
    icon:  '📋',
    label: 'Validated planning records',
    color: '#1d4ed8',
  },
  {
    key:   'total_clusters',
    icon:  '📍',
    label: 'Site clusters identified',
    color: '#0369a1',
  },
  {
    key:   'high_confidence_clusters',
    icon:  '⭐',
    label: 'High-confidence clusters',
    color: '#16a34a',
  },
  {
    key:   'confirmed_data_centre_records',
    icon:  '🏢',
    label: 'Confirmed DC planning records',
    color: '#7c3aed',
  },
  {
    key:   'coordinate_ready_clusters',
    icon:  '🌐',
    label: 'Coordinate-ready clusters',
    color: '#0891b2',
  },
  {
    key:   'candidate_count',
    icon:  '🎯',
    label: 'Candidate sites scored',
    color: '#d97706',
  },
]

export default function KpiCards({ summary, candidateCount }) {
  const values = {
    ...summary,
    candidate_count: candidateCount ?? summary?.candidate_count ?? 0,
  }

  return (
    <div className="card-grid">
      {CARDS.map(({ key, icon, label, color }) => (
        <div className="kpi-card" key={key}>
          <div className="kpi-icon">{icon}</div>
          <div className="kpi-value" style={{ color }}>
            {fmtNum(values?.[key] ?? '—')}
          </div>
          <div className="kpi-label">{label}</div>
        </div>
      ))}
    </div>
  )
}
