$log = "G:\Romul\logs\weekend\evolve.out.log"
$err = "G:\Romul\logs\weekend\evolve.err.log"
Write-Host "=== PROCESS ==="
Get-Process -Id 30224 -ErrorAction SilentlyContinue |
  Select-Object Id, StartTime, @{N="RAM_MB";E={[math]::Round($_.WorkingSet64/1MB)}}
Write-Host ""
Write-Host "=== LAST TIMESTAMPED LINES ==="
Get-Content $log -Tail 8 -Encoding UTF8
Write-Host ""
Write-Host "=== DATA FILES (real progress) ==="
Get-ChildItem G:\Romul\data -File |
  Sort-Object LastWriteTime -Descending |
  Select-Object -First 6 Name, Length, LastWriteTime
Write-Host ""
Write-Host "=== ERRORS ==="
if ((Get-Item $err).Length -gt 0) {
  Get-Content $err -Tail 15 -Encoding UTF8
} else { Write-Host "none" }
Write-Host ""
Write-Host "=== OLLAMA ==="
try {
  (Invoke-RestMethod http://localhost:11434/api/ps).models |
    Select-Object name, @{N="RAM_GB";E={[math]::Round($_.size/1GB,1)}}, expires_at
} catch { Write-Host "ollama not responding" }
