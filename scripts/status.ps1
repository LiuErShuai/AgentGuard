param([string]$RuntimeDirectory)
. (Join-Path $PSScriptRoot 'local-common.ps1')
$record = Read-State (Get-RuntimePath $RuntimeDirectory)
if (!$record) { Write-Output 'No managed AgentGuard services.'; return }
$processes = @($record.processes | ForEach-Object {
    [pscustomobject]@{ role=$_.role; pid=$_.pid; owned=[bool](Get-OwnedProcess $_) }
})
$backendLive = @($processes | Where-Object { $_.role -eq 'backend' -and $_.owned }).Count -gt 0
$health = if ($backendLive) { Invoke-Probe "$($record.api)$($record.prefix)/health/dependencies" }
$frontend = if (@($processes | Where-Object owned).Count) { Invoke-Probe $record.web }
[pscustomobject]@{
    mode=$record.mode; api=$record.api; frontend=$record.web; frontend_ready=($frontend.Content -match 'name="application-name"')
    processes=$processes; health=$(if ($health) { $health.Content | ConvertFrom-Json })
} | ConvertTo-Json -Depth 6
