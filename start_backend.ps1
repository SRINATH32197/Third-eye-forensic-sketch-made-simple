# Quick Start Script - Runs FULL Backend + React UI
# Now uses Real AI Pipeline!

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  🚀 Starting Full Application (Real AI)" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# Check existing threads
Write-Host "✅ React UI: http://localhost:5173" -ForegroundColor Green
Write-Host "🛑 Make sure api_demo.py is STOPPED first!" -ForegroundColor Yellow
Write-Host ""

# Start Backend API 
Write-Host "🔧 Starting Backend API (FULL AI MODE)..." -ForegroundColor Yellow
Write-Host "   This will load AI models (takes 30-60s)..." -ForegroundColor Yellow
Write-Host ""

# Run Real Backend
python api.py
