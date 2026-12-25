# phishsentinel 🛡️

PhishSentinel is a local-first simulator for vishing awareness and resistance training.

![PhishSentinel](docs/phishsentinel-banner.svg)

[![CI](https://github.com/iftiurhossen11/PhishSentinel/actions/workflows/ci.yml/badge.svg)](https://github.com/iftiurhossen11/PhishSentinel/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Docker](https://img.shields.io/badge/Docker-supported-2496ED.svg)](docker-compose.yml)

# What is PhishSentinel?

PhishSentinel is a privacy-conscious, locally deployable, text-first vishing awareness and resistance training simulator. Learners receive fictional caller prompts, submit typed responses, and receive transparent, deterministic feedback based on explainable rules.

The project is intended for cybersecurity awareness labs, ethical demonstrations, and safe local practice. It does not make phone calls, send SMS, clone voices, collect real credentials, or require an external AI API.

## Features

- Five fictional voice-phishing scenarios
- Bank/MFS, telecom, IT support, delivery, and government pressure
- Basic, Intermediate, and Advanced difficulty
- Five dialogue decisions per scenario
- English, Bangla, and Banglish response patterns
- Explainable 0–100 resistance scoring
- Independent-verification and safer-response guidance
- Live checkpoint feedback
- JSON and Markdown reports
- Anonymous SQLite progress tracking
- Critical-failure cap and incomplete-session handling
- Local-only core mode
- Responsive React interface

## Project structure

```text
PhishSentinel/
|-- backend/
|   |-- app.py
|   |-- data/
|   |-- modules/
|   `-- tests/
|-- frontend/
|   `-- src/
|-- scripts/
|-- .github/
|-- Dockerfile.backend
|-- Dockerfile.frontend
|-- docker-compose.yml
`-- README.md
```

## Architecture

```text
React frontend
      |
      | Local HTTP API + anti-CSRF protection
      v
Flask API
      |-- Dialogue state machine -> scenarios.json
      |-- Rule-based evaluator -> response_rules.json
      |-- Resistance scoring -> score_weights.json
      |-- Report generator -> JSON / Markdown
      `-- Progress store -> SQLite
```

Core classification and scoring remain fully deterministic and local. Optional Ollama integration may only paraphrase or explain existing decisions; it must never classify responses or control scores.

The Docker backend intentionally runs one Gunicorn worker because active training sessions and CSRF tokens are held in process memory. Keep one worker unless that state is moved to shared storage.

## Target platforms

- Kali Linux
- Ubuntu
- Windows 10/11
- Windows WSL
- macOS
- Docker Desktop
- Docker Engine

## Requirements

- Python 3.11+
- Python 3.13 recommended for Docker
- Node.js 20.19+ or 22.12+
- npm
- Docker optional

## Installation on Kali Linux / Ubuntu

```sh
sudo apt update
sudo apt install -y python3 python3-venv nodejs npm git
git clone https://github.com/iftiurhossen11/PhishSentinel.git
cd PhishSentinel
chmod +x scripts/setup.sh scripts/run.sh scripts/test.sh
./scripts/setup.sh
./scripts/run.sh
```

Open `http://127.0.0.1:5173`.

## Installation on Windows

PowerShell:

```powershell
Set-ExecutionPolicy -Scope Process Bypass
.\scripts\setup.ps1
.\scripts\run.ps1
```

Open `http://127.0.0.1:5173`.

## Installation on macOS

```sh
chmod +x scripts/setup.sh scripts/run.sh scripts/test.sh
./scripts/setup.sh
./scripts/run.sh
```

## Manual installation

```sh
git clone https://github.com/iftiurhossen11/PhishSentinel.git
cd PhishSentinel
python -m venv .venv
```

Activate the environment:

```powershell
# Windows
.\\.venv\\Scripts\\Activate.ps1
```

```sh
# macOS/Linux
source .venv/bin/activate
```

Install and run:

```sh
python -m pip install --upgrade pip
python -m pip install -r requirements-dev.txt
python backend/app.py
```

In another terminal:

```sh
cd frontend
npm ci
npm run dev
```

The frontend build requires Node.js 20.19+ or 22.12+. If your operating
system package repository provides an older Node.js release, upgrade Node.js
before running the setup script.

## Docker installation

```sh
docker compose up --build
```

The frontend is available at `http://127.0.0.1:5173` and the backend at `http://127.0.0.1:5000`. Compose publishes loopback-only ports.

Stop the environment:

```sh
docker compose down
```

## Scoring rules

Base score:

```text
max(0, 100 - sum of distinct applicable deductions)
```

| Penalty | Deduction |
|---|---:|
| Discloses a simulated credential or verification code | 35 |
| Agrees to an unverified payment, transfer, or remote access | 25 |
| No independent verification after a high-risk request | 15 |
| Ignores a warning sign and continues compliance | 10 |

A cautious pause, refusal, independent verification, or safe ending receives no applicable caution penalty.

Critical-failure rule:

- Disclosure or unsafe action: final score is capped at 49
- Otherwise: final score equals base score

Bands:

- 80–100: Strong Resistance
- 50–79: Needs Caution
- 0–49: High-Risk Decisions
- More than 30% uncertain responses: Incomplete with no score or band

## Privacy and security

- Never enter real passwords, OTPs, PINs, bank details, card details, or national IDs
- Secret-like input is masked before processing
- Raw learner responses are not stored
- SQLite writes use parameterized SQL
- Mutating API calls require anti-CSRF tokens
- CORS and Origin checks restrict browser access
- Request size and text length are limited
- Sessions expire after 30 minutes by default
- Docker containers run the backend as a non-root user
- Core mode does not require network access beyond local HTTP

## Testing

```sh
python -m pytest backend/tests -q
```

Windows helper:

```powershell
.\scripts\test.ps1
```

macOS/Linux helper:

```sh
./scripts/test.sh
```

The tests cover dialogue transitions, scenario completeness, multilingual classification, macro-F1/unsafe recall thresholds, deterministic scoring, critical-failure capping, uncertain sessions, input validation, privacy masking, and API health.

## Security checks

```sh
python -m bandit -r backend -ll
python -m pip_audit -r requirements-dev.txt
cd frontend
npm audit --audit-level=high
```

## Optional Ollama

Ollama support is disabled by default. If enabled in a future release, it may only:

- rephrase pre-approved feedback
- explain existing deterministic decisions
- run locally

It must never classify responses or modify scoring.

## Ethical use

PhishSentinel is a defensive training simulator. Use it only for authorized awareness education and approved cybersecurity demonstrations.

Do not use this project to collect real credentials, location data, personal information, or payment information.

## License

Released under the [MIT License](LICENSE).

## Contributing

Contributions are governed by [CONTRIBUTING.md](CONTRIBUTING.md). Security issues should follow [SECURITY.md](SECURITY.md).
