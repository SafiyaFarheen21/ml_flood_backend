import { ReactNode } from 'react'
import { Link, useLocation } from 'react-router-dom'
import {
  LayoutDashboard,
  Map,
  Key,
  Activity,
} from 'lucide-react'
import { useState } from 'react'

interface LayoutProps {
  children: ReactNode
  apiKey: string
  setApiKey: (key: string) => void
}

const Layout = ({ children, apiKey, setApiKey }: LayoutProps) => {
  const location = useLocation()
  const [showKeyInput, setShowKeyInput] = useState(false)

  const navItems = [
    { path: '/', label: 'Dashboard', icon: LayoutDashboard },
    { path: '/map', label: 'Map', icon: Map },
    { path: '/live', label: 'Live Monitor', icon: Activity },
  ]

  const isActive = (path: string) => location.pathname === path

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <header className="bg-white shadow-sm border-b border-gray-200">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex justify-between items-center h-16">
            <div className="flex items-center">
              <h1 className="text-2xl font-bold text-accent">Flood Prediction</h1>
            </div>
            <div className="flex items-center gap-4">
              <button
                onClick={() => setShowKeyInput(!showKeyInput)}
                className="flex items-center gap-2 text-sm text-gray-600 hover:text-gray-900"
                title="Change API Key"
              >
                <Key className="w-4 h-4" />
                <span className="hidden sm:inline">API Key</span>
              </button>
              {showKeyInput && (
                <input
                  type="text"
                  value={apiKey}
                  onChange={(e) => setApiKey(e.target.value)}
                  placeholder="API Key"
                  className="px-3 py-1 text-sm border border-gray-300 rounded"
                  onBlur={() => setShowKeyInput(false)}
                  autoFocus
                />
              )}
            </div>
          </div>
        </div>
      </header>

      {/* Navigation */}
      <nav className="bg-white border-b border-gray-200">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex space-x-8">
            {navItems.map((item) => {
              const Icon = item.icon
              return (
                <Link
                  key={item.path}
                  to={item.path}
                  className={`
                    flex items-center gap-2 px-3 py-4 border-b-2 font-medium text-sm
                    transition-colors duration-200
                    ${isActive(item.path)
                      ? 'border-accent text-accent'
                      : 'border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300'
                    }
                  `}
                >
                  <Icon className="w-4 h-4" />
                  {item.label}
                </Link>
              )
            })}
          </div>
        </div>
      </nav>

      {/* Main Content */}
      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {children}
      </main>

      {/* Footer */}
      <footer className="bg-white border-t border-gray-200 mt-12">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6">
          <p className="text-center text-sm text-gray-500">
            Flood Prediction Dashboard © 2024
          </p>
        </div>
      </footer>
    </div>
  )
}

export default Layout



