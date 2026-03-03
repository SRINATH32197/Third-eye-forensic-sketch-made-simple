# Ultra-Luxury UI Startup Script
# Starts both Backend API and React UI

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  🚀 Starting Sketch-to-Face System" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# Start Backend API in new window
Write-Host "📡 Starting Backend API..." -ForegroundColor Yellow
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd 'e:\final year'; python api.py"

# Wait a bit for API to start
Start-Sleep -Seconds 3

# Start React UI in new window  
Write-Host "🎨 Starting React UI..." -ForegroundColor Yellow
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd 'e:\final year\ui'; npm run dev"

# Wait for UI to start
Start-Sleep -Seconds 5

Write-Host ""
Write-Host "========================================" -ForegroundColor Green
Write-Host "  ✅ Both servers starting!" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Green
Write-Host ""
Write-Host "Backend API: http://localhost:8000" -ForegroundColor White
Write-Host "React UI:    http://localhost:5173" -ForegroundColor White
Write-Host ""
Write-Host "Opening browser..." -ForegroundColor Yellow

# Wait a bit more then open browser
Start-Sleep -Seconds 3
Start-Process "http://localhost:5173"

Write-Host ""
Write-Host "✨ Enjoy the ultra-luxury interface! ✨" -ForegroundColor Magenta
