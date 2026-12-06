# Creates a desktop shortcut that starts the app (scripts\run_app.bat). Right-click it > "Pin to taskbar" for taskbar access.
$root = Split-Path -Parent $PSScriptRoot
$target = Join-Path $root "scripts\run_app.bat"
$lnk = Join-Path ([Environment]::GetFolderPath("Desktop")) "Marginalia.lnk"
$sh = New-Object -ComObject WScript.Shell
$s = $sh.CreateShortcut($lnk)
$s.TargetPath = $target
$s.WorkingDirectory = $root
$s.Description = "Marginalia - personal knowledge base"
$s.Save()
Write-Host "Shortcut created: $lnk"
