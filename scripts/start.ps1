param([ValidateSet('production','development')][string]$Mode = 'production',[string]$RuntimeDirectory)
. (Join-Path $PSScriptRoot 'local-common.ps1')
$folder = Get-RuntimePath $RuntimeDirectory
Use-RuntimeLock $folder {
    $previous = Read-State $folder
    if ($previous -and @($previous.processes | Where-Object { Get-OwnedProcess $_ }).Count) {
        throw 'AgentGuard services are already managed here. Use status.ps1 or restart.ps1.'
    }
    & (Join-Path $PSScriptRoot 'check-environment.ps1') -PrepareDirectories
    $config = Get-AgentGuardConfig
    $origin = New-Origin $config.host $config.port
    Test-PortFree $config.host $config.port
    $frontHost = if ($env:AGENTGUARD_FRONTEND_HOST) { $env:AGENTGUARD_FRONTEND_HOST } else { '127.0.0.1' }
    $frontPort = if ($env:AGENTGUARD_FRONTEND_PORT) { [int]$env:AGENTGUARD_FRONTEND_PORT } else { 5173 }
    $web = $origin
    if ($Mode -eq 'development') {
        if ($frontPort -eq $config.port) { throw 'Frontend and backend ports must differ in development.' }
        $web = New-Origin $frontHost $frontPort
        Test-PortFree $frontHost $frontPort
    }
    Invoke-Backend @('-m','alembic','upgrade','head')
    $priorPrefix = $env:VITE_API_PREFIX
    $priorUrl = $env:AGENTGUARD_BACKEND_URL
    $env:VITE_API_PREFIX = $config.prefix
    $env:AGENTGUARD_BACKEND_URL = $origin
    $record = [ordered]@{ root=$ProjectRoot; mode=$Mode; api=$origin; web=$web; prefix=$config.prefix; processes=@() }
    $statePath = Join-Path $folder 'services.json'
    $run = [Guid]::NewGuid().ToString('N')
    function Start-Owned {
        param([string]$Name,[string]$Executable,[string]$Arguments,[string]$Directory)
        $marker = Join-Path $folder "$run-$Name.stop"
        $launch = @{
            FilePath=$Executable; ArgumentList=('{0} "{1}"' -f $Arguments,$marker)
            WorkingDirectory=$Directory; WindowStyle='Hidden'; PassThru=$true
            RedirectStandardOutput=(Join-Path $folder "$Name.stdout.log")
            RedirectStandardError=(Join-Path $folder "$Name.stderr.log")
        }
        $process = Start-Process @launch
        $record.processes += @{ role=$Name; pid=$process.Id; marker=$marker; started=$process.StartTime.ToUniversalTime().Ticks.ToString() }
        $record | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath $statePath -Encoding UTF8
    }
    try {
        $backendCommand = "-m app.local_runtime serve --mode $Mode"
        if ($Mode -eq 'production') {
            $dist = Join-Path $folder "frontend-$run"
            Push-Location -LiteralPath $Frontend
            try {
                & npm.cmd run build -- --outDir $dist
                if ($LASTEXITCODE -ne 0) { throw 'Frontend production build failed.' }
            } finally { Pop-Location }
            $backendCommand += (' --dist "{0}"' -f $dist)
        }
        Start-Owned 'backend' $Python "$backendCommand --stop-file" $Backend
        if ($Mode -eq 'development') {
            Start-Owned 'frontend' (Get-Command node.exe).Source 'local-runner.mjs' $Frontend
        }
        $deadline = [datetime]::UtcNow.AddSeconds(35)
        $ui = $null
        do {
            $api = Invoke-Probe "$origin$($config.prefix)/health/ready"
            if ($api) { $ui = Invoke-Probe $web }
            if ($api -and $ui -and $ui.Content -match 'name="application-name"') { break }
            Start-Sleep -Milliseconds 400
        } until ([datetime]::UtcNow -ge $deadline)
        if (!($api -and $ui -and $ui.Content -match 'name="application-name"')) {
            throw 'Startup health check failed. Review the runtime stdout and stderr logs.'
        }
        $null = Invoke-Probe "$origin$($config.prefix)/health/dependencies"
        Write-Output "AgentGuard $($config.version) ($Mode): $web"
        Write-Output "Swagger: $origin/docs"
        Write-Output "Runtime directory: $folder"
    } catch {
        foreach ($entry in $record.processes) {
            if (Get-OwnedProcess $entry) { [IO.File]::WriteAllText($entry.marker,'stop') }
        }
        throw
    } finally {
        $env:VITE_API_PREFIX = $priorPrefix
        $env:AGENTGUARD_BACKEND_URL = $priorUrl
    }
}
