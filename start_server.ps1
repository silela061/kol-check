$ErrorActionPreference = "Stop"

$ProjectDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$PythonPath = "C:\Users\Og\Documents\New project\codex_n8n_blogger_summary\.venv\Scripts\python.exe"
$Port = 8000

Set-Location $ProjectDir

if (-not (Test-Path $PythonPath)) {
    Write-Host "Cannot find Python runtime:" $PythonPath -ForegroundColor Red
    Write-Host "Please ask Codex to recreate the local Python environment." -ForegroundColor Yellow
    Read-Host "Press Enter to exit"
    exit 1
}

if (-not (Test-Path ".env") -and (Test-Path ".env.example")) {
    Copy-Item ".env.example" ".env"
}

$existing = Get-NetTCPConnection -LocalAddress 127.0.0.1 -LocalPort $Port -State Listen -ErrorAction SilentlyContinue
if ($existing) {
    Write-Host "KOL Monitor is already running at http://127.0.0.1:$Port" -ForegroundColor Green
    Start-Process "http://127.0.0.1:$Port"
    Read-Host "Press Enter to close this window"
    exit 0
}

Write-Host "Starting KOL Monitor at http://127.0.0.1:$Port ..." -ForegroundColor Cyan
$arguments = @("-m", "uvicorn", "main:app", "--host", "127.0.0.1", "--port", "$Port")
Start-Process -FilePath $PythonPath -ArgumentList $arguments -WorkingDirectory $ProjectDir -WindowStyle Hidden

for ($index = 0; $index -lt 20; $index++) {
    Start-Sleep -Milliseconds 500
    try {
        $response = Invoke-WebRequest -UseBasicParsing -Uri "http://127.0.0.1:$Port/health" -TimeoutSec 2
        if ($response.StatusCode -eq 200) {
            Write-Host "KOL Monitor is running at http://127.0.0.1:$Port" -ForegroundColor Green
            Start-Process "http://127.0.0.1:$Port"
            exit 0
        }
    } catch {
        Start-Sleep -Milliseconds 300
    }
}

Write-Host "Started the background process, but health check did not respond yet." -ForegroundColor Yellow
Write-Host "Try opening http://127.0.0.1:$Port in a few seconds." -ForegroundColor Yellow
