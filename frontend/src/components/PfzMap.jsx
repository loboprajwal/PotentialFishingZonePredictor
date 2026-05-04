import React, { useEffect, useRef } from 'react'
import L from 'leaflet'
import { fetchHabitatGeoJSON } from '../utils/api.js'

// Fix Leaflet marker icons in Vite
delete L.Icon.Default.prototype._getIconUrl
L.Icon.Default.mergeOptions({
  iconRetinaUrl: 'https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon-2x.png',
  iconUrl:       'https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon.png',
  shadowUrl:     'https://unpkg.com/leaflet@1.9.4/dist/images/marker-shadow.png',
})

const INDIA_CENTER = [20.0, 80.0]
const INDIA_ZOOM   = 5
const INDIA_BOUNDS = [
  [5.0, 68.1],   // Southwest coordinates
  [37.0, 97.4]   // Northeast coordinates
]

// Habitat layer style — distinct from PFZ polygons
// Uses a teal/cyan outline with light fill to represent
// env-variable-predicted suitable habitat zones
const HABITAT_STYLE = {
  fillColor:   '#00E5FF',
  fillOpacity: 0.15,
  color:       '#00BCD4',
  weight:      1.2,
  opacity:     0.75,
  dashArray:   '6 3',
}

export default function PfzMap({ pfzGeoJSON, nodes, activeSpecies, speciesList, selectedDate, mapMode }) {
  const mapRef       = useRef(null)
  const mapObj       = useRef(null)
  const pfzLayer     = useRef(null)
  const heatLayer    = useRef(null)
  const habitatLayer = useRef(null)

  // Initialise map once
  useEffect(() => {
    if (mapObj.current) return
    const map = L.map(mapRef.current, {
      center: INDIA_CENTER,
      zoom:   INDIA_ZOOM,
      minZoom: 4,
      maxZoom: 12,
      maxBounds: INDIA_BOUNDS,
      maxBoundsViscosity: 1.0,
      zoomControl: true,
    })

    // Basemap — CartoDB Voyager (clean, no bathymetry lines)
    L.tileLayer(
      'https://{s}.basemaps.cartocdn.com/rastertiles/voyager/{z}/{x}/{y}{r}.png',
      { attribution: '&copy; OpenStreetMap &copy; CARTO', maxZoom: 13 }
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
    if (heatLayer.current) {
      map.removeLayer(heatLayer.current)
      heatLayer.current = null
    }

    if (!pfzGeoJSON || !pfzGeoJSON.features) return

    const speciesColorMap = Object.fromEntries(
      (speciesList || []).map(s => [s.id, s.color])
    )

    // Filter features to only show PFZ polygons where the dominant species is currently selected
    const filteredFeatures = pfzGeoJSON.features.filter(feat => {
      if (activeSpecies.length === 0) return false
      return activeSpecies.includes(feat.properties.dominant_species)
    })

    if (mapMode === 'polygon') {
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
                <tr style="color:var(--text-muted); border-bottom: 1px solid var(--border-color);">
                  <td style="color:${s.color}; padding: 4px 0;">●</td>
                  <td style="padding: 4px 0;">${s.common_name}</td>
                  <td style="text-align:right; padding: 4px 0;">${((p[`prob_${s.id}`] || 0) * 100).toFixed(0)}%</td>
                </tr>`)
              .join('')

            lyr.bindPopup(`
              <div style="min-width:220px; padding: 16px;">
                <div style="color:var(--text-main); font-weight: 600; font-size: 14px; margin-bottom: 4px;">PFZ Cell</div>
                <div style="color:var(--text-muted); font-size: 12px; margin-bottom: 12px;">${p.date || selectedDate}</div>
                
                <div style="display:flex; justify-content: space-between; margin-bottom: 4px; font-size: 13px;">
                  <span style="color:var(--text-muted)">Ensemble prob:</span>
                  <span style="font-weight:600; color:var(--text-main)">${((p.pfz_probability || 0) * 100).toFixed(1)}%</span>
                </div>
                <div style="display:flex; justify-content: space-between; margin-bottom: 12px; font-size: 13px;">
                  <span style="color:var(--text-muted)">Dominant:</span>
                  <span style="font-weight:600; color:var(--text-main)">${name}</span>
                </div>
                
                <div style="height: 1px; background: var(--border-color); margin: 8px 0;"></div>
                
                <table style="width:100%; border-collapse:collapse; font-size: 12px; margin-top: 8px;">
                  <tr style="color:var(--text-muted); border-bottom: 1px solid var(--border-color);">
                    <th style="padding-bottom: 4px;"></th>
                    <th style="text-align:left; padding-bottom: 4px;">Species</th>
                    <th style="text-align:right; padding-bottom: 4px;">Prob</th>
                  </tr>
                  ${rows}
                </table>
              </div>
            `, { className: 'custom-popup' })
          },
        }
      )
      layer.addTo(map)
      pfzLayer.current = layer
    } else if (mapMode === 'heatmap' && L.heatLayer) {
      // Create heatmap data array: [lat, lon, intensity]
      const heatData = filteredFeatures.map(feat => {
        let latSum = 0, lonSum = 0, count = 0
        const ring = feat.geometry.coordinates[0]
        ring.forEach(coord => {
          lonSum += coord[0]
          latSum += coord[1]
          count++
        })
        const prob = feat.properties.pfz_probability || 0
        // Multiply prob by a factor to make hotspots more visible
        return [latSum / count, lonSum / count, prob * 1.5]
      })
      
      const layer = L.heatLayer(heatData, {
        radius: 30,
        blur: 20,
        maxZoom: 9,
        gradient: {0.3: 'blue', 0.5: 'lime', 0.8: 'yellow', 1.0: 'red'}
      })
      layer.addTo(map)
      heatLayer.current = layer
    }
  }, [pfzGeoJSON, activeSpecies, speciesList, selectedDate, mapMode])

  // Load & draw predicted habitat zones (env-variable based)
  useEffect(() => {
    const map = mapObj.current
    if (!map || !selectedDate) return

    // Remove existing habitat layer
    if (habitatLayer.current) {
      map.removeLayer(habitatLayer.current)
      habitatLayer.current = null
    }

    fetchHabitatGeoJSON(selectedDate)
      .then(geojson => {
        if (!geojson || !geojson.features || geojson.features.length === 0) return

        // Filter to active species only
        const activeFeatures = geojson.features.filter(feat =>
          activeSpecies.length === 0 ? false :
            activeSpecies.includes(feat.properties.dominant_species)
        )

        if (activeFeatures.length === 0) return

        const layer = L.geoJSON(
          { type: 'FeatureCollection', features: activeFeatures },
          {
            style: () => HABITAT_STYLE,
            onEachFeature: (feat, lyr) => {
              const p = feat.properties
              lyr.bindPopup(`
                <div style="min-width:200px; padding: 14px;">
                  <div style="color:#00BCD4; font-weight:700; font-size:13px; margin-bottom:6px;">
                    🌊 Predicted Habitat Zone
                  </div>
                  <div style="color:var(--text-muted); font-size:11px; margin-bottom:10px;">
                    Based on environmental variables (SST, Chl-a, Salinity, pH)
                  </div>
                  <div style="display:flex; justify-content:space-between; font-size:12px; margin-bottom:4px;">
                    <span style="color:var(--text-muted)">Habitat suitability:</span>
                    <span style="color:#00BCD4; font-weight:600">${((p.habitat_score || 0)*100).toFixed(1)}%</span>
                  </div>
                  <div style="display:flex; justify-content:space-between; font-size:12px; margin-bottom:4px;">
                    <span style="color:var(--text-muted)">Primary species:</span>
                    <span style="font-weight:600; color:var(--text-main)">${p.dominant_species || '—'}</span>
                  </div>
                  <div style="display:flex; justify-content:space-between; font-size:12px;">
                    <span style="color:var(--text-muted)">SST range:</span>
                    <span style="font-weight:600; color:var(--text-main)">${p.sst_min?.toFixed(1) || '—'}–${p.sst_max?.toFixed(1) || '—'} °C</span>
                  </div>
                </div>
              `, { className: 'custom-popup' })
            }
          }
        )
        // Add habitat layer below PFZ layer (insert at bottom of overlay pane)
        layer.addTo(map)
        if (pfzLayer.current) pfzLayer.current.bringToFront()
        habitatLayer.current = layer
      })
      .catch(() => {
        // Habitat endpoint may not exist yet — fail silently
      })
  }, [selectedDate, activeSpecies, speciesList])

  return (
    <div
      ref={mapRef}
      style={{ width: '100%', height: '100%' }}
    />
  )
}
