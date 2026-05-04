import React from 'react'

export default function SpeciesPanel({ species, activeSpecies, onToggle, onSelectAll, onClearAll }) {
  return (
    <div style={{
      width: 260, background: 'var(--bg-panel)', borderRight: '1px solid var(--border-color)',
      display: 'flex', flexDirection: 'column', overflowY: 'auto', zIndex: 500,
      boxShadow: 'var(--shadow-sm)'
    }}>
      {/* Header */}
      <div style={{
        background: 'var(--bg-dark)', color: 'var(--bg-card)', padding: '16px 20px',
        fontSize: 14, fontWeight: 700, borderBottom: '1px solid var(--border-color)',
        letterSpacing: '0.02em'
      }}>
        Marine Species Catalog
        <div style={{ fontSize: 12, fontWeight: 400, color: 'var(--text-muted)', marginTop: 4 }}>
          {activeSpecies.length}/{species.length} active
        </div>
      </div>

      {/* Select / Clear */}
      <div style={{ display: 'flex', gap: 8, padding: '12px 20px', borderBottom: '1px solid var(--border-color)' }}>
        <button onClick={onSelectAll} style={btnStyle('var(--bg-dark)', 'var(--text-light)')}>Select All</button>
        <button onClick={onClearAll}  style={btnStyle('var(--bg-card)', 'var(--text-main)', '1px solid var(--border-color)')}>Clear</button>
      </div>

      {/* Species list */}
      <div style={{ flex: 1, overflowY: 'auto', padding: '8px 10px' }}>
        {species.map(sp => {
          const active = activeSpecies.includes(sp.id)
          return (
            <div
              key={sp.id}
              onClick={() => onToggle(sp.id)}
              style={{
                display: 'flex', alignItems: 'center', gap: 12,
                padding: '10px 12px', cursor: 'pointer',
                background: active ? '#ffffff' : 'transparent',
                borderRadius: 8,
                border: active ? '1px solid var(--border-color)' : '1px solid transparent',
                boxShadow: active ? 'var(--shadow-sm)' : 'none',
                marginBottom: 4,
                transition: 'all 0.2s ease',
              }}
              onMouseOver={e => !active && (e.currentTarget.style.background = 'rgba(0,0,0,0.02)')}
              onMouseOut={e => !active && (e.currentTarget.style.background = 'transparent')}
            >
              {/* Color dot */}
              <span style={{
                width: 12, height: 12, borderRadius: '50%',
                background: sp.color, flexShrink: 0,
                opacity: active ? 1 : 0.4,
                boxShadow: active ? `0 0 0 2px ${sp.color}33` : 'none',
              }} />
              <div style={{ flex: 1, minWidth: 0 }}>
                <div style={{
                  fontSize: 13, fontWeight: 600,
                  color: active ? 'var(--text-main)' : 'var(--text-muted)',
                  whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis'
                }}>
                  {sp.common_name}
                </div>
                <div style={{ fontSize: 11, color: 'var(--text-muted)', fontStyle: 'italic',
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
        padding: '16px 20px', borderTop: '1px solid var(--border-color)',
        fontSize: 12, color: 'var(--text-muted)', background: 'var(--bg-card)'
      }}>
        <div style={{ fontWeight: 600, marginBottom: 12, color: 'var(--text-main)' }}>Map Legend</div>
        <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 8 }}>
          <span style={{ width: 24, height: 12, background: 'var(--accent-pfz)', borderRadius: 3, display:'inline-block' }}/>
          <span>PFZ Zone (model predicted)</span>
        </div>
        <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 8 }}>
          <span style={{
            width: 24, height: 12, borderRadius: 3, display:'inline-block',
            background: 'rgba(0,229,255,0.2)',
            border: '2px dashed #00BCD4',
          }}/>
          <span style={{ color: '#00838F' }}>Habitat Suitability (env)</span>
        </div>
        <div style={{ marginTop: 12, fontSize: 11, display: 'flex', alignItems: 'center', gap: 6 }}>
          <span style={{ width: 8, height: 8, borderRadius: '50%', background: 'var(--accent-success)' }}/>
          = model trained
        </div>
      </div>
    </div>
  )
}

function btnStyle(bg, color, border = 'none') {
  return {
    flex: 1, padding: '6px 0', fontSize: 12, border: border,
    borderRadius: 6, cursor: 'pointer', background: bg, color: color,
    fontWeight: 600, transition: 'opacity 0.2s',
  }
}
