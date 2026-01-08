import { useState } from 'react'
import { useMutation } from '@tanstack/react-query'
import { predictPoint, explainPoint } from '../api/predict'
import { getApiKey } from '../api/client'
import toast from 'react-hot-toast'
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer, BarChart, Bar } from 'recharts'

const PointPredict = () => {
  const [lat, setLat] = useState('22.5')
  const [lon, setLon] = useState('82.5')
  const [rainfall, setRainfall] = useState([10, 15, 20, 12, 8])
  const [sewerBlock, setSewerBlock] = useState(false)
  const [rainfallMultiplier, setRainfallMultiplier] = useState(1.0)

  const predictMutation = useMutation({
    mutationFn: async () => {
      // Construct feature vector (13 features as per model)
      const features = [
        rainfall[rainfall.length - 1] * rainfallMultiplier, // rainfall
        rainfall[rainfall.length - 1] * 0.2, // runoff (simplified)
        rainfall.slice(-1).reduce((a, b) => a + b, 0), // rainfall_roll1h
        rainfall.slice(-6).reduce((a, b) => a + b, 0), // rainfall_roll6h
        rainfall.reduce((a, b) => a + b, 0), // rainfall_roll24h
        rainfall.slice(-1).reduce((a, b) => a + b, 0) * 0.2, // runoff_roll1h
        rainfall.slice(-6).reduce((a, b) => a + b, 0) * 0.2, // runoff_roll6h
        rainfall.reduce((a, b) => a + b, 0) * 0.2, // runoff_roll24h
        100.0, // dem
        0.5, // flow_accumulation
        0.2, // impervious_fraction
        80.0, // soil_cn
        sewerBlock ? 5.0 : 15.0, // sewer_capacity
      ]
      return predictPoint(features, getApiKey())
    },
    onSuccess: () => {
      toast.success('Prediction completed')
    },
    onError: () => {
      toast.error('Prediction failed')
    },
  })

  const explainMutation = useMutation({
    mutationFn: async () => {
      const features = [
        rainfall[rainfall.length - 1] * rainfallMultiplier,
        rainfall[rainfall.length - 1] * 0.2,
        rainfall.slice(-1).reduce((a, b) => a + b, 0),
        rainfall.slice(-6).reduce((a, b) => a + b, 0),
        rainfall.reduce((a, b) => a + b, 0),
        rainfall.slice(-1).reduce((a, b) => a + b, 0) * 0.2,
        rainfall.slice(-6).reduce((a, b) => a + b, 0) * 0.2,
        rainfall.reduce((a, b) => a + b, 0) * 0.2,
        100.0, 0.5, 0.2, 80.0,
        sewerBlock ? 5.0 : 15.0,
      ]
      return explainPoint({ features }, getApiKey())
    },
    onError: () => {
      toast.error('SHAP explanation not available (shap package may not be installed)')
    },
  })

  const handlePredict = () => {
    predictMutation.mutate()
    explainMutation.mutate()
  }

  const addRainfall = () => {
    setRainfall([...rainfall, 10])
  }

  const removeRainfall = (index: number) => {
    setRainfall(rainfall.filter((_, i) => i !== index))
  }

  const updateRainfall = (index: number, value: number) => {
    const newRainfall = [...rainfall]
    newRainfall[index] = value
    setRainfall(newRainfall)
  }

  const rainfallData = rainfall.map((val, idx) => ({
    hour: idx + 1,
    rainfall: val * rainfallMultiplier,
  }))

  const shapData = explainMutation.data
    ? explainMutation.data.feature_names.map((name, idx) => ({
      feature: name,
      contribution: explainMutation.data.shap_values[idx],
    }))
    : []

  return (
    <div className="space-y-6">
      <div className="card">
        <h2 className="text-2xl font-bold mb-6">Single-Point Prediction & Scenario Simulator</h2>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          {/* Input Form */}
          <div className="space-y-4">
            <div>
              <label className="block text-sm font-medium mb-2">Latitude</label>
              <input
                type="number"
                value={lat}
                onChange={(e) => setLat(e.target.value)}
                className="input-field"
                step="0.0001"
              />
            </div>

            <div>
              <label className="block text-sm font-medium mb-2">Longitude</label>
              <input
                type="number"
                value={lon}
                onChange={(e) => setLon(e.target.value)}
                className="input-field"
                step="0.0001"
              />
            </div>

            <div>
              <label className="block text-sm font-medium mb-2">Recent Rainfall History (mm)</label>
              <div className="space-y-2">
                {rainfall.map((val, idx) => (
                  <div key={idx} className="flex gap-2">
                    <input
                      type="number"
                      value={val}
                      onChange={(e) => updateRainfall(idx, Number(e.target.value))}
                      className="input-field flex-1"
                      step="0.1"
                    />
                    <button
                      onClick={() => removeRainfall(idx)}
                      className="px-3 py-2 bg-red-500 text-white rounded hover:bg-red-600"
                    >
                      Remove
                    </button>
                  </div>
                ))}
                <button onClick={addRainfall} className="btn-secondary w-full">
                  Add Hour
                </button>
              </div>
            </div>

            <div>
              <label className="flex items-center gap-2">
                <input
                  type="checkbox"
                  checked={sewerBlock}
                  onChange={(e) => setSewerBlock(e.target.checked)}
                />
                <span>Sewer Blockage</span>
              </label>
            </div>

            <div>
              <label className="block text-sm font-medium mb-2">
                Rainfall Multiplier: {rainfallMultiplier}x
              </label>
              <input
                type="range"
                min="0.5"
                max="3.0"
                step="0.1"
                value={rainfallMultiplier}
                onChange={(e) => setRainfallMultiplier(Number(e.target.value))}
                className="w-full"
              />
            </div>

            <button
              onClick={handlePredict}
              disabled={predictMutation.isPending}
              className="btn-primary w-full"
            >
              {predictMutation.isPending ? 'Predicting...' : 'Predict'}
            </button>
          </div>

          {/* Results */}
          <div className="space-y-4">
            {predictMutation.isSuccess && predictMutation.data && (
              <>
                <div className="p-4 bg-blue-50 rounded-lg">
                  <h3 className="font-semibold mb-2">Prediction Results</h3>
                  <p className="text-sm">
                    <strong>Flood Depth:</strong> {predictMutation.data.depth.toFixed(4)}m
                  </p>
                  <p className="text-sm">
                    <strong>Flood Probability:</strong> {(predictMutation.data.flood_probability * 100).toFixed(1)}%
                  </p>
                </div>

                {/* Rainfall Chart */}
                <div className="h-48">
                  <ResponsiveContainer width="100%" height="100%">
                    <LineChart data={rainfallData}>
                      <CartesianGrid strokeDasharray="3 3" />
                      <XAxis dataKey="hour" />
                      <YAxis />
                      <Tooltip />
                      <Legend />
                      <Line type="monotone" dataKey="rainfall" stroke="#0ea5a4" />
                    </LineChart>
                  </ResponsiveContainer>
                </div>
              </>
            )}
          </div>
        </div>
      </div>

      {/* SHAP Explanation */}
      {explainMutation.isSuccess && shapData.length > 0 && (
        <div className="card">
          <h3 className="text-lg font-semibold mb-4">SHAP Feature Contributions</h3>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={shapData.slice(0, 10)} layout="vertical">
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis type="number" />
                <YAxis dataKey="feature" type="category" width={150} />
                <Tooltip />
                <Bar dataKey="contribution" fill="#0ea5a4" />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      )}
    </div>
  )
}

export default PointPredict
