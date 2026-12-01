Set-Location (Split-Path $PSScriptRoot -Parent)
Push-Location backend
& '.\.venv\Scripts\python.exe' -m pip install -r requirements-dev.txt
& '.\.venv\Scripts\python.exe' -m pytest -q
Pop-Location
Push-Location frontend
npm run build
npm run test
Pop-Location
