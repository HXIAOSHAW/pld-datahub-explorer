import React from 'react'

const NAV_ITEMS = [
  { href: '#kpi',          label: 'Overview' },
  { href: '#pipeline',     label: 'Data Pipeline' },
  { href: '#map',          label: 'Planning Map' },
  { href: '#candidates',   label: 'Candidate Sites' },
  { href: '#scores',       label: 'Score Breakdown' },
  { href: '#boroughs',     label: 'Borough Summary' },
  { href: '#clusters',     label: 'Cluster Explorer' },
  { href: '#capabilities', label: 'Capabilities' },
  { href: '#limitations',  label: 'Limitations' },
]

export default function Layout({ children }) {
  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="sidebar-logo">
          Planning Intelligence
          <small>AI Infrastructure Site Selection</small>
        </div>
        <nav>
          <ul className="sidebar-nav">
            {NAV_ITEMS.map(({ href, label }) => (
              <li key={href}>
                <a href={href}>{label}</a>
              </li>
            ))}
          </ul>
        </nav>
        <div className="sidebar-footer">
          PLD Datahub Explorer<br />
          Orion-adjacent prototype<br />
          Local demo only
        </div>
      </aside>

      <main className="main-content">
        {children}
      </main>
    </div>
  )
}
