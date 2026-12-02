param([Parameter(Mandatory)][string]$Bundle,[Parameter(Mandatory)][string]$Destination)
. (Join-Path $PSScriptRoot 'local-common.ps1')
$bundlePath = [IO.Path]::GetFullPath($Bundle)
$destinationPath = [IO.Path]::GetFullPath($Destination)
Invoke-Backend @('-m','app.core.data_bundle','restore',$destinationPath,'--bundle',$bundlePath)
Write-Output "Verified recovery in new directory: $destinationPath"
