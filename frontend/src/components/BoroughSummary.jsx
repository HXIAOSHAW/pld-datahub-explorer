import React, { useState } from 'react'
import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer,
} from 'recharts'

export default function BoroughSummary({ borough }) {
  const [topN, setTopN] = useState(20)

  if (!borough || borough.length === 0) {
    return (
      <div className="card" style={{ color: 'var(--text-muted)', fontSize: 13 }}>
        No borough data available.
      </div>
    )
  }

  const sorted = [...borough]
    .map((b) => {
      const categorised =
        (b.confirmed_data_centre_count || 0) +
        (b.likely_data_centre_count    || 0) +
        (b.supporting_power_or_cooling || 0) +
        (b.telecoms_or_fibre_count     || 0)
      return {
        ...b,
        other_records: Math.max(0, (b.unique_records || 0) - categorised),
      }
    })
    .sort((a, b) => b.unique_records - a.unique_records)
  const data = sorted.slice(0, topN)

  return (
    <div>
      <div style={{ display: 'flex', justifyContent: 'flex-end', marginBottom: 8, gap: 8 }}>
        {[10, 20, 33].map((n) => (
          <button
            key={n}
            onClick={() => setTopN(n)}
            style={{
              padding: '4px 12px',
              borderRadius: 6,
              border: '1px solid var(--border-dark)',
              background: topN === n ? 'var(--blue)' : 'white',
              color: topN === n ? 'white' : 'var(--text)',
              fontSize: 12,
              cursor: 'pointer',
            }}
          >
            Top {n}
          </button>
        ))}
      </div>

      <div className="borough-chart-wrap">
        <ResponsiveContainer width="100%" height={Math.max(320, data.length * 26)}>
          <BarChart
            data={data}
            layout="vertical"
            margin={{ left: 16, right: 24, top: 8, bottom: 8 }}
          >
            <CartesianGrid strokeDasharray="3 3" horizontal={false} stroke="#f1f5f9" />
            <XAxis type="number" tick={{ fontSize: 10 }} />
            <YAxis
              type="category"
              dataKey="borough"
              width={130}
              tick={{ fontSize: 10, fill: '#64748b' }}
            />
            <Tooltip contentStyle={{ fontSize: 12 }} />
            <Legend
              iconSize={10}
              wrapperStyle={{ fontSize: 11 }}
            />
            <Bar dataKey="confirmed_data_centre_count" name="Confirmed DC"        fill="#1d4ed8" stackId="a" />
            <Bar dataKey="likely_data_centre_count"    name="Likely DC"           fill="#38bdf8" stackId="a" />
            <Bar dataKey="supporting_power_or_cooling" name="Power / cooling"     fill="#fbbf24" stackId="a" />
            <Bar dataKey="telecoms_or_fibre_count"     name="Telecoms / fibre"    fill="#a78bfa" stackId="a" />
            <Bar
              dataKey="other_records"
              name="Other / unclear"
              fill="#e2e8f0"
              stackId="a"
              radius={[0, 3, 3, 0]}
            />
          </BarChart>
        </ResponsiveContainer>

        <p className="borough-note">
          Borough counts are based on explored PLD records and query scope. They are not a
          complete London market sizing dataset. High counts reflect both genuine activity and
          query coverage breadth.
        </p>
      </div>
    </div>
  )
}
