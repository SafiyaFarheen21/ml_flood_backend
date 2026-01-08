import { BrowserRouter, Routes, Route } from 'react-router-dom'
import { useState } from 'react'
import Layout from './components/Layout'
import Dashboard from './pages/Dashboard'
import MapPage from './pages/MapPage'
import LiveRiskPage from './pages/LiveRiskPage'

function App() {
  const [apiKey, setApiKey] = useState<string>(
    import.meta.env.VITE_API_KEY || 'dev-test-key'
  )

  return (
    <BrowserRouter>
      <Layout apiKey={apiKey} setApiKey={setApiKey}>
        <Routes>
          <Route path="/" element={<Dashboard />} />
          <Route path="/map" element={<MapPage />} />
          <Route path="/live" element={<LiveRiskPage />} />
        </Routes>
      </Layout>
    </BrowserRouter>
  )
}

export default App



