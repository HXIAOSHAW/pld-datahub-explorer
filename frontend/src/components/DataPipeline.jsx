import React from 'react'

const STEPS = [
  {
    icon:   '🔌',
    title:  'PLD API',
    output: 'API connected',
    limit:  'Public planning records only',
    future: false,
  },
  {
    icon:   '🔍',
    title:  'Keyword search',
    output: 'Signal records extracted',
    limit:  'Keyword match, no NLP',
    future: false,
  },
  {
    icon:   '✅',
    title:  'Signal validation',
    output: '819 validated records',
    limit:  'Rule-based classification',
    future: false,
  },
  {
    icon:   '📍',
    title:  'Site clustering',
    output: '614 clusters generated',
    limit:  'Geo-proximity clustering',
    future: false,
  },
  {
    icon:   '📊',
    title:  'Proximity scoring',
    output: 'Candidates scored v2',
    limit:  '3 anonymised candidates',
    future: false,
  },
  {
    icon:   '📄',
    title:  'Intelligence cards',
    output: 'Reports generated',
    limit:  'Sanitised + internal',
    future: false,
  },
  {
    icon:   '🔗',
    title:  'Orion integration',
    output: 'Not yet built',
    limit:  'Requires evidence review',
    future: true,
  },
]

export default function DataPipeline() {
  return (
    <div className="pipeline-container">
      <div className="pipeline-row">
        {STEPS.map((step) => (
          <div
            key={step.title}
            className={`pipeline-step${step.future ? ' future' : ''}`}
          >
            <div className="pipeline-step-icon">{step.icon}</div>
            <div className="pipeline-step-title">{step.title}</div>
            <div className="pipeline-step-output">
              {step.future ? step.output : `✓ ${step.output}`}
            </div>
            <div className="pipeline-step-limit">{step.limit}</div>
          </div>
        ))}
      </div>
    </div>
  )
}
