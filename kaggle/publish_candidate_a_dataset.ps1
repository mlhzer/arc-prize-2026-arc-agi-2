# Publish the frozen Candidate A Stage-A bundle as a private flat Kaggle dataset.
# Default mode audits a disposable staging directory and does not call Kaggle.
# Pass -Create to run: kaggle datasets create -p <flat-staging-root>
# This script does not modify files under kaggle/stage-a-candidate-a/.

[CmdletBinding()]
param(
    [string]$RepoRoot = "",
    [string]$StagingParent = "",
    [switch]$Create,
    [string]$KaggleExecutable = ""
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$ExecutionFiles = @(
    "candidate-a-artifact.json",
    "candidate-a-profile.json",
    "compare_candidate_a_metadata.py",
    "hf_causal_lm_gpu_benchmark.py",
    "kernel-metadata.json",
    "stage_a.py",
    "verify_hf_model_package.py"
)
$DatasetTitle = "ARC-AGI-2 | Candidate A Stage-A Execution Bundle"
$DatasetId = "mlhzer/arc-agi-2-candidate-a-stage-a-execution-bundle"
$DatasetDescription = "Reproducible Candidate A Stage-A execution bundle for ARC-AGI-2. No model weights are included. The Kaggle Qwen resource qwen-lm/qwen2.5-coder/transformers/14b-instruct-awq/1 is attached separately. The bundled source files are MIT-0."
$MetadataName = "dataset-metadata.json"
$StagingName = "arc-agi-2-candidate-a-stage-a-execution-bundle"

function Fail([string]$Message) {
    throw "publication invariant failed: $Message"
}

function Get-FullPath([string]$Path) {
    return [System.IO.Path]::GetFullPath($Path)
}

function Test-ChildPath([string]$Parent, [string]$Child) {
    $parentFull = Get-FullPath $Parent
    if (-not $parentFull.EndsWith("\")) {
        $parentFull = $parentFull + "\"
    }
    $childFull = Get-FullPath $Child
    return $childFull.StartsWith($parentFull, [System.StringComparison]::OrdinalIgnoreCase)
}

function Get-Sha256Hex([string]$Path) {
    $sha = [System.Security.Cryptography.SHA256]::Create()
    $stream = [System.IO.File]::Open($Path, [System.IO.FileMode]::Open, [System.IO.FileAccess]::Read, [System.IO.FileShare]::Read)
    try {
        $hash = $sha.ComputeHash($stream)
    } finally {
        $stream.Dispose()
        $sha.Dispose()
    }
    return ([System.BitConverter]::ToString($hash)).Replace("-", "").ToLowerInvariant()
}

function Test-ExcludedName([string]$Name) {
    return $Name -eq "__pycache__" -or $Name.EndsWith(".pyc")
}

function Assert-SourceBundle([string]$Source) {
    if (-not (Test-Path -LiteralPath $Source -PathType Container)) {
        Fail "authoritative bundle directory is missing: $Source"
    }
    $children = @(Get-ChildItem -LiteralPath $Source -Force)
    foreach ($child in $children) {
        if (Test-ExcludedName $child.Name) {
            continue
        }
        if ($child.PSIsContainer) {
            Fail "unexpected directory in source bundle: $($child.Name)"
        }
        if ($ExecutionFiles -notcontains $child.Name) {
            Fail "unexpected file in source bundle: $($child.Name)"
        }
        if ($child.Attributes -band [System.IO.FileAttributes]::ReparsePoint) {
            Fail "refusing to copy reparse point: $($child.Name)"
        }
    }
    foreach ($name in $ExecutionFiles) {
        $path = Join-Path $Source $name
        if (-not (Test-Path -LiteralPath $path -PathType Leaf)) {
            Fail "missing source file: $name"
        }
    }
}

function Write-DatasetMetadata([string]$Path) {
    $json = @"
{
  "title": "$DatasetTitle",
  "id": "$DatasetId",
  "licenses": [{"name": "other"}],
  "description": "$DatasetDescription"
}
"@
    $encoding = [System.Text.UTF8Encoding]::new($false)
    [System.IO.File]::WriteAllText($Path, ($json.Trim() + "`n"), $encoding)
}

function Assert-StagedBundle([string]$Source, [string]$Staging) {
    $children = @(Get-ChildItem -LiteralPath $Staging -Force)
    foreach ($child in $children) {
        if ($child.PSIsContainer) {
            Fail "directory in upload root: $($child.Name)"
        }
    }
    $execution = @($children | Where-Object { $_.Name -ne $MetadataName })
    if ($execution.Count -ne $ExecutionFiles.Count) {
        Fail "upload root must contain exactly $($ExecutionFiles.Count) execution files, found $($execution.Count)"
    }
    $actualNames = @($execution | ForEach-Object { $_.Name } | Sort-Object)
    $expectedNames = @($ExecutionFiles | Sort-Object)
    for ($index = 0; $index -lt $expectedNames.Count; $index++) {
        if ($actualNames[$index] -ne $expectedNames[$index]) {
            Fail "staged execution file mismatch: expected $($expectedNames[$index]), found $($actualNames[$index])"
        }
    }
    $metadataPath = Join-Path $Staging $MetadataName
    if (-not (Test-Path -LiteralPath $metadataPath -PathType Leaf)) {
        Fail "missing $MetadataName"
    }
    foreach ($name in $ExecutionFiles) {
        $sourcePath = Join-Path $Source $name
        $stagedPath = Join-Path $Staging $name
        $sourceHash = Get-Sha256Hex $sourcePath
        $stagedHash = Get-Sha256Hex $stagedPath
        $sourceLength = (Get-Item -LiteralPath $sourcePath).Length
        $stagedLength = (Get-Item -LiteralPath $stagedPath).Length
        if ($sourceHash -ne $stagedHash -or $sourceLength -ne $stagedLength) {
            Fail "$name staged bytes do not match the authoritative source"
        }
        Write-Output ("sha256 {0} {1}" -f $name, $stagedHash)
    }
    $metadata = Get-Content -LiteralPath $metadataPath -Raw -Encoding utf8 | ConvertFrom-Json
    if ($metadata.title -ne $DatasetTitle) {
        Fail "dataset title mismatch"
    }
    if ($metadata.id -ne $DatasetId) {
        Fail "dataset id mismatch"
    }
    $licenses = @($metadata.licenses)
    if ($licenses.Count -ne 1 -or $licenses[0].name -ne "other") {
        Fail "dataset license must be the single Kaggle value other"
    }
    foreach ($phrase in @(
        "Reproducible Candidate A Stage-A execution bundle",
        "No model weights are included",
        "qwen-lm/qwen2.5-coder/transformers/14b-instruct-awq/1",
        "attached separately",
        "MIT-0"
    )) {
        if ($metadata.description -notlike "*$phrase*") {
            Fail "dataset description is missing required text: $phrase"
        }
    }
}

function Resolve-KaggleExecutable([string]$Explicit) {
    if ($Explicit) {
        if (-not (Test-Path -LiteralPath $Explicit -PathType Leaf)) {
            Fail "Kaggle executable not found: $Explicit"
        }
        return (Resolve-Path -LiteralPath $Explicit).Path
    }
    $isolated = Join-Path $env:USERPROFILE ".tools\kaggle-cli\Scripts\kaggle.exe"
    if (Test-Path -LiteralPath $isolated -PathType Leaf) {
        return $isolated
    }
    $command = Get-Command kaggle -ErrorAction SilentlyContinue
    if ($null -ne $command -and $command.Source) {
        return $command.Source
    }
    Fail "Kaggle CLI was not found"
}

function Invoke-DatasetCreate([string]$Executable, [string]$Staging, [string]$WorkingDirectory) {
    $publishArgs = @("datasets", "create", "-p", $Staging)
    $forbidden = @("--public", "-u", "--dir-mode", "-r", "zip", "tar")
    foreach ($arg in $publishArgs) {
        if ($forbidden -contains $arg) {
            Fail "refusing forbidden dataset create argument: $arg"
        }
    }
    if ($publishArgs.Count -ne 4 -or $publishArgs[0] -ne "datasets" -or $publishArgs[1] -ne "create" -or $publishArgs[2] -ne "-p") {
        Fail "dataset create command drifted from kaggle datasets create -p"
    }
    $process = Start-Process -FilePath $Executable -ArgumentList $publishArgs -WorkingDirectory $WorkingDirectory -Wait -PassThru -NoNewWindow
    if ($null -eq $process.ExitCode -or $process.ExitCode -ne 0) {
        Fail "kaggle datasets create failed with exit code $($process.ExitCode)"
    }
}

if (-not $RepoRoot) {
    $RepoRoot = Split-Path -Parent $PSScriptRoot
}
$RepoRoot = Get-FullPath $RepoRoot
$source = Join-Path $RepoRoot "kaggle\stage-a-candidate-a"
if (-not $StagingParent) {
    $StagingParent = Join-Path (Split-Path -Parent $RepoRoot) "kaggle-work"
}
$StagingParent = Get-FullPath $StagingParent
$staging = Join-Path $StagingParent $StagingName

if (Test-ChildPath $RepoRoot $staging) {
    Fail "refusing to stage inside the Git repository: $staging"
}
if (-not (Test-ChildPath $StagingParent $staging)) {
    Fail "staging directory escapes its parent: $staging"
}
if ((Get-FullPath $source) -eq $staging -or (Test-ChildPath $source $staging)) {
    Fail "refusing to use the source bundle as staging"
}

Assert-SourceBundle $source

if (Test-Path -LiteralPath $staging) {
    Remove-Item -LiteralPath $staging -Recurse -Force
}
New-Item -ItemType Directory -Path $StagingParent -Force | Out-Null
New-Item -ItemType Directory -Path $staging | Out-Null

foreach ($name in $ExecutionFiles) {
    Copy-Item -LiteralPath (Join-Path $source $name) -Destination (Join-Path $staging $name)
}
Write-DatasetMetadata (Join-Path $staging $MetadataName)
Assert-StagedBundle $source $staging

Write-Output "staging=$staging"
Write-Output "execution_files=$($ExecutionFiles.Count)"
Write-Output "directories=0"
if (-not $Create) {
    Write-Output "mode=audit"
    return
}

$executable = Resolve-KaggleExecutable $KaggleExecutable
Invoke-DatasetCreate $executable $staging $StagingParent
Write-Output "mode=create"
