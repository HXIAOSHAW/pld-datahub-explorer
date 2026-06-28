import React from 'react'
import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer, Cell,
} from 'recharts'
import { scoreLabel } from '../utils/formatters.js'

const COMPONENTS = [
  { key: 'nearest_dc_score',       label: 'Nearest DC',      color: '#1d4ed8', max: 25 },
  { key: 'dc_density_1km_score',   label: 'DC density 1km',  color: '#2563eb', max: 20 },
  { key: 'dc_density_3km_score',   label: 'DC density 3km',  color: '#3b82f6', max: 20 },
  { key: 'dc_density_5km_score',   label: 'DC density 5km',  color: '#60a5fa', max: 10 },
  { key: 'power_cooling_score',    label: 'Power / cooling', color: '#d97706', max: 15 },
  { key: 'telecoms_fibre_score',   label: 'Telecoms / fibre',color: '#7c3aed', max: 10 },
  { key: 'active_recent_score',    label: 'Active / recent', color: '#16a34a', max: 15 },
  { key: 'industrial_utility_score', label: 'Industrial',    color: '#64748b', max: 5  },
]

function CandidateChart({ candidate }) {
  const data = COMPONENTS.map(({ key, label, max }) => ({
    name:   label,
    score:  candidate[key] || 0,
    max,
  }))

  const { label: scoreL, color } = scoreLabel(candidate.planning_intelligence_score)

  return (
    <div className="card">
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: 12 }}>
        <div>
          <div style={{ fontWeight: 700, fontSize: 15 }}>{candidate.anonymised_candidate_id}</div>
          <div style={{ fontSize: 12, color: 'var(--text-muted)' }}>
            {candidate.broad_region || 'Region not shown'}
          </div>
        </div>
        <div
          style={{
            background: color,
            color: 'white',
            borderRadius: '50%',
            width: 44,
            height: 44,
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            fontWeight: 800,
            fontSize: 16,
            flexShrink: 0,
          }}
          title={scoreL}
        >
          {candidate.planning_intelligence_score}
        </div>
      </div>

      <ResponsiveContainer width="100%" height={220}>
        <BarChart data={data} layout="vertical" margin={{ left: 0, right: 16, top: 0, bottom: 0 }}>
          <CartesianGrid strokeDasharray="3 3" horizontal={false} stroke="#f1f5f9" />
          <XAxis type="number" domain={[0, 'dataMax']} tick={{ fontSize: 10 }} />
          <YAxis
            type="category"
            dataKey="name"
            width={110}
            tick={{ fontSize: 10, fill: '#64748b' }}
          />
          <Tooltip
            formatter={(val, name, { payload }) =>
              [`${val} / ${payload.max}`, 'Score']
            }
            contentStyle={{ fontSize: 12 }}
          />
          <Bar dataKey="score" name="Score" radius={[0, 3, 3, 0]}>
            {data.map((entry, i) => (
              <Cell key={i} fill={COMPONENTS[i].color} />
            ))}
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </div>
  )
}

export default function ScoreBreakdown({ scores }) {
  if (!scores || scores.length === 0) {
    return (
      <div className="card" style={{ color: 'var(--text-muted)', fontSize: 13 }}>
        No score data available.
      </div>
    )
  }

  return (
    <div className="score-breakdown-grid">
      {scores.map((s) => (
        <CandidateChart key={s.anonymised_candidate_id} candidate={s} />
      ))}
    </div>
  )
}
