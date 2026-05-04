import React from 'react'

export default function SpeciesPanel({ species, activeSpecies, onToggle, onSelectAll, onClearAll }) {
  return (
    <div style={{
      width: 230, background: '#f8f9fa', borderRight: '1px solid #ddd',
      display: 'flex', flexDirection: 'column', overflowY: 'auto',
      boxShadow: '2px 0 6px rgba(0,0,0,0.08)'
    }}>
      {/* Header */}
      <div style={{
        background: '#003366', color: '#fff', padding: '10px 12px',
        fontSize: 13, fontWeight: 600
      }}>
        Species Filter
        <div style={{ fontSize: 11, fontWeight: 400, opacity: 0.8, marginTop: 2 }}>
          {activeSpecies.length}/{species.length} active
        </div>
      </div>

      {/* Select / Clear */}
      <div style={{ display: 'flex', gap: 6, padding: '8px 10px', borderBottom: '1px solid #e0e0e0' }}>
        <button onClick={onSelectAll} style={btnStyle('#003366')}>All</button>
        <button onClick={onClearAll}  style={btnStyle('#888')}>None</button>
      </div>

      {/* Species list */}
      <div style={{ flex: 1, overflowY: 'auto', padding: '4px 0' }}>
        {species.map(sp => {
          const active = activeSpecies.includes(sp.id)
          return (
            <div
              key={sp.id}
              onClick={() => onToggle(sp.id)}
              style={{
                display: 'flex', alignItems: 'center', gap: 8,
                padding: '7px 12px', cursor: 'pointer',
                background: active ? '#e8f0fe' : 'transparent',
                borderLeft: active ? `3px solid ${sp.color}` : '3px solid transparent',
                transition: 'background 0.15s',
              }}
            >
              {/* Color dot */}
              <span style={{
                width: 11, height: 11, borderRadius: '50%',
                background: sp.color, flexShrink: 0,
                opacity: active ? 1 : 0.3,
              }} />
              <div style={{ flex: 1, minWidth: 0 }}>
                <div style={{
                  fontSize: 12, fontWeight: 600,
                  color: active ? '#003366' : '#888',
                  whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis'
                }}>
                  {sp.common_name}
                </div>
                <div style={{ fontSize: 10, color: '#999', fontStyle: 'italic',
                  whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>
                  {sp.scientific_name}
                </div>
              </div>
              {/* Model status dot */}
              <span
                title={sp.model_trained ? 'Model trained' : 'Not yet trained'}
                style={{
                  width: 7, height: 7, borderRadius: '50%', flexShrink: 0,
                  background: sp.model_trained ? '#4CAF50' : '#ccc',
                }}
              />
            </div>
          )
        })}
      </div>

      {/* Legend */}
      <div style={{
        padding: '10px 12px', borderTop: '1px solid #e0e0e0',
        fontSize: 11, color: '#555'
      }}>
        <div style={{ fontWeight: 600, marginBottom: 6, color: '#333' }}>Map Legend</div>
        <div style={{ display: 'flex', alignItems: 'center', gap: 6, marginBottom: 4 }}>
          <span style={{ width: 20, height: 10, background: '#FF6B35', borderRadius: 2, display:'inline-block' }}/>
          PFZ Zone (active)
        </div>
        <div style={{ display: 'flex', alignItems: 'center', gap: 6, marginBottom: 4 }}>
          <span style={{ width: 10, height: 10, borderRadius: '50%', background: '#FF6B35', display:'inline-block' }}/>
          Node — PFZ active
        </div>
        <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
          <span style={{ width: 10, height: 10, borderRadius: '50%', background: '#2196F3', display:'inline-block' }}/>
          Node — no PFZ
        </div>
        <div style={{ marginTop: 6, color: '#aaa' }}>
          ● = model trained
        </div>
      </div>
    </div>
  )
}

function btnStyle(bg) {
  return {
    flex: 1, padding: '4px 0', fontSize: 11, border: 'none',
    borderRadius: 4, cursor: 'pointer', background: bg, color: '#fff',
    fontWeight: 600,
  }
}
