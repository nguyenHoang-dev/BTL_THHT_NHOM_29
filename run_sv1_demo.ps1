# Script khởi chạy nhanh cả 2 dịch vụ Academic (:5000) và Finance (:5001) trên Windows PowerShell
$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$PythonExe = Join-Path $ProjectRoot ".venv\Scripts\python.exe"

if (-not (Test-Path $PythonExe)) {
    Write-Host "Chưa tìm thấy .venv, đang dùng python hệ thống..." -ForegroundColor Yellow
    $PythonExe = "python"
}

Write-Host "Đang mở cửa sổ Finance Service (http://127.0.0.1:5001)..." -ForegroundColor Cyan
Start-Process powershell -ArgumentList "-NoExit", "-Command", "Set-Location '$ProjectRoot'; & '$PythonExe' -m services.finance_service.app --port 5001"

Start-Sleep -Seconds 1

Write-Host "Đang mở cửa sổ Academic Service (http://127.0.0.1:5000)..." -ForegroundColor Green
Start-Process powershell -ArgumentList "-NoExit", "-Command", "Set-Location '$ProjectRoot'; & '$PythonExe' -m services.academic_service.app --port 5000"

Write-Host "`nĐã khởi chạy hoàn tất!" -ForegroundColor Green
Write-Host " - Giao diện Học vụ (Academic): http://127.0.0.1:5000"
Write-Host " - Giao diện Tài chính (Finance): http://127.0.0.1:5001"
