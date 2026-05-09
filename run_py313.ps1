$ErrorActionPreference = "Stop"

if (-not (Test-Path ".\.venv\Scripts\python.exe")) {
    Write-Host "Chua co .venv. Dang tao moi truong Python 3.13..."
    & .\setup_py313.ps1
}

& .\.venv\Scripts\python.exe app.py
