# Quick Start Guide - Backend + Frontend

## Option 1: Start Both at Once (Easiest)

```powershell
.\START_BOTH.bat
```

This will:
1. Start backend on port 8080
2. Start frontend on port 3000
3. Open both in separate windows

---

## Option 2: Start Separately

### Step 1: Start Backend

```powershell
# Activate virtual environment
.\.venv\Scripts\Activate.ps1

# Start server
uvicorn src.serve.app:app --host 0.0.0.0 --port 8080
```

Or use the helper:
```powershell
.\run_server.bat
```

**Backend will be at:** `http://localhost:8080`
**API Docs at:** `http://localhost:8080/docs`

### Step 2: Start Frontend (in a NEW terminal)

```powershell
cd frontend

# First time only: Install dependencies
npm install

# Start dev server
npm run dev
```

**Frontend will be at:** `http://localhost:3000`

---

## Verify Integration

1. **Backend Health:** Open `http://localhost:8080/health` → Should show `{"status":"ok"}`
2. **Frontend:** Open `http://localhost:3000` → Should load the dashboard
3. **Check Connection:** Frontend dashboard should show "System Status: Online"

---

## Environment Variables

Make sure `frontend/.env` exists:

```env
VITE_API_URL=http://127.0.0.1:8080
VITE_API_KEY=dev-test-key
VITE_ADMIN_KEY=dev-admin-key
```

If `.env` doesn't exist, copy from example:
```powershell
cd frontend
copy .env.example .env
```

---

## Troubleshooting

**Backend not starting:**
- Check if port 8080 is busy: `netstat -ano | findstr :8080`
- Stop existing server: `.\stop_server.bat`
- Make sure virtual environment is activated

**Frontend not connecting:**
- Check `frontend/.env` has correct `VITE_API_URL`
- Make sure backend is running first
- Check browser console for errors

**Frontend build errors:**
- Run `cd frontend && npm install` again
- Delete `node_modules` and reinstall if needed

---

## Full Integration Status

✅ **Fully Integrated:**
- Frontend API client configured to use backend URL
- All endpoints wired: health, model, upload, predict, explain
- API key authentication included in all requests
- Error handling with toast notifications
- React Query for data fetching with retries

**All features work together:**
- Dashboard shows backend status
- Map fetches predictions from backend
- Upload sends files to backend
- Predictions use backend models
- Admin panel controls backend training



