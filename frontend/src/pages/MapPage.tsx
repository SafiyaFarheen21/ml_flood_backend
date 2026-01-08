import { useEffect, useState, useMemo } from 'react'
import { MapContainer, TileLayer, CircleMarker, useMap, Tooltip as LeafletTooltip } from 'react-leaflet'
import { useQuery } from '@tanstack/react-query'
import { predictGrid, explainPoint, GridPrediction } from '../api/predict'
import { getApiKey } from '../api/client'
import L from 'leaflet'
import 'leaflet/dist/leaflet.css'
import { BarChart, Bar, XAxis, YAxis, ResponsiveContainer, Cell, PieChart, Pie } from 'recharts'
import { motion, AnimatePresence } from 'framer-motion'
import { Info, AlertCircle, Droplets, Map as MapIcon, ChevronRight } from 'lucide-react'

// Fix for default marker icons
if (typeof window !== 'undefined') {
  delete (L.Icon.Default.prototype as any)._getIconUrl
  L.Icon.Default.mergeOptions({
    iconRetinaUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/images/marker-icon-2x.png',
    iconUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/images/marker-icon.png',
    shadowUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/images/marker-shadow.png',
  })
}

const INDIA_BBOX = {
  lat_min: 8.0,
  lat_max: 37.0,
  lon_min: 68.0,
  lon_max: 97.0,
}

interface MapControllerProps {
  onBoundsChange: (bounds: L.LatLngBounds) => void
}

const MapController = ({ onBoundsChange }: MapControllerProps) => {
  const map = useMap()
  useEffect(() => {
    const updateBounds = () => onBoundsChange(map.getBounds())
    map.on('moveend', updateBounds)
    map.on('zoomend', updateBounds)
    updateBounds()
    return () => {
      map.off('moveend', updateBounds)
      map.off('zoomend', updateBounds)
    }
  }, [map, onBoundsChange])
  return null
}

const MapPage = () => {
  const [bounds, setBounds] = useState<L.LatLngBounds | null>(null)
  const [selectedCell, setSelectedCell] = useState<(GridPrediction & { lat: number; lon: number }) | null>(null)

  const { data: predictions, isLoading: prefLoading } = useQuery({
    queryKey: ['grid-predictions', bounds?.toBBoxString()],
    queryFn: async () => {
      if (!bounds) return null
      const res = 15
      const points: number[][] = []
      const latMin = Math.max(bounds.getSouth(), INDIA_BBOX.lat_min)
      const latMax = Math.min(bounds.getNorth(), INDIA_BBOX.lat_max)
      const lonMin = Math.max(bounds.getWest(), INDIA_BBOX.lon_min)
      const lonMax = Math.min(bounds.getEast(), INDIA_BBOX.lon_max)
      if (latMin > latMax || lonMin > lonMax) return null
      const latStep = (latMax - latMin) / res
      const lonStep = (lonMax - lonMin) / res
      for (let i = 0; i <= res; i++) {
        for (let j = 0; j <= res; j++) {
          points.push([latMin + i * latStep, lonMin + j * lonStep])
        }
      }
      return await predictGrid(points, getApiKey())
    },
    enabled: !!bounds,
    staleTime: 60000,
  })

  const { data: shapData, isLoading: shapLoading } = useQuery({
    queryKey: ['explain-point', selectedCell?.lat, selectedCell?.lon],
    queryFn: async () => {
      if (!selectedCell) return null
      return await explainPoint({ lat: selectedCell.lat, lon: selectedCell.lon }, getApiKey())
    },
    enabled: !!selectedCell,
  })

  const riskStats = useMemo(() => {
    if (!predictions?.predictions) return null
    const counts = { High: 0, Medium: 0, Low: 0 }
    predictions.predictions.forEach(p => {
      const level = p.risk_level as 'High' | 'Medium' | 'Low'
      if (counts[level] !== undefined) counts[level]++
      else counts.Low++
    })
    return [
      { name: 'High', value: counts.High, color: '#ef4444' },
      { name: 'Medium', value: counts.Medium, color: '#f59e0b' },
      { name: 'Low', value: counts.Low, color: '#10b981' },
    ]
  }, [predictions])

  const shapChartData = useMemo(() => {
    if (!shapData) return []
    return shapData.feature_names.map((name, i) => ({
      name: name.replace(/_/g, ' '),
      value: shapData.shap_values[i],
    })).sort((a, b) => Math.abs(b.value) - Math.abs(a.value)).slice(0, 6)
  }, [shapData])

  return (
    <div className="h-[calc(100vh-120px)] flex flex-col lg:flex-row gap-6 p-2">
      {/* Map Section */}
      <div className="flex-1 relative rounded-3xl overflow-hidden border-4 border-white shadow-[0_20px_50px_rgba(0,0,0,0.1)]">
        <MapContainer
          center={[22.5, 82.5]}
          zoom={5}
          minZoom={4}
          maxBounds={[[5, 65], [40, 100]]}
          style={{ height: '100%', width: '100%' }}
          className="z-0"
          preferCanvas={true}
        >
          <TileLayer url="https://{s}.basemaps.cartocdn.com/rastertiles/voyager_nolabels/{z}/{x}/{y}{r}.png" />
          <TileLayer url="https://{s}.basemaps.cartocdn.com/rastertiles/voyager_only_labels/{z}/{x}/{y}{r}.png" opacity={0.6} />
          <MapController onBoundsChange={setBounds} />

          {predictions?.predictions?.filter(p => !p.is_water).map((pred, idx) => {
            const level = pred.risk_level ?? 'Low'
            const color = level === 'High' ? '#ef4444' : level === 'Medium' ? '#f59e0b' : '#10b981'
            return (
              <CircleMarker
                key={`${idx}-${pred.lat}`}
                center={[pred.lat!, pred.lon!]}
                radius={level === 'High' ? 8 : 5}
                pathOptions={{
                  fillColor: color,
                  fillOpacity: 0.8,
                  color: level === 'High' ? '#fff' : color,
                  weight: level === 'High' ? 2 : 1,
                }}
                eventHandlers={{ click: () => setSelectedCell({ ...pred } as any) }}
              >
                {level === 'High' && <LeafletTooltip>High Alert Zone</LeafletTooltip>}
              </CircleMarker>
            )
          })}
        </MapContainer>

        {/* Floating Controls Overlay */}
        <div className="absolute top-6 left-6 z-[1000] flex flex-col gap-3">
          <div className="bg-white/80 backdrop-blur-xl p-4 rounded-2xl shadow-xl border border-white/40 flex items-center gap-4">
            <div className="w-10 h-10 rounded-full bg-blue-600 flex items-center justify-center text-white shadow-lg shadow-blue-200">
              <MapIcon className="w-5 h-5" />
            </div>
            <div>
              <h4 className="font-bold text-gray-800 leading-tight">Spatial Analysis</h4>
              <p className="text-[10px] text-gray-500 uppercase font-black tracking-widest">Active Grid v2.4</p>
            </div>
          </div>
        </div>

        {prefLoading && (
          <div className="absolute inset-0 bg-white/40 backdrop-blur-[2px] z-[2000] flex items-center justify-center">
            <div className="flex flex-col items-center gap-4">
              <div className="w-12 h-12 border-4 border-blue-600 border-t-transparent rounded-full animate-spin"></div>
              <p className="font-black text-blue-900 text-xs uppercase tracking-widest">Scanning India...</p>
            </div>
          </div>
        )}
      </div>

      {/* Side Intelligence Panel */}
      <div className="w-full lg:w-[450px] flex flex-col gap-4 overflow-y-auto pr-2 custom-scrollbar">
        {/* Risk Spectrum Card */}
        <motion.div initial={{ opacity: 0, scale: 0.9 }} animate={{ opacity: 1, scale: 1 }} className="bg-white rounded-3xl p-6 shadow-xl border border-gray-100">
          <div className="flex justify-between items-center mb-6">
            <h3 className="font-black text-gray-800 uppercase tracking-tighter text-lg">Inundation Spectrum</h3>
            <Info className="w-5 h-5 text-gray-300" />
          </div>

          <div className="flex items-center gap-6 h-40">
            <div className="w-1/2 h-full">
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie data={riskStats || []} innerRadius={35} outerRadius={55} paddingAngle={4} dataKey="value">
                    {riskStats?.map((entry, i) => <Cell key={i} fill={entry.color} />)}
                  </Pie>
                </PieChart>
              </ResponsiveContainer>
            </div>
            <div className="w-1/2 space-y-3">
              {riskStats?.map((s, i) => (
                <div key={i} className="flex items-center justify-between">
                  <div className="flex items-center gap-2">
                    <div className="w-2 h-2 rounded-full" style={{ background: s.color }} />
                    <span className="text-xs font-bold text-gray-600">{s.name}</span>
                  </div>
                  <span className="text-sm font-black text-gray-900">{s.value}</span>
                </div>
              ))}
            </div>
          </div>
        </motion.div>

        {/* Dynamic Detail View */}
        <AnimatePresence mode="wait">
          {selectedCell ? (
            <motion.div key="selected" initial={{ opacity: 0, y: 30 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: -30 }} className="flex-1 space-y-4">
              <div className={`p-6 rounded-3xl border-4 text-white shadow-2xl relative overflow-hidden ${selectedCell.risk_score >= 0.7 ? 'bg-red-600 border-red-500' : selectedCell.risk_score >= 0.3 ? 'bg-amber-500 border-amber-400' : 'bg-green-600 border-green-500'}`}>
                <div className="absolute -right-4 -top-4 opacity-20"><AlertCircle className="w-32 h-32" /></div>
                <div className="relative z-10">
                  <p className="text-xs font-black uppercase tracking-widest opacity-80 mb-1">Target Analysis</p>
                  <h2 className="text-4xl font-black mb-4">{(selectedCell.risk_score * 100).toFixed(0)}<span className="text-lg opacity-60">%</span></h2>
                  <div className="flex gap-4">
                    <div className="bg-white/20 backdrop-blur-md px-4 py-2 rounded-xl">
                      <p className="text-[10px] uppercase font-bold opacity-70">Depth</p>
                      <p className="text-lg font-black">{selectedCell.depth.toFixed(2)}m</p>
                    </div>
                    <div className="bg-white/20 backdrop-blur-md px-4 py-2 rounded-xl">
                      <p className="text-[10px] uppercase font-bold opacity-70">Region</p>
                      <p className="text-lg font-black">{selectedCell.lat > 25 ? 'North' : 'South'} India</p>
                    </div>
                  </div>
                </div>
              </div>

              <div className="bg-gray-50 rounded-3xl p-6 border border-gray-100">
                <div className="flex items-center justify-between mb-6">
                  <h4 className="font-black text-gray-700 uppercase text-xs tracking-widest flex items-center gap-2">
                    <Droplets className="w-4 h-4 text-blue-500" />
                    Causal Influence (SHAP)
                  </h4>
                  <ChevronRight className="w-4 h-4 text-gray-300" />
                </div>

                {shapLoading ? (
                  <div className="h-40 flex items-center justify-center animate-pulse"><div className="w-full h-4 bg-gray-200 rounded-full mx-10" /></div>
                ) : (
                  <div className="h-48">
                    <ResponsiveContainer width="100%" height="100%">
                      <BarChart layout="vertical" data={shapChartData} margin={{ left: 5, right: 20 }}>
                        <XAxis type="number" hide />
                        <YAxis type="category" dataKey="name" width={80} tick={{ fontSize: 9, fontWeight: 700 }} axisLine={false} tickLine={false} />
                        <Bar dataKey="value" radius={[0, 4, 4, 0]} barSize={12}>
                          {shapChartData.map((e, i) => <Cell key={i} fill={e.value > 0 ? '#ef4444' : '#3b82f6'} />)}
                        </Bar>
                      </BarChart>
                    </ResponsiveContainer>
                  </div>
                )}
                <p className="text-[9px] text-center text-gray-400 font-bold uppercase mt-4">Red: Increases Risk | Blue: Stabilizing Factors</p>
              </div>
              <button onClick={() => setSelectedCell(null)} className="w-full py-4 text-gray-400 hover:text-gray-600 font-bold text-xs uppercase tracking-widest transition-colors">Clear Selection</button>
            </motion.div>
          ) : (
            <motion.div key="empty" initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="flex-1 flex flex-col items-center justify-center text-center p-12 bg-gray-50 rounded-3xl border-2 border-dashed border-gray-200">
              <div className="w-20 h-20 bg-white rounded-full flex items-center justify-center shadow-lg mb-6"><MapIcon className="w-10 h-10 text-gray-300" /></div>
              <h3 className="font-bold text-gray-800 mb-2">Sensor Hub Idle</h3>
              <p className="text-xs text-gray-500 leading-relaxed">Select any high-intensity marker on the Indian map to initialize deep-packet causal analysis.</p>
            </motion.div>
          )}
        </AnimatePresence>
      </div>
    </div>
  )
}

export default MapPage
