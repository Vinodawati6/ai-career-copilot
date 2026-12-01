$root = Split-Path -Parent $MyInvocation.MyCommand.Path

Write-Host "Starting AI Career Copilot Backend on http://127.0.0.1:8000 ..." -ForegroundColor Cyan
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd `"$root\backend`"; .\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000"

Write-Host "Starting AI Career Copilot Frontend on http://localhost:5173 ..." -ForegroundColor Green
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd `"$root\frontend`"; & `"C:\Program Files\nodejs\npm.cmd`" run dev"

Write-Host "Opened separate terminals for Backend (8000) and Frontend (5173)." -ForegroundColor Yellow
