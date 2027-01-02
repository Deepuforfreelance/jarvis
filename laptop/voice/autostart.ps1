# Jarvis starts as soon as you sign in to Windows, before the long row of other programs.
param([string]$Python, [string]$Voice, [string]$Folder)
$ErrorActionPreference = 'Stop'
$me = [Security.Principal.WindowsIdentity]::GetCurrent().Name
$a = New-ScheduledTaskAction -Execute $Python -Argument ('"' + $Voice + '"') -WorkingDirectory $Folder
$t = New-ScheduledTaskTrigger -AtLogOn -User $me
$s = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable -ExecutionTimeLimit ([TimeSpan]::Zero) -MultipleInstances IgnoreNew -Priority 4
$p = New-ScheduledTaskPrincipal -UserId $me -LogonType Interactive -RunLevel Limited
Register-ScheduledTask -TaskName 'Jarvis' -Description 'Starts Jarvis when you sign in.' -Action $a -Trigger $t -Settings $s -Principal $p -Force | Out-Null
'Jarvis starts when you sign in.'
