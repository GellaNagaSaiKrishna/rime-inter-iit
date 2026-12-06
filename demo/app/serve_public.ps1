<#
Public link to the voice demo for a few days, free: runs the app on this laptop (CPU) behind a Cloudflare quick tunnel.
Visitors need the password, and can only use a voice they upload: the A/B/C and Part 3 presets are hidden.

Needs cloudflared once:   winget install --id Cloudflare.cloudflared      (or put cloudflared.exe in demo\bin)
Start (PowerShell):       powershell -ExecutionPolicy Bypass -File demo\app\serve_public.ps1 [-Password <pw>]
Stop:                     powershell -ExecutionPolicy Bypass -File demo\app\serve_public.ps1 -Stop
Without -Password it makes one up; -NoPassword serves it with no password (anyone with the link can use it).
-AppOnly restarts only the app (e.g. to change the password) and keeps the tunnel, so the link stays the same.
Run it again after a restart or if the link stops: the address changes each time.
Keep the laptop plugged in with the lid open; while this runs it keeps Windows from sleeping.
Logs and the current link: demo\public\
#>
param([string]$Password = "", [int]$Port = 8601, [switch]$Stop, [switch]$NoPassword, [switch]$AppOnly)
$ErrorActionPreference = "Stop"
$Demo = Split-Path -Parent $PSScriptRoot
$Py = Join-Path $Demo ".venv\Scripts\python.exe"
$Run = Join-Path $Demo "public"
New-Item -ItemType Directory -Force $Run | Out-Null

function Stop-Demo([switch]$KeepTunnel) {
    Get-CimInstance Win32_Process | Where-Object {
        $c = $_.CommandLine
        $c -and (($c -like "*streamlit*run*app.py*" -and $c -like "*$Port*") -or
                 ($c -like "*demo*app*worker.py*") -or
                 (-not $KeepTunnel -and $c -like "*cloudflared*tunnel*127.0.0.1:$Port*") -or
                 (-not $KeepTunnel -and $c -like "*demo_keep_awake*"))
    } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
}

function Start-App {
    # the app, locked to uploads (presets hidden), with or without a password. XSRF/CORS off so uploads work
    # through the tunnel.
    if ($script:Password) { $env:DEMO_APP_PASSWORD = $script:Password } else { Remove-Item Env:DEMO_APP_PASSWORD -ErrorAction SilentlyContinue }
    $env:DEMO_SPEAKER_ALLOW = "none"
    $env:DEMO_ALLOW_UPLOAD = "1"
    Start-Process -FilePath $Py -WindowStyle Hidden -RedirectStandardOutput "$Run\streamlit.out.log" `
        -RedirectStandardError "$Run\streamlit.err.log" -ArgumentList @(
        "-m", "streamlit", "run", "`"$Demo\app\app.py`"", "--server.address", "127.0.0.1", "--server.port", "$Port",
        "--server.headless", "true", "--server.enableXsrfProtection", "false", "--server.enableCORS", "false",
        "--browser.gatherUsageStats", "false") | Out-Null
    $up = $false
    for ($i = 0; $i -lt 60 -and -not $up; $i++) {
        Start-Sleep 1
        try { $up = (Invoke-WebRequest "http://127.0.0.1:$Port/_stcore/health" -UseBasicParsing -TimeoutSec 2).Content -eq "ok" } catch {}
    }
    if (-not $up) { Get-Content "$Run\streamlit.err.log" -Tail 20; throw "The app did not start (see $Run\streamlit.err.log)" }
}

if ($Stop) { Stop-Demo; Remove-Item (Join-Path $Run "link.txt") -ErrorAction SilentlyContinue; "Stopped."; return }
if (-not (Test-Path $Py)) { throw "No app environment at $Py" }
if (-not $Password -and -not $NoPassword) {
    $chars = "abcdefghjkmnpqrstuvwxyz23456789".ToCharArray()
    $Password = "rime-" + (-join (1..10 | ForEach-Object { $chars | Get-Random }))
}
$PwText = if ($Password) { $Password } else { "(none: anyone with the link can use it)" }

if ($AppOnly) {
    Stop-Demo -KeepTunnel
    Start-Sleep 1
    Start-App
    $link = Join-Path $Run "link.txt"
    $url = if (Test-Path $link) { (Select-String -Path $link -Pattern "https://\S+" | Select-Object -First 1).Matches[0].Value } else { "(no tunnel running)" }
    "link: $url`npassword: $PwText`nstarted: $(Get-Date -Format s)" | Set-Content $link -Encoding UTF8
    "App restarted; link unchanged: $url  | password: $PwText"
    return
}

$Cf = (Get-Command cloudflared -ErrorAction SilentlyContinue).Source
foreach ($p in @((Join-Path $Demo "bin\cloudflared.exe"), "${env:ProgramFiles(x86)}\cloudflared\cloudflared.exe",
                 "$env:ProgramFiles\cloudflared\cloudflared.exe")) {
    if (-not $Cf -and (Test-Path $p)) { $Cf = $p }
}
if (-not $Cf) { throw "cloudflared not found. Install it with:  winget install --id Cloudflare.cloudflared  (then open a new terminal)" }

Stop-Demo
Start-Sleep 1

# 1. the app
Start-App

# 2. keep Windows awake while this runs (ES_CONTINUOUS | ES_SYSTEM_REQUIRED); closing the lid can still sleep
$ka = Join-Path $Run "demo_keep_awake.ps1"
Set-Content -Path $ka -Encoding UTF8 -Value @'
Add-Type -MemberDefinition '[DllImport("kernel32.dll")] public static extern uint SetThreadExecutionState(uint f);' -Name P -Namespace W
while ($true) { [W.P]::SetThreadExecutionState(0x80000001) | Out-Null; Start-Sleep 30 }
'@
Start-Process powershell -WindowStyle Hidden -ArgumentList @("-NoProfile", "-ExecutionPolicy", "Bypass", "-File", "`"$ka`"") | Out-Null

# 3. the tunnel: a random https://<words>.trycloudflare.com address that forwards to the app
Remove-Item "$Run\tunnel.log" -ErrorAction SilentlyContinue
Start-Process -FilePath $Cf -WindowStyle Hidden -ArgumentList @(
    "tunnel", "--no-autoupdate", "--url", "http://127.0.0.1:$Port", "--logfile", "`"$Run\tunnel.log`"") | Out-Null
$url = $null
for ($i = 0; $i -lt 90 -and -not $url; $i++) {
    Start-Sleep 1
    if (Test-Path "$Run\tunnel.log") {
        $m = Select-String -Path "$Run\tunnel.log" -Pattern "https://[a-z0-9-]+\.trycloudflare\.com" | Select-Object -First 1
        if ($m) { $url = $m.Matches[0].Value }
    }
}
if (-not $url) { Get-Content "$Run\tunnel.log" -Tail 20 -ErrorAction SilentlyContinue; throw "No tunnel address yet (see $Run\tunnel.log)" }

"link: $url`npassword: $PwText`nstarted: $(Get-Date -Format s)" | Set-Content (Join-Path $Run "link.txt") -Encoding UTF8
""
"  Public link : $url"
"  Password    : $PwText"
""
"  The first clip takes several minutes (CPU, models loading); later ones are faster. One clip at a time."
"  Saved in $Run\link.txt. Stop with:  powershell -ExecutionPolicy Bypass -File `"$PSCommandPath`" -Stop"
