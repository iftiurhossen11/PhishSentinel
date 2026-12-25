# Contributing

## Development setup

Use Python 3.11+ and Node.js 20+.

```sh
./scripts/setup.sh
./scripts/run.sh
```

On Windows:

```powershell
.\scripts\setup.ps1
.\scripts\run.ps1
```

## Validation

Run the complete test suite before submitting changes:

```sh
python -m pytest backend/tests -q
cd frontend && npm run build
python -m pip_audit -r requirements.txt
npm audit --audit-level=high
```

## Pull requests

- Keep response classification and scoring deterministic.
- Do not store raw learner text.
- Do not add external AI dependencies to core mode.
- Add or update tests for behavior changes.
- Do not add real credential collection or phone/SMS features.
