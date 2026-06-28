import React from 'react'

const CURRENT = [
  'Identify public planning records linked to data centres and supporting infrastructure',
  'Group planning records into geo-proximity site clusters',
  'Calculate candidate proximity to confirmed planning clusters',
  'Score planning intelligence around candidate sites (v2 scoring model)',
  'Generate internal and sanitised candidate intelligence cards',
  'Visualise planning context on an interactive map',
  'Produce borough-level signal distribution summaries',
  'Export sanitised frontend demo for portfolio or internal review',
]

const FUTURE = [
  'Add real Orion candidate sites (after evidence and governance review)',
  'Add power capacity data (grid connection availability)',
  'Add fibre availability or Neos survey results',
  'Add property / land availability and development pipeline data',
  'Enable full PLD pagination for complete London dataset coverage',
  'Extend to national planning data beyond London',
  'Export investor-ready or portfolio one-page report',
  'Integrate into Orion site selection workflow after evidence review',
  'Add NLP-based description classification beyond keyword matching',
]

export default function CapabilityPanel() {
  return (
    <div className="two-col">
      <div className="panel-box">
        <h3>Already possible with this pipeline</h3>
        <ul className="capability-list">
          {CURRENT.map((item) => (
            <li key={item}>{item}</li>
          ))}
        </ul>
      </div>

      <div className="panel-box">
        <h3>Future extensions</h3>
        <ul className="capability-list future-list">
          {FUTURE.map((item) => (
            <li key={item}>{item}</li>
          ))}
        </ul>
      </div>
    </div>
  )
}
