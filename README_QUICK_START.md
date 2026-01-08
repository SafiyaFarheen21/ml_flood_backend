# Quick Start Guide

## Is the Server Running?

Run this to check:
```powershell
.\server_status.bat
```

**If running:** You'll see `[✓] Server IS running` and can access:
- http://localhost:8080/docs (Interactive API docs)
- http://localhost:8080/health (Health check)

**If not running:** You'll see `[X] Server is NOT running`

---

## Start the Server

**Simple way:**
```powershell
.\run_server.bat
```

This will:
1. Check if port 8080 is busy and free it
2. Install missing dependencies
3. Start the server
4. Show you the URLs to access

**Keep the terminal window open** - closing it stops the server.

---

## What "Running" Looks Like

When the server is running, you'll see:
```
INFO:     Started server process [12345]
INFO:     Waiting for application startup.
INFO:     Application startup complete.
INFO:     Uvicorn running on http://0.0.0.0:8080 (Press CTRL+C to quit)
```

**Important:** The terminal must stay open. If you see "Application shutdown complete", the server stopped.

---

## Test It's Working

1. **Check status:** `.\server_status.bat`
2. **Start server:** `.\run_server.bat`
3. **Open browser:** Go to http://localhost:8080/docs
4. **Test health:** Click on `/health` → "Try it out" → "Execute"

You should see: `{"status":"ok"}`

---

## Common Issues

**Port 8080 busy:**
- Run `.\stop_server.bat` first
- Or use `.\run_server.bat` (it auto-stops old servers)

**Server stops immediately:**
- Check for errors in the terminal
- Make sure virtual environment is activated
- Run `pip install -r requirements.txt`

**Can't access http://localhost:8080:**
- Make sure server is running (check with `.\server_status.bat`)
- Use `localhost` not `0.0.0.0` in browser
- Try `http://127.0.0.1:8080` instead

---

## First Time Setup

If you haven't trained the model yet:
```powershell
.\setup_once.bat
```

This generates the training dataset and trains the model (takes a few minutes).

Then start the server:
```powershell
.\run_server.bat
```



