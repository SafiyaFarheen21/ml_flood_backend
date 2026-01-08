# Flood Prediction Dashboard - Frontend

Professional React application for flood risk assessment and prediction.

## Quick Start

### Prerequisites

- Node.js 18+ and npm
- Backend server running at `http://127.0.0.1:8080` (or configure `VITE_API_URL`)

### Installation

```bash
cd frontend
npm install
```

### Environment Setup

Copy `.env.example` to `.env` and configure:

```bash
cp .env.example .env
```

Edit `.env`:
```
VITE_API_URL=http://127.0.0.1:8080
VITE_API_KEY=dev-test-key
VITE_ADMIN_KEY=dev-admin-key
VITE_MAPBOX_TOKEN=your_token_here  # Optional
```

### Development

```bash
npm run dev
```

The app will open at `http://localhost:3000`

### Build

```bash
npm run build
npm run preview
```

### Testing

```bash
npm test
npm run test:e2e
```

## Features

- **Dashboard**: System status, KPIs, and quick actions
- **Interactive Map**: Flood risk heatmap with time slider
- **Batch Upload**: Upload CSV/Parquet files for batch predictions
- **Point Prediction**: Single-point prediction with scenario simulation
- **Admin Panel**: Model management and training controls
- **SHAP Explanations**: Model interpretability visualizations

## Project Structure

```
frontend/
├── src/
│   ├── api/          # API client functions
│   ├── components/   # Reusable UI components
│   ├── pages/        # Page components
│   ├── App.tsx       # Main app component
│   └── main.tsx      # Entry point
├── public/           # Static assets
└── package.json
```

## API Integration

All API calls use the `VITE_API_URL` environment variable and include the `X-API-KEY` header from `VITE_API_KEY`.

Admin endpoints require `VITE_ADMIN_KEY`.

## Map Integration

- If `VITE_MAPBOX_TOKEN` is provided, uses Mapbox GL
- Otherwise, uses Leaflet with OpenStreetMap tiles

## Browser Support

Modern browsers (Chrome, Firefox, Safari, Edge) with ES2020 support.



