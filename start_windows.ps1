# Start the app. PC: http://localhost:8000   Phone (same Wi-Fi): http://<PC-IP>:8000
Set-Location "$PSScriptRoot\backend"
$ip = (Get-NetIPAddress -AddressFamily IPv4 | Where-Object { $_.IPAddress -notmatch '^(127|169)\.' } | Select-Object -First 1).IPAddress
Write-Host "PC:    http://localhost:8000" -ForegroundColor Cyan
Write-Host "Phone: http://$($ip):8000" -ForegroundColor Cyan
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 0.0.0.0 --port 8000
