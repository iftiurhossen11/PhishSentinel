# Changelog

All notable changes to PhishSentinel are documented here.

## 1.0.1 - 2026-12-25

- Restricted the Docker backend to one Gunicorn worker so in-memory sessions and CSRF tokens remain available across requests
- Added an end-to-end Docker smoke test for CSRF, training sessions, and reports

## 1.0.0 - 2026-12-25

- Added five fictional vishing scenarios across three difficulties
- Added a server-side finite-state dialogue engine
- Added English, Bangla, and Banglish response classification
- Added deterministic resistance scoring and critical-failure caps
- Added privacy masking and SQLite progress tracking
- Added JSON and Markdown reports
- Added responsive React dashboard and training interface
- Added Windows, macOS, Linux, and Docker setup
- Added pytest, GitHub Actions, Bandit, pip-audit, npm audit, and Docker smoke coverage
