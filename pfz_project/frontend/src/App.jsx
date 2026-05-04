import React, { useState, useEffect } from 'react'
import PfzMap from './components/PfzMap.jsx'
import SpeciesPanel from './components/SpeciesPanel.jsx'
import InfoBar from './components/InfoBar.jsx'
import { fetchAvailableDates, fetchPfzGeoJSON, fetchNodes, fetchSpeciesList } from './utils/api.js'

export default function App() {
  const [availableDates, setAvailableDates] = useState([])
  const [selectedDate, setSelectedDate]     = useState(null)
  const [pfzGeoJSON, setPfzGeoJSON]         = useState(null)
  const [nodes, setNodes]                   = useState([])
  const [speciesList, setSpeciesList]       = useState([])
  const [activeSpecies, setActiveSpecies]   = useState([])
  const [loading, setLoading]               = useState(false)
  const [error, setError]                   = useState(null)

  // Load species list and available dates on mount
  useEffect(() => {
    fetchSpeciesList().then(data => {
      setSpeciesList(data.species || [])
      setActiveSpecies((data.species || []).map(s => s.id))
    })
    fetchAvailableDates().then(data => {
      const dates = data.available_dates || []
      setAvailableDates(dates)
      if (dates.length > 0) setSelectedDate(dates[dates.length - 1])
    })
  }, [])

  // Load PFZ data when date changes
  useEffect(() => {
    if (!selectedDate) return
    setLoading(true)
    setError(null)
    Promise.all([
      fetchPfzGeoJSON(selectedDate),
      fetchNodes(selectedDate),
    ])
      .then(([geojson, nodeData]) => {
        setPfzGeoJSON(geojson)
        setNodes(nodeData.nodes || [])
      })
      .catch(err => setError(`Failed to load data for ${selectedDate}: ${err.message}`))
      .finally(() => setLoading(false))
  }, [selectedDate])

  return (
    <div style={{ display: 'flex', flexDirection: 'column', height: '100vh' }}>
      {/* Top bar */}
      <header style={{
        background: '#003366', color: '#fff', padding: '8px 16px',
        display: 'flex', alignItems: 'center', gap: 16, zIndex: 1000,
        boxShadow: '0 2px 6px rgba(0,0,0,0.4)'
      }}>
        <img src="/incois_logo.png" alt="" style={{ height: 36 }}
          onError={e => e.target.style.display = 'none'} />
        <div>
          <div style={{ fontWeight: 700, fontSize: 15 }}>
            Potential Fishing Zone (PFZ) Advisory
          </div>
          <div style={{ fontSize: 11, opacity: 0.75 }}>
            Indian Coastline · 15 Species · {availableDates.length} advisories
          </div>
        </div>

        <div style={{ marginLeft: 'auto', display: 'flex', alignItems: 'center', gap: 8 }}>
          <label style={{ fontSize: 12 }}>Advisory Date:</label>
          <select
            value={selectedDate || ''}
            onChange={e => setSelectedDate(e.target.value)}
            style={{ padding: '4px 8px', borderRadius: 4, border: 'none', fontSize: 13 }}
          >
            {availableDates.length === 0 && (
              <option value="">No data — run pipeline first</option>
            )}
            {availableDates.map(d => (
              <option key={d} value={d}>{d}</option>
            ))}
          </select>
          {loading && (
            <span style={{ fontSize: 12, opacity: 0.8 }}>Loading…</span>
          )}
        </div>
      </header>

      {error && (
        <div style={{
          background: '#fff3cd', color: '#856404', padding: '8px 16px',
          fontSize: 13, borderBottom: '1px solid #ffc107'
        }}>
          ⚠ {error}
        </div>
      )}

      {/* Main layout */}
      <div style={{ display: 'flex', flex: 1, overflow: 'hidden' }}>
        {/* Left sidebar */}
        <SpeciesPanel
          species={speciesList}
          activeSpecies={activeSpecies}
          onToggle={id => setActiveSpecies(prev =>
            prev.includes(id) ? prev.filter(x => x !== id) : [...prev, id]
          )}
          onSelectAll={() => setActiveSpecies(speciesList.map(s => s.id))}
          onClearAll={() => setActiveSpecies([])}
        />

        {/* Map */}
        <div style={{ flex: 1, position: 'relative' }}>
          <PfzMap
            pfzGeoJSON={pfzGeoJSON}
            nodes={nodes}
            activeSpecies={activeSpecies}
            speciesList={speciesList}
            selectedDate={selectedDate}
          />
          {pfzGeoJSON && (
            <InfoBar
              geojson={pfzGeoJSON}
              nodes={nodes}
              selectedDate={selectedDate}
            />
          )}
        </div>
      </div>
    </div>
  )
}
