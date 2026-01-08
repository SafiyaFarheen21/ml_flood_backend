# 🚀 Complete Startup Guide

## ✅ YES - Fully Integrated!

The frontend is **100% integrated** with the backend:
- All API endpoints connected
- Authentication headers included
- Error handling in place
- Real-time data fetching

---

## 🎯 EASIEST WAY: Start Everything at Once

### Run this ONE command:

```powershell
.\START_EVERYTHING.bat
```

**This will:**
1. ✅ Check/install backend dependencies
2. ✅ Check/install frontend dependencies  
3. ✅ Train model if needed
4. ✅ Start backend on port 8080
5. ✅ Start frontend on port 3000
6. ✅ Open both in separate windows

**Then open:** `http://localhost:3000`

---

## 📋 Alternative: Start Separately

### Terminal 1: Backend

```powershell
.\START_BACKEND.bat
```

Or manually:
```powershell
.\.venv\Scripts\Activate.ps1
uvicorn src.serve.app:app --host 0.0.0.0 --port 8080
```

### Terminal 2: Frontend

```powershell
.\START_FRONTEND.bat
```

Or manually:
```powershell
cd frontend
npm install  # First time only
npm run dev
```

---

## 🔍 Verify Everything Works

1. **Backend Health:** `http://localhost:8080/health` → `{"status":"ok"}`
2. **Frontend:** `http://localhost:3000` → Dashboard loads
3. **Integration:** Dashboard shows "System Status: Online"

---

## 📁 Project Structure

```
ml_flood_backend/
├── src/                    # Backend Python code
├── artifacts/              # Trained models
├── data/                   # Training datasets
├── frontend/               # React frontend
│   ├── src/
│   │   ├── api/           # Backend API client
│   │   ├── pages/         # All pages
│   │   └── components/    # UI components
│   └── .env               # API configuration
└── START_EVERYTHING.bat    # ⭐ Use this!
```

---

## 🎨 What You Get

**Frontend Features:**
- 📊 Dashboard with KPIs and system status
- 🗺️ Interactive map with flood risk visualization
- 📤 File upload for batch predictions
- 🎯 Single-point prediction with scenarios
- ⚙️ Admin panel for model management
- 📈 Charts and SHAP explanations

**Backend Features:**
- 🧠 Trained XGBoost models
- 📡 REST API with all endpoints
- 🔐 API key authentication
- 📁 File upload handling
- 🎯 Real-time predictions

---

## 🐛 Troubleshooting

**Backend won't start:**
- Run: `.\stop_server.bat` (if exists)
- Check: Port 8080 is free
- Install: `pip install python-multipart`

**Frontend won't connect:**
- Check: `frontend/.env` exists with correct `VITE_API_URL`
- Verify: Backend is running first
- Check: Browser console for errors

**Model not found:**
- Run: `.\train_model.bat` to train on dataset.parquet

---

## 🎉 You're Ready!

Just run:
```powershell
.\START_EVERYTHING.bat
```

Then open: **http://localhost:3000**

Everything is integrated and ready to go! 🚀



