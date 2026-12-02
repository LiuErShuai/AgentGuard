param([ValidateSet('production','development')][string]$Mode,[string]$RuntimeDirectory)
. (Join-Path $PSScriptRoot 'local-common.ps1')
if (!$Mode) {
    $state = Read-State (Get-RuntimePath $RuntimeDirectory)
    $Mode = if ($state) { $state.mode } else { 'production' }
}
& (Join-Path $PSScriptRoot 'stop.ps1') -RuntimeDirectory $RuntimeDirectory
& (Join-Path $PSScriptRoot 'start.ps1') -RuntimeDirectory $RuntimeDirectory -Mode $Mode
