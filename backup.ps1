param(
    [Parameter(Mandatory = $true)]
    [string]$TargetDir,

    [switch]$VerifyOnly
)

$ErrorActionPreference = "Stop"
$SourceRoot = "D:\fno"
$TargetRoot = [System.IO.Path]::GetFullPath($TargetDir)

if ($TargetRoot.TrimEnd('\') -eq $SourceRoot.TrimEnd('\')) {
    throw "TargetDir cannot be identical to source root ($SourceRoot)."
}

New-Item -ItemType Directory -Force -Path $TargetRoot | Out-Null

function Invoke-SafeRobocopy {
    param(
        [string]$Src,
        [string]$Dst,
        [string[]]$FileFilter = @(),
        [switch]$Recursive
    )
    $rcArgs = @($Src, $Dst)
    if ($FileFilter.Count -gt 0) { $rcArgs += $FileFilter }
    if ($Recursive) { $rcArgs += "/E" }
    $rcArgs += @("/R:2", "/W:2", "/NP", "/NFL", "/NDL")
    if ($VerifyOnly) { $rcArgs += "/L" }

    & robocopy @rcArgs | Out-Host
    $rc = $LASTEXITCODE
    if ($rc -ge 8) {
        throw "robocopy failed ($Src -> $Dst) with exit code $rc"
    }
    return [int]$rc
}

$folders = @("code", "store", "RAW DATA", "external")
foreach ($f in $folders) {
    $srcPath = Join-Path $SourceRoot $f
    $dstPath = Join-Path $TargetRoot $f
    if (-not (Test-Path -LiteralPath $srcPath -PathType Container)) {
        throw "Missing required source folder: $srcPath"
    }
    Write-Host ("Backing up {0} -> {1} (robocopy /E{2})..." -f $srcPath, $dstPath, $(if ($VerifyOnly) { " /L dry-run" } else { "" }))
    $rc = Invoke-SafeRobocopy -Src $srcPath -Dst $dstPath -Recursive
    Write-Host ("  OK (robocopy exit={0})" -f $rc)
}

# Explicitly copy append-only prediction_log.csv to a top-level snapshot directory too
$logSrcDir = Join-Path $SourceRoot "code\marketlens_vol\data"
$logDstDir = Join-Path $TargetRoot "prediction_log"
Write-Host ("Backing up prediction_log.csv -> {0}..." -f $logDstDir)
$rcLog = Invoke-SafeRobocopy -Src $logSrcDir -Dst $logDstDir -FileFilter @("prediction_log.csv")
Write-Host ("  OK (robocopy exit={0})" -f $rcLog)

Write-Host ("Backup finished{0}: {1}" -f $(if ($VerifyOnly) { " (verify-only dry run)" } else { "" }), $TargetRoot)
exit 0
