param([string]$RuntimeDirectory,[ValidateRange(1,300)][int]$WaitSeconds = 45)
. (Join-Path $PSScriptRoot 'local-common.ps1')
$folder = Get-RuntimePath $RuntimeDirectory
Use-RuntimeLock $folder {
    $record = Read-State $folder
    if (!$record) { Write-Output 'No managed AgentGuard services.'; return }
    $entries = @($record.processes)
    foreach ($entry in $entries) {
        if ((Split-Path $entry.marker) -ne $folder -or (Split-Path $entry.marker -Leaf) -notmatch '^[a-f0-9]{32}-(backend|frontend)\.stop$') {
            throw 'Invalid shutdown marker in runtime state.'
        }
        if (Get-OwnedProcess $entry) { [IO.File]::WriteAllText($entry.marker,'stop') }
    }
    $deadline = [datetime]::UtcNow.AddSeconds($WaitSeconds)
    while (@($entries | Where-Object { Get-OwnedProcess $_ }).Count) {
        if ([datetime]::UtcNow -ge $deadline) { throw 'Graceful shutdown is still pending. State retained for another check.' }
        Start-Sleep -Milliseconds 350
    }
    foreach ($entry in $entries) {
        if (Test-Path -LiteralPath $entry.marker) { Remove-Item -LiteralPath $entry.marker }
    }
    Remove-Item -LiteralPath (Join-Path $folder 'services.json')
    Write-Output 'Managed AgentGuard services stopped.'
}
