param([switch]$PrepareDirectories)
. (Join-Path $PSScriptRoot 'local-common.ps1')
foreach ($command in @('node.exe','npm.cmd','git.exe')) {
    if (!(Get-Command $command -ErrorAction SilentlyContinue)) { throw "$command is missing from PATH." }
}
$node = [version]((& node.exe -p 'process.versions.node').Trim())
if (!(($node.Major -eq 20 -and $node.Minor -ge 19) -or $node -ge [version]'22.12')) {
    throw 'Node.js 20.19+ (20.x) or 22.12+ is required.'
}
$config = Get-AgentGuardConfig
if ([version]$config.python -lt [version]'3.11') { throw 'Python 3.11 or newer is required.' }
Invoke-Backend @('-m','pip','check')
Push-Location -LiteralPath $Frontend
try {
    & npm.cmd ls --depth=0 --silent | Out-Null
    if ($LASTEXITCODE -ne 0) { throw 'Frontend packages are missing. Run npm ci in frontend.' }
} finally { Pop-Location }
if ($PrepareDirectories) { Invoke-Backend @('-m','app.local_runtime','prepare') }
Write-Output "Python $($config.python), Node.js $node, Git and package checks passed."
