$ErrorActionPreference = "Stop"

$backendPython = if (Test-Path ".\.venv\Scripts\python.exe") { (Resolve-Path ".\.venv\Scripts\python.exe").Path } else { "python" }
Start-Process -FilePath "powershell.exe" -ArgumentList "-NoProfile", "-Command", "Set-Location '$PWD'; & '$backendPython' backend/app.py"
Start-Sleep -Seconds 2
Set-Location frontend
npm.cmd run dev
