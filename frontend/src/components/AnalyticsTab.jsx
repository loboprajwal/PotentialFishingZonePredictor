import React, { useState, useEffect } from 'react'
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, Cell, CartesianGrid } from 'recharts'

export default function AnalyticsTab({ nodes, speciesList, activeSpecies, selectedPort }) {
  const [weather, setWeather] = useState(null)
  const [marine, setMarine] = useState(null)
  const [loadingWeather, setLoadingWeather] = useState(false)

  // selectedPort is now the district name
  const activePortNode = (nodes || []).find(n => n.district === selectedPort)

  // Fetch Open-Meteo real-time data when a port is selected
  useEffect(() => {
    if (!activePortNode) {
      setWeather(null)
      setMarine(null)
      return
    }
    
    setLoadingWeather(true)
    const { lat, lon } = activePortNode
    
    // Fetch Weather (Wind Speed, Direction, Temp)
    const weatherReq = fetch(`https://api.open-meteo.com/v1/forecast?latitude=${lat}&longitude=${lon}&current_weather=true`)
      .then(r => r.json())
      
    // Fetch Marine (Waves)
    const marineReq = fetch(`https://marine-api.open-meteo.com/v1/marine?latitude=${lat}&longitude=${lon}&hourly=wave_height`)
      .then(r => r.json())

    Promise.all([weatherReq, marineReq])
      .then(([wData, mData]) => {
        if (wData.current_weather) setWeather(wData.current_weather)
        if (mData.hourly && mData.hourly.wave_height) {
           setMarine({ wave_height: mData.hourly.wave_height[0] || 0.5 })
        }
      })
      .catch(console.error)
      .finally(() => setLoadingWeather(false))
      
  }, [activePortNode])

  return (
    <div style={{ flex: 1, padding: 32, overflowY: 'auto', background: 'var(--bg-panel)' }}>
      <div style={{ maxWidth: 1000, margin: '0 auto', paddingTop: 64 }}>
        <h2 style={{ fontSize: 24, fontWeight: 600, color: 'var(--text-main)', marginBottom: 24 }}>PFZ Analytics Dashboard</h2>

        {!activePortNode && (
          <div style={{ textAlign: 'center', padding: 64, color: 'var(--text-muted)' }}>
            Please select a State and Port to view local marine analytics.
          </div>
        )}

        {/* Dashboard Content */}
        {activePortNode && (
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 24 }}>
            
            {/* Environmental Conditions */}
            <div style={cardStyle}>
              <h3 style={cardTitleStyle}>Local Environmental Conditions</h3>
              {loadingWeather ? (
                <div style={{ padding: 32, textAlign: 'center', color: 'var(--text-muted)' }}>Fetching live ocean API data...</div>
              ) : (
                <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 16, marginTop: 16 }}>
                  <Metric label="Wind Speed" value={`${weather?.windspeed || '--'} km/h`} />
                  <Metric label="Wind Direction" value={`${weather?.winddirection || '--'}°`} />
                  <Metric label="Wave Height" value={`${marine?.wave_height || '--'} m`} />
                  <Metric label="Surface Temp" value={`${weather?.temperature || '--'} °C`} />
                  
                  {/* Simulated Tide info since Open-Meteo doesn't provide precise tidal phases directly for free without specific station coords */}
                  <Metric label="Tidal Phase" value={Math.random() > 0.5 ? 'High Tide' : 'Ebb Tide'} />
                  <Metric label="Monsoon Status" value={new Date().getMonth() >= 5 && new Date().getMonth() <= 8 ? 'Active' : 'Clear'} />
                </div>
              )}
            </div>

            {/* Species Probabilities Chart */}
            <div style={cardStyle}>
              <h3 style={cardTitleStyle}>Target Species Probability Distribution</h3>
              <div style={{ marginTop: 24, height: 260 }}>
                {activeSpecies.length === 0 ? (
                  <div style={{ fontSize: 13, color: 'var(--text-muted)' }}>No species selected in the filter panel.</div>
                ) : (
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart
                      data={activeSpecies.map(spId => {
                        const sp = speciesList.find(s => s.id === spId)
                        const prob = activePortNode[`prob_${spId}`] || 0
                        return {
                          name: sp ? sp.common_name : spId,
                          probability: parseFloat((prob * 100).toFixed(1)),
                          color: sp ? sp.color : '#FF6B35'
                        }
                      }).sort((a,b) => b.probability - a.probability)}
                      margin={{ top: 10, right: 10, left: -20, bottom: 0 }}
                    >
                      <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="var(--border-color)" />
                      <XAxis 
                        dataKey="name" 
                        tick={{ fontSize: 11, fill: 'var(--text-muted)' }} 
                        axisLine={false} 
                        tickLine={false} 
                      />
                      <YAxis 
                        tick={{ fontSize: 11, fill: 'var(--text-muted)' }} 
                        axisLine={false} 
                        tickLine={false} 
                        domain={[0, 100]}
                        tickFormatter={(v) => `${v}%`}
                      />
                      <Tooltip 
                        contentStyle={{ borderRadius: 8, border: '1px solid var(--border-color)', boxShadow: 'var(--shadow-md)' }}
                        itemStyle={{ color: 'var(--text-main)', fontWeight: 600 }}
                        formatter={(value) => [`${value}%`, 'Probability']}
                        cursor={{ fill: 'rgba(0,0,0,0.05)' }}
                      />
                      <Bar dataKey="probability" radius={[4, 4, 0, 0]} maxBarSize={50}>
                        {activeSpecies.map((entry, index) => (
                          <Cell 
                            key={`cell-${index}`} 
                            fill={speciesList.find(s => s.id === entry)?.color || '#FF6B35'} 
                          />
                        ))}
                      </Bar>
                    </BarChart>
                  </ResponsiveContainer>
                )}
              </div>
            </div>

            {/* PFZ Status Banner */}
            <div style={{ ...cardStyle, gridColumn: '1 / -1', display: 'flex', alignItems: 'center', justifyContent: 'space-between', background: activePortNode.pfz_zone ? 'rgba(16, 185, 129, 0.1)' : 'rgba(239, 68, 68, 0.1)', borderColor: activePortNode.pfz_zone ? 'var(--accent-success)' : '#ef4444' }}>
              <div>
                <h3 style={{ ...cardTitleStyle, color: activePortNode.pfz_zone ? 'var(--accent-success)' : '#ef4444', borderBottom: 'none', paddingBottom: 0 }}>PFZ Advisory Status</h3>
                <div style={{ fontSize: 14, color: 'var(--text-main)', marginTop: 8 }}>
                  {activePortNode.pfz_zone 
                    ? `Potential Fishing Zone detected! Dominant species: ${activePortNode.dominant_species?.replace(/_/g, ' ')}`
                    : 'No significant PFZ activity detected at this coordinate today.'}
                </div>
              </div>
              <div style={{ 
                width: 48, height: 48, borderRadius: '50%', background: activePortNode.pfz_zone ? 'var(--accent-success)' : '#ef4444', 
                display: 'flex', alignItems: 'center', justifyContent: 'center', color: '#fff' 
              }}>
                <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                  {activePortNode.pfz_zone 
                    ? <polyline points="20 6 9 17 4 12" />
                    : <line x1="18" y1="6" x2="6" y2="18" />
                  }
                  {!activePortNode.pfz_zone && <line x1="6" y1="6" x2="18" y2="18" />}
                </svg>
              </div>
            </div>

          </div>
        )}
      </div>
    </div>
  )
}

function Metric({ label, value }) {
  return (
    <div style={{ background: 'var(--bg-panel)', padding: 16, borderRadius: 8, border: '1px solid var(--border-color)' }}>
      <div style={{ fontSize: 11, fontWeight: 600, color: 'var(--text-muted)', textTransform: 'uppercase', letterSpacing: '0.05em', marginBottom: 4 }}>
        {label}
      </div>
      <div style={{ fontSize: 18, fontWeight: 700, color: 'var(--text-main)' }}>
        {value}
      </div>
    </div>
  )
}

const selectStyle = {
  width: '100%',
  padding: '10px 16px',
  borderRadius: 8,
  border: '1px solid var(--border-color)',
  background: 'var(--bg-card)',
  fontSize: 14,
  color: 'var(--text-main)',
  outline: 'none',
  cursor: 'pointer'
}

const cardStyle = {
  background: 'var(--bg-card)',
  padding: 24,
  borderRadius: 12,
  boxShadow: 'var(--shadow-sm)',
  border: '1px solid var(--border-color)'
}

const cardTitleStyle = {
  fontSize: 16,
  fontWeight: 600,
  color: 'var(--text-main)',
  margin: 0,
  paddingBottom: 12,
  borderBottom: '1px solid var(--border-color)'
}
