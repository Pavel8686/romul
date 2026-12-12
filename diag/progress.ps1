$log = "G:\Romul\logs\weekend\evolve.out.log"
$cyc = @(Select-String -Path $log -Pattern "--- cycle (\d+)/100 ---")
$snap = @(Select-String -Path $log -Pattern "replay=")
$done = $snap.Count
$cur = 0
if ($cyc.Count -gt 0) {
  $cur = [int]$cyc[-1].Matches[0].Groups[1].Value
}
$p = Get-Process -Id 30224 -ErrorAction SilentlyContinue
$el = 0
if ($p) { $el = ((Get-Date) - $p.StartTime).TotalMinutes }
$per = 27.6
if ($done -gt 0) { $per = $el / $done }
$left = (100 - $done) * $per
Write-Host "=== PROGRESS ==="
Write-Host ("current cycle : {0}/100" -f $cur)
Write-Host ("completed     : {0}" -f $done)
Write-Host ("alive         : {0}" -f [bool]$p)
Write-Host ("elapsed       : {0:N0} min ({1:N1} h)" -f $el, ($el/60))
Write-Host ("min/cycle     : {0:N1}" -f $per)
Write-Host ("remaining     : {0:N1} h" -f ($left/60))
if ($done -gt 0) {
  Write-Host ("ETA           : {0}" -f (Get-Date).AddMinutes($left).ToString("dd.MM HH:mm"))
}
Write-Host ""
Write-Host "=== LAST SNAPSHOT ==="
if ($snap.Count -gt 0) { Write-Host $snap[-1].Line } else { Write-Host "none yet" }
Write-Host ""
Write-Host "=== FINISHED? ==="
$f = Select-String -Path $log -Pattern "AUTO-LEARN DONE"
if ($f) { Write-Host $f.Line } else { Write-Host "still running" }
