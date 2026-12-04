param([Parameter(Mandatory)][string]$Bundle,[Parameter(Mandatory)][string]$Destination)
. (Join-Path $PSScriptRoot 'local-common.ps1')
$bundlePath = Get-ProjectPath $Bundle
$destinationPath = Get-ProjectPath $Destination
Invoke-Backend @('-m','app.core.data_bundle','restore',$destinationPath,'--bundle',$bundlePath)
Write-Output "Verified recovery in new directory: $destinationPath"
