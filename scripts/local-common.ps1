$ErrorActionPreference = 'Stop'
$ProjectRoot = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '..')).Path
$Backend = Join-Path $ProjectRoot 'backend'
$Frontend = Join-Path $ProjectRoot 'frontend'
$Python = Join-Path $Backend '.venv\Scripts\python.exe'
function Invoke-Backend {
    param([string[]]$Arguments)
    if (!(Test-Path -LiteralPath $Python -PathType Leaf)) { throw 'Create backend/.venv first. See the installation guide.' }
    Push-Location -LiteralPath $Backend
    try {
        & $Python @Arguments
        if ($LASTEXITCODE -ne 0) { throw "Backend command failed with exit code $LASTEXITCODE." }
    } finally { Pop-Location }
}
function Get-AgentGuardConfig { Invoke-Backend @('-m','app.local_runtime','config') | ConvertFrom-Json }
function Get-ProjectPath {
    param([string]$Path)
    if ([IO.Path]::IsPathRooted($Path)) { return [IO.Path]::GetFullPath($Path) }
    [IO.Path]::GetFullPath((Join-Path $ProjectRoot $Path))
}
function Get-RuntimePath {
    param([string]$Directory)
    Get-ProjectPath $(if ($Directory) { $Directory } else { 'data\runtime' })
}
function New-Origin {
    param([string]$Name,[int]$Port)
    $literal = $Name.Trim('[',']')
    $ip = $null
    if ($literal -ne 'localhost' -and !([Net.IPAddress]::TryParse($literal,[ref]$ip) -and [Net.IPAddress]::IsLoopback($ip))) {
        throw 'Local start accepts loopback hosts only.'
    }
    if ($literal.Contains(':')) { $literal = "[$literal]" }
    "http://${literal}:$Port"
}
function Test-PortFree {
    param([string]$Name,[int]$Port)
    $ip = if ($Name -eq 'localhost') { [Net.IPAddress]::Loopback } else { [Net.IPAddress]::Parse($Name.Trim('[',']')) }
    $listener = [Net.Sockets.TcpListener]::new($ip,$Port)
    try {
        $listener.Server.ExclusiveAddressUse = $true
        $listener.Start()
    } catch { throw "Port $Port is occupied or unavailable. Choose a free loopback port." }
    finally { $listener.Stop() }
}
function Get-OwnedProcess {
    param($Entry)
    $live = Get-Process -Id $Entry.pid -ErrorAction SilentlyContinue
    if (!$live) { return }
    try {
        if ($live.StartTime.ToUniversalTime().Ticks.ToString() -ne $Entry.started) { return }
    } catch { return }
    $row = Get-CimInstance Win32_Process -Filter "ProcessId=$($live.Id)"
    if ($row -and $row.CommandLine -and $row.CommandLine.Contains([string]$Entry.marker)) { $live }
}
function Use-RuntimeLock {
    param([string]$Directory,[scriptblock]$Action)
    [IO.Directory]::CreateDirectory($Directory) | Out-Null
    $path = Join-Path $Directory 'operation.lock'
    $lock = [IO.File]::Open($path,[IO.FileMode]::OpenOrCreate,[IO.FileAccess]::ReadWrite,[IO.FileShare]::None)
    try { & $Action } finally { $lock.Dispose() }
}
function Invoke-Probe {
    param([string]$Uri)
    try {
        $response = Invoke-WebRequest -UseBasicParsing -Uri $Uri -TimeoutSec 5
        if ($response.StatusCode -eq 200) { $response }
    } catch { return }
}
function Read-State {
    param([string]$Folder)
    $state = Join-Path $Folder 'services.json'
    if (Test-Path -LiteralPath $state) {
        $record = Get-Content -LiteralPath $state -Raw -Encoding UTF8 | ConvertFrom-Json
        if ($record.root -ne $ProjectRoot) { throw 'Runtime state belongs to a different AgentGuard directory.' }
        $record
    }
}
