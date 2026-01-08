import { ExternalLink, Book, Mail } from 'lucide-react'

const AboutPage = () => {
  const apiUrl = import.meta.env.VITE_API_URL || 'http://127.0.0.1:8080'

  return (
    <div className="space-y-6">
      <div className="card">
        <h2 className="text-2xl font-bold mb-4">About Flood Prediction Dashboard</h2>
        <p className="text-gray-600 mb-4">
          A professional AI-powered flood risk assessment and prediction system. 
          This dashboard provides real-time flood predictions, batch processing capabilities, 
          and interactive mapping tools for flood risk analysis.
        </p>
      </div>

      <div className="card">
        <h3 className="text-lg font-semibold mb-4 flex items-center gap-2">
          <Book className="w-5 h-5" />
          Documentation
        </h3>
        <div className="space-y-2">
          <a
            href={`${apiUrl}/docs`}
            target="_blank"
            rel="noopener noreferrer"
            className="flex items-center gap-2 text-accent hover:underline"
          >
            <ExternalLink className="w-4 h-4" />
            Backend API Documentation
          </a>
          <p className="text-sm text-gray-600 mt-2">
            View the complete API documentation with interactive endpoints, request/response schemas, 
            and example requests.
          </p>
        </div>
      </div>

      <div className="card">
        <h3 className="text-lg font-semibold mb-4">Features</h3>
        <ul className="list-disc list-inside space-y-2 text-gray-600">
          <li>Interactive map with flood risk heatmap visualization</li>
          <li>Batch prediction on uploaded CSV/Parquet files</li>
          <li>Single-point prediction with scenario simulation</li>
          <li>SHAP explanations for model interpretability</li>
          <li>Model version management and admin controls</li>
          <li>Real-time dashboard with system status monitoring</li>
        </ul>
      </div>

      <div className="card">
        <h3 className="text-lg font-semibold mb-4 flex items-center gap-2">
          <Mail className="w-5 h-5" />
          Contact & Support
        </h3>
        <p className="text-gray-600">
          For issues, questions, or feature requests, please refer to the API documentation 
          or contact the development team.
        </p>
      </div>

      <div className="card">
        <h3 className="text-lg font-semibold mb-4">System Information</h3>
        <div className="space-y-2 text-sm">
          <p><strong>API URL:</strong> {apiUrl}</p>
          <p><strong>Version:</strong> 1.0.0</p>
          <p><strong>Framework:</strong> React + TypeScript + Vite</p>
        </div>
      </div>
    </div>
  )
}

export default AboutPage



