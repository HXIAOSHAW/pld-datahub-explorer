import React from 'react'

export default function ModeBanner({ mode, internalAvailable, onModeChange }) {
  return (
    <div className={`mode-banner ${mode}`}>
      <div className="mode-banner-left">
        <span className="mode-banner-text">
          {mode === 'sanitised'
            ? '✓ Sanitised demo mode — no confidential data is shown'
            : '⚠ Internal exploratory view'}
        </span>
        <span className="mode-banner-text" style={{ fontWeight: 400, opacity: 0.8 }}>
          Internal data available locally: {internalAvailable ? 'Yes' : 'No'}
        </span>
        {mode === 'internal' && (
          <span className="mode-banner-warning">
            Do not share externally
          </span>
        )}
      </div>

      {internalAvailable && (
        <div className="mode-toggle">
          <button
            className={mode === 'sanitised' ? 'active-mode' : ''}
            onClick={() => onModeChange('sanitised')}
          >
            Sanitised
          </button>
          <button
            className={mode === 'internal' ? 'active-mode' : ''}
            onClick={() => onModeChange('internal')}
          >
            Internal
          </button>
        </div>
      )}
    </div>
  )
}
