import React from 'react'
import { fmtFloat, fmtNum, scoreLabel } from '../utils/formatters.js'

export default function CandidateCards({ scores, proximity, mode }) {
  if (!scores || scores.length === 0) {
    return (
      <div className="card" style={{ color: 'var(--text-muted)', fontSize: 13 }}>
        No candidate scores available. Run <code>make frontend-data</code> to generate data.
      </div>
    )
  }

  return (
    <div className="candidate-grid">
      {scores.map((s) => {
        const { label, color } = scoreLabel(s.planning_intelligence_score)

        const nearby = proximity
          ? proximity
              .filter((p) => p.candidate_label === s.anonymised_candidate_id)
              .sort((a, b) => (a.distance_km || 99) - (b.distance_km || 99))
              .slice(0, 5)
          : []

        return (
          <div className="candidate-card" key={s.anonymised_candidate_id}>
            <div className="candidate-card-header">
              <div>
                <div className="candidate-name">{s.anonymised_candidate_id}</div>
                <div className="candidate-region">
                  {s.broad_region || (mode === 'sanitised' ? 'Region not shown' : '—')}
                </div>
              </div>
              <div
                className="score-pill"
                style={{ background: color }}
                title={s.score_label}
              >
                {s.planning_intelligence_score}
              </div>
            </div>

            <div className="candidate-stats">
              <div className="stat-item">
                <div className="stat-label">Score label</div>
                <div className="stat-value" style={{ color }}>{s.score_label || label}</div>
              </div>
              <div className="stat-item">
                <div className="stat-label">Nearest confirmed DC</div>
                <div className="stat-value">
                  {s.nearest_confirmed_dc_distance_km != null
                    ? `${fmtFloat(s.nearest_confirmed_dc_distance_km)} km`
                    : '—'}
                </div>
              </div>
              <div className="stat-item">
                <div className="stat-label">Confirmed DC clusters ≤1km</div>
                <div className="stat-value">{fmtNum(s.confirmed_dc_clusters_within_1km)}</div>
              </div>
              <div className="stat-item">
                <div className="stat-label">Confirmed DC clusters ≤3km</div>
                <div className="stat-value">{fmtNum(s.confirmed_dc_clusters_within_3km)}</div>
              </div>
              <div className="stat-item">
                <div className="stat-label">Confirmed DC clusters ≤5km</div>
                <div className="stat-value">{fmtNum(s.confirmed_dc_clusters_within_5km)}</div>
              </div>
              <div className="stat-item">
                <div className="stat-label">Planning records ≤3km</div>
                <div className="stat-value">{fmtNum(s.total_planning_signal_records_within_3km)}</div>
              </div>
              <div className="stat-item">
                <div className="stat-label">Active clusters ≤5km</div>
                <div className="stat-value">{fmtNum(s.active_or_recent_clusters_within_5km)}</div>
              </div>
              <div className="stat-item">
                <div className="stat-label">PLD coverage</div>
                <div className="stat-value" style={{ fontSize: 11 }}>
                  {s.pld_coverage_status?.replace(/_/g, ' ') || '—'}
                </div>
              </div>
            </div>

            {s.pld_coverage_warning && (
              <div className="coverage-warning">⚠ {s.pld_coverage_warning}</div>
            )}

            {nearby.length > 0 && (
              <div>
                <div style={{ fontSize: 11, fontWeight: 600, color: 'var(--text-muted)', marginBottom: 4 }}>
                  Nearest planning clusters
                </div>
                {nearby.map((p) => (
                  <div
                    key={p.cluster_id}
                    style={{
                      fontSize: 11,
                      display: 'flex',
                      justifyContent: 'space-between',
                      padding: '2px 0',
                      borderBottom: '1px solid var(--border)',
                    }}
                  >
                    <span style={{ maxWidth: '70%', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                      {p.cluster_name}
                    </span>
                    <span style={{ color: 'var(--text-muted)', flexShrink: 0, marginLeft: 8 }}>
                      {fmtFloat(p.distance_km)} km · {p.cluster_confidence}
                    </span>
                  </div>
                ))}
              </div>
            )}

            <div className="interpretation">{s.summary_interpretation}</div>
          </div>
        )
      })}
    </div>
  )
}
