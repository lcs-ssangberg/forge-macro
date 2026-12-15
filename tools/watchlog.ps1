param([string]$Since = (Get-Date -Format "yyyy-MM-dd HH:mm:ss"), [int]$Minutes = 30)
$log = "$env:LOCALAPPDATA\ForgeMacro\raids.log"
$pat = "raid \d summary|FAILED|ERROR|STOPPED|ALERT|boss: dead|at the door|missed|sale says|totals|finished|cycle \d+ done|rejoin: not loaded|calibration|DEAD|No Ticket|Disconnected|NO cooldown"
$end = (Get-Date).AddMinutes($Minutes)
while ((Get-Date) -lt $end) {
    try {
        $lines = Get-Content $log -Tail 400 -ErrorAction Stop | Where-Object { $_ -match '^\d{4}-\d\d-\d\d \d\d:\d\d:\d\d ' -and $_.Substring(0,19) -gt $Since }
        foreach ($l in $lines) { if ($l -match $pat) { $l.Substring(0, [Math]::Min(170, $l.Length)) } }
        if ($lines) { $Since = ($lines | Select-Object -Last 1).Substring(0,19) }
    } catch {}
    Start-Sleep -Seconds 15
}
