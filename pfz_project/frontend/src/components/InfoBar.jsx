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
      position: 'absolute', bottom: 24, left: '50%',
      transform: 'translateX(-50%)',
      background: 'rgba(0,30,80,0.88)',
      color: '#fff', padding: '8px 20px',
      borderRadius: 8, display: 'flex', gap: 24,
      fontSize: 12, zIndex: 1000,
      boxShadow: '0 2px 12px rgba(0,0,0,0.4)',
      backdropFilter: 'blur(4px)',
    }}>
      <Stat label="Date"        value={selectedDate || '—'} />
      <Stat label="PFZ Cells"   value={pfzCells.toLocaleString()} />
      <Stat label="Nodes in PFZ" value={`${pfzNodes} / ${totalNodes}`} />
      <Stat label="Top Species" value={topDominant || '—'} />
    </div>
  )
}

function Stat({ label, value }) {
  return (
    <div style={{ textAlign: 'center' }}>
      <div style={{ fontSize: 10, opacity: 0.65, textTransform: 'uppercase', letterSpacing: 1 }}>
        {label}
      </div>
      <div style={{ fontWeight: 700, fontSize: 13 }}>{value}</div>
    </div>
  )
}
