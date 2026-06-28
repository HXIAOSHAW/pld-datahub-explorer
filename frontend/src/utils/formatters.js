/**
 * formatters.js
 * Display formatting helpers.
 */

export function fmtNum(n, fallback = '—') {
  if (n == null || n === '') return fallback
  return Number(n).toLocaleString()
}

export function fmtFloat(n, decimals = 1, fallback = '—') {
  if (n == null || n === '') return fallback
  return Number(n).toFixed(decimals)
}

export function fmtDate(dateStr, fallback = '—') {
  if (!dateStr) return fallback
  try {
    return new Date(dateStr).toLocaleDateString('en-GB', {
      year: 'numeric', month: 'short', day: 'numeric',
    })
  } catch {
    return dateStr
  }
}

export function confidenceColor(conf) {
  switch ((conf || '').toLowerCase()) {
    case 'high':   return '#22c55e'
    case 'medium': return '#f59e0b'
    case 'low':    return '#ef4444'
    default:       return '#94a3b8'
  }
}

export function categoryColor(category) {
  switch ((category || '').toLowerCase()) {
    case 'confirmed_data_centre':        return '#1d4ed8'
    case 'likely_data_centre':           return '#2563eb'
    case 'supporting_power_or_cooling':  return '#d97706'
    case 'telecoms_or_fibre':            return '#7c3aed'
    case 'generic_industrial':           return '#64748b'
    case 'server_room_or_it_upgrade':    return '#0891b2'
    default:                             return '#94a3b8'
  }
}

export function scoreLabel(score) {
  if (score >= 80) return { label: 'Very strong', color: '#16a34a' }
  if (score >= 60) return { label: 'Strong',      color: '#65a30d' }
  if (score >= 40) return { label: 'Moderate',    color: '#d97706' }
  if (score >= 20) return { label: 'Limited',     color: '#ea580c' }
  return               { label: 'Weak',           color: '#dc2626' }
}

export function truncate(str, n = 80) {
  if (!str) return ''
  return str.length > n ? str.slice(0, n) + '…' : str
}

export function categoryLabel(cat) {
  const map = {
    confirmed_data_centre:       'Confirmed data centre',
    likely_data_centre:          'Likely data centre',
    supporting_power_or_cooling: 'Power / cooling',
    telecoms_or_fibre:           'Telecoms / fibre',
    generic_industrial:          'Industrial / utility',
    server_room_or_it_upgrade:   'Server room / IT upgrade',
  }
  return map[cat] || cat || 'Unknown'
}
