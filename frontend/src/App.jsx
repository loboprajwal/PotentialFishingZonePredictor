import React, { useState, useEffect, useMemo } from 'react'
import PfzMap from './components/PfzMap.jsx'
import SpeciesPanel from './components/SpeciesPanel.jsx'
import AnalyticsTab from './components/AnalyticsTab.jsx'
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
  
  const [activeTab, setActiveTab]           = useState('map') // 'map' or 'analytics'
  const [mapMode, setMapMode]               = useState('polygon') // 'polygon' or 'heatmap'

  // Global State and Port selection
  const [selectedState, setSelectedState]   = useState('')
  const [selectedPort, setSelectedPort]     = useState('')

  // Unique sorted states derived from nodes
  const availableStates = useMemo(() => {
    return [...new Set((nodes || []).map(n => n.state).filter(Boolean))].sort()
  }, [nodes])
  
  // Ports for the selected state
  const availablePorts = useMemo(() => {
    // Deduplicate ports by district to fix dropdown fault (avoiding 100s of "Kutch" entries)
    const stateNodes = (nodes || []).filter(n => n.state === selectedState && n.district)
    const uniquePorts = Array.from(new Map(stateNodes.map(n => [n.district, n])).values())
    return uniquePorts.sort((a, b) => a.district.localeCompare(b.district))
  }, [nodes, selectedState])

  // Reset port when state changes
  useEffect(() => {
    setSelectedPort('')
  }, [selectedState])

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
        background: 'var(--bg-dark)', color: 'var(--text-light)', padding: '12px 24px',
        display: 'flex', alignItems: 'center', gap: 20, zIndex: 1000,
        boxShadow: 'var(--shadow-md)'
      }}>
        <img src="/incois_logo.png" alt="" style={{ height: 40 }}
          onError={e => e.target.style.display = 'none'} />
        <div>
          <div style={{ fontWeight: 600, fontSize: 18, letterSpacing: '-0.01em' }}>
            Potential Fishing Zone (PFZ) Advisory
          </div>
          <div style={{ fontSize: 12, opacity: 0.8, marginTop: 2, fontWeight: 400 }}>
            Indian Coastline · 15 Species · {availableDates.length} advisories
          </div>
        </div>
        
        {/* Tabs */}
        <div style={{ display: 'flex', gap: 4, background: 'rgba(255,255,255,0.05)', padding: 4, borderRadius: 8, marginLeft: 20 }}>
          <button onClick={() => setActiveTab('map')} style={{
            background: activeTab === 'map' ? 'rgba(255,255,255,0.15)' : 'transparent',
            color: '#fff', border: 'none', padding: '6px 16px', borderRadius: 6, cursor: 'pointer', fontSize: 13, fontWeight: 600, transition: '0.2s'
          }}>Map View</button>
          <button onClick={() => setActiveTab('analytics')} style={{
            background: activeTab === 'analytics' ? 'rgba(255,255,255,0.15)' : 'transparent',
            color: '#fff', border: 'none', padding: '6px 16px', borderRadius: 6, cursor: 'pointer', fontSize: 13, fontWeight: 600, transition: '0.2s'
          }}>Analytics</button>
        </div>

        <div style={{ marginLeft: 'auto', display: 'flex', alignItems: 'center', gap: 12 }}>
          <label style={{ fontSize: 13, fontWeight: 500, color: 'var(--border-color)' }}>Advisory Date:</label>
          <select
            value={selectedDate || ''}
            onChange={e => setSelectedDate(e.target.value)}
            style={{ 
              padding: '6px 12px', borderRadius: 6, border: '1px solid rgba(255,255,255,0.2)', 
              fontSize: 14, background: 'rgba(255,255,255,0.1)', color: '#fff', outline: 'none', cursor: 'pointer',
              fontWeight: 500, transition: 'background 0.2s'
            }}
            onMouseOver={e => e.target.style.background = 'rgba(255,255,255,0.2)'}
            onMouseOut={e => e.target.style.background = 'rgba(255,255,255,0.1)'}
          >
            {availableDates.length === 0 && (
              <option value="">No data — run pipeline first</option>
            )}
            {availableDates.map(d => (
              <option key={d} value={d} style={{ color: '#333' }}>{d}</option>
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

        {/* Main Content Area */}
        <div style={{ flex: 1, position: 'relative', display: 'flex', flexDirection: 'column', overflow: 'hidden' }}>
          
          {/* Floating Navigation Bar */}
          <div style={{
            position: 'absolute', top: 16, left: '50%', transform: 'translateX(-50%)',
            display: 'flex', gap: 16, background: '#ffffff', padding: '12px 24px',
            borderRadius: 8, boxShadow: '0 4px 12px rgba(0,0,0,0.1)', zIndex: 1000,
            border: '1px solid var(--border-color)', alignItems: 'center'
          }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
              <span style={{ fontSize: 13, fontWeight: 700, color: '#000080', textTransform: 'uppercase', letterSpacing: '0.05em' }}>State</span>
              <select 
                value={selectedState} 
                onChange={e => setSelectedState(e.target.value)}
                style={{
                  padding: '6px 12px', borderRadius: 4, border: '1px solid var(--border-color)',
                  fontSize: 14, color: '#000080', outline: 'none', cursor: 'pointer', background: '#f8fafc'
                }}
              >
                <option value="">-- Choose State --</option>
                {availableStates.map(s => <option key={s} value={s}>{s}</option>)}
              </select>
            </div>
            <div style={{ width: 1, height: 24, background: 'var(--border-color)' }} />
            <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
              <span style={{ fontSize: 13, fontWeight: 700, color: '#000080', textTransform: 'uppercase', letterSpacing: '0.05em' }}>Port</span>
              <select 
                value={selectedPort} 
                onChange={e => setSelectedPort(e.target.value)}
                disabled={!selectedState}
                style={{
                  padding: '6px 12px', borderRadius: 4, border: '1px solid var(--border-color)',
                  fontSize: 14, color: '#000080', outline: 'none', cursor: selectedState ? 'pointer' : 'default',
                  background: selectedState ? '#f8fafc' : '#e2e8f0', opacity: selectedState ? 1 : 0.6
                }}
              >
                <option value="">-- Choose Port --</option>
                {availablePorts.map(p => <option key={p.district} value={p.district}>{p.district}</option>)}
              </select>
            </div>
          </div>

          {activeTab === 'map' ? (
            <>
              {/* Map Mode Toggle */}
              <div style={{ position: 'absolute', top: 16, right: 16, zIndex: 1000, background: 'var(--bg-card)', padding: 4, borderRadius: 8, boxShadow: 'var(--shadow-md)', display: 'flex', gap: 4 }}>
                <button onClick={() => setMapMode('polygon')} style={{
                  background: mapMode === 'polygon' ? 'var(--bg-panel)' : 'transparent',
                  color: mapMode === 'polygon' ? 'var(--text-main)' : 'var(--text-muted)',
                  border: 'none', padding: '4px 12px', borderRadius: 6, cursor: 'pointer', fontSize: 12, fontWeight: 600
                }}>Polygons</button>
                <button onClick={() => setMapMode('heatmap')} style={{
                  background: mapMode === 'heatmap' ? 'var(--bg-panel)' : 'transparent',
                  color: mapMode === 'heatmap' ? 'var(--text-main)' : 'var(--text-muted)',
                  border: 'none', padding: '4px 12px', borderRadius: 6, cursor: 'pointer', fontSize: 12, fontWeight: 600
                }}>Heatmap</button>
              </div>

              <PfzMap
                pfzGeoJSON={pfzGeoJSON}
                nodes={nodes}
                activeSpecies={activeSpecies}
                speciesList={speciesList}
                selectedDate={selectedDate}
                mapMode={mapMode}
              />
            </>
          ) : (
            <AnalyticsTab 
              nodes={nodes} 
              speciesList={speciesList} 
              activeSpecies={activeSpecies} 
              selectedPort={selectedPort}
            />
          )}
        </div>
      </div>
    </div>
  )
}
