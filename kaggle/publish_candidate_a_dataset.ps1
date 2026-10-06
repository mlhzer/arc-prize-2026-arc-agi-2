# Publish the frozen Candidate A Stage-A bundle as a private flat Kaggle dataset.
# Default mode audits a disposable staging directory and does not call Kaggle.
# Pass -Create to run: kaggle datasets create -p <flat-staging-root>
# This script does not modify files under kaggle/stage-a-candidate-a/.
#
# Frozen Git source bundle: 7 files, including kernel-metadata.json.
# Local staging root: those 7 files plus dataset-metadata.json.
# Kaggle uploadable payload: 6 files. upload_files() skips kernel-metadata.json.
# kernel-metadata.json stays under that name for kernel push. It is not renamed or duplicated.

[CmdletBinding()]
param(
    [string]$RepoRoot = "",
    [string]$StagingParent = "",
    [switch]$Create,
    [string]$KaggleExecutable = ""
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$SourceBundleFiles = @(
    "candidate-a-artifact.json",
    "candidate-a-profile.json",
    "compare_candidate_a_metadata.py",
    "hf_causal_lm_gpu_benchmark.py",
    "kernel-metadata.json",
    "stage_a.py",
    "verify_hf_model_package.py"
)
$ReservedKaggleMetadataFiles = @(
    "kernel-metadata.json"
)
$KaggleUploadableFiles = @(
    "candidate-a-artifact.json",
    "candidate-a-profile.json",
    "compare_candidate_a_metadata.py",
    "hf_causal_lm_gpu_benchmark.py",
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
        if ($SourceBundleFiles -notcontains $child.Name) {
            Fail "unexpected file in source bundle: $($child.Name)"
        }
        if ($child.Attributes -band [System.IO.FileAttributes]::ReparsePoint) {
            Fail "refusing to copy reparse point: $($child.Name)"
        }
    }
    foreach ($name in $SourceBundleFiles) {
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
    $sourceFiles = @($children | Where-Object { $_.Name -ne $MetadataName })
    if ($children.Count -ne ($SourceBundleFiles.Count + 1)) {
        Fail "staging root must contain $($SourceBundleFiles.Count) source files plus $MetadataName, found $($children.Count)"
    }
    if ($sourceFiles.Count -ne $SourceBundleFiles.Count) {
        Fail "staging root must contain exactly $($SourceBundleFiles.Count) frozen source files, found $($sourceFiles.Count)"
    }
    $actualNames = @($sourceFiles | ForEach-Object { $_.Name } | Sort-Object)
    $expectedNames = @($SourceBundleFiles | Sort-Object)
    for ($index = 0; $index -lt $expectedNames.Count; $index++) {
        if ($actualNames[$index] -ne $expectedNames[$index]) {
            Fail "staged source file mismatch: expected $($expectedNames[$index]), found $($actualNames[$index])"
        }
    }
    $metadataPath = Join-Path $Staging $MetadataName
    if (-not (Test-Path -LiteralPath $metadataPath -PathType Leaf)) {
        Fail "missing $MetadataName"
    }
    foreach ($name in $SourceBundleFiles) {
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

function Assert-FileClassification {
    if ($SourceBundleFiles.Count -ne 7) {
        Fail "frozen source bundle identity must contain 7 files"
    }
    if ($KaggleUploadableFiles.Count -ne 6) {
        Fail "Kaggle uploadable payload must contain 6 files"
    }
    if ($ReservedKaggleMetadataFiles.Count -ne 1 -or $ReservedKaggleMetadataFiles[0] -ne "kernel-metadata.json") {
        Fail "kernel-metadata.json must be the single reserved Kaggle dataset-upload file"
    }
    if ($KaggleUploadableFiles -contains "kernel-metadata.json") {
        Fail "kernel-metadata.json is reserved and cannot be classified as uploadable"
    }
    $classifiedNames = [System.Collections.Generic.List[string]]::new()
    foreach ($name in $KaggleUploadableFiles) {
        $classifiedNames.Add($name)
    }
    foreach ($name in $ReservedKaggleMetadataFiles) {
        if ($SourceBundleFiles -notcontains $name) {
            Fail "classified file is not in the frozen source bundle: $name"
        }
        $classifiedNames.Add($name)
    }
    foreach ($name in $KaggleUploadableFiles) {
        if ($SourceBundleFiles -notcontains $name) {
            Fail "classified file is not in the frozen source bundle: $name"
        }
    }
    $classified = @($classifiedNames | Sort-Object -Unique)
    $expected = @($SourceBundleFiles | Sort-Object)
    if ($classified.Count -ne $expected.Count) {
        Fail "uploadable files plus reserved metadata must equal the frozen source bundle"
    }
    for ($index = 0; $index -lt $expected.Count; $index++) {
        if ($classified[$index] -ne $expected[$index]) {
            Fail "source classification mismatch: expected $($expected[$index]), found $($classified[$index])"
        }
    }
}

function Assert-CreatePreconditions([string]$Staging) {
    Assert-FileClassification
    $children = @(Get-ChildItem -LiteralPath $Staging -Force)
    foreach ($child in $children) {
        if ($child.PSIsContainer) {
            Fail "directory in upload root: $($child.Name)"
        }
    }
    if ($children.Count -ne 8) {
        Fail "before create, staging root must contain 7 source files plus dataset-metadata.json, found $($children.Count)"
    }
    foreach ($name in $SourceBundleFiles) {
        if (-not (Test-Path -LiteralPath (Join-Path $Staging $name) -PathType Leaf)) {
            Fail "before create, missing staged source file: $name"
        }
    }
    if (-not (Test-Path -LiteralPath (Join-Path $Staging $MetadataName) -PathType Leaf)) {
        Fail "before create, missing dataset-metadata.json"
    }
    foreach ($name in $KaggleUploadableFiles) {
        if (-not (Test-Path -LiteralPath (Join-Path $Staging $name) -PathType Leaf)) {
            Fail "before create, missing uploadable file: $name"
        }
    }
    $reservedPath = Join-Path $Staging "kernel-metadata.json"
    if (-not (Test-Path -LiteralPath $reservedPath -PathType Leaf)) {
        Fail "kernel-metadata.json is reserved Kaggle metadata, not a missing source file"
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

Assert-FileClassification
Assert-SourceBundle $source

if (Test-Path -LiteralPath $staging) {
    Remove-Item -LiteralPath $staging -Recurse -Force
}
New-Item -ItemType Directory -Path $StagingParent -Force | Out-Null
New-Item -ItemType Directory -Path $staging | Out-Null

foreach ($name in $SourceBundleFiles) {
    Copy-Item -LiteralPath (Join-Path $source $name) -Destination (Join-Path $staging $name)
}
Write-DatasetMetadata (Join-Path $staging $MetadataName)
Assert-StagedBundle $source $staging

Write-Output "staging=$staging"
Write-Output "source_bundle_files=$($SourceBundleFiles.Count)"
Write-Output "kaggle_uploadable_files=$($KaggleUploadableFiles.Count)"
Write-Output "reserved_kaggle_metadata_files=$($ReservedKaggleMetadataFiles.Count)"
Write-Output ("kaggle_uploadable_payload=" + ($KaggleUploadableFiles -join ","))
Write-Output ("reserved_kaggle_metadata=" + ($ReservedKaggleMetadataFiles -join ","))
Write-Output "kernel-metadata.json=reserved_kaggle_dataset_upload"
Write-Output "directories=0"
if (-not $Create) {
    Write-Output "mode=audit"
    return
}

Assert-CreatePreconditions $staging
$executable = Resolve-KaggleExecutable $KaggleExecutable
Invoke-DatasetCreate $executable $staging $StagingParent
Write-Output "mode=create"
