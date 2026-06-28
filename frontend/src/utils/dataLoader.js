/**
 * dataLoader.js
 * Loads frontend JSON data from public/data/.
 * All data is loaded at app startup and cached in module scope.
 */

const BASE_SANITISED = '/data/sanitised'
const BASE_INTERNAL  = '/data/internal'

async function fetchJSON(url) {
  const res = await fetch(url)
  if (!res.ok) throw new Error(`Failed to load ${url}: ${res.status}`)
  return res.json()
}

async function tryFetchJSON(url) {
  try {
    return await fetchJSON(url)
  } catch {
    return null
  }
}

export async function loadSanitisedData() {
  const [summary, clusters, scores, proximity, borough, topRecords] = await Promise.all([
    fetchJSON(`${BASE_SANITISED}/dashboard_summary.json`),
    fetchJSON(`${BASE_SANITISED}/clusters.json`),
    fetchJSON(`${BASE_SANITISED}/candidate_scores.json`),
    fetchJSON(`${BASE_SANITISED}/candidate_proximity.json`),
    fetchJSON(`${BASE_SANITISED}/borough_summary.json`),
    fetchJSON(`${BASE_SANITISED}/top_records.json`),
  ])
  return { summary, clusters, scores, proximity, borough, topRecords }
}

export async function loadInternalData() {
  const [scores, proximity] = await Promise.all([
    tryFetchJSON(`${BASE_INTERNAL}/candidate_scores_internal.json`),
    tryFetchJSON(`${BASE_INTERNAL}/candidate_proximity_internal.json`),
  ])
  if (!scores && !proximity) return null
  return { scores, proximity }
}

export async function checkInternalAvailable() {
  const data = await loadInternalData()
  return data !== null
}
