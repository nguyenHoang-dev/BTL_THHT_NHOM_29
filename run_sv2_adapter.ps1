# Script khởi chạy Integration Adapter và kiểm tra RabbitMQ Broker (Dành cho Sinh viên 2)
# Học phần: Nhập môn Tích hợp Hệ thống - Chủ đề 10
$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$PythonExe = Join-Path $ProjectRoot ".venv\Scripts\python.exe"

if (-not (Test-Path $PythonExe)) {
    Write-Host "Chưa tìm thấy .venv, đang dùng python hệ thống..." -ForegroundColor Yellow
    $PythonExe = "python"
}

Write-Host "==========================================================================" -ForegroundColor Cyan
Write-Host "   KHỞI CHẠY INTEGRATION ADAPTER - PHIÊN BẢN B (SINH VIÊN 2 PHỤ TRÁCH)   " -ForegroundColor Cyan
Write-Host "==========================================================================" -ForegroundColor Cyan

# 1. Kiểm tra RabbitMQ Port 5672
Write-Host "[1/3] Đang kiểm tra kết nối RabbitMQ Broker (Port 5672)..." -ForegroundColor Yellow
$PortTest = Test-NetConnection -ComputerName 127.0.0.1 -Port 5672 -WarningAction SilentlyContinue

if (-not $PortTest.TcpTestSucceeded) {
    Write-Host "`n[CẢNH BÁO] Cổng 5672 chưa mở! RabbitMQ Broker chưa được khởi chạy." -ForegroundColor Red
    
    # Kiểm tra xem máy có lệnh docker không
    $DockerInstalled = Get-Command docker -ErrorAction SilentlyContinue
    if ($DockerInstalled) {
        Write-Host "Phát hiện Docker! Đang khởi động RabbitMQ container qua docker compose..." -ForegroundColor Green
        Set-Location "$ProjectRoot\middleware_adapter"
        docker compose up -d
        Set-Location $ProjectRoot
        Write-Host "Chờ RabbitMQ sẵn sàng trong 5 giây..." -ForegroundColor Yellow
        Start-Sleep -Seconds 5
    } else {
        Write-Host "`nMáy chưa cài hoặc chưa bật Docker Desktop." -ForegroundColor Yellow
        Write-Host "Hướng dẫn chạy RabbitMQ:" -ForegroundColor White
        Write-Host "  1. Bật Docker Desktop và chạy: docker compose -f middleware_adapter/docker-compose.yml up -d" -ForegroundColor White
        Write-Host "  2. Hoặc cài đặt dịch vụ RabbitMQ cho Windows từ https://www.rabbitmq.com/" -ForegroundColor White
        Write-Host "  3. Giao diện quản lý Web: http://127.0.0.1:15672 (guest / guest)`n" -ForegroundColor White
    }
} else {
    Write-Host "[OK] RabbitMQ Broker đang lắng nghe tại 127.0.0.1:5672!" -ForegroundColor Green
    Write-Host "     Giao diện quản lý Web: http://127.0.0.1:15672 (guest / guest)" -ForegroundColor Green
}

# 2. Khởi chạy Integration Adapter Worker
Write-Host "[2/3] Đang mở tiến trình Integration Adapter (adapter_service.py)..." -ForegroundColor Cyan
Start-Process powershell -ArgumentList "-NoExit", "-Command", "Set-Location '$ProjectRoot'; & '$PythonExe' -m middleware_adapter.adapter_service"

Start-Sleep -Seconds 1
Write-Host "[3/3] Tiến trình Adapter đã được khởi chạy trong cửa sổ riêng!" -ForegroundColor Green
Write-Host "`nLưu ý vận hành:" -ForegroundColor White
Write-Host " - Kịch bản 1: Sửa FINANCE_TARGET_URL trong file .env khi Finance đổi cổng (ví dụ sang 5002)." -ForegroundColor Gray
Write-Host " - Kịch bản 2: Sửa FINANCE_CREDITS_FIELD_NAME=total_credits trong file .env khi Finance đổi schema." -ForegroundColor Gray
Write-Host " - Kịch bản 3 & 4: Adapter tự động giữ tin nhắn trong hàng đợi (requeue=True) khi Finance trễ hoặc tắt.`n" -ForegroundColor Gray
