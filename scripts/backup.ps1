param([Parameter(Mandatory)][string]$Destination,[string]$RuntimeDirectory)
. (Join-Path $PSScriptRoot 'local-common.ps1')
$folder = Get-RuntimePath $RuntimeDirectory
$destinationPath = [IO.Path]::GetFullPath($Destination)
Use-RuntimeLock $folder {
    $record = Read-State $folder
    if ($record -and @($record.processes | Where-Object { Get-OwnedProcess $_ }).Count) {
        throw 'Stop AgentGuard before a combined SQLite, Chroma and report backup.'
    }
    $config = Get-AgentGuardConfig
    Test-PortFree $config.host $config.port
    Invoke-Backend @('-m','app.core.data_bundle','backup',$destinationPath)
    Write-Output "Verified backup: $destinationPath"
}
