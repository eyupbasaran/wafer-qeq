param(
    [ValidateSet('status','verify','start','stop')][string]$Action = 'status',
    [switch]$ConfirmStop,
    [ValidateRange(0,300)][int]$WaitSeconds = 0
)
$ErrorActionPreference = 'Stop'
$py = 'C:/Users/eyupa/AppData/Local/Programs/Python/Python311/python.exe'
$arguments = @((Join-Path $PSScriptRoot 'vm_control.py'), $Action, '--wait-seconds', [string]$WaitSeconds)
if ($ConfirmStop) { $arguments += '--confirm-stop' }
& $py @arguments
exit $LASTEXITCODE
