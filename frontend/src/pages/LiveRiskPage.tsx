import { useEffect, useState } from 'react'
import { useMutation } from '@tanstack/react-query'
import { getRealtimeRisk, RealtimeResponse, RealtimePrediction } from '../api/realtime'
import { getApiKey } from '../api/client'
import toast from 'react-hot-toast'
import {
  MapPin,
  Navigation,
  Activity,
  ShieldCheck,
  Droplets,
  Mountain,
  Waves,
  Info,
  ChevronRight,
  Zap
} from 'lucide-react'
import {
  AreaChart,
  Area,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
  ResponsiveContainer,
  ReferenceLine,
  Defs,
  LinearGradient
} from 'recharts'
import { useLocation, useNavigate } from 'react-router-dom'

const LiveRiskPage = () => {
  const navigate = useNavigate()
  const location = useLocation()
  const params = new URLSearchParams(location.search)
  const [lat, setLat] = useState(() => params.get('lat') || '12.97')
  const [lon, setLon] = useState(() => params.get('lon') || '77.59')
  const [data, setData] = useState<RealtimeResponse | null>(null)

  useEffect(() => {
    const query = new URLSearchParams()
    query.set('lat', lat)
    query.set('lon', lon)
    navigate(`/live?${query.toString()}`, { replace: true })
  }, [lat, lon, navigate])

  const mutation = useMutation({
    mutationFn: async () => {
      const resp = await getRealtimeRisk(Number(lat), Number(lon), getApiKey())
      setData(resp)
      return resp
    },
    onError: (err: any) => {
      const msg = err?.response?.data?.detail || 'Failed to fetch real-time risk'
      toast.error(msg)
    },
  })

  const handleUseLocation = () => {
    if (!navigator.geolocation) {
      toast.error('Geolocation not supported')
      return
    }
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        setLat(pos.coords.latitude.toFixed(4))
        setLon(pos.coords.longitude.toFixed(4))
      },
      () => toast.error('Failed to get your location')
    )
  }

  const chartData =
    data?.rainfall_chart?.values
      ? data.rainfall_chart.values.map((val, idx) => ({
        hour: idx,
        rainfall: val,
      }))
      : []

  const getTechnicalInsight = (pred: RealtimePrediction) => {
    const f = pred.current_features
    const lines = []

    if (f.dem < 100) {
      lines.push("Low elevation increases vulnerability to basin-level accumulation.")
    } else {
      lines.push("High elevation provides natural drainage advantages.")
    }

    if (f.impervious_fraction > 0.5) {
      lines.push("High urban density (concrete cover) limits natural ground absorption.")
    } else {
      lines.push("Porous land cover allows significant natural infiltration.")
    }

    if (f.sewer_capacity < 15) {
      lines.push("Limited local drainage capacity may struggle during peak surges.")
    } else {
      lines.push("Robust drainage infrastructure mitigates surface runoff risk.")
    }

    return lines
  }

  return (
    <div className="space-y-6 animate-in fade-in duration-700">
      {/* Header Section */}
      <div className="relative overflow-hidden bg-gradient-to-r from-emerald-600 to-teal-700 rounded-3xl p-8 text-white shadow-xl">
        <div className="relative z-10 flex flex-col md:flex-row md:items-center justify-between gap-6">
          <div>
            <div className="flex items-center gap-2 mb-2">
              <div className="bg-white/20 p-2 rounded-xl backdrop-blur-md">
                <Activity className="w-6 h-6" />
              </div>
              <span className="font-semibold tracking-wider text-emerald-100 uppercase text-xs">System Live</span>
            </div>
            <h2 className="text-3xl font-bold">Spatial Flood Intelligence</h2>
            <p className="text-emerald-50 text-sm opacity-90 mt-1 max-w-md">
              Real-time atmospheric and terrain analysis for granular risk monitoring.
            </p>
          </div>

          <div className="flex flex-col sm:flex-row gap-3">
            <button
              onClick={handleUseLocation}
              className="px-6 py-3 bg-white/10 hover:bg-white/20 backdrop-blur-md rounded-2xl border border-white/20 transition-all flex items-center gap-2 font-medium"
            >
              <Navigation className="w-4 h-4" />
              My Location
            </button>
            <button
              onClick={() => mutation.mutate()}
              disabled={mutation.isPending}
              className="px-8 py-3 bg-white text-emerald-700 hover:bg-emerald-50 rounded-2xl shadow-lg transition-all flex items-center gap-2 font-bold disabled:opacity-50"
            >
              <Zap className={`w-4 h-4 ${mutation.isPending ? 'animate-pulse' : ''}`} />
              {mutation.isPending ? 'Analyzing...' : 'Execute Analysis'}
            </button>
          </div>
        </div>

        {/* Decorative elements */}
        <div className="absolute -right-20 -top-20 w-64 h-64 bg-white/10 rounded-full blur-3xl"></div>
        <div className="absolute -left-20 -bottom-20 w-64 h-64 bg-emerald-400/20 rounded-full blur-3xl"></div>
      </div>

      {/* Input Coordinate Section */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <div className="bg-white p-6 rounded-3xl border-2 border-gray-100 shadow-sm flex items-center gap-4">
          <div className="bg-emerald-50 p-3 rounded-2xl text-emerald-600">
            <MapPin className="w-5 h-5" />
          </div>
          <div className="flex-1">
            <p className="text-[10px] font-bold text-gray-400 uppercase tracking-widest mb-1">Target Latitude</p>
            <input
              type="number"
              value={lat}
              onChange={(e) => setLat(e.target.value)}
              className="text-xl font-bold text-gray-700 w-full bg-transparent border-none p-0 focus:ring-0"
              step="0.0001"
            />
          </div>
        </div>
        <div className="bg-white p-6 rounded-3xl border-2 border-gray-100 shadow-sm flex items-center gap-4">
          <div className="bg-emerald-50 p-3 rounded-2xl text-emerald-600">
            <MapPin className="w-5 h-5" />
          </div>
          <div className="flex-1">
            <p className="text-[10px] font-bold text-gray-400 uppercase tracking-widest mb-1">Target Longitude</p>
            <input
              type="number"
              value={lon}
              onChange={(e) => setLon(e.target.value)}
              className="text-xl font-bold text-gray-700 w-full bg-transparent border-none p-0 focus:ring-0"
              step="0.0001"
            />
          </div>
        </div>
      </div>

      {data && data.predictions && data.predictions.length > 0 && (
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 pb-12">

          {/* Main Risk Display */}
          <div className="lg:col-span-4 space-y-6">
            <div className={`relative overflow-hidden p-8 rounded-[2rem] border-2 transition-all shadow-lg ${data.predictions[0].risk_level === 'High' ? 'bg-red-50 border-red-100' :
                data.predictions[0].risk_level === 'Medium' ? 'bg-amber-50 border-amber-100' :
                  'bg-emerald-50 border-emerald-100'
              }`}>
              <div className="flex justify-between items-start mb-6">
                <div>
                  <h4 className="text-gray-500 text-xs font-bold uppercase tracking-widest mb-1">Current Status</h4>
                  <div className={`text-3xl font-black ${data.predictions[0].risk_level === 'High' ? 'text-red-600' :
                      data.predictions[0].risk_level === 'Medium' ? 'text-amber-600' :
                        'text-emerald-600'
                    }`}>
                    {data.predictions[0].risk_level.toUpperCase()} RISK
                  </div>
                </div>
                <div className={`p-4 rounded-2xl ${data.predictions[0].risk_level === 'High' ? 'bg-red-600 text-white' :
                    data.predictions[0].risk_level === 'Medium' ? 'bg-amber-500 text-white' :
                      'bg-emerald-600 text-white'
                  }`}>
                  <Waves className="w-8 h-8" />
                </div>
              </div>

              <div className="space-y-6">
                <div className="bg-white/60 backdrop-blur-md rounded-2xl p-4 border border-white">
                  <div className="flex justify-between items-end">
                    <div>
                      <span className="text-xs text-gray-400 font-bold uppercase tracking-tighter">Inundation Prob.</span>
                      <div className="text-4xl font-black text-gray-800">{(data.predictions[0].inundation_prob * 100).toFixed(0)}%</div>
                    </div>
                    <div className="text-right">
                      <span className="text-xs text-gray-400 font-bold uppercase tracking-tighter">Flood Depth</span>
                      <div className="text-2xl font-bold text-gray-700">{data.predictions[0].flood_depth.toFixed(2)}m</div>
                    </div>
                  </div>
                </div>

                <div className="grid grid-cols-2 gap-4">
                  <div className="bg-white/40 p-4 rounded-2xl border border-white">
                    <div className="flex items-center gap-2 mb-2">
                      <Mountain className="w-3 h-3 text-gray-400" />
                      <span className="text-[10px] font-bold text-gray-400 uppercase tracking-widest">Elevation</span>
                    </div>
                    <div className="text-xl font-bold text-gray-700">{data.predictions[0].current_features.dem.toFixed(0)}m</div>
                  </div>
                  <div className="bg-white/40 p-4 rounded-2xl border border-white text-right">
                    <div className="flex items-center gap-2 mb-2 justify-end">
                      <span className="text-[10px] font-bold text-gray-400 uppercase tracking-widest">Risk Score</span>
                      <Activity className="w-3 h-3 text-gray-400" />
                    </div>
                    <div className="text-xl font-bold text-gray-700">{data.predictions[0].risk_score.toFixed(2)}</div>
                  </div>
                </div>
              </div>
            </div>

            {/* Terrain Defense Metrics */}
            <div className="bg-white p-8 rounded-[2rem] border-2 border-gray-100 shadow-sm">
              <div className="flex items-center gap-2 mb-6">
                <ShieldCheck className="w-5 h-5 text-emerald-600" />
                <h3 className="text-lg font-bold text-gray-800">Terrain Stability</h3>
              </div>

              <div className="space-y-6">
                <div>
                  <div className="flex justify-between text-xs font-bold uppercase tracking-widest text-gray-400 mb-2">
                    <span>Infiltration Potential</span>
                    <span className="text-gray-600">{((1 - data.predictions[0].current_features.impervious_fraction) * 100).toFixed(0)}%</span>
                  </div>
                  <div className="h-2 bg-gray-100 rounded-full overflow-hidden">
                    <div
                      className="h-full bg-emerald-500 rounded-full transition-all duration-1000"
                      style={{ width: `${(1 - data.predictions[0].current_features.impervious_fraction) * 100}%` }}
                    ></div>
                  </div>
                </div>
                <div>
                  <div className="flex justify-between text-xs font-bold uppercase tracking-widest text-gray-400 mb-2">
                    <span>Sewer Retention</span>
                    <span className="text-gray-600">{(data.predictions[0].current_features.sewer_capacity / 25 * 100).toFixed(0)}%</span>
                  </div>
                  <div className="h-2 bg-gray-100 rounded-full overflow-hidden">
                    <div
                      className="h-full bg-blue-500 rounded-full transition-all duration-1000"
                      style={{ width: `${(data.predictions[0].current_features.sewer_capacity / 25 * 100)}%` }}
                    ></div>
                  </div>
                </div>
                <div>
                  <div className="flex justify-between text-xs font-bold uppercase tracking-widest text-gray-400 mb-2">
                    <span>Soil Strength (CN)</span>
                    <span className="text-gray-600">{data.predictions[0].current_features.soil_cn.toFixed(0)}</span>
                  </div>
                  <div className="h-2 bg-gray-100 rounded-full overflow-hidden">
                    <div
                      className="h-full bg-amber-500 rounded-full transition-all duration-1000"
                      style={{ width: `${(data.predictions[0].current_features.soil_cn / 100 * 100)}%` }}
                    ></div>
                  </div>
                </div>
              </div>
            </div>
          </div>

          {/* Visualization & Insights Column */}
          <div className="lg:col-span-8 space-y-6">
            <div className="bg-white p-8 rounded-[2rem] border-2 border-gray-100 shadow-sm h-full flex flex-col">
              <div className="flex items-center justify-between mb-8">
                <div className="flex items-center gap-3">
                  <div className="bg-emerald-50 p-2 rounded-xl">
                    <Droplets className="w-5 h-5 text-emerald-600" />
                  </div>
                  <h3 className="text-xl font-extrabold text-gray-800">Rainfall Projection</h3>
                </div>
                <div className="flex items-center gap-4 text-xs font-bold uppercase tracking-tighter">
                  <div className="flex items-center gap-1.5 text-gray-400">
                    <div className="w-3 h-3 rounded-full bg-emerald-500/20 border border-emerald-500"></div>
                    Historical
                  </div>
                  <div className="flex items-center gap-1.5 text-emerald-600">
                    <div className="w-3 h-3 rounded-full bg-emerald-500"></div>
                    Forecast
                  </div>
                </div>
              </div>

              <div className="flex-1 min-h-[300px]">
                <ResponsiveContainer width="100%" height="100%">
                  <AreaChart data={chartData} margin={{ top: 10, right: 10, left: -20, bottom: 0 }}>
                    <defs>
                      <linearGradient id="colorRain" x1="0" y1="0" x2="0" y2="1">
                        <stop offset="5%" stopColor="#10b981" stopOpacity={0.4} />
                        <stop offset="95%" stopColor="#10b981" stopOpacity={0.05} />
                      </linearGradient>
                    </defs>
                    <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#f3f4f6" />
                    <XAxis
                      dataKey="hour"
                      axisLine={false}
                      tickLine={false}
                      tick={{ fill: '#9ca3af', fontSize: 10 }}
                      tickFormatter={(val) => val % 6 === 0 ? `${val}h` : ''}
                    />
                    <YAxis
                      axisLine={false}
                      tickLine={false}
                      tick={{ fill: '#9ca3af', fontSize: 10 }}
                    />
                    <Tooltip
                      contentStyle={{
                        borderRadius: '16px',
                        border: 'none',
                        boxShadow: '0 10px 30px rgba(0,0,0,0.1)',
                        fontWeight: 'bold'
                      }}
                      formatter={(val: number) => [`${val.toFixed(2)} mm`, 'Rainfall']}
                      labelFormatter={(label) => `t + ${label} hours`}
                    />
                    <ReferenceLine
                      x={24}
                      stroke="#10b981"
                      strokeDasharray="5 5"
                      label={{ value: 'MONITORING START', position: 'top', fill: '#10b981', fontSize: 10, fontWeight: 'bold' }}
                    />
                    <Area
                      type="monotone"
                      dataKey="rainfall"
                      stroke="#10b981"
                      strokeWidth={4}
                      fillOpacity={1}
                      fill="url(#colorRain)"
                      animationDuration={1500}
                    />
                  </AreaChart>
                </ResponsiveContainer>
              </div>

              {/* Technical Analysis Insights */}
              <div className="mt-8 pt-8 border-t border-gray-100">
                <div className="flex items-center gap-2 mb-4">
                  <Info className="w-4 h-4 text-emerald-600" />
                  <h4 className="text-sm font-black text-gray-800 uppercase tracking-widest">Executive Assessment</h4>
                </div>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  {getTechnicalInsight(data.predictions[0]).map((line, i) => (
                    <div key={i} className="flex gap-3 p-4 bg-gray-50 rounded-2xl group hover:bg-emerald-50 transition-colors cursor-default border border-transparent hover:border-emerald-100">
                      <div className="mt-1">
                        <ChevronRight className="w-4 h-4 text-emerald-500" />
                      </div>
                      <p className="text-sm text-gray-600 font-medium leading-relaxed">{line}</p>
                    </div>
                  ))}
                </div>

                {/* Educational Footer */}
                <div className="mt-6 p-4 bg-blue-50 rounded-2xl flex items-center gap-4 text-blue-800 border border-blue-100">
                  <div className="bg-blue-600 text-white p-2 rounded-xl">
                    <Waves className="w-4 h-4" />
                  </div>
                  <div>
                    <p className="text-xs font-bold leading-snug">
                      System uses a Hybrid Pipeline (SARIMA + LSTM + XGBoost) to cross-reference historical precipitation trends with current atmospheric dynamics.
                    </p>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}

export default LiveRiskPage
