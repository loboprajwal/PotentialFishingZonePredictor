import React from 'react'

export default function InfoBar({ geojson, nodes, selectedDate }) {
  if (!geojson) return null

  const pfzCells   = geojson.features?.length || 0
  const pfzNodes   = nodes.filter(n => n.pfz_zone === 1).length
  const totalNodes = nodes.length

  // Dominant species count
  const dominantCount = {}
  geojson.features?.forEach(f => {
    const d = f.properties?.dominant_species
    if (d) dominantCount[d] = (dominantCount[d] || 0) + 1
  })
  const topDominant = Object.entries(dominantCount)
    .sort((a, b) => b[1] - a[1])
    .slice(0, 3)
    .map(([id]) => id.replace(/_/g, ' '))
    .join(', ')

  return (
    <div style={{
      position: 'absolute', bottom: 32, left: '50%',
      transform: 'translateX(-50%)',
      background: 'var(--glass-bg)',
      color: 'var(--text-main)', padding: '12px 32px',
      borderRadius: 12, display: 'flex', gap: 32,
      fontSize: 13, zIndex: 1000,
      boxShadow: 'var(--shadow-lg)',
      backdropFilter: 'var(--glass-blur)',
      border: 'var(--glass-border)',
    }}>
      <Stat label="Date"        value={selectedDate || '—'} />
      <Stat label="PFZ Cells"   value={pfzCells.toLocaleString()} />
      <Stat label="Nodes in PFZ" value={`${pfzNodes} / ${totalNodes}`} />
      <Stat label="Top Species" value={topDominant || '—'} style={{ textTransform: 'capitalize' }} />
    </div>
  )
}

function Stat({ label, value, style = {} }) {
  return (
    <div style={{ textAlign: 'center' }}>
      <div style={{ fontSize: 11, color: 'var(--text-muted)', fontWeight: 600, textTransform: 'uppercase', letterSpacing: '0.05em', marginBottom: 4 }}>
        {label}
      </div>
      <div style={{ fontWeight: 700, fontSize: 16, color: 'var(--text-main)', ...style }}>{value}</div>
    </div>
  )
}
