# Kill Python processes on Port 8000
# Used to stop zombies or stuck servers

$port = 8000
$tcp = Get-NetTCPConnection -LocalPort $port -ErrorAction SilentlyContinue

if ($tcp) {
    $pid_val = $tcp.OwningProcess
    Write-Host "Found process on port $port (PID: $pid_val)" -ForegroundColor Yellow
    Stop-Process -Id $pid_val -Force -ErrorAction SilentlyContinue
    Write-Host "Stopped process!" -ForegroundColor Green
}
else {
    Write-Host "No process found on port $port." -ForegroundColor Cyan
}
