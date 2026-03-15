foreach ($port in @(8000, 5173)) {
    $conn = Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue
    if ($conn) {
        Stop-Process -Id $conn.OwningProcess -Force -ErrorAction SilentlyContinue
        Write-Host "Killed port $port (PID $($conn.OwningProcess))"
    } else {
        $line = netstat -ano | Select-String ":$port\s+\S+\s+LISTENING"
        if ($line) {
            $pid2 = ($line -split '\s+')[-1]
            Stop-Process -Id $pid2 -Force -ErrorAction SilentlyContinue
            Write-Host "Killed port $port (PID $pid2)"
        } else {
            Write-Host "Nothing found on port $port"
        }
    }
}
Write-Host "Done. Now run: python app.py"
