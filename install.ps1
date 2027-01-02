# Puts Jarvis on this computer, for you only. No administrator rights needed. Run it again with -Update after a new version.
#   powershell -ExecutionPolicy Bypass -File install.ps1 [-StartWithWindows] [-Update]
param([switch]$StartWithWindows, [switch]$Update, [string]$Root = (Join-Path $env:USERPROFILE '.claude'))
$ErrorActionPreference = 'Stop'
$from = Join-Path $PSScriptRoot 'laptop'; $to = Join-Path $Root 'skills\nova'; $own = Join-Path $Root 'nova-voice'; $py = Join-Path $own 'venv\Scripts\python.exe'
function Test-Tool($name) { [bool](Get-Command $name -ErrorAction SilentlyContinue) }
$missing = @(); if (-not (Test-Tool 'python')) { $missing += 'Python 3.12 or newer (python.org)' }; if (-not (Test-Tool 'claude')) { $missing += 'Claude Code (claude.com/claude-code)' }
if (-not @($env:ProgramFiles, ${env:ProgramFiles(x86)}, $env:LOCALAPPDATA | Where-Object { $_ -and (Test-Path (Join-Path $_ 'Google\Chrome\Application\chrome.exe')) })) { $missing += 'Google Chrome (Jarvis hears through it)' }
if ($missing) { Write-Host 'Please install first:'; $missing | ForEach-Object { Write-Host "  - $_" }; exit 1 }
python -c "import sys; sys.exit(sys.version_info < (3, 12))"; if ($LASTEXITCODE) { Write-Host 'Python 3.12 or newer is needed.'; exit 1 }
if ((Test-Path $to) -and -not $Update) { Write-Host "Jarvis is already in $to. Use -Update to replace the program. Your own words, chats and settings stay."; exit 1 }
New-Item -ItemType Directory -Force $own, $to | Out-Null
if (-not (Test-Path $py)) { Write-Host 'Making a Python of its own...'; python -m venv (Join-Path $own 'venv'); if ($LASTEXITCODE) { exit 1 } }
Write-Host 'Getting the voice (edge-tts)...'; & $py -m pip install --quiet --disable-pip-version-check 'edge-tts>=7,<8'; if ($LASTEXITCODE) { Write-Host 'The voice could not be downloaded. Check your internet and run this again.'; exit 1 }
Copy-Item (Join-Path $from '*') $to -Recurse -Force; Copy-Item (Join-Path $from 'voice\jarvis.ico') $own -Force
$shell = New-Object -ComObject WScript.Shell; $places = @($own); if ($StartWithWindows) { $places += [Environment]::GetFolderPath('Startup') }
foreach ($p in $places) { $s = $shell.CreateShortcut((Join-Path $p 'Jarvis.lnk')); $s.TargetPath = Join-Path $own 'venv\Scripts\pythonw.exe'; $s.Arguments = '"' + (Join-Path $to 'voice\float.py') + '"'; $s.WorkingDirectory = $own; $s.IconLocation = (Join-Path $own 'jarvis.ico') + ',0'; $s.Save() }
# The shortcut alone waits for all other programs to open first. This starts Jarvis at once; if Windows does not allow it, the shortcut still works.
if ($StartWithWindows) { try { & (Join-Path $to 'voice\autostart.ps1') -Python (Join-Path $own 'venv\Scripts\pythonw.exe') -Voice (Join-Path $to 'voice\float.py') -Folder $own } catch { Write-Host 'Jarvis starts a little after you sign in.' } }
Write-Host "Ready. Jarvis starts now and opens its settings page, where you sign in and choose what it may read. Next time open $own\Jarvis.lnk."
Start-Process (Join-Path $own 'Jarvis.lnk')
