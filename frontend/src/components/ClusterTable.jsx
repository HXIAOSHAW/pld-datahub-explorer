import React, { useState, useMemo } from 'react'
import { fmtDate, fmtNum } from '../utils/formatters.js'

const PAGE_SIZE = 25

export default function ClusterTable({ clusters }) {
  const [search, setSearch]   = useState('')
  const [catFilter, setCat]   = useState('all')
  const [confFilter, setConf] = useState('all')
  const [page, setPage]       = useState(0)

  const categories = useMemo(() => {
    const cats = new Set()
    clusters.forEach((c) => {
      if (c.confirmed_data_centre_records > 0)  cats.add('confirmed_data_centre')
      if (c.likely_data_centre_records > 0)     cats.add('likely_data_centre')
      if (c.supporting_power_or_cooling > 0)    cats.add('power_cooling')
      if (c.telecoms_or_fibre_records > 0)      cats.add('telecoms_fibre')
    })
    return [...cats].sort()
  }, [clusters])

  const filtered = useMemo(() => {
    const q = search.toLowerCase()
    return clusters.filter((c) => {
      if (q && !(
        c.cluster_name?.toLowerCase().includes(q) ||
        c.borough?.toLowerCase().includes(q) ||
        c.cluster_id?.toLowerCase().includes(q)
      )) return false
      if (confFilter !== 'all' && c.cluster_confidence !== confFilter) return false
      if (catFilter === 'confirmed_data_centre' && !(c.confirmed_data_centre_records > 0)) return false
      if (catFilter === 'likely_data_centre'    && !(c.likely_data_centre_records > 0))    return false
      if (catFilter === 'power_cooling'         && !(c.supporting_power_or_cooling > 0))   return false
      if (catFilter === 'telecoms_fibre'        && !(c.telecoms_or_fibre_records > 0))     return false
      return true
    })
  }, [clusters, search, catFilter, confFilter])

  const pages = Math.ceil(filtered.length / PAGE_SIZE)
  const visible = filtered.slice(page * PAGE_SIZE, (page + 1) * PAGE_SIZE)

  const handleSearch = (e) => { setSearch(e.target.value); setPage(0) }
  const handleCat    = (e) => { setCat(e.target.value);    setPage(0) }
  const handleConf   = (e) => { setConf(e.target.value);   setPage(0) }

  return (
    <div>
      <div className="table-controls">
        <input
          className="table-search"
          type="text"
          placeholder="Search by cluster name, borough or ID…"
          value={search}
          onChange={handleSearch}
        />
        <select className="table-select" value={catFilter} onChange={handleCat}>
          <option value="all">All categories</option>
          <option value="confirmed_data_centre">Confirmed DC</option>
          <option value="likely_data_centre">Likely DC</option>
          <option value="power_cooling">Power / cooling</option>
          <option value="telecoms_fibre">Telecoms / fibre</option>
        </select>
        <select className="table-select" value={confFilter} onChange={handleConf}>
          <option value="all">All confidence</option>
          <option value="High">High</option>
          <option value="Medium">Medium</option>
          <option value="Low">Low</option>
        </select>
      </div>

      <div className="data-table-wrap">
        <table className="data-table">
          <thead>
            <tr>
              <th>Cluster name</th>
              <th>Borough</th>
              <th>Confidence</th>
              <th>Records</th>
              <th>Conf. DC</th>
              <th>Likely DC</th>
              <th>Power</th>
              <th>Latest decision</th>
              <th>Active</th>
              <th>Coords</th>
            </tr>
          </thead>
          <tbody>
            {visible.map((c) => (
              <tr key={c.cluster_id}>
                <td style={{ maxWidth: 220, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                  <span title={c.cluster_name}>{c.cluster_name || c.cluster_id}</span>
                </td>
                <td style={{ whiteSpace: 'nowrap' }}>{c.borough}</td>
                <td>
                  <span className={`conf-badge conf-${c.cluster_confidence}`}>
                    {c.cluster_confidence}
                  </span>
                </td>
                <td style={{ textAlign: 'right' }}>{fmtNum(c.record_count)}</td>
                <td style={{ textAlign: 'right' }}>{fmtNum(c.confirmed_data_centre_records)}</td>
                <td style={{ textAlign: 'right' }}>{fmtNum(c.likely_data_centre_records)}</td>
                <td style={{ textAlign: 'right' }}>{fmtNum(c.supporting_power_or_cooling)}</td>
                <td style={{ whiteSpace: 'nowrap', color: 'var(--text-muted)', fontSize: 11 }}>
                  {fmtDate(c.latest_decision_date)}
                </td>
                <td style={{ textAlign: 'center' }}>
                  {c.active_or_recent_signal ? (
                    <span style={{ color: 'var(--green)' }}>✓</span>
                  ) : (
                    <span style={{ color: 'var(--text-light)' }}>–</span>
                  )}
                </td>
                <td style={{ textAlign: 'center' }}>
                  {c.has_valid_coordinates ? (
                    <span style={{ color: 'var(--blue)' }}>✓</span>
                  ) : (
                    <span style={{ color: 'var(--text-light)' }}>–</span>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginTop: 10 }}>
        <span className="table-count">
          Showing {visible.length} of {filtered.length} clusters
          {filtered.length !== clusters.length && ` (filtered from ${clusters.length})`}
        </span>
        {pages > 1 && (
          <div style={{ display: 'flex', gap: 6 }}>
            <button
              onClick={() => setPage((p) => Math.max(0, p - 1))}
              disabled={page === 0}
              style={{
                padding: '4px 10px', borderRadius: 5, border: '1px solid var(--border-dark)',
                background: 'white', cursor: page === 0 ? 'not-allowed' : 'pointer', fontSize: 12,
              }}
            >
              ‹ Prev
            </button>
            <span style={{ fontSize: 12, color: 'var(--text-muted)', lineHeight: '28px' }}>
              {page + 1} / {pages}
            </span>
            <button
              onClick={() => setPage((p) => Math.min(pages - 1, p + 1))}
              disabled={page >= pages - 1}
              style={{
                padding: '4px 10px', borderRadius: 5, border: '1px solid var(--border-dark)',
                background: 'white', cursor: page >= pages - 1 ? 'not-allowed' : 'pointer', fontSize: 12,
              }}
            >
              Next ›
            </button>
          </div>
        )}
      </div>
    </div>
  )
}
