import React, { useEffect, useRef } from 'react'
import L from 'leaflet'

// Fix Leaflet marker icons in Vite
delete L.Icon.Default.prototype._getIconUrl
L.Icon.Default.mergeOptions({
  iconRetinaUrl: 'https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon-2x.png',
  iconUrl:       'https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon.png',
  shadowUrl:     'https://unpkg.com/leaflet@1.9.4/dist/images/marker-shadow.png',
})

const INDIA_CENTER = [15.5, 80.0]
const INDIA_ZOOM   = 5

export default function PfzMap({ pfzGeoJSON, nodes, activeSpecies, speciesList, selectedDate }) {
  const mapRef     = useRef(null)
  const mapObj     = useRef(null)
  const pfzLayer   = useRef(null)
  const nodeLayer  = useRef(null)

  // Initialise map once
  useEffect(() => {
    if (mapObj.current) return
    const map = L.map(mapRef.current, {
      center: INDIA_CENTER,
      zoom:   INDIA_ZOOM,
      zoomControl: true,
    })

    // Basemap — ESRI Ocean (matches INCOIS look)
    L.tileLayer(
      'https://server.arcgisonline.com/ArcGIS/rest/services/Ocean/World_Ocean_Base/MapServer/tile/{z}/{y}/{x}',
      { attribution: 'Tiles © Esri', maxZoom: 13 }
    ).addTo(map)

    // Reference tile overlay
    L.tileLayer(
      'https://server.arcgisonline.com/ArcGIS/rest/services/Ocean/World_Ocean_Reference/MapServer/tile/{z}/{y}/{x}',
      { attribution: '', maxZoom: 13, opacity: 0.6 }
    ).addTo(map)

    mapObj.current = map
  }, [])

  // Re-draw PFZ zones whenever data or active species change
  useEffect(() => {
    const map = mapObj.current
    if (!map) return

    if (pfzLayer.current) {
      map.removeLayer(pfzLayer.current)
      pfzLayer.current = null
    }

    if (!pfzGeoJSON || !pfzGeoJSON.features) return

    const speciesColorMap = Object.fromEntries(
      (speciesList || []).map(s => [s.id, s.color])
    )

    // Filter features to only those where at least one active species has high prob
    const filteredFeatures = pfzGeoJSON.features.filter(feat => {
      if (activeSpecies.length === 0) return true
      const props = feat.properties
      return activeSpecies.some(sid => (props[`prob_${sid}`] || 0) > 0.3)
    })

    const layer = L.geoJSON(
      { type: 'FeatureCollection', features: filteredFeatures },
      {
        style: feat => {
          const prob  = feat.properties.pfz_probability || 0
          const alpha = 0.3 + prob * 0.5   // 0.3–0.8 opacity
          const dom   = feat.properties.dominant_species
          const color = speciesColorMap[dom] || '#FF6B35'
          return {
            fillColor:   color,
            fillOpacity: alpha,
            color:       color,
            weight:      0.5,
            opacity:     0.8,
          }
        },
        onEachFeature: (feat, lyr) => {
          const p    = feat.properties
          const dom  = p.dominant_species || 'mixed'
          const sp   = (speciesList || []).find(s => s.id === dom)
          const name = sp ? sp.common_name : dom

          const rows = (speciesList || [])
            .filter(s => (p[`prob_${s.id}`] || 0) > 0.1)
            .sort((a, b) => (p[`prob_${b.id}`] || 0) - (p[`prob_${a.id}`] || 0))
            .map(s => `
              <tr>
                <td style="color:${s.color}">●</td>
                <td>${s.common_name}</td>
                <td style="text-align:right">${((p[`prob_${s.id}`] || 0) * 100).toFixed(0)}%</td>
              </tr>`)
            .join('')

          lyr.bindPopup(`
            <div style="min-width:200px;font-size:13px">
              <b style="color:#003366">PFZ Cell</b><br/>
              <small>${p.date || selectedDate}</small><br/><br/>
              <b>Ensemble prob:</b> ${((p.pfz_probability || 0) * 100).toFixed(1)}%<br/>
              <b>Dominant:</b> ${name}<br/><br/>
              <table style="width:100%;border-collapse:collapse">
                <tr><th></th><th style="text-align:left">Species</th><th>Prob</th></tr>
                ${rows}
              </table>
            </div>
          `)
        },
      }
    )
    layer.addTo(map)
    pfzLayer.current = layer
  }, [pfzGeoJSON, activeSpecies, speciesList, selectedDate])

  // Re-draw nodes
  useEffect(() => {
    const map = mapObj.current
    if (!map) return

    if (nodeLayer.current) {
      map.removeLayer(nodeLayer.current)
      nodeLayer.current = null
    }

    if (!nodes || nodes.length === 0) return

    const group = L.layerGroup()

    nodes.forEach(node => {
      if (!node.lat || !node.lon) return
      const inPfz = node.pfz_zone === 1
      const color = inPfz ? '#FF6B35' : '#2196F3'
      const r     = inPfz ? 5 : 3

      const circle = L.circleMarker([node.lat, node.lon], {
        radius:      r,
        fillColor:   color,
        color:       '#fff',
        weight:      1,
        opacity:     0.9,
        fillOpacity: 0.85,
      })

      circle.bindPopup(`
        <div style="font-size:13px;min-width:180px">
          <b>${node.district || node.node_id}</b><br/>
          <small>${node.state || ''}</small><br/><br/>
          <b>Status:</b>
          <span style="color:${color};font-weight:700">
            ${inPfz ? '🐟 PFZ Active' : 'No PFZ'}
          </span><br/>
          ${inPfz ? `<b>Probability:</b> ${((node.pfz_probability || 0)*100).toFixed(1)}%<br/>
          <b>Top species:</b> ${node.dominant_species || '—'}` : ''}
        </div>
      `)

      group.addLayer(circle)
    })

    group.addTo(map)
    nodeLayer.current = group
  }, [nodes])

  return (
    <div
      ref={mapRef}
      style={{ width: '100%', height: '100%' }}
    />
  )
}
