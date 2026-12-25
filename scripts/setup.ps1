param(
    [switch]$Docker
)

$ErrorActionPreference = "Stop"

if ($Docker) {
    docker compose up --build
    exit
}

python -m venv .venv
& .\.venv\Scripts\python.exe -m pip install --upgrade pip
& .\.venv\Scripts\python.exe -m pip install -r requirements.txt
Push-Location frontend
npm install
Pop-Location
Write-Host "Setup complete. Run '.\scripts\run.ps1' to start PhishSentinel."
