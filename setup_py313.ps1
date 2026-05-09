$ErrorActionPreference = "Stop"

$Python313 = "$env:LOCALAPPDATA\Programs\Python\Python313\python.exe"

if (-not (Test-Path $Python313)) {
    Write-Error "Khong tim thay Python 3.13 tai: $Python313"
}

& $Python313 --version
& $Python313 -m venv .venv
& .\.venv\Scripts\python.exe -m pip install --upgrade pip
& .\.venv\Scripts\python.exe -m pip install -r requirements.txt

Write-Host ""
Write-Host "Da tao moi truong .venv bang Python 3.13."
Write-Host "Chay app bang lenh: .\run_py313.ps1"
