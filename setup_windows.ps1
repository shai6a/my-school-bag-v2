# One-time setup (PowerShell, from the project folder)
$ErrorActionPreference = "Stop"
Set-Location "$PSScriptRoot\backend"
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m playwright install chromium
Write-Host "Setup done. Run: .\start_windows.ps1" -ForegroundColor Green
