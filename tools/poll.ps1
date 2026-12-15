param([int]$Wait = 540)
$log = "$env:LOCALAPPDATA\ForgeMacro\raids.log"
$mark = "$env:LOCALAPPDATA\ForgeMacro\poll.mark"
$sw = [Diagnostics.Stopwatch]::StartNew()
while ($sw.Elapsed.TotalSeconds -lt $Wait -and (Get-Process -Name AutoHotkey64 -ErrorAction SilentlyContinue)) { Start-Sleep 5 }
$fs = [IO.File]::Open($log, 'Open', 'Read', 'ReadWrite'); $sr = New-Object IO.StreamReader($fs, [Text.Encoding]::UTF8); $all = $sr.ReadToEnd(); $sr.Close(); $fs.Close()
$lines = $all -split "`r?`n"
$from = 0; if (Test-Path $mark) { $from = [int](Get-Content $mark) }
if ($from -gt $lines.Count) { $from = 0 }
$new = $lines[$from..($lines.Count - 1)]
Set-Content $mark $lines.Count
$new | Where-Object { $_ -match 'summary:|ERROR|STOPPED|OUT OF|rejoin:|boss: dead|FAILED|cycle \d+ done|missed the door|giving up|watchdog|: hp |dead: |resurrection' } | ForEach-Object { $_.Substring(0, [Math]::Min(150, $_.Length)) }
"last: " + ($lines | Where-Object { $_ } | Select-Object -Last 1).Substring(0,[Math]::Min(120,($lines | Where-Object { $_ } | Select-Object -Last 1).Length))
"watchdog: " + (Get-Content "$env:LOCALAPPDATA\ForgeMacro\watchdog.log" -Tail 1)
"procs: " + ((Get-Process AutoHotkey64 -ErrorAction SilentlyContinue | ForEach-Object { $_.Id }) -join ',')
