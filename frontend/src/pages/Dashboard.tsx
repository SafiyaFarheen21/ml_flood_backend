import { useQuery } from '@tanstack/react-query'
import { useNavigate } from 'react-router-dom'
import { Map, AlertTriangle, Activity, Bell, ShieldAlert, Waves } from 'lucide-react'
import KPICard from '../components/KPICard'
import { checkHealth } from '../api'
import { getApiKey } from '../api/client'
import { useState } from 'react'
import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer,
  Cell, PieChart, Pie
} from 'recharts'
import { motion } from 'framer-motion'

const regionData = [
  { name: 'Northeast', vulnerability: 85, color: '#ef4444' },
  { name: 'West Coast', vulnerability: 70, color: '#f97316' },
  { name: 'Ganga Basin', vulnerability: 60, color: '#eab308' },
  { name: 'Odisha', vulnerability: 55, color: '#3b82f6' },
  { name: 'South Interior', vulnerability: 30, color: '#22c55e' },
]

const hazardTypeData = [
  { name: 'Flash Flood', value: 400 },
  { name: 'Riverine', value: 300 },
  { name: 'Coastal', value: 200 },
  { name: 'Urban Drain', value: 150 },
]

const COLORS = ['#ef4444', '#3b82f6', '#10b981', '#f59e0b']

const Dashboard = () => {
  const navigate = useNavigate()
  const [apiKey] = useState(getApiKey())

  const { data: health, isLoading: healthLoading } = useQuery({
    queryKey: ['health'],
    queryFn: () => checkHealth(apiKey),
    refetchInterval: 30000,
  })

  return (
    <div className="space-y-8 pb-12">
      {/* Hero Section with Animation */}
      <motion.div
        initial={{ opacity: 0, y: -20 }}
        animate={{ opacity: 1, y: 0 }}
        className="text-center py-16 bg-gradient-to-br from-blue-900 via-indigo-800 to-blue-900 text-white rounded-3xl shadow-2xl relative overflow-hidden"
      >
        <div className="absolute inset-0 opacity-10 pointer-events-none">
          <Waves className="w-96 h-96 -top-20 -left-20 absolute rotate-12" />
          <Waves className="w-96 h-96 -bottom-20 -right-20 absolute -rotate-12" />
        </div>

        <h1 className="text-5xl font-black mb-4 tracking-tight">India Flood Intelligence</h1>
        <p className="text-xl mb-10 opacity-80 max-w-2xl mx-auto">
          Next-generation hybrid ML system for precise flood risk monitoring,
          regional vulnerability analysis, and real-time alerts.
        </p>
        <div className="flex justify-center gap-4">
          <button
            onClick={() => navigate('/map')}
            className="bg-white text-blue-900 px-10 py-4 rounded-2xl font-bold hover:scale-105 transition-all shadow-xl flex items-center gap-3"
          >
            <Map className="w-6 h-6" />
            Launch Hazards Map
          </button>
          <button
            onClick={() => navigate('/live')}
            className="bg-blue-700/30 backdrop-blur-md border border-white/20 text-white px-10 py-4 rounded-2xl font-bold hover:bg-blue-700/50 transition-all flex items-center gap-3"
          >
            <Activity className="w-6 h-6" />
            Live Monitor
          </button>
        </div>
      </motion.div>

      {/* KPI Cards Section */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-8">
        <KPICard
          title="Regional Vulnerability"
          value="CRITICAL"
          icon={ShieldAlert}
          subtitle="Active Monsoon Phase"
          className="border-red-100 bg-red-50/30"
        />
        <KPICard
          title="Active Alerts"
          value="12 Regions"
          icon={Bell}
          subtitle="Assam & Kerala under watch"
          className="border-amber-100 bg-amber-50/30"
        />
        <KPICard
          title="Engine Status"
          value={healthLoading ? 'Initializing...' : health?.status === 'ok' ? 'Operational' : 'Critical Failure'}
          icon={Activity}
          subtitle={health?.status === 'ok' ? 'Hybrid Model v0.3 active' : 'Check backend connection'}
          className={health?.status === 'ok' ? 'border-green-100 bg-green-50/30' : 'border-red-100 bg-red-50/30'}
        />
      </div>

      {/* Visualizations Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
        {/* Regional Breakdown */}
        <motion.div
          initial={{ opacity: 0, x: -20 }}
          animate={{ opacity: 1, x: 0 }}
          transition={{ delay: 0.2 }}
          className="card p-8"
        >
          <div className="flex justify-between items-center mb-6">
            <h3 className="text-xl font-bold text-gray-800">Regional Flood Susceptibility</h3>
            <span className="text-xs font-semibold px-2 py-1 bg-gray-100 rounded text-gray-500 uppercase tracking-widest">Active Model</span>
          </div>
          <div className="h-80 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={regionData} layout="vertical" margin={{ left: 20 }}>
                <CartesianGrid strokeDasharray="3 3" horizontal={false} opacity={0.3} />
                <XAxis type="number" hide />
                <YAxis dataKey="name" type="category" axisLine={false} tickLine={false} width={100} tick={{ fill: '#374151', fontSize: 13 }} />
                <Tooltip
                  cursor={{ fill: 'rgba(0,0,0,0.05)' }}
                  contentStyle={{ borderRadius: '12px', border: 'none', boxShadow: '0 10px 15px -3px rgba(0,0,0,0.1)' }}
                />
                <Bar dataKey="vulnerability" radius={[0, 8, 8, 0]} barSize={32}>
                  {regionData.map((entry, index) => (
                    <Cell key={`cell-${index}`} fill={entry.color} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </motion.div>

        {/* Hazard Types */}
        <motion.div
          initial={{ opacity: 0, x: 20 }}
          animate={{ opacity: 1, x: 0 }}
          transition={{ delay: 0.3 }}
          className="card p-8"
        >
          <h3 className="text-xl font-bold text-gray-800 mb-6 text-center">Inundation Category Share</h3>
          <div className="h-80 w-full flex items-center justify-center">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={hazardTypeData}
                  cx="50%"
                  cy="50%"
                  innerRadius={60}
                  outerRadius={100}
                  paddingAngle={5}
                  dataKey="value"
                  label={({ name, percent }) => `${name} ${(percent * 100).toFixed(0)}%`}
                >
                  {hazardTypeData.map((entry, index) => (
                    <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                  ))}
                </Pie>
                <Tooltip />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </motion.div>
      </div>

      {/* System Health / Connection Status */}
      <motion.div
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        transition={{ delay: 0.4 }}
        className="card border-0 bg-gray-900 text-white overflow-hidden"
      >
        <div className="flex flex-col md:flex-row items-center justify-between p-8 gap-6">
          <div className="space-y-2">
            <h4 className="text-lg font-bold flex items-center gap-2">
              <span className={`w-3 h-3 rounded-full ${health?.status === 'ok' ? 'bg-green-500 shadow-[0_0_12px_rgba(34,197,94,0.8)]' : 'bg-red-500 animate-pulse'}`}></span>
              Backend Intelligence Hub
            </h4>
            <p className="text-gray-400 text-sm">
              Endpoint: <code className="text-indigo-400">{import.meta.env.VITE_API_URL || 'http://127.0.0.1:8080'}</code>
            </p>
          </div>
          {health?.status !== 'ok' && (
            <div className="flex items-center gap-3 bg-red-900/30 border border-red-500/30 px-6 py-3 rounded-2xl">
              <AlertTriangle className="text-red-500 w-5 h-5" />
              <div className="text-sm">
                <p className="font-bold text-red-500 uppercase tracking-tighter">Connection Lost</p>
                <p className="text-red-200/60 text-xs">Ensure backend is running on port 8080</p>
              </div>
            </div>
          )}
          <div className="grid grid-cols-2 gap-4">
            <div className="text-center p-3 bg-white/5 rounded-xl border border-white/10">
              <p className="text-xs text-gray-500 mb-1">Inference Latency</p>
              <p className="font-mono text-xl">124ms</p>
            </div>
            <div className="text-center p-3 bg-white/5 rounded-xl border border-white/10">
              <p className="text-xs text-gray-500 mb-1">Nodes Active</p>
              <p className="font-mono text-xl">1,240</p>
            </div>
          </div>
        </div>
      </motion.div>
    </div>
  )
}

export default Dashboard

