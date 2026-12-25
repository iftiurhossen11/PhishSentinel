param(
    [switch]$Docker
)

$ErrorActionPreference = "Stop"

if ($Docker) {
    docker compose up --build
    exit
}

$nodeCommand = Get-Command node -ErrorAction SilentlyContinue
if (-not $nodeCommand) {
    throw "Node.js 20.19+ or 22.12+ is required."
}
$nodeVersion = [version]((& node --version).TrimStart("v"))
$supportedNode = ($nodeVersion.Major -eq 20 -and $nodeVersion.Minor -ge 19) -or
    ($nodeVersion.Major -eq 22 -and $nodeVersion.Minor -ge 12) -or
    ($nodeVersion.Major -gt 22)
if (-not $supportedNode) {
    throw "Node.js 20.19+ or 22.12+ is required; found $nodeVersion."
}

python -m venv .venv
& .\.venv\Scripts\python.exe -m pip install --upgrade pip
& .\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
Push-Location frontend
npm.cmd ci
Pop-Location
Write-Host "Setup complete. Run '.\scripts\run.ps1' to start PhishSentinel."
