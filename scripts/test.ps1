$ErrorActionPreference = "Stop"
$testPython = if (Test-Path ".\.venv\Scripts\python.exe") { (Resolve-Path ".\.venv\Scripts\python.exe").Path } else { "python" }
& $testPython -m pytest backend/tests -q
Push-Location frontend
npm run build
npm audit --audit-level=high
Pop-Location
