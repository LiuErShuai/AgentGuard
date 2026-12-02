[CmdletBinding(SupportsShouldProcess,ConfirmImpact='High')]
param([string]$RuntimeDirectory,[ValidateRange(1,3650)][int]$Days = 30)
. (Join-Path $PSScriptRoot 'local-common.ps1')
$folder = Get-RuntimePath $RuntimeDirectory
if (!(Test-Path -LiteralPath $folder -PathType Container)) { return }
Use-RuntimeLock $folder {
    if (Read-State $folder) { throw 'Stop managed services before clearing runtime logs.' }
    $before = [DateTime]::UtcNow.AddDays(-$Days)
    foreach ($name in @('backend.stdout.log','backend.stderr.log','frontend.stdout.log','frontend.stderr.log')) {
        $file = Get-Item -LiteralPath (Join-Path $folder $name) -ErrorAction SilentlyContinue
        if ($file -and !$file.PSIsContainer -and !($file.Attributes -band [IO.FileAttributes]::ReparsePoint) -and $file.LastWriteTimeUtc -lt $before) {
            if ($PSCmdlet.ShouldProcess($file.FullName,'Delete old launcher log')) { Remove-Item -LiteralPath $file.FullName }
        }
    }
}
