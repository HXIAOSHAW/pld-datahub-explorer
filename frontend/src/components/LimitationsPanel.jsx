import React from 'react'

const LIMITATIONS = [
  'PLD is public planning data, not a data centre asset database. Planning records are not the same as operational facilities.',
  'Multiple planning records may refer to the same physical site — site-level deduplication is partial.',
  'PLD does not provide power capacity, grid connection status or substation headroom.',
  'PLD does not provide fibre availability or connectivity infrastructure data.',
  'PLD does not provide land availability, ownership or development readiness.',
  'A weak PLD signal around a candidate site may mean out-of-coverage, not weak feasibility.',
  'Cluster coordinates are centroids of planning application footprints — not precise site boundaries.',
  'Results need validation with power, fibre, real estate and geotechnical data before use in decisions.',
  'Query scope affects borough counts — high counts may reflect query breadth, not actual market density.',
  'This pipeline covers London boroughs explored to date; full national coverage is not yet built.',
]

export default function LimitationsPanel() {
  return (
    <div className="panel-box" style={{ borderLeft: '4px solid var(--amber)' }}>
      <h3 style={{ color: 'var(--amber)' }}>Important limitations and caveats</h3>
      <ul className="limitation-list">
        {LIMITATIONS.map((item) => (
          <li key={item}>{item}</li>
        ))}
      </ul>
    </div>
  )
}
