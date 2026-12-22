# PostToolUse hook (Edit|Write): checks the syntax of an edited .ahk file; exit 2 shows the error to Claude.
$file = ([Console]::In.ReadToEnd() | ConvertFrom-Json).tool_input.file_path
if ($file -notlike '*.ahk' -or -not (Test-Path -LiteralPath $file)) { exit 0 }
# these are parts of raids.ahk; alone, the validator hangs or reports missing functions
if ((Split-Path $file -Leaf) -in 'boss.ahk', 'raidlib.ahk', 'raiddetect.ahk', 'OCR.ahk') { $file = Join-Path (Split-Path $file) 'raids.ahk' }
$ahk = "$env:ProgramFiles\AutoHotkey\v2\AutoHotkey64.exe"
if (-not (Test-Path $ahk)) { exit 0 }
$err = [IO.Path]::GetTempFileName()
$p = Start-Process $ahk -ArgumentList '/ErrorStdOut', '/validate', "`"$file`"" -PassThru -RedirectStandardError $err -RedirectStandardOutput "$err.out"
$null = $p.Handle   # (without it ExitCode stays empty)
$done = $p.WaitForExit(20000)
if (-not $done) { $p.Kill() }
$text = (Get-Content $err, "$err.out" -ErrorAction SilentlyContinue) -join "`n"
Remove-Item $err, "$err.out" -ErrorAction SilentlyContinue
if ($done -and $p.ExitCode -eq 0) { exit 0 }
[Console]::Error.WriteLine("AHK validation failed for ${file}: " + $(if ($done) { $text } else { 'no answer in 20 s (an error dialog?)' }))
exit 2
