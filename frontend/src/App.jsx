import React, { useEffect, useState } from 'react'
import Layout from './components/Layout.jsx'
import ModeBanner from './components/ModeBanner.jsx'
import KpiCards from './components/KpiCards.jsx'
import DataPipeline from './components/DataPipeline.jsx'
import PlanningMap from './components/PlanningMap.jsx'
import CandidateCards from './components/CandidateCards.jsx'
import ScoreBreakdown from './components/ScoreBreakdown.jsx'
import BoroughSummary from './components/BoroughSummary.jsx'
import ClusterTable from './components/ClusterTable.jsx'
import CapabilityPanel from './components/CapabilityPanel.jsx'
import LimitationsPanel from './components/LimitationsPanel.jsx'
import { loadSanitisedData, loadInternalData } from './utils/dataLoader.js'

export default function App() {
  const [data, setData]               = useState(null)
  const [mode, setMode]               = useState('sanitised')
  const [internalData, setInternalData] = useState(null)
  const [internalAvailable, setInternalAvailable] = useState(false)
  const [loading, setLoading]         = useState(true)
  const [error, setError]             = useState(null)

  useEffect(() => {
    async function init() {
      try {
        const sanitised = await loadSanitisedData()
        setData(sanitised)

        const internal = await loadInternalData()
        if (internal) {
          setInternalData(internal)
          setInternalAvailable(true)
        }
      } catch (e) {
        setError(e.message)
      } finally {
        setLoading(false)
      }
    }
    init()
  }, [])

  if (loading) {
    return (
      <div className="loading-screen">
        <div className="loading-spinner" />
        <p>Loading planning intelligence data…</p>
      </div>
    )
  }

  if (error) {
    return (
      <div className="error-screen">
        <h2>Data load error</h2>
        <p>{error}</p>
        <p className="error-hint">
          Run <code>make frontend-data</code> to generate the JSON files, then restart the dev server.
        </p>
      </div>
    )
  }

  const activeScores    = mode === 'internal' && internalData?.scores    ? internalData.scores    : data.scores
  const activeProximity = mode === 'internal' && internalData?.proximity ? internalData.proximity : data.proximity

  return (
    <Layout>
      {/* Header */}
      <header className="page-header">
        <div className="header-inner">
          <div className="header-title-block">
            <h1>Planning Intelligence for AI Infrastructure Site Selection</h1>
            <p className="header-subtitle">
              Using public London planning data to identify data centre, infrastructure and
              development pipeline signals around candidate sites.
            </p>
          </div>
          <div className="header-badges">
            <span className="badge badge-prototype">Orion-adjacent research prototype</span>
            <span className={`badge ${mode === 'internal' ? 'badge-internal' : 'badge-sanitised'}`}>
              {mode === 'internal' ? 'Internal mode' : 'Sanitised mode by default'}
            </span>
          </div>
        </div>
      </header>

      {/* Mode Banner */}
      <ModeBanner
        mode={mode}
        internalAvailable={internalAvailable}
        onModeChange={setMode}
      />

      {/* KPI Cards */}
      <section className="section" id="kpi">
        <KpiCards summary={data.summary} candidateCount={activeScores.length} />
      </section>

      {/* Data Pipeline */}
      <section className="section" id="pipeline">
        <h2 className="section-title">Data Pipeline</h2>
        <DataPipeline />
      </section>

      {/* Interactive Map */}
      <section className="section" id="map">
        <h2 className="section-title">Planning Clusters Map</h2>
        <p className="section-desc">
          PLD planning clusters shown by category. Cluster coordinates are derived from
          public planning records. Candidate site markers show planning intelligence score.
          These are planning record clusters, not confirmed operational assets.
        </p>
        <PlanningMap
          clusters={data.clusters}
          scores={activeScores}
          proximity={activeProximity}
          mode={mode}
        />
      </section>

      {/* Candidate Cards */}
      <section className="section" id="candidates">
        <h2 className="section-title">Candidate Site Intelligence</h2>
        <p className="section-desc">
          Anonymised candidate sites scored against PLD planning context.
          {mode === 'sanitised' && ' Exact locations, postcodes and internal IDs are not shown in sanitised mode.'}
        </p>
        <CandidateCards scores={activeScores} proximity={activeProximity} mode={mode} />
      </section>

      {/* Score Breakdown */}
      <section className="section" id="scores">
        <h2 className="section-title">Score Breakdown</h2>
        <p className="section-desc">
          Component-level breakdown explaining why each candidate scores higher or lower
          on planning intelligence.
        </p>
        <ScoreBreakdown scores={activeScores} />
      </section>

      {/* Borough Summary */}
      <section className="section" id="boroughs">
        <h2 className="section-title">Borough Summary</h2>
        <p className="section-desc">
          Planning record distribution across London boroughs.
        </p>
        <BoroughSummary borough={data.borough} />
      </section>

      {/* Cluster Table */}
      <section className="section" id="clusters">
        <h2 className="section-title">Cluster Explorer</h2>
        <p className="section-desc">
          Searchable and filterable table of all PLD planning clusters.
        </p>
        <ClusterTable clusters={data.clusters} />
      </section>

      {/* Capability Panel */}
      <section className="section" id="capabilities">
        <h2 className="section-title">Current Capabilities &amp; Future Extensions</h2>
        <CapabilityPanel />
      </section>

      {/* Limitations Panel */}
      <section className="section" id="limitations">
        <h2 className="section-title">Limitations &amp; Caveats</h2>
        <LimitationsPanel />
      </section>

      <footer className="page-footer">
        <p>
          PLD Datahub Explorer — Orion-adjacent research prototype. 
          Data sourced from Planning London Datahub (public). 
          No Orion production systems involved.
        </p>
        <p className="footer-generated">
          Data generated: {data.summary?.last_generated_at?.slice(0, 10) || '—'}
        </p>
      </footer>
    </Layout>
  )
}
