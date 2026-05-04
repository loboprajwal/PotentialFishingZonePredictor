const BASE = '/api'

async function get(url) {
  const res = await fetch(url)
  if (!res.ok) {
    const text = await res.text()
    throw new Error(`${res.status} ${text}`)
  }
  return res.json()
}

export const fetchAvailableDates  = () => get(`${BASE}/pfz/available`)
export const fetchPfzGeoJSON      = (date) => get(`${BASE}/pfz/daily?date=${date}`)
export const fetchNodes           = (date) => get(`${BASE}/pfz/nodes?date=${date}`)
export const fetchPfzSummary      = (date) => get(`${BASE}/pfz/summary?date=${date}`)
export const fetchHabitatGeoJSON  = (date) => get(`${BASE}/pfz/habitat?date=${date}`)
export const fetchSpeciesList     = () => get(`${BASE}/species/`)
export const fetchSpeciesMetrics  = (id) => get(`${BASE}/species/${id}/metrics`)
export const fetchSpeciesMap      = (id, date) => get(`${BASE}/species/${id}/map?date=${date}`)
export const fetchCatchHistory    = (species) =>
  get(`${BASE}/catch/history${species ? `?species=${encodeURIComponent(species)}` : ''}`)
